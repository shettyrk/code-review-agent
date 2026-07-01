package com.aireview.backend.admin;

import com.aireview.backend.github.GitHubApiClient;
import com.aireview.backend.review.PostedComment;
import com.aireview.backend.review.PostedCommentRepository;
import com.aireview.backend.review.ReviewRun;
import com.aireview.backend.review.ReviewRunRepository;
import jakarta.validation.Valid;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin")
public class AdminController {
    private final ReviewRunRepository reviewRunRepository;
    private final PostedCommentRepository postedCommentRepository;
    private final GitHubApiClient gitHubApiClient;

    public AdminController(
            ReviewRunRepository reviewRunRepository,
            PostedCommentRepository postedCommentRepository,
            GitHubApiClient gitHubApiClient
    ) {
        this.reviewRunRepository = reviewRunRepository;
        this.postedCommentRepository = postedCommentRepository;
        this.gitHubApiClient = gitHubApiClient;
    }

    @GetMapping("/review-runs")
    public List<ReviewRunSummary> reviewRuns(@RequestParam(defaultValue = "25") int limit) {
        return reviewRunRepository.findAllByOrderByCreatedAtDesc(PageRequest.of(0, Math.min(limit, 100)))
                .stream()
                .map(ReviewRunSummary::from)
                .toList();
    }

    @GetMapping("/review-runs/{id}/comments")
    public List<CommentSummary> comments(@PathVariable UUID id) {
        return postedCommentRepository.findByReviewRunId(id).stream()
                .map(CommentSummary::from)
                .toList();
    }

    @PostMapping("/comments/{id}/feedback")
    @Transactional
    public ResponseEntity<Map<String, String>> feedback(
            @PathVariable UUID id,
            @Valid @RequestBody FeedbackRequest request
    ) {
        PostedComment comment = postedCommentRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("Unknown comment: " + id));
        comment.setFeedback(request.feedback());
        comment.setFeedbackNote(request.note());
        return ResponseEntity.ok(Map.of("status", "saved"));
    }

    @GetMapping("/github/rate-limit/{reviewRunId}")
    public Map<String, Object> githubRateLimit(@PathVariable UUID reviewRunId) {
        ReviewRun run = reviewRunRepository.findById(reviewRunId)
                .orElseThrow(() -> new IllegalArgumentException("Unknown review run: " + reviewRunId));
        return Map.of("data", gitHubApiClient.graphqlRateLimit(run.getInstallationId()));
    }

    public record ReviewRunSummary(
            UUID id,
            String repositoryFullName,
            int pullRequestNumber,
            String headSha,
            String status,
            String riskLevel,
            String queuedAt,
            String completedAt,
            String failureReason
    ) {
        static ReviewRunSummary from(ReviewRun run) {
            return new ReviewRunSummary(
                    run.getId(),
                    run.getRepositoryFullName(),
                    run.getPullRequestNumber(),
                    run.getHeadSha(),
                    run.getStatus().name(),
                    run.getRiskLevel(),
                    run.getQueuedAt() == null ? null : run.getQueuedAt().toString(),
                    run.getCompletedAt() == null ? null : run.getCompletedAt().toString(),
                    run.getFailureReason()
            );
        }
    }

    public record CommentSummary(
            UUID id,
            String commentType,
            String path,
            Integer line,
            String body,
            String severity,
            String category,
            String feedback,
            String feedbackNote
    ) {
        static CommentSummary from(PostedComment comment) {
            return new CommentSummary(
                    comment.getId(),
                    comment.getCommentType(),
                    comment.getPath(),
                    comment.getLine(),
                    comment.getBody(),
                    comment.getSeverity(),
                    comment.getCategory(),
                    comment.getFeedback(),
                    comment.getFeedbackNote()
            );
        }
    }
}

