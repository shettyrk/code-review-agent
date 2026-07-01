package com.aireview.backend.review;

public record PullRequestWebhookData(
        long repositoryId,
        String repositoryFullName,
        String repositoryOwner,
        String repositoryName,
        long installationId,
        int pullRequestNumber,
        String headSha,
        String baseSha,
        String diffUrl,
        String deliveryId
) {
}

