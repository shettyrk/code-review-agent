package com.aireview.backend.review;

import java.util.UUID;

public record ReviewJob(
        UUID reviewRunId,
        long repositoryId,
        String repositoryFullName,
        long installationId,
        int pullRequestNumber,
        String headSha,
        String baseSha
) {
    public static ReviewJob from(ReviewRun run) {
        return new ReviewJob(
                run.getId(),
                run.getRepositoryId(),
                run.getRepositoryFullName(),
                run.getInstallationId(),
                run.getPullRequestNumber(),
                run.getHeadSha(),
                run.getBaseSha()
        );
    }
}

