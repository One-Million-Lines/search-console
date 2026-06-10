"""Google Search Console connector.

Provides three ways to obtain search-analytics rows so the product works for real
users *and* runs end-to-end with no Google credentials:

1. ``api``    – real GSC API via google-api-python-client (used when credentials exist).
2. ``csv``    – parse a Search Console CSV export uploaded by the user.
3. ``sample`` – deterministic, realistic demo data derived from the project so the
                whole pipeline can be exercised offline and in tests.

Each method returns a list of dict rows with keys:
``query, page_url, clicks, impressions, ctr, position``.
"""
from __future__ import annotations

import csv
import hashlib
import io
import random
from typing import Any

# Seed topics used to synthesize realistic demo queries. Combined with the
# project's products/services to produce on-topic sample data.
_SAMPLE_TEMPLATES = [
    "how to {kw}",
    "{kw} examples",
    "best {kw} tools",
    "{kw} guide",
    "what is {kw}",
    "{kw} for beginners",
    "{kw} pricing",
    "{kw} vs alternatives",
    "{kw} best practices",
    "why {kw} matters",
    "{kw} checklist",
    "{kw} template",
    "{kw} strategy",
    "improve {kw}",
    "{kw} mistakes to avoid",
    "{kw} automation",
    "{kw} tips",
    "{kw} step by step",
    "how does {kw} work",
    "{kw} software",
]


def _keywords_from_project(products_services: str, name: str) -> list[str]:
    """Derive a handful of seed keywords from the project's offering text."""
    from ..utils import seo

    text = f"{products_services} {name}".strip()
    toks = [t for t in seo.tokens(text) if len(t) > 3]
    # Build 1- and 2-grams as seed keywords.
    seeds: list[str] = []
    for i, t in enumerate(toks):
        seeds.append(t)
        if i + 1 < len(toks):
            seeds.append(f"{t} {toks[i + 1]}")
    seeds = list(dict.fromkeys(seeds))  # dedupe, keep order
    if not seeds:
        seeds = ["content marketing", "seo", "email automation", "lead generation"]
    return seeds[:8]


def generate_sample_rows(project_name: str, products_services: str, site_url: str, n: int = 60) -> list[dict[str, Any]]:
    """Generate deterministic realistic GSC-like rows for a project.

    The PRNG is seeded from the project so repeated imports are stable, which makes
    the demo and tests reproducible.
    """
    seed = int(hashlib.md5(f"{project_name}|{site_url}".encode()).hexdigest(), 16) % (2**32)
    rng = random.Random(seed)
    keywords = _keywords_from_project(products_services, project_name)
    base = site_url.rstrip("/") if site_url else "https://example.com"

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    slugs = ["", "/blog", "/features", "/guides", "/pricing", "/about", "/blog/getting-started"]
    while len(rows) < n:
        kw = rng.choice(keywords)
        tmpl = rng.choice(_SAMPLE_TEMPLATES)
        query = tmpl.format(kw=kw)
        if query in seen:
            continue
        seen.add(query)
        position = round(rng.uniform(1.5, 45.0), 1)
        # Impressions decay with position; clicks decay with CTR-by-position.
        impressions = int(rng.uniform(50, 5000) * (1.6 if position < 15 else 0.6))
        from ..utils import seo

        exp_ctr = seo.expected_ctr(position)
        ctr = max(0.0, exp_ctr * rng.uniform(0.2, 1.4))
        clicks = int(impressions * ctr)
        page = base + rng.choice(slugs)
        rows.append(
            {
                "query": query,
                "page_url": page,
                "clicks": clicks,
                "impressions": impressions,
                "ctr": round(ctr, 4),
                "position": position,
            }
        )
    return rows


def parse_csv_rows(content: bytes) -> list[dict[str, Any]]:
    """Parse a Search Console CSV export into normalized rows.

    Accepts the typical GSC export headers (Query/Top queries, Clicks, Impressions,
    CTR, Position) and is tolerant of header naming and percentage formatting.
    """
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    rows: list[dict[str, Any]] = []
    for raw in reader:
        low = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}

        def pick(*names: str, default: str = "") -> str:
            for n in names:
                if n in low and low[n] != "":
                    return low[n]
            return default

        query = pick("query", "top queries", "queries", "search query")
        if not query:
            continue
        ctr_raw = pick("ctr", "click-through rate", default="0").replace("%", "").strip()
        try:
            ctr = float(ctr_raw)
            if ctr > 1.0:  # percentage form
                ctr /= 100.0
        except ValueError:
            ctr = 0.0
        rows.append(
            {
                "query": query,
                "page_url": pick("page", "url", "landing page", default=None) or None,
                "clicks": int(float(pick("clicks", default="0") or 0)),
                "impressions": int(float(pick("impressions", default="0") or 0)),
                "ctr": ctr,
                "position": float(pick("position", "average position", default="0") or 0),
            }
        )
    return rows


def fetch_api_rows(
    credentials_file: str,
    token_file: str,
    property_url: str,
    date_from: str,
    date_to: str,
    row_limit: int = 1000,
) -> list[dict[str, Any]]:
    """Fetch real rows from the GSC Search Analytics API.

    Imports google libraries lazily so the dependency is optional. Supports both
    service-account JSON and OAuth client-secret files (with a cached token file).
    Raises ``RuntimeError`` with a helpful message on misconfiguration.
    """
    import json
    import os

    try:
        from googleapiclient.discovery import build  # type: ignore
    except Exception as e:  # pragma: no cover - exercised only with deps installed
        raise RuntimeError(f"Google API client not available: {e}")

    creds = _load_credentials(credentials_file, token_file)
    service = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
    body = {
        "startDate": date_from,
        "endDate": date_to,
        "dimensions": ["query", "page"],
        "rowLimit": row_limit,
    }
    resp = service.searchanalytics().query(siteUrl=property_url, body=body).execute()
    rows: list[dict[str, Any]] = []
    for r in resp.get("rows", []):
        keys = r.get("keys", [])
        rows.append(
            {
                "query": keys[0] if keys else "",
                "page_url": keys[1] if len(keys) > 1 else None,
                "clicks": int(r.get("clicks", 0)),
                "impressions": int(r.get("impressions", 0)),
                "ctr": float(r.get("ctr", 0.0)),
                "position": float(r.get("position", 0.0)),
            }
        )
    return rows


def list_api_properties(credentials_file: str, token_file: str) -> list[str]:
    """List GSC properties available to the configured credentials."""
    try:
        from googleapiclient.discovery import build  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError(f"Google API client not available: {e}")
    creds = _load_credentials(credentials_file, token_file)
    service = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
    resp = service.sites().list().execute()
    return [s.get("siteUrl") for s in resp.get("siteEntry", []) if s.get("siteUrl")]


def _load_credentials(credentials_file: str, token_file: str):  # pragma: no cover - needs real creds
    """Load Google credentials from a service-account or OAuth client file."""
    import json
    import os

    if not credentials_file or not os.path.isfile(credentials_file):
        raise RuntimeError("GSC credentials file not found. Set GSC_CREDENTIALS_FILE.")

    with open(credentials_file, "r", encoding="utf-8") as f:
        info = json.load(f)

    scopes = ["https://www.googleapis.com/auth/webmasters.readonly"]

    if info.get("type") == "service_account":
        from google.oauth2 import service_account  # type: ignore

        return service_account.Credentials.from_service_account_info(info, scopes=scopes)

    # OAuth installed-app flow with cached token.
    from google.oauth2.credentials import Credentials  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from google.auth.transport.requests import Request  # type: ignore

    creds = None
    if token_file and os.path.isfile(token_file):
        creds = Credentials.from_authorized_user_file(token_file, scopes)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, scopes)
            creds = flow.run_local_server(port=0)
        if token_file:
            with open(token_file, "w", encoding="utf-8") as f:
                f.write(creds.to_json())
    return creds
