# AI Code Review Agent

Production-oriented GitHub App that reviews pull requests asynchronously. Spring Boot owns GitHub App security, persistence, queueing, and comment posting. The Python review service owns the reasoning pipeline and exposes MCP tools for on-demand repository context.

## Architecture

```mermaid
flowchart LR
    GH[GitHub Webhooks] --> BE[Spring Boot backend]
    BE --> PG[(PostgreSQL)]
    BE --> R[(Redis queue)]
    RS[FastAPI + LangGraph review service] --> R
    RS --> MCP[MCP tool server]
    MCP --> BE
    RS --> LLM[LLM provider interface]
    BE --> GHA[GitHub REST and GraphQL APIs]
    BE --> GHPR[PR comments and reviews]
    DASH[React admin dashboard] --> BE
```

## Service Boundaries

The backend is the GitHub integration boundary. It verifies webhook signatures, creates installation access tokens, fetches PR context, deduplicates review runs by repository, PR, and head SHA, enqueues work, and posts inline review comments plus an editable summary comment.

The review service is the reasoning boundary. It consumes jobs, triages diff hunks, calls MCP tools for context only when needed, computes complexity with static analysis, asks the LLM for review findings behind a provider interface, and returns normalized results to the backend.

## Why MCP Instead Of One Big Prompt

Large PRs do not fit cleanly into an LLM context window, and full-repo prompts create noisy reviews. MCP gives the agent callable tools such as `get_diff`, `get_file_content`, `get_file_history`, `run_static_analysis`, and `search_repo_symbol`. The pipeline starts with diff triage, then asks for exact context only for risky files and hunks. This keeps cost controlled and comments anchored to changed lines.

## Local Development

1. Create a GitHub App using [docs/github-app-setup.md](docs/github-app-setup.md).
2. Copy `.env.example` to `.env` and fill in secrets.
3. Place the GitHub App private key where `GITHUB_PRIVATE_KEY_PATH` points.
4. Start the stack:

```bash
docker compose -f infra/docker-compose.yml --env-file .env up --build
```

Services:

- Backend: `http://localhost:8080`
- Review service: `http://localhost:8000`
- Dashboard: `http://localhost:5173`
- Postgres: `localhost:5432`
- Redis: `localhost:6379`

### Local Llama/Ollama Provider

The review service supports three provider modes:

- `AI_REVIEW_LLM_PROVIDER=auto`: uses OpenAI when `OPENAI_API_KEY` is set, otherwise uses deterministic heuristics.
- `AI_REVIEW_LLM_PROVIDER=openai`: requires `OPENAI_API_KEY`.
- `AI_REVIEW_LLM_PROVIDER=ollama`: uses a local Ollama-compatible llama model.

For Docker Compose on Linux, Ollama usually needs to listen on the host network:

```bash
OLLAMA_HOST=0.0.0.0:11434 ollama serve
ollama list
```

Then set these values in `.env`:

```bash
AI_REVIEW_LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.2:latest
AI_REVIEW_LLM_INPUT_CHARS=12000
AI_REVIEW_LLM_MAX_OUTPUT_TOKENS=1800
```

For code review, prefer a code-tuned local model such as `qwen2.5-coder:7b` when it is available in `ollama list`.

If you run `review-service` directly on the host instead of through Docker, use `OLLAMA_BASE_URL=http://localhost:11434`.

## Pull Request Flow

1. GitHub sends a `pull_request` webhook.
2. Backend verifies `X-Hub-Signature-256`.
3. Backend inserts `review_runs` with a unique key on repository, PR number, and head SHA.
4. If the row is new, backend enqueues a compact Redis job and returns `202 Accepted`.
5. Review service consumes the job, runs LangGraph nodes, and posts a result document to the backend.
6. Backend posts inline comments through the PR review API and creates or updates one top-level summary comment.

## Safety Guarantees

- No auto-merge, auto-approve, branch writes, or commits.
- Duplicate webhook deliveries do not enqueue duplicate reviews for the same commit.
- Every inline finding must include a file and changed line.
- The summary comment is updated in place on new pushes.
- Cost-related limits are environment variables and can also be overridden per repo with `.ai-review.yml`.

## Repository Config

Teams can add `.ai-review.yml`:

```yaml
exclude_paths:
  - generated/**
  - vendor/**
complexity_threshold: 10
max_deep_files: 30
max_hunks_per_file: 20
enable_test_generation: true
```

## Validation

Backend:

```bash
cd backend
mvn test
```

If Maven is not installed locally, run this from the repository root:

```bash
docker run --rm -v "$PWD/backend:/workspace" -w /workspace maven:3.9-eclipse-temurin-21 mvn test
```

Review service:

```bash
cd review-service
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[test]"
python -m pytest
```

If you prefer Docker, run this from the repository root:

```bash
docker run --rm -v "$PWD/review-service:/src" -w /src python:3.12-slim sh -c 'pip install -e ".[test]" && python -m pytest'
```

Dashboard:

```bash
cd dashboard
npm install
npm run build
```
