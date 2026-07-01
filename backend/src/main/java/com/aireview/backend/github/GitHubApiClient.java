package com.aireview.backend.github;

import com.aireview.backend.review.ReviewRun;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.UncheckedIOException;
import java.net.URI;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.StreamUtils;
import org.springframework.web.client.RestClient;

@Component
public class GitHubApiClient {
    private static final Logger log = LoggerFactory.getLogger(GitHubApiClient.class);
    private final GitHubAppTokenProvider tokenProvider;
    private final RestClient restClient;
    private final ObjectMapper objectMapper;

    public GitHubApiClient(
            GitHubAppTokenProvider tokenProvider,
            RestClient.Builder restClientBuilder,
            com.aireview.backend.config.GitHubAppProperties properties,
            ObjectMapper objectMapper
    ) {
        this.tokenProvider = tokenProvider;
        this.restClient = restClientBuilder.baseUrl(properties.apiBaseUrl()).build();
        this.objectMapper = objectMapper;
    }

    public String getPullRequestDiff(ReviewRun run) {
        return requestString(run.getInstallationId(), HttpMethod.GET,
                "/repos/%s/%s/pulls/%d".formatted(run.getRepositoryOwner(), run.getRepositoryName(), run.getPullRequestNumber()),
                null,
                "application/vnd.github.v3.diff");
    }

    public JsonNode listPullRequestFiles(ReviewRun run) {
        List<JsonNode> files = new ArrayList<>();
        int page = 1;
        while (true) {
            String body = requestString(run.getInstallationId(), HttpMethod.GET,
                    "/repos/%s/%s/pulls/%d/files?per_page=100&page=%d".formatted(
                            run.getRepositoryOwner(),
                            run.getRepositoryName(),
                            run.getPullRequestNumber(),
                            page
                    ),
                    null,
                    "application/vnd.github+json");
            JsonNode array = readTree(body);
            if (!array.isArray() || array.isEmpty()) {
                break;
            }
            array.forEach(files::add);
            if (array.size() < 100) {
                break;
            }
            page++;
        }
        return objectMapper.valueToTree(files);
    }

    public String getFileContent(ReviewRun run, String path, String ref) {
        String sha = "base".equalsIgnoreCase(ref) ? run.getBaseSha() : run.getHeadSha();
        return requestString(run.getInstallationId(), HttpMethod.GET,
                "/repos/%s/%s/contents/%s?ref=%s".formatted(
                        run.getRepositoryOwner(),
                        run.getRepositoryName(),
                        encodePath(path),
                        encode(sha)
                ),
                null,
                "application/vnd.github.raw");
    }

    public JsonNode getFileHistory(ReviewRun run, String path) {
        String body = requestString(run.getInstallationId(), HttpMethod.GET,
                "/repos/%s/%s/commits?path=%s&sha=%s&per_page=20".formatted(
                        run.getRepositoryOwner(),
                        run.getRepositoryName(),
                        encode(path),
                        encode(run.getHeadSha())
                ),
                null,
                "application/vnd.github+json");
        return readTree(body);
    }

    public JsonNode searchRepoSymbol(ReviewRun run, String symbol) {
        String query = "%s repo:%s/%s".formatted(symbol, run.getRepositoryOwner(), run.getRepositoryName());
        String body = requestString(run.getInstallationId(), HttpMethod.GET,
                "/search/code?q=%s&per_page=20".formatted(encode(query)),
                null,
                "application/vnd.github+json");
        return readTree(body);
    }

    public JsonNode listIssueComments(ReviewRun run) {
        String body = requestString(run.getInstallationId(), HttpMethod.GET,
                "/repos/%s/%s/issues/%d/comments?per_page=100".formatted(
                        run.getRepositoryOwner(),
                        run.getRepositoryName(),
                        run.getPullRequestNumber()
                ),
                null,
                "application/vnd.github+json");
        return readTree(body);
    }

    public JsonNode createIssueComment(ReviewRun run, String body) {
        return jsonRequest(run.getInstallationId(), HttpMethod.POST,
                "/repos/%s/%s/issues/%d/comments".formatted(
                        run.getRepositoryOwner(),
                        run.getRepositoryName(),
                        run.getPullRequestNumber()
                ),
                Map.of("body", body));
    }

    public JsonNode updateIssueComment(ReviewRun run, long commentId, String body) {
        return jsonRequest(run.getInstallationId(), HttpMethod.PATCH,
                "/repos/%s/%s/issues/comments/%d".formatted(
                        run.getRepositoryOwner(),
                        run.getRepositoryName(),
                        commentId
                ),
                Map.of("body", body));
    }

    public JsonNode createPullRequestReview(ReviewRun run, List<Map<String, Object>> comments) {
        Map<String, Object> payload = Map.of(
                "commit_id", run.getHeadSha(),
                "event", "COMMENT",
                "body", "AI Code Review Agent inline findings.",
                "comments", comments
        );
        return jsonRequest(run.getInstallationId(), HttpMethod.POST,
                "/repos/%s/%s/pulls/%d/reviews".formatted(
                        run.getRepositoryOwner(),
                        run.getRepositoryName(),
                        run.getPullRequestNumber()
                ),
                payload);
    }

    public JsonNode graphqlRateLimit(long installationId) {
        String query = "query { rateLimit { limit cost remaining resetAt } }";
        return jsonRequest(installationId, HttpMethod.POST, "/graphql", Map.of("query", query));
    }

    private JsonNode jsonRequest(long installationId, HttpMethod method, String uri, Object payload) {
        try {
            String body = objectMapper.writeValueAsString(payload);
            return readTree(requestString(installationId, method, uri, body, "application/vnd.github+json"));
        } catch (UncheckedIOException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to serialize GitHub request body", ex);
        }
    }

    private String requestString(long installationId, HttpMethod method, String uri, String body, String accept) {
        String token = tokenProvider.installationToken(installationId);
        int attempts = 0;
        while (true) {
            int currentAttempt = attempts;
            try {
                return restClient.method(method)
                        .uri(URI.create(uri))
                        .headers(headers -> setHeaders(headers, token, accept))
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(body == null ? "" : body)
                        .exchange((request, response) -> {
                            HttpStatusCode status = response.getStatusCode();
                            if (isRateLimited(status, response.getHeaders()) && currentAttempt == 0) {
                                throw new GitHubRateLimitedException(retryDelay(response.getHeaders()));
                            }
                            String responseBody = StreamUtils.copyToString(response.getBody(), StandardCharsets.UTF_8);
                            if (status.isError()) {
                                throw new GitHubApiException(status.value(), responseBody);
                            }
                            return responseBody;
                        });
            } catch (GitHubRateLimitedException ex) {
                attempts++;
                sleepBeforeRetry(ex.delay());
                log.warn("Retried GitHub API request after rate-limit delay: uri={}", uri);
            }
        }
    }

    private void setHeaders(HttpHeaders headers, String token, String accept) {
        headers.setBearerAuth(token);
        headers.setAccept(List.of(MediaType.parseMediaType(accept)));
        headers.set("X-GitHub-Api-Version", "2022-11-28");
    }

    private boolean isRateLimited(HttpStatusCode status, HttpHeaders headers) {
        if (status.value() != 403 && status.value() != 429) {
            return false;
        }
        return "0".equals(headers.getFirst("X-RateLimit-Remaining")) || headers.containsKey("Retry-After");
    }

    private Duration retryDelay(HttpHeaders headers) {
        String retryAfter = headers.getFirst("Retry-After");
        if (retryAfter != null) {
            return Duration.ofSeconds(Math.min(60, Long.parseLong(retryAfter)));
        }
        String reset = headers.getFirst("X-RateLimit-Reset");
        if (reset == null) {
            return Duration.ofSeconds(10);
        }
        long resetEpoch = Long.parseLong(reset);
        long seconds = Math.max(1, resetEpoch - Instant.now().getEpochSecond());
        return Duration.ofSeconds(Math.min(60, seconds));
    }

    private void sleepBeforeRetry(Duration delay) {
        try {
            Thread.sleep(delay.toMillis());
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while backing off GitHub rate limit", ex);
        }
    }

    private JsonNode readTree(String body) {
        try {
            return objectMapper.readTree(body);
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to parse GitHub API response", ex);
        }
    }

    private String encode(String value) {
        return URLEncoder.encode(value, StandardCharsets.UTF_8);
    }

    private String encodePath(String value) {
        return value.split("/", -1).length == 0
                ? value
                : String.join("/", java.util.Arrays.stream(value.split("/"))
                .map(this::encode)
                .toList());
    }

    private static class GitHubRateLimitedException extends RuntimeException {
        private final Duration delay;

        GitHubRateLimitedException(Duration delay) {
            this.delay = delay;
        }

        Duration delay() {
            return delay;
        }
    }

    public static class GitHubApiException extends RuntimeException {
        private final int statusCode;

        public GitHubApiException(int statusCode, String responseBody) {
            super("GitHub API request failed with status %d: %s".formatted(statusCode, responseBody));
            this.statusCode = statusCode;
        }

        public int statusCode() {
            return statusCode;
        }
    }
}
