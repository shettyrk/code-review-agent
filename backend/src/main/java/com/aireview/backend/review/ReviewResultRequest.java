package com.aireview.backend.review;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.util.List;

public record ReviewResultRequest(
        @NotBlank String summaryMarkdown,
        @NotBlank String riskLevel,
        List<@Valid InlineReviewComment> inlineComments,
        List<@Valid ComplexityDelta> complexityDeltas,
        List<@Valid TestSuggestion> testSuggestions
) {
    public List<InlineReviewComment> inlineCommentsOrEmpty() {
        return inlineComments == null ? List.of() : inlineComments;
    }

    public List<ComplexityDelta> complexityDeltasOrEmpty() {
        return complexityDeltas == null ? List.of() : complexityDeltas;
    }

    public List<TestSuggestion> testSuggestionsOrEmpty() {
        return testSuggestions == null ? List.of() : testSuggestions;
    }

    public record InlineReviewComment(
            @NotBlank String path,
            @NotNull Integer line,
            @NotBlank String body,
            String severity,
            String category
    ) {
    }

    public record ComplexityDelta(
            @NotBlank String path,
            @NotBlank String functionName,
            int oldComplexity,
            int newComplexity,
            int delta,
            int line
    ) {
    }

    public record TestSuggestion(
            @NotBlank String path,
            @NotBlank String body,
            String suggestedTestPath
    ) {
    }
}

