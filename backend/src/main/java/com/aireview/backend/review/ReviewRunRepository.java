package com.aireview.backend.review;

import java.util.Optional;
import java.util.UUID;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ReviewRunRepository extends JpaRepository<ReviewRun, UUID> {
    Optional<ReviewRun> findByRepositoryIdAndPullRequestNumberAndHeadSha(
            long repositoryId,
            int pullRequestNumber,
            String headSha
    );

    Page<ReviewRun> findAllByOrderByCreatedAtDesc(Pageable pageable);
}

