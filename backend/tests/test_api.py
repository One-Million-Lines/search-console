"""API + pipeline integration tests (heuristic mode, no external services)."""


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert r.json()["llm_mode"] == "heuristic"


def test_project_crud(client):
    r = client.post(
        "/api/projects",
        json={
            "name": "Acme",
            "site_url": "https://acme.test",
            "gsc_property_url": "sc-domain:example.com",
        },
    )
    assert r.status_code == 201
    pid = r.json()["id"]

    r = client.get(f"/api/projects/{pid}")
    assert r.status_code == 200 and r.json()["name"] == "Acme"

    r = client.put(f"/api/projects/{pid}", json={"tone_of_voice": "bold"})
    assert r.json()["tone_of_voice"] == "bold"

    assert client.get("/api/projects/999999").status_code == 404


def test_project_create_requires_valid_property(client):
    r = client.post(
        "/api/projects",
        json={"name": "Bad", "site_url": "https://bad.test", "gsc_property_url": "sc-domain:not-linked.test"},
    )
    assert r.status_code == 400
    assert "linked Search Console properties" in r.text


def test_settings_gsc_endpoints(client):
    cfg = client.get("/api/settings/gsc")
    assert cfg.status_code == 200
    assert cfg.json()["setup_complete"] is True

    test = client.post("/api/settings/gsc/test-connection")
    assert test.status_code == 200
    assert test.json()["ok"] is True
    assert len(test.json()["properties"]) >= 1

    props = client.get("/api/settings/gsc/properties")
    assert props.status_code == 200
    assert "sc-domain:example.com" in props.json()["properties"]


def test_gsc_import_dedupe(client, project):
    pid = project["id"]
    r = client.post(f"/api/projects/{pid}/gsc/import", data={"source": "api"})
    assert r.status_code == 200
    first = r.json()
    assert first["rows_imported"] > 0

    # Re-import the same deterministic mocked API rows -> duplicates skipped.
    r2 = client.post(f"/api/projects/{pid}/gsc/import", data={"source": "api"})
    assert r2.json()["rows_imported"] == 0
    assert r2.json()["rows_skipped"] == first["rows_imported"]


def test_csv_import(client, project):
    pid = project["id"]
    csv = (
        "Query,Clicks,Impressions,CTR,Position\n"
        "how to recover abandoned carts,5,400,1.25%,8.3\n"
        "best abandoned cart software,2,150,1.3%,12.1\n"
    )
    r = client.post(
        f"/api/projects/{pid}/gsc/import",
        data={"source": "csv"},
        files={"file": ("export.csv", csv, "text/csv")},
    )
    assert r.status_code == 200
    assert r.json()["rows_imported"] == 2


def _run_to_articles(client, pid):
    client.post(f"/api/projects/{pid}/gsc/import", data={"source": "api"})
    # classify (synchronous service via job endpoint -> poll)
    client.post(f"/api/projects/{pid}/queries/classify")
    # use the synchronous pipeline pieces directly through detect/cluster jobs
    import time

    for path in [
        f"/api/projects/{pid}/queries/classify",
        f"/api/projects/{pid}/opportunities/detect",
        f"/api/projects/{pid}/clusters/generate",
    ]:
        job = client.post(path).json()
        for _ in range(50):
            cur = client.get(f"/api/jobs/{job['id']}").json()
            if cur["status"] in ("completed", "failed"):
                break
            time.sleep(0.1)
        assert cur["status"] == "completed", (path, cur)


def test_full_pipeline_to_export(client, project):
    pid = project["id"]
    _run_to_articles(client, pid)

    queries = client.get(f"/api/projects/{pid}/queries").json()
    assert len(queries) > 0
    assert any(q["intent"] for q in queries)

    opps = client.get(f"/api/projects/{pid}/opportunities").json()
    assert len(opps) > 0
    assert opps[0]["priority_score"] >= opps[-1]["priority_score"]  # sorted desc
    assert "Recommended because" in opps[0]["reason"]

    clusters = client.get(f"/api/projects/{pid}/clusters").json()
    assert len(clusters) > 0

    # Generate a brief from the first non-skip cluster.
    cluster = next(c for c in clusters if c["recommended_action"] != "skip")
    brief = client.post(f"/api/clusters/{cluster['id']}/brief").json()
    assert brief["title"]
    assert len(brief["outline"]) > 0

    # Generate an article (defaults to needs_review per spec Rule 4).
    article = client.post(f"/api/briefs/{brief['id']}/article").json()
    assert article["status"] == "needs_review"
    assert len(article["markdown_content"]) > 0
    assert article["quality_score"] > 0

    # Image prompts.
    imgs = client.post(f"/api/articles/{article['id']}/image-prompt").json()
    assert len(imgs) >= 1
    assert imgs[0]["prompt"]

    # Approve + export as zip.
    client.post(f"/api/articles/{article['id']}/approve")
    r = client.post(f"/api/articles/{article['id']}/export?fmt=zip")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/zip"
    assert len(r.content) > 100


def test_ai_logs_recorded(client, project):
    pid = project["id"]
    client.post(f"/api/projects/{pid}/gsc/import", data={"source": "api"})
    job = client.post(f"/api/projects/{pid}/queries/classify").json()
    import time

    for _ in range(50):
        if client.get(f"/api/jobs/{job['id']}").json()["status"] == "completed":
            break
        time.sleep(0.1)
    logs = client.get(f"/api/ai-logs?project_id={pid}").json()
    assert len(logs) > 0
    assert all(l["mode"] == "heuristic" for l in logs)
