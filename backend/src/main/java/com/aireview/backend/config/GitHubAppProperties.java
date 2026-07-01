package com.aireview.backend.config;

import jakarta.validation.constraints.NotBlank;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties(prefix = "github.app")
public record GitHubAppProperties(
        @NotBlank String appId,
        @NotBlank String webhookSecret,
        @NotBlank String privateKeyPath,
        String apiBaseUrl
) {
    public String apiBaseUrl() {
        return apiBaseUrl == null || apiBaseUrl.isBlank() ? "https://api.github.com" : apiBaseUrl;
    }
}

