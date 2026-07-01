package com.aireview.backend.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "ai-review.queue")
public record QueueProperties(String name) {
    public String name() {
        return name == null || name.isBlank() ? "review-jobs" : name;
    }
}

