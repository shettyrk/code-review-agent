package com.aireview.backend.review;

import java.time.Instant;
import java.util.UUID;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

@Service
public class ReviewRunService {
    private final ReviewRunRepository reviewRunRepository;
    private final ReviewJobProducer reviewJobProducer;

    public ReviewRunService(ReviewRunRepository reviewRunRepository, ReviewJobProducer reviewJobProducer) {
        this.reviewRunRepository = reviewRunRepository;
        this.reviewJobProducer = reviewJobProducer;
    }

    @Transactional
    public ReviewRun createAndEnqueueIfNew(PullRequestWebhookData data) {
        return reviewRunRepository
                .findByRepositoryIdAndPullRequestNumberAndHeadSha(
                        data.repositoryId(),
                        data.pullRequestNumber(),
                        data.headSha()
                )
                .orElseGet(() -> insertAndEnqueue(data));
    }

    private ReviewRun insertAndEnqueue(PullRequestWebhookData data) {
        ReviewRun run = new ReviewRun();
        run.setRepositoryId(data.repositoryId());
        run.setRepositoryFullName(data.repositoryFullName());
        run.setRepositoryOwner(data.repositoryOwner());
        run.setRepositoryName(data.repositoryName());
        run.setInstallationId(data.installationId());
        run.setPullRequestNumber(data.pullRequestNumber());
        run.setHeadSha(data.headSha());
        run.setBaseSha(data.baseSha());
        run.setStatus(ReviewRunStatus.QUEUED);
        run.setGithubDeliveryId(data.deliveryId());
        run.setDiffUrl(data.diffUrl());
        try {
            ReviewRun saved = reviewRunRepository.saveAndFlush(run);
            enqueueAfterCommit(saved);
            return saved;
        } catch (DataIntegrityViolationException ex) {
            return reviewRunRepository
                    .findByRepositoryIdAndPullRequestNumberAndHeadSha(
                            data.repositoryId(),
                            data.pullRequestNumber(),
                            data.headSha()
                    )
                    .orElseThrow(() -> ex);
        }
    }

    private void enqueueAfterCommit(ReviewRun run) {
        if (!TransactionSynchronizationManager.isSynchronizationActive()) {
            reviewJobProducer.enqueue(run);
            return;
        }
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override
            public void afterCommit() {
                reviewJobProducer.enqueue(run);
            }
        });
    }

    @Transactional
    public ReviewRun markRunning(UUID id) {
        ReviewRun run = get(id);
        if (run.getStatus() != ReviewRunStatus.COMPLETED) {
            run.setStatus(ReviewRunStatus.RUNNING);
            run.setStartedAt(Instant.now());
        }
        return run;
    }

    @Transactional
    public ReviewRun markCompleted(UUID id, String riskLevel, Long summaryCommentId) {
        ReviewRun run = get(id);
        run.setStatus(ReviewRunStatus.COMPLETED);
        run.setRiskLevel(riskLevel);
        run.setSummaryCommentId(summaryCommentId);
        run.setCompletedAt(Instant.now());
        return run;
    }

    @Transactional
    public ReviewRun markFailed(UUID id, String reason) {
        ReviewRun run = get(id);
        run.setStatus(ReviewRunStatus.FAILED);
        run.setFailureReason(reason);
        run.setFailedAt(Instant.now());
        return run;
    }

    @Transactional(readOnly = true)
    public ReviewRun get(UUID id) {
        return reviewRunRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("Unknown review run: " + id));
    }
}
