# mindtrace
# MindTrace

A tool that helps therapists review a client's AI chat history (ChatGPT, Claude, Gemini exports).
Exports are uploaded, parsed into one format, scored for sentiment by a HuggingFace model,
analysed by an LLM, and shown on a dashboard. Every finding links back to the original message.

> MindTrace is a supplementary reference, not a diagnostic tool.

## Project structure

| Folder | What it holds |
|--------|---------------|
| `web/` | React frontend (upload wizard, dashboard, report) |
| `api/` | FastAPI backend (uploads, jobs, patients, insights) |
| `worker/` | Parsers, sentiment scoring, LLM analysis |
| `db/` | Database schema and migrations |
| `docs/` | Architecture and data contract |
| `sample-data/` | Fake (synthetic) chats for testing only |

## Getting started

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/).
2. Copy the example settings file and set your own passwords:
   ```
   cp .env.example .env
   ```
3. Start the database and file storage:
   ```
   docker compose up -d
   ```
4. Check that it works:
   - MinIO console: http://localhost:9001
   - PostgreSQL: `localhost:5432`

To stop everything: `docker compose down`

## Weekly analysis and aggregates

Apply `db/schema.sql` to the PostgreSQL database before running the workers. Run
weekly analysis with `python -m worker.analyze`. It groups timestamped messages
by conversation and UTC week, persists each bundle and its SHA-256 `input_hash`,
and atomically replaces that conversation's weekly insights and evidence when
the input changes. Messages without timestamps are not assigned to a week.

The default `MINDTRACE_LLM_PROVIDER=fake` uses a deterministic test provider.
To use Claude, set `MINDTRACE_LLM_PROVIDER=claude`, provide `ANTHROPIC_API_KEY`,
and optionally set `CLAUDE_MODEL` (default `claude-haiku-5-5`) in `.env`. The
Claude adapter uses Anthropic's Python SDK and Messages API. To keep using the
existing OpenRouter adapter, set `MINDTRACE_LLM_PROVIDER=openrouter`,
`OPENROUTER_API_KEY`, and `MINDTRACE_LLM_MODEL` in `.env`. Chat text is treated
as untrusted source data; all provider output is validated against the fixed
category list and exact source quotes. The prompt is versioned in
`worker/prompts/weekly-chat-insights-v2.txt`.

Insight categories are a fixed theme vocabulary, not diagnoses. Each evidence
quote is checked against the cited source message and stored with its exact
character offsets. The schema exposes `weekly_sentiment_aggregates`,
`monthly_sentiment_aggregates`, `weekly_theme_counts`, `monthly_theme_counts`,
`weekly_events`, and `monthly_events` views for the Insights API. There is no
Insights API implementation in this repository yet, so its builder should
confirm the view columns before wiring the response contract.

## Celery workers

Install worker and Celery dependencies with
`python -m pip install -r worker/requirements.txt -r worker/requirements-celery.txt`,
then start PostgreSQL and Redis with `docker compose up -d`. Run one worker per
queue in separate WSL terminals:

```sh
celery -A worker.celery_app:app worker -Q parse -n parse@%h --loglevel=INFO
celery -A worker.celery_app:app worker -Q score -n score@%h --loglevel=INFO
celery -A worker.celery_app:app worker -Q llm -n llm@%h --loglevel=INFO
```

The API should create a queued `jobs` row and call
`worker.tasks.enqueue_job(job_id)` after creating it. `file_key` must currently
point to a local extracted-chat directory or a supported export file:

| Platform | Accepted input | Import behavior |
|----------|----------------|-----------------|
| ChatGPT | ZIP archive or `conversations.json` | Reads the active message branch through `current_node`; skips visually hidden messages. |
| Claude | ZIP archive or JSON conversation file | Reads `conversations.json`, using `uuid`, `name`/`title`, and message timestamps. |
| Gemini | Takeout ZIP/TGZ, `My Activity.html`, or activity JSON | Reads `My Activity/Gemini Apps/My Activity.html`; each prompt/response entry is imported as its own conversation. |

Imports normalize text and timestamps before loading. Gemini entries have no
source conversation ID or title, so the importer generates a stable ID and
leaves the title empty. Takeout timezone abbreviations are converted for the
supported common zones.

Attachments and linked asset files are not imported. The database currently
stores message text and timestamps, but not attachment references, per-message
model names, or conversation update times. ChatGPT model names and export
`updated_at` values are present in normalized files but are not persisted by the
database loader. Tool-role messages are also not stored because the message
schema only accepts `user`, `assistant`, and `system`.

Object-storage download is not implemented here. The API package is not
present, so its active-job limit still needs to be added by that integration.

Jobs record `stage`, progress, and message counts in PostgreSQL. Score tasks
are split into groups of 500, retries use exponential backoff, and a shared
Redis fixed-window limiter caps real LLM requests per model (default 30/minute).
Late acknowledgements, worker-loss rejection, persistent Redis queues, unique
sentiment rows, and cached weekly bundle hashes make redelivered tasks
idempotent. The LLM stage only marks a job done after all of its weekly bundles
have been processed. Apply `db/migrations/003_celery_job_progress.sql` to an
existing database, or use the updated `db/schema.sql` when creating a fresh
database.

Run the parser, loader, sentiment, and analysis edge-case suites with:

```sh
python -m pip install -r requirements-dev.txt
pytest
```

## Team rules

- Never commit `.env`, API keys or passwords.
- Never commit real chat data. Use only fake data in `sample-data/`.
- Work on a branch, open a pull request, and get one teammate to review before merging into `main`.
- Write clear commit messages, for example `Add messages table`.
