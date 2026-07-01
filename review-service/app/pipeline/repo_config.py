from __future__ import annotations

import yaml

from app.core.models import RepoConfig
from app.core.settings import Settings


def parse_repo_config(content: str, settings: Settings) -> RepoConfig:
    defaults = RepoConfig(
        max_deep_files=settings.max_deep_files,
        max_hunks_per_file=settings.max_hunks_per_file,
        enable_test_generation=settings.enable_test_gen,
    )
    if not content.strip():
        return defaults
    loaded = yaml.safe_load(content) or {}
    return defaults.model_copy(
        update={
            key: value
            for key, value in loaded.items()
            if key in RepoConfig.model_fields and value is not None
        }
    )

