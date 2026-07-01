package com.aireview.backend.github;

import java.util.List;
import org.springframework.http.MediaType;

final class Lists {
    private Lists() {
    }

    static List<MediaType> githubJson() {
        return List.of(MediaType.parseMediaType("application/vnd.github+json"));
    }
}

