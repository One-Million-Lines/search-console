# OrganicLoop

## Project Name

OrganicLoop (`search-console`)

## What it does

OrganicLoop is a local-first SEO content operations app. It pulls search data, classifies queries, identifies opportunities, clusters topics, generates briefs and articles, exports assets, and tracks performance over time.

## Why it exists

The project keeps the SEO workflow grounded in real search data instead of generic prompt-only content generation. It is designed to run locally, keep the pipeline transparent, and stay usable even when no LLM key is configured.

## Features

- Google Search Console connection and property discovery
- CSV import for query data
- Project CRUD with local SQLite storage
- Query classification and opportunity scoring
- Topic clustering and brief generation
- Article generation, review, approval, and export
- Image prompt generation
- Performance tracking snapshots
- Background jobs and scheduler support
- Heuristic mode when no LLM key is configured
- Frontend + backend test coverage for core API and SEO heuristics

## How it works

1. Create a project and connect it to a Search Console property.
2. Import query data from the API or CSV.
3. Run classification, opportunity detection, and cluster generation jobs.
4. Turn an opportunity or cluster into a brief.
5. Generate and review an article.
6. Export the result and track later performance.

## Tech stack

- FastAPI
- SQLModel + SQLite
- Pydantic Settings
- APScheduler
- LiteLLM
- Google Search Console client libraries
- React + TypeScript + Vite
- Tailwind CSS
- TanStack Query

## Project structure

```text
search-console/
├── backend/
│   ├── app/
│   │   ├── connectors/   # Google Search Console integrations
│   │   ├── routes/       # FastAPI routers
│   │   ├── services/     # analysis, export, scheduler, pipeline logic
│   │   ├── utils/        # SEO helpers
│   │   └── main.py       # FastAPI entrypoint
│   └── tests/            # backend test suite
├── frontend/
│   └── src/
│       ├── api.ts        # typed API client
│       └── pages/        # dashboard and workflow pages
├── Dockerfile
├── docker-compose.yml
└── Makefile
```

## Getting started

### Local development

```bash
make install
```

Run the API and UI in separate terminals:

```bash
make backend   # http://127.0.0.1:8091
make frontend  # http://127.0.0.1:5173
```

### Single-process build

```bash
make run
```

### Docker

```bash
docker compose up --build
```

## Configuration

A root `.env.example` is included as a reference for both frontend and backend settings.

Runtime notes:

- the backend reads `backend/.env`
- the frontend can optionally read `frontend/.env` for `VITE_API_BASE`
- in local dev, Vite already proxies `/api` to `http://127.0.0.1:8091`

Important variables:

- `GSC_CREDENTIALS_FILE` — required for live Search Console API access
- `GSC_TOKEN_FILE` — needed for OAuth flows
- `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` — optional LLM integration
- `IMAGE_PROVIDER` / `IMAGE_MODEL` — optional image generation settings
- `CRAWLER_*` — crawler limits and user agent

## Usage

1. Configure Search Console access in **Settings**.
2. Create a project.
3. Import data from Search Console or CSV.
4. Run the analysis pipeline.
5. Generate briefs and articles.
6. Review, approve, and export outputs.
7. Run performance tracking for published URLs.

## Development

Common commands:

- `make install`
- `make backend`
- `make frontend`
- `make build`
- `make test`

The frontend production build is written to `backend/static`.

## Roadmap

- Add stronger publishing integrations
- Expand automated tests for crawler and image flows
- Improve operational visibility for long-running jobs
- Reduce setup friction around credential onboarding

## Contributing

Contributions are welcome. See `CONTRIBUTING.md`.

## License

MIT. See `LICENSE`.
