package com.aireview.backend.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "ai-review.internal")
public record InternalAuthProperties(String token) {
    public boolean configured() {
        return token != null && !token.isBlank();
    }
}

