"""GSCService: connect, validate config, list properties, and import analytics."""
from __future__ import annotations

import json
import os
from typing import Any

from sqlmodel import Session, select

from ..config import settings
from ..connectors import gsc
from ..models import GscCredential, GscImportRun, Project, SearchQuery
from ..utils.common import now


def inspect_global_gsc_config() -> dict[str, Any]:
    """Return a detailed status of GSC-related environment/configuration.

    This powers the Settings onboarding UI and explains exactly what is missing.
    """
    credentials_file = (settings.GSC_CREDENTIALS_FILE or "").strip()
    token_file = (settings.GSC_TOKEN_FILE or "").strip()
    credentials_abs = os.path.abspath(credentials_file) if credentials_file else ""
    token_abs = os.path.abspath(token_file) if token_file else ""

    credentials_file_set = bool(credentials_file)
    credentials_file_exists = bool(credentials_file and os.path.isfile(credentials_abs))
    token_file_set = bool(token_file)
    token_file_exists = bool(token_file and os.path.isfile(token_abs))
    token_file_dir_exists = bool(
        token_file and os.path.isdir(os.path.dirname(token_abs) or ".")
    )

    credentials_type = "unknown"
    principal_email = None
    parse_error = ""
    requires_token_file = False

    if credentials_file_exists:
        try:
            with open(credentials_abs, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if payload.get("type") == "service_account":
                credentials_type = "service_account"
                principal_email = payload.get("client_email")
                requires_token_file = False
            elif "installed" in payload or "web" in payload:
                credentials_type = "oauth_client"
                requires_token_file = True
            else:
                credentials_type = "unknown"
        except Exception as e:  # noqa: BLE001
            credentials_type = "invalid"
            parse_error = str(e)

    missing_env: list[str] = []
    missing_files: list[str] = []
    warnings: list[str] = []

    if not credentials_file_set:
        missing_env.append("GSC_CREDENTIALS_FILE")
    if credentials_file_set and not credentials_file_exists:
        missing_files.append("GSC_CREDENTIALS_FILE")
    if requires_token_file and not token_file_set:
        missing_env.append("GSC_TOKEN_FILE")
    if requires_token_file and token_file_set and not token_file_dir_exists:
        missing_files.append("Directory for GSC_TOKEN_FILE")
    if token_file_set and not token_file_exists:
        warnings.append(
            "GSC_TOKEN_FILE does not exist yet. It can be created automatically during OAuth consent."
        )
    if credentials_type == "invalid":
        warnings.append("GSC_CREDENTIALS_FILE exists but is not valid JSON.")

    setup_complete = (
        credentials_file_exists
        and credentials_type in {"service_account", "oauth_client"}
        and (not requires_token_file or token_file_set)
        and (not requires_token_file or token_file_dir_exists)
    )

    return {
        "credentials_file": credentials_file,
        "credentials_file_abs": credentials_abs,
        "credentials_file_set": credentials_file_set,
        "credentials_file_exists": credentials_file_exists,
        "token_file": token_file,
        "token_file_abs": token_abs,
        "token_file_set": token_file_set,
        "token_file_exists": token_file_exists,
        "token_file_dir_exists": token_file_dir_exists,
        "credentials_type": credentials_type,
        "principal_email": principal_email,
        "requires_token_file": requires_token_file,
        "parse_error": parse_error,
        "missing_env": missing_env,
        "missing_files": missing_files,
        "warnings": warnings,
        "setup_complete": setup_complete,
    }


def list_global_properties() -> list[str]:
    """List Search Console properties linked to current environment credentials."""
    status = inspect_global_gsc_config()
    if not status["setup_complete"]:
        missing = status["missing_env"] + status["missing_files"]
        missing_msg = ", ".join(missing) if missing else "invalid GSC setup"
        raise RuntimeError(
            f"GSC configuration is incomplete ({missing_msg}). Fix Settings > GSC setup first."
        )
    properties = gsc.list_api_properties(
        settings.GSC_CREDENTIALS_FILE,
        settings.GSC_TOKEN_FILE,
    )
    if not properties:
        raise RuntimeError(
            "Connected successfully but no Search Console properties were found for this account."
        )
    return properties


def test_global_connection() -> dict[str, Any]:
    """Test Search Console API connectivity and return linked properties."""
    status = inspect_global_gsc_config()
    if not status["setup_complete"]:
        return {
            "ok": False,
            "message": "GSC configuration is incomplete.",
            "properties": [],
            "config": status,
        }
    try:
        properties = list_global_properties()
    except Exception as e:  # noqa: BLE001
        return {
            "ok": False,
            "message": str(e),
            "properties": [],
            "config": status,
        }
    return {
        "ok": True,
        "message": f"Connected. Found {len(properties)} linked Search Console properties.",
        "properties": properties,
        "config": status,
    }


def validate_project_property(property_url: str | None) -> list[str]:
    """Validate selected project property against linked Search Console properties."""
    properties = list_global_properties()
    if not property_url:
        raise ValueError(
            "gsc_property_url is required. Choose one of the properties linked to your Search Console account."
        )
    if property_url not in properties:
        raise ValueError(
            "Invalid gsc_property_url. Choose one of your linked Search Console properties."
        )
    return properties


class GSCService:
    """Handles Google Search Console connection and data import."""

    def __init__(self, db: Session):
        self.db = db

    # ---------------------------------------------------------------- connection
    def get_credential(self, project_id: int) -> GscCredential | None:
        return self.db.exec(
            select(GscCredential).where(GscCredential.project_id == project_id)
        ).first()

    def connect(
        self,
        project_id: int,
        auth_type: str,
        property_url: str | None,
        credentials_json: str | None,
    ) -> GscCredential:
        """Create/update the stored GSC connection for a project after validation."""
        validate_project_property(property_url)
        cred = self.get_credential(project_id)
        if not cred:
            cred = GscCredential(project_id=project_id)
        config = inspect_global_gsc_config()
        cred.auth_type = (
            config["credentials_type"]
            if config["credentials_type"] in {"service_account", "oauth_client"}
            else auth_type
        )
        cred.property_url = property_url
        cred.credentials_json = credentials_json
        cred.status = "connected"
        cred.updated_at = now()
        self.db.add(cred)
        self.db.commit()
        self.db.refresh(cred)
        return cred

    def list_properties(self, project_id: int) -> list[str]:
        """List real Search Console properties for the active credentials."""
        _ = self.db.get(Project, project_id)
        return list_global_properties()

    # -------------------------------------------------------------------- import
    def import_data(
        self,
        project_id: int,
        *,
        source: str = "api",
        date_from: str = "",
        date_to: str = "",
        csv_content: bytes | None = None,
        limit: int = 1000,
    ) -> GscImportRun:
        """Import analytics rows from API/CSV/sample and persist new queries."""
        project = self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")

        rows: list[dict[str, Any]] = []
        message = ""
        try:
            if source == "csv":
                rows = gsc.parse_csv_rows(csv_content or b"")
            elif source == "sample":
                rows = gsc.generate_sample_rows(
                    project.name, project.target_products_services, project.site_url
                )
            else:  # api
                source = "api"
                validate_project_property(project.gsc_property_url)
                prop = project.gsc_property_url or ""
                rows = gsc.fetch_api_rows(
                    settings.GSC_CREDENTIALS_FILE,
                    settings.GSC_TOKEN_FILE,
                    prop,
                    date_from,
                    date_to,
                    row_limit=limit,
                )
        except Exception as e:
            run = GscImportRun(
                project_id=project_id,
                source=source,
                date_from=date_from,
                date_to=date_to,
                rows_imported=0,
                rows_skipped=0,
                status="failed",
                message=str(e),
            )
            self.db.add(run)
            self.db.commit()
            self.db.refresh(run)
            return run

        imported, skipped = self._persist_rows(project_id, rows, date_from, date_to)
        run = GscImportRun(
            project_id=project_id,
            source=source,
            date_from=date_from,
            date_to=date_to,
            rows_imported=imported,
            rows_skipped=skipped,
            status="completed",
            message=message
            or f"Imported {imported} rows ({skipped} duplicates skipped).",
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def _persist_rows(
        self, project_id: int, rows: list[dict[str, Any]], date_from: str, date_to: str
    ) -> tuple[int, int]:
        """Insert rows, skipping duplicates per the uniqueness rule."""
        imported = skipped = 0
        for r in rows:
            query = (r.get("query") or "").strip()
            if not query:
                continue
            page_url = r.get("page_url")
            existing = self.db.exec(
                select(SearchQuery).where(
                    SearchQuery.project_id == project_id,
                    SearchQuery.query == query,
                    SearchQuery.page_url == page_url,
                    SearchQuery.date_from == date_from,
                    SearchQuery.date_to == date_to,
                )
            ).first()
            if existing:
                existing.clicks = int(r.get("clicks", 0))
                existing.impressions = int(r.get("impressions", 0))
                existing.ctr = float(r.get("ctr", 0.0))
                existing.position = float(r.get("position", 0.0))
                self.db.add(existing)
                skipped += 1
                continue
            self.db.add(
                SearchQuery(
                    project_id=project_id,
                    query=query,
                    page_url=page_url,
                    clicks=int(r.get("clicks", 0)),
                    impressions=int(r.get("impressions", 0)),
                    ctr=float(r.get("ctr", 0.0)),
                    position=float(r.get("position", 0.0)),
                    date_from=date_from,
                    date_to=date_to,
                    status="new",
                )
            )
            imported += 1
        self.db.commit()
        return imported, skipped
