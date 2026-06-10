# OrganicLoop

**Open-source, local-first SEO content automation.**

OrganicLoop connects to Google Search Console, analyzes real search data from a client
website, detects SEO content opportunities, groups similar queries into meaningful
topics, and uses AI to generate blog briefs, articles, metadata, internal links, FAQs,
schema suggestions, and image prompts.

It is **not** a generic AI blog generator. The core value is the pipeline:

```
Search Console data → classify → opportunity → grouped topic → brief → article → export → performance tracking
```

> LLM is optional (heuristic mode works without an API key), but **Google Search Console
> connection is mandatory** for creating projects and running API imports.

---

## Tech stack

| Layer    | Tech |
|----------|------|
| Backend  | Python, FastAPI, SQLModel/SQLite, Pydantic, litellm (OpenAI-compatible), APScheduler, httpx + BeautifulSoup/trafilatura |
| Frontend | React, Vite, TypeScript, Tailwind CSS, TanStack Query, react-router |
| Storage  | Local SQLite (`backend/data/organicloop.db`) |

No login, billing, or multi-user — local-first by design.

---

## Quick start

```bash
make install        # create venv + install backend & frontend deps

# Terminal 1 – API on http://127.0.0.1:8091
make backend

# Terminal 2 – UI on http://127.0.0.1:5173
make frontend
```

Then open <http://127.0.0.1:5173> and:

1. Open **Settings** and complete **Google Search Console setup**.
2. Click **Test Search Console connection** and confirm linked properties are detected.
3. **Create a project** and select one of those linked properties.
4. On the project overview, click **Import from Search Console API**.
5. Click **Run full analysis** — classifies queries, detects opportunities, builds topic clusters, generates briefs.
6. Open a **Topic Cluster** → **Generate brief** → edit → **Generate article**.
7. Review the article (quality/SEO scores + issues), generate **image prompts**, **Approve**, and **Export** (Markdown/HTML/JSON/ZIP).
8. Later, **Track performance** to snapshot rankings for published URLs.

### Production / single-process

```bash
make run            # builds the SPA into backend/static and serves everything on :8091
# or
docker compose up --build
```

---

## Configuration

Copy `backend/.env.example` to `backend/.env`.

| Variable | Purpose |
|----------|---------|
| `LLM_API_KEY` / `LLM_MODEL` / `LLM_BASE_URL` | OpenAI-compatible LLM (OpenAI, Azure, OpenRouter, Ollama, LM Studio). Empty = heuristic mode. |
| `GSC_CREDENTIALS_FILE` | **Required**. Path to Google OAuth client JSON or service-account JSON. |
| `GSC_TOKEN_FILE` | Required when using OAuth client credentials; optional for service accounts. OAuth consent creates this token file. |
| `IMAGE_PROVIDER` | `none` (SVG placeholders) or `openai` (real image generation). |
| `CRAWLER_*` | Crawl limits (max pages/depth, user agent, timeout). |

### Required vs optional GSC variables

- **Always required:** `GSC_CREDENTIALS_FILE`
- **Conditionally required:** `GSC_TOKEN_FILE` (required for OAuth client JSON; not required for service-account JSON)

Project creation is blocked until:
1. Required env vars are present.
2. Credential files are readable/valid.
3. Connection test succeeds.
4. At least one linked Search Console property is found.

The **Settings** page shows exactly what is missing from env/config and includes a
connection test plus linked-property listing.

---

## Search Console onboarding

1. In Google Cloud Console, create/select a project and enable **Search Console API**.
2. Create credentials:
   - **Service account** (recommended for backend use), or
   - **OAuth client** (desktop/web) with consent.
3. Set in `backend/.env`:
   - `GSC_CREDENTIALS_FILE=/absolute/path/to/credentials.json`
   - `GSC_TOKEN_FILE=./data/gsc_token.json` (OAuth)
4. If using service account, add its `client_email` as a user in Search Console property access.
5. In app Settings, click **Test Search Console connection**.
6. Create project and choose one of the linked properties returned by the test.

---

## Architecture

```
backend/app/
  config.py            # pydantic-settings
  db.py                # SQLite engine + session
  models.py            # SQLModel tables (projects, search_queries, opportunities, …)
  schemas.py           # Pydantic IO + row converters
  connectors/gsc.py    # GSC API / CSV / sample-data connector
  ai/
    llm.py             # OpenAI-compatible client + heuristic fallback + ai_logs
    tasks.py           # classify / cluster / brief / write / review / image tasks
    prompts/*.md       # reusable prompt templates
  services/            # GSC, Crawler, Classifier, Opportunity, Cluster, Brief,
                       # Article, Image, Export, Performance, Scheduler, Job, Dashboard
  routes/              # FastAPI routers (one per resource)
  utils/seo.py         # rule-based SEO heuristics (questions, long-tail, intent, CTR, similarity)
frontend/src/
  api.ts               # typed API client
  pages/               # Dashboard, Projects, Queries, Opportunities, Clusters,
                       # Briefs, BriefEditor, Articles, ArticleEditor, Settings
  components/          # Layout, UI primitives, job-polling hook
```

### How the analysis works

- **Classification** (`utils/seo.py` + `ai/tasks.classify_query`): branded / question /
  long-tail / intent / business-relevance, rules first then optional LLM.
- **Opportunities** (`opportunity_service.py`): five rules (positions 5–20, high-impression
  low-CTR, question, long-tail, existing-page support) with a weighted **priority score**
  (`ranking*0.30 + impressions*0.20 + ctr_gap*0.15 + relevance*0.20 + content_gap*0.15`) and
  a transparent `reason` string.
- **Clustering** (`cluster_service.py`): normalize → remove stop words → greedy grouping by
  token-set similarity **and** matching intent → LLM validation. One article per cluster.
- **Decision engine**: create new / improve existing / add FAQ / skip, based on intent,
  content gap, and existing crawled pages.
- **Transparency**: every AI call is stored in `ai_logs` (visible on the Settings page).

---

## API overview

`GET /api/health`, `GET /api/dashboard`, plus REST resources under `/api`:
`projects`, `projects/{id}/gsc/{connect,properties,import,imports}`,
`projects/{id}/crawl` + `pages`, `projects/{id}/queries[/classify]`,
`projects/{id}/opportunities/detect` + `opportunities/{id}`,
`projects/{id}/clusters/generate`, `clusters/{id}/brief`, `briefs/{id}`,
`briefs/{id}/article`, `articles/{id}/{review,approve,export,regenerate}`,
`articles/{id}/image-prompt`, `projects/{id}/performance/track`,
`scheduler/jobs`, `jobs/{id}`, `ai-logs`, `settings`,
`settings/gsc`, `settings/gsc/test-connection`, `settings/gsc/properties`.

Long-running actions return a **Job** (`/api/jobs/{id}`) the UI polls for progress.

---

## Testing

```bash
make test           # pytest: SEO heuristics + full API pipeline (heuristic mode)
```

---

## Scheduling

Configure recurring automation on the **Settings** page (daily/weekly/monthly).
Default automation detects opportunities and generates briefs; **draft generation only
runs if explicitly enabled** (spec rule — human review first).

## License

Open-source. Built to keep the SEO data pipeline as the core; everything else is secondary.
