package com.aireview.backend;

import com.aireview.backend.config.GitHubAppProperties;
import com.aireview.backend.config.InternalAuthProperties;
import com.aireview.backend.config.QueueProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;

@SpringBootApplication
@EnableConfigurationProperties({
        GitHubAppProperties.class,
        InternalAuthProperties.class,
        QueueProperties.class
})
public class AiReviewBackendApplication {
    public static void main(String[] args) {
        SpringApplication.run(AiReviewBackendApplication.class, args);
    }
}

