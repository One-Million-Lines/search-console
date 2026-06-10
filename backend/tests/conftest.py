"""Pytest fixtures: isolate the app onto a temporary SQLite database.

The backend builds its engine from settings at import time, so we point
``APP_DB_URL`` at a temp file *before* importing any app module.
"""
import os
import tempfile

import pytest

_tmp = tempfile.mkdtemp(prefix="organicloop_test_")
os.environ["APP_DB_URL"] = f"sqlite:///{os.path.join(_tmp, 'test.db')}"
os.environ["APP_DATA_DIR"] = _tmp
os.environ["LLM_API_KEY"] = ""  # force deterministic heuristic mode

from fastapi.testclient import TestClient  # noqa: E402

from app.db import engine, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _setup_db():
    init_db()
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _mock_gsc_connection(monkeypatch):
    """Mock GSC API/config so tests stay local while exercising strict GSC flow."""
    from app.services import gsc_service

    properties = ["sc-domain:example.com", "https://example.com/"]

    monkeypatch.setattr(
        gsc_service,
        "inspect_global_gsc_config",
        lambda: {
            "credentials_file": "/tmp/fake-gsc.json",
            "credentials_file_abs": "/tmp/fake-gsc.json",
            "credentials_file_set": True,
            "credentials_file_exists": True,
            "token_file": "/tmp/fake-token.json",
            "token_file_abs": "/tmp/fake-token.json",
            "token_file_set": True,
            "token_file_exists": True,
            "token_file_dir_exists": True,
            "credentials_type": "service_account",
            "principal_email": "svc@example.iam.gserviceaccount.com",
            "requires_token_file": False,
            "parse_error": "",
            "missing_env": [],
            "missing_files": [],
            "warnings": [],
            "setup_complete": True,
        },
    )
    monkeypatch.setattr(gsc_service, "list_global_properties", lambda: properties)
    monkeypatch.setattr(
        gsc_service,
        "test_global_connection",
        lambda: {
            "ok": True,
            "message": "Connected.",
            "properties": properties,
            "config": gsc_service.inspect_global_gsc_config(),
        },
    )
    monkeypatch.setattr(gsc_service.gsc, "list_api_properties", lambda *_args, **_kwargs: properties)
    monkeypatch.setattr(
        gsc_service.gsc,
        "fetch_api_rows",
        lambda *_args, **_kwargs: gsc_service.gsc.generate_sample_rows(
            "Test Shop",
            "abandoned cart email automation, ecommerce marketing",
            "https://example.com",
            n=40,
        ),
    )


@pytest.fixture()
def project(client):
    resp = client.post(
        "/api/projects",
        json={
            "name": "Test Shop",
            "site_url": "https://example.com",
            "gsc_property_url": "sc-domain:example.com",
            "target_products_services": "abandoned cart email automation, ecommerce marketing",
            "brand_terms": "testshop",
            "tone_of_voice": "friendly",
        },
    )
    assert resp.status_code == 201
    return resp.json()
