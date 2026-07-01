# `.ai-review.yml`

Per-repository configuration is read from the PR head SHA. Missing config falls back to safe defaults from the review service environment.

```yaml
exclude_paths:
  - generated/**
  - vendor/**
  - "**/*.lock"
complexity_threshold: 10
max_deep_files: 30
max_hunks_per_file: 20
enable_test_generation: true
```

## Fields

- `exclude_paths`: glob patterns skipped from deep review.
- `complexity_threshold`: functions above this cyclomatic complexity are called out.
- `max_deep_files`: maximum files sent into deep analysis after triage.
- `max_hunks_per_file`: maximum hunks considered per file.
- `enable_test_generation`: toggles test suggestion generation.

