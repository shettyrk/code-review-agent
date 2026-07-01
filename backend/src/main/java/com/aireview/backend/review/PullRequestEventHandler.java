package com.aireview.backend.review;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
public class PullRequestEventHandler {
    private static final Logger log = LoggerFactory.getLogger(PullRequestEventHandler.class);
    private static final Set<String> REVIEW_ACTIONS = Set.of("opened", "synchronize", "reopened");

    private final ObjectMapper objectMapper;
    private final ReviewRunService reviewRunService;
    private final WebhookDeliveryRepository webhookDeliveryRepository;

    public PullRequestEventHandler(
            ObjectMapper objectMapper,
            ReviewRunService reviewRunService,
            WebhookDeliveryRepository webhookDeliveryRepository
    ) {
        this.objectMapper = objectMapper;
        this.reviewRunService = reviewRunService;
        this.webhookDeliveryRepository = webhookDeliveryRepository;
    }

    @Transactional
    public HandleResult handle(String event, String deliveryId, byte[] payload) {
        JsonNode root = parse(payload);
        String action = root.path("action").asText("");
        if (!recordDelivery(deliveryId, event, action)) {
            return new HandleResult("duplicate_delivery", deliveryId);
        }

        if (!"pull_request".equals(event)) {
            return new HandleResult("ignored", "event not handled: " + event);
        }
        if (!REVIEW_ACTIONS.contains(action)) {
            return new HandleResult("ignored", "pull_request action not reviewed: " + action);
        }

        PullRequestWebhookData data = toWebhookData(root, deliveryId);
        ReviewRun run = reviewRunService.createAndEnqueueIfNew(data);
        if (run.getStatus() == ReviewRunStatus.QUEUED && deliveryId.equals(run.getGithubDeliveryId())) {
            log.info("Queued review run {} for {}/PR#{} at {}",
                    run.getId(), run.getRepositoryFullName(), run.getPullRequestNumber(), run.getHeadSha());
            return new HandleResult("queued", run.getId().toString());
        }
        return new HandleResult("duplicate", run.getId().toString());
    }

    private boolean recordDelivery(String deliveryId, String event, String action) {
        if (webhookDeliveryRepository.existsById(deliveryId)) {
            return false;
        }
        try {
            WebhookDelivery delivery = new WebhookDelivery();
            delivery.setDeliveryId(deliveryId);
            delivery.setEventType(event);
            delivery.setAction(action);
            webhookDeliveryRepository.save(delivery);
            return true;
        } catch (DataIntegrityViolationException ex) {
            log.info("Ignoring duplicate GitHub delivery {}", deliveryId);
            return false;
        }
    }

    private PullRequestWebhookData toWebhookData(JsonNode root, String deliveryId) {
        JsonNode repository = root.path("repository");
        JsonNode pullRequest = root.path("pull_request");
        JsonNode head = pullRequest.path("head");
        JsonNode base = pullRequest.path("base");
        String fullName = repository.path("full_name").asText();
        String[] parts = fullName.split("/", 2);
        return new PullRequestWebhookData(
                repository.path("id").asLong(),
                fullName,
                parts[0],
                parts[1],
                root.path("installation").path("id").asLong(),
                pullRequest.path("number").asInt(),
                head.path("sha").asText(),
                base.path("sha").asText(),
                pullRequest.path("diff_url").asText(),
                deliveryId
        );
    }

    private JsonNode parse(byte[] payload) {
        try {
            return objectMapper.readTree(new String(payload, StandardCharsets.UTF_8));
        } catch (Exception ex) {
            throw new IllegalArgumentException("Invalid GitHub webhook payload", ex);
        }
    }

    public record HandleResult(String status, String message) {
    }
}
