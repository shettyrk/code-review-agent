package com.aireview.backend.review;

import com.aireview.backend.config.QueueProperties;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

@Component
public class ReviewJobProducer {
    private final StringRedisTemplate redisTemplate;
    private final ObjectMapper objectMapper;
    private final QueueProperties queueProperties;

    public ReviewJobProducer(
            StringRedisTemplate redisTemplate,
            ObjectMapper objectMapper,
            QueueProperties queueProperties
    ) {
        this.redisTemplate = redisTemplate;
        this.objectMapper = objectMapper;
        this.queueProperties = queueProperties;
    }

    public void enqueue(ReviewRun run) {
        try {
            redisTemplate.opsForList().rightPush(queueProperties.name(), objectMapper.writeValueAsString(ReviewJob.from(run)));
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to enqueue review job", ex);
        }
    }
}

