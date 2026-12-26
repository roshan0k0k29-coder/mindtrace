# MindTrace frontend

MindTrace is a React dashboard prototype for therapist workflows: patient records, document uploads, processing jobs, conversations, messages, prompt versions, AI insights, sentiment analysis, and supporting evidence.

## Run locally

```sh
npm install
npm run dev
```

Run `npm run build` to create a production bundle and `npm run lint` to check the source.

## Demo data and backend

The app uses sample records and local demo sign-in by default. Do not enter real patient or other sensitive health information. Copy `.env.example` to `.env` and set `VITE_API_BASE_URL` to configure the Axios client for your backend.

With a backend URL configured, entity list/detail requests expect `GET /{entity}` (an array or `{ "items": [] }`) and `GET /{entity}/{id}` (an object or `{ "item": {} }`). Create/update and upload actions use `POST /patients`, `PUT /patients/{id}`, and `POST /uploads`; the message viewer uses `GET /conversations/{id}/messages`. The `prompts` screen maps to the `prompt_versions` API path. Provide the camelCase fields used by the UI, or adapt the response mapping in `src/pages/EntityPages.jsx`. Dashboard and sentiment aggregate charts remain sample data until analytics endpoints are connected. Connect real authentication, authorization, and backend security controls before using production data.

## Project structure

- `src/components` — reusable UI primitives
- `src/context` — authentication state
- `src/data` — sample records and entity metadata
- `src/layouts` — authenticated application shell
- `src/pages` — authentication, dashboard, entity, detail, message, and sentiment views
- `src/services` — Axios API client and backend operations
