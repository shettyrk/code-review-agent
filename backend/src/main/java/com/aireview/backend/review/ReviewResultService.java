package com.aireview.backend.review;

import com.aireview.backend.github.GitHubApiClient;
import com.fasterxml.jackson.databind.JsonNode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ReviewResultService {
    private static final String SUMMARY_MARKER = "<!-- ai-code-review-agent:summary -->";

    private final ReviewRunRepository reviewRunRepository;
    private final PostedCommentRepository postedCommentRepository;
    private final ReviewRunService reviewRunService;
    private final GitHubApiClient gitHubApiClient;

    public ReviewResultService(
            ReviewRunRepository reviewRunRepository,
            PostedCommentRepository postedCommentRepository,
            ReviewRunService reviewRunService,
            GitHubApiClient gitHubApiClient
    ) {
        this.reviewRunRepository = reviewRunRepository;
        this.postedCommentRepository = postedCommentRepository;
        this.reviewRunService = reviewRunService;
        this.gitHubApiClient = gitHubApiClient;
    }

    @Transactional
    public void acceptResult(UUID reviewRunId, ReviewResultRequest result) {
        ReviewRun run = reviewRunService.markRunning(reviewRunId);
        if (run.getStatus() == ReviewRunStatus.COMPLETED) {
            return;
        }

        Long summaryCommentId = upsertSummary(run, result);
        postInlineComments(run, result.inlineCommentsOrEmpty());
        recordSummary(run, result.summaryMarkdown(), summaryCommentId);
        reviewRunService.markCompleted(reviewRunId, result.riskLevel(), summaryCommentId);
    }

    private Long upsertSummary(ReviewRun run, ReviewResultRequest result) {
        String body = SUMMARY_MARKER + "\n"
                + "**AI Code Review Agent**\n\n"
                + "Repository: `" + run.getRepositoryFullName() + "`\n\n"
                + "Pull request: `#" + run.getPullRequestNumber() + "`\n\n"
                + "Head SHA: `" + run.getHeadSha() + "`\n\n"
                + result.summaryMarkdown();

        JsonNode comments = gitHubApiClient.listIssueComments(run);
        for (JsonNode comment : comments) {
            String existingBody = comment.path("body").asText("");
            if (existingBody.startsWith(SUMMARY_MARKER)) {
                long id = comment.path("id").asLong();
                gitHubApiClient.updateIssueComment(run, id, body);
                return id;
            }
        }
        JsonNode created = gitHubApiClient.createIssueComment(run, body);
        return created.path("id").asLong();
    }

    private void postInlineComments(ReviewRun run, List<ReviewResultRequest.InlineReviewComment> inlineComments) {
        List<Map<String, Object>> reviewComments = new ArrayList<>();
        for (ReviewResultRequest.InlineReviewComment comment : inlineComments) {
            String hash = hash(comment.path() + ":" + comment.line() + ":" + comment.body());
            if (postedCommentRepository.findByReviewRunIdAndCommentTypeAndBodyHash(
                    run.getId(), "INLINE", hash).isPresent()) {
                continue;
            }
            reviewComments.add(Map.of(
                    "path", comment.path(),
                    "line", comment.line(),
                    "side", "RIGHT",
                    "body", comment.body()
            ));
        }

        if (reviewComments.isEmpty()) {
            return;
        }
        JsonNode review = gitHubApiClient.createPullRequestReview(run, reviewComments);
        JsonNode returnedComments = review.path("comments");
        for (int i = 0; i < inlineComments.size(); i++) {
            ReviewResultRequest.InlineReviewComment comment = inlineComments.get(i);
            String hash = hash(comment.path() + ":" + comment.line() + ":" + comment.body());
            if (postedCommentRepository.findByReviewRunIdAndCommentTypeAndBodyHash(run.getId(), "INLINE", hash).isPresent()) {
                continue;
            }
            PostedComment posted = new PostedComment();
            posted.setReviewRun(run);
            posted.setCommentType("INLINE");
            posted.setPath(comment.path());
            posted.setLine(comment.line());
            posted.setBody(comment.body());
            posted.setBodyHash(hash);
            posted.setSeverity(comment.severity());
            posted.setCategory(comment.category());
            if (returnedComments.isArray() && returnedComments.size() > i) {
                posted.setGithubCommentId(returnedComments.get(i).path("id").asLong());
            }
            postedCommentRepository.save(posted);
        }
    }

    private void recordSummary(ReviewRun run, String body, Long githubCommentId) {
        String hash = hash("SUMMARY:" + body);
        postedCommentRepository.findByReviewRunIdAndCommentTypeAndBodyHash(run.getId(), "SUMMARY", hash)
                .orElseGet(() -> {
                    PostedComment posted = new PostedComment();
                    posted.setReviewRun(run);
                    posted.setCommentType("SUMMARY");
                    posted.setGithubCommentId(githubCommentId);
                    posted.setBody(body);
                    posted.setBodyHash(hash);
                    posted.setSeverity("info");
                    posted.setCategory("summary");
                    return postedCommentRepository.save(posted);
                });
    }

    @Transactional
    public void markFailed(UUID reviewRunId, String reason) {
        reviewRunService.markFailed(reviewRunId, reason);
    }

    private String hash(String value) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to hash posted comment", ex);
        }
    }
}

