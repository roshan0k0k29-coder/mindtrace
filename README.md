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

## Team rules

- Never commit `.env`, API keys or passwords.
- Never commit real chat data. Use only fake data in `sample-data/`.
- Work on a branch, open a pull request, and get one teammate to review before merging into `main`.
- Write clear commit messages, for example `Add messages table`.