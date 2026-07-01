package com.aireview.backend.internal;

import com.aireview.backend.review.ReviewResultRequest;
import com.aireview.backend.review.ReviewResultService;
import jakarta.validation.Valid;
import java.util.Map;
import java.util.UUID;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/internal/review-runs/{reviewRunId}")
public class ReviewResultController {
    private final ReviewResultService reviewResultService;

    public ReviewResultController(ReviewResultService reviewResultService) {
        this.reviewResultService = reviewResultService;
    }

    @PostMapping("/results")
    public Map<String, String> results(
            @PathVariable UUID reviewRunId,
            @Valid @RequestBody ReviewResultRequest request
    ) {
        reviewResultService.acceptResult(reviewRunId, request);
        return Map.of("status", "accepted");
    }

    @PostMapping("/failure")
    public Map<String, String> failure(@PathVariable UUID reviewRunId, @RequestBody Map<String, String> request) {
        reviewResultService.markFailed(reviewRunId, request.getOrDefault("reason", "review failed"));
        return Map.of("status", "recorded");
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<Map<String, String>> handle(Exception ex) {
        return ResponseEntity.internalServerError().body(Map.of("error", ex.getMessage()));
    }
}

