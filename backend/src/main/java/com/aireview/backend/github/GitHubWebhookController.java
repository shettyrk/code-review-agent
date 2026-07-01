package com.aireview.backend.github;

import com.aireview.backend.review.PullRequestEventHandler;
import jakarta.servlet.http.HttpServletRequest;
import java.io.IOException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/github")
public class GitHubWebhookController {
    private final GitHubWebhookVerifier verifier;
    private final PullRequestEventHandler eventHandler;

    public GitHubWebhookController(GitHubWebhookVerifier verifier, PullRequestEventHandler eventHandler) {
        this.verifier = verifier;
        this.eventHandler = eventHandler;
    }

    @PostMapping("/webhook")
    public ResponseEntity<WebhookResponse> receive(
            HttpServletRequest request,
            @RequestHeader("X-Hub-Signature-256") String signature,
            @RequestHeader("X-GitHub-Event") String event,
            @RequestHeader("X-GitHub-Delivery") String deliveryId
    ) throws IOException {
        byte[] payload = request.getInputStream().readAllBytes();
        if (!verifier.isValid(payload, signature)) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                    .body(new WebhookResponse("rejected", "invalid signature"));
        }

        PullRequestEventHandler.HandleResult result = eventHandler.handle(event, deliveryId, payload);
        return ResponseEntity.accepted().body(new WebhookResponse(result.status(), result.message()));
    }

    public record WebhookResponse(String status, String message) {
    }
}

