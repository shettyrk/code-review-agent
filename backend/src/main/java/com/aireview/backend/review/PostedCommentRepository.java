package com.aireview.backend.review;

import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface PostedCommentRepository extends JpaRepository<PostedComment, UUID> {
    List<PostedComment> findByReviewRunId(UUID reviewRunId);

    Optional<PostedComment> findByReviewRunIdAndCommentTypeAndBodyHash(
            UUID reviewRunId,
            String commentType,
            String bodyHash
    );
}

