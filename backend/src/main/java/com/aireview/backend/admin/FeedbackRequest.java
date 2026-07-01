package com.aireview.backend.admin;

import jakarta.validation.constraints.Pattern;

public record FeedbackRequest(
        @Pattern(regexp = "up|down") String feedback,
        String note
) {
}

