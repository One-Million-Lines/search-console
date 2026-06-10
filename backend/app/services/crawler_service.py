"""CrawlerService: fetch and extract content from the client website.

Uses httpx for fetching and BeautifulSoup for HTML parsing, with trafilatura as the
main-content extractor when available. Honors the spec crawler limits (max pages,
max depth, same-domain-only, ignore query params, respect robots.txt). Degrades
gracefully when offline so the rest of the pipeline keeps working.
"""
from __future__ import annotations

import hashlib
import json
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from sqlmodel import Session, select

from ..config import settings
from ..models import Project, WebsitePage
from ..utils.common import now


class CrawlerService:
    """Crawls a project's website and stores extracted page content."""

    def __init__(self, db: Session):
        self.db = db

    def crawl(self, project_id: int, max_pages: int | None = None, max_depth: int | None = None, progress=None) -> int:
        """BFS-crawl the project's site within configured limits.

        Returns:
            Number of pages stored/updated.
        """
        project = self.db.get(Project, project_id)
        if not project or not project.site_url:
            raise ValueError("Project or site_url not found")

        max_pages = max_pages or settings.CRAWLER_MAX_PAGES
        max_depth = max_depth if max_depth is not None else settings.CRAWLER_MAX_DEPTH
        start = project.site_url.rstrip("/")
        domain = urlparse(start).netloc

        robots = self._load_robots(start)
        queue: list[tuple[str, int]] = [(start, 0)]
        visited: set[str] = set()
        stored = 0

        headers = {"User-Agent": settings.CRAWLER_USER_AGENT}
        with httpx.Client(timeout=settings.CRAWLER_TIMEOUT, headers=headers, follow_redirects=True) as client:
            while queue and stored < max_pages:
                url, depth = queue.pop(0)
                url = urldefrag(url)[0]
                if settings.CRAWLER_MAX_DEPTH is not None and depth > max_depth:
                    continue
                if url in visited:
                    continue
                visited.add(url)
                if robots and not robots.can_fetch(settings.CRAWLER_USER_AGENT, url):
                    continue
                try:
                    resp = client.get(url)
                    if resp.status_code != 200 or "text/html" not in resp.headers.get("content-type", ""):
                        continue
                    html = resp.text
                except Exception:
                    continue

                page_data = self._extract(url, html)
                self._store(project_id, page_data)
                stored += 1
                if progress:
                    progress(stored, max_pages)

                if depth < max_depth:
                    for link in self._links(html, url):
                        p = urlparse(link)
                        if p.netloc != domain:
                            continue
                        clean = urldefrag(link)[0]
                        # ignore query params
                        clean = clean.split("?")[0]
                        if clean not in visited:
                            queue.append((clean, depth + 1))
        return stored

    # --------------------------------------------------------------- extraction
    def _extract(self, url: str, html: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        title = (soup.title.string.strip() if soup.title and soup.title.string else "")
        meta_desc = ""
        tag = soup.find("meta", attrs={"name": "description"})
        if tag and tag.get("content"):
            meta_desc = tag["content"].strip()
        h1 = ""
        h1_tag = soup.find("h1")
        if h1_tag:
            h1 = h1_tag.get_text(strip=True)
        headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"])][:50]

        content_text = self._main_text(html, soup)
        return {
            "url": url,
            "title": title,
            "meta_description": meta_desc,
            "h1": h1,
            "headings": headings,
            "content_text": content_text,
        }

    @staticmethod
    def _main_text(html: str, soup: BeautifulSoup) -> str:
        try:
            import trafilatura

            extracted = trafilatura.extract(html, include_comments=False, include_tables=False)
            if extracted:
                return extracted.strip()
        except Exception:
            pass
        for t in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            t.decompose()
        return " ".join(soup.get_text(" ").split())[:20000]

    @staticmethod
    def _links(html: str, base: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        out = []
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith(("mailto:", "tel:", "javascript:", "#")):
                continue
            out.append(urljoin(base, href))
        return out

    def _load_robots(self, start: str) -> RobotFileParser | None:
        try:
            parsed = urlparse(start)
            robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
            rp = RobotFileParser()
            rp.set_url(robots_url)
            rp.read()
            return rp
        except Exception:
            return None

    # ------------------------------------------------------------------ storage
    def _store(self, project_id: int, data: dict) -> None:
        content_hash = hashlib.md5((data.get("content_text") or "").encode()).hexdigest()
        existing = self.db.exec(
            select(WebsitePage).where(
                WebsitePage.project_id == project_id, WebsitePage.url == data["url"]
            )
        ).first()
        text = data.get("content_text") or ""
        if existing:
            page = existing
        else:
            page = WebsitePage(project_id=project_id, url=data["url"])
        page.title = data.get("title", "")
        page.meta_description = data.get("meta_description", "")
        page.h1 = data.get("h1", "")
        page.headings_json = json.dumps(data.get("headings", []))
        page.content_text = text
        page.content_hash = content_hash
        page.word_count = len(text.split())
        page.last_crawled_at = now()
        self.db.add(page)
        self.db.commit()
