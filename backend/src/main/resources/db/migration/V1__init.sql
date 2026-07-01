CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE review_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    repository_id BIGINT NOT NULL,
    repository_full_name TEXT NOT NULL,
    repository_owner TEXT NOT NULL,
    repository_name TEXT NOT NULL,
    installation_id BIGINT NOT NULL,
    pull_request_number INTEGER NOT NULL,
    head_sha TEXT NOT NULL,
    base_sha TEXT NOT NULL,
    status TEXT NOT NULL,
    risk_level TEXT,
    github_delivery_id TEXT NOT NULL,
    diff_url TEXT,
    summary_comment_id BIGINT,
    queued_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    failed_at TIMESTAMPTZ,
    failure_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_review_run_commit UNIQUE (repository_id, pull_request_number, head_sha)
);

CREATE INDEX idx_review_runs_repo_pr ON review_runs(repository_id, pull_request_number);
CREATE INDEX idx_review_runs_status ON review_runs(status);

CREATE TABLE webhook_deliveries (
    delivery_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    action TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE posted_comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_run_id UUID NOT NULL REFERENCES review_runs(id) ON DELETE CASCADE,
    github_comment_id BIGINT,
    comment_type TEXT NOT NULL,
    path TEXT,
    line INTEGER,
    body_hash TEXT NOT NULL,
    body TEXT NOT NULL,
    severity TEXT,
    category TEXT,
    feedback TEXT,
    feedback_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_posted_comment_fingerprint UNIQUE (review_run_id, comment_type, body_hash)
);

