package com.aireview.backend.github;

import com.aireview.backend.config.GitHubAppProperties;
import java.nio.charset.StandardCharsets;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class GitHubWebhookVerifierTest {
    @Test
    void validatesSha256Signature() throws Exception {
        GitHubWebhookVerifier verifier = new GitHubWebhookVerifier(
                new GitHubAppProperties("1", "secret", "/tmp/key.pem", "https://api.github.com")
        );
        byte[] payload = "{\"action\":\"opened\"}".getBytes(StandardCharsets.UTF_8);
        String signature = "sha256=" + hmac(payload, "secret");

        assertThat(verifier.isValid(payload, signature)).isTrue();
        assertThat(verifier.isValid(payload, "sha256=bad")).isFalse();
    }

    private String hmac(byte[] payload, String secret) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        StringBuilder builder = new StringBuilder();
        for (byte b : mac.doFinal(payload)) {
            builder.append(String.format("%02x", b));
        }
        return builder.toString();
    }
}

