package com.aireview.backend.internal;

import com.aireview.backend.github.GitHubApiClient;
import com.aireview.backend.review.ReviewRun;
import com.aireview.backend.review.ReviewRunService;
import com.fasterxml.jackson.databind.JsonNode;
import java.util.Map;
import java.util.UUID;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/internal/review-runs/{reviewRunId}/context")
public class ReviewContextController {
    private final ReviewRunService reviewRunService;
    private final GitHubApiClient gitHubApiClient;

    public ReviewContextController(ReviewRunService reviewRunService, GitHubApiClient gitHubApiClient) {
        this.reviewRunService = reviewRunService;
        this.gitHubApiClient = gitHubApiClient;
    }

    @GetMapping(value = "/diff", produces = "text/plain")
    public String diff(@PathVariable UUID reviewRunId) {
        return gitHubApiClient.getPullRequestDiff(run(reviewRunId));
    }

    @GetMapping("/files")
    public JsonNode files(@PathVariable UUID reviewRunId) {
        return gitHubApiClient.listPullRequestFiles(run(reviewRunId));
    }

    @GetMapping(value = "/file", produces = MediaType.TEXT_PLAIN_VALUE)
    public String file(
            @PathVariable UUID reviewRunId,
            @RequestParam String path,
            @RequestParam(defaultValue = "head") String ref
    ) {
        return gitHubApiClient.getFileContent(run(reviewRunId), path, ref);
    }

    @GetMapping("/history")
    public JsonNode history(@PathVariable UUID reviewRunId, @RequestParam String path) {
        return gitHubApiClient.getFileHistory(run(reviewRunId), path);
    }

    @GetMapping("/search")
    public JsonNode search(@PathVariable UUID reviewRunId, @RequestParam String symbol) {
        return gitHubApiClient.searchRepoSymbol(run(reviewRunId), symbol);
    }

    @GetMapping("/repo-config")
    public Map<String, String> repoConfig(@PathVariable UUID reviewRunId) {
        try {
            return Map.of("content", gitHubApiClient.getFileContent(run(reviewRunId), ".ai-review.yml", "head"));
        } catch (GitHubApiClient.GitHubApiException ex) {
            if (ex.statusCode() == 404) {
                return Map.of("content", "");
            }
            throw ex;
        }
    }

    private ReviewRun run(UUID reviewRunId) {
        return reviewRunService.get(reviewRunId);
    }
}

