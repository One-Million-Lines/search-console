"""OpportunityService: detect and score SEO opportunities from classified queries.

Implements the five default rules (spec section 7) and the weighted priority score
(section 8). Produces a human-readable ``reason`` string for every opportunity so the
UI can explain *why* it was recommended (spec Rule 5: Be Transparent).
"""
from __future__ import annotations

import json
from typing import Iterable

from sqlmodel import Session, select

from ..models import Opportunity, Project, SearchQuery, WebsitePage
from ..utils import seo
from ..utils.common import now

# Detection thresholds (conservative defaults; sample data is tuned to trigger them).
MIN_IMPRESSIONS = 30
MIN_IMPRESSIONS_QUESTION = 20
MIN_IMPRESSIONS_LONGTAIL = 15


class OpportunityService:
    """Detects opportunities and computes priority/difficulty/relevance scores."""

    def __init__(self, db: Session):
        self.db = db

    # ----------------------------------------------------------------- detection
    def detect(self, project_id: int, progress=None) -> int:
        """Run all opportunity rules for a project and persist new opportunities.

        Re-running clears previously auto-detected (status='new') opportunities and
        regenerates them, preserving any the user approved/skipped/briefed.

        Returns:
            Number of opportunities created.
        """
        project = self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")

        # Clear stale, untouched detections.
        stale = self.db.exec(
            select(Opportunity).where(
                Opportunity.project_id == project_id, Opportunity.status == "new"
            )
        ).all()
        for o in stale:
            self.db.delete(o)
        self.db.commit()

        queries = self.db.exec(
            select(SearchQuery).where(SearchQuery.project_id == project_id)
        ).all()
        pages = self.db.exec(
            select(WebsitePage).where(WebsitePage.project_id == project_id)
        ).all()

        max_impr = max((q.impressions for q in queries), default=1) or 1
        created = 0
        total = len(queries)
        seen_titles: set[str] = set()
        for i, q in enumerate(queries):
            opp_type = self._match_rule(q)
            if opp_type is None:
                if progress and total:
                    progress(i + 1, total)
                continue
            title = self._title_for(q)
            if title.lower() in seen_titles:
                if progress and total:
                    progress(i + 1, total)
                continue
            seen_titles.add(title.lower())

            content_gap = self._content_gap_score(q, pages)
            action = self._recommended_action(q, opp_type, content_gap)
            scores = self._score(q, opp_type, max_impr, content_gap)
            opp = Opportunity(
                project_id=project_id,
                title=title,
                primary_query=q.query,
                related_queries=json.dumps([q.query]),
                target_page_url=q.page_url,
                recommended_action=action,
                opportunity_type=opp_type,
                intent=q.intent,
                priority_score=scores["priority"],
                difficulty_score=scores["difficulty"],
                business_relevance_score=q.business_relevance_score,
                content_gap_score=content_gap,
                reason=self._reason(q, opp_type, content_gap),
                status="new",
            )
            self.db.add(opp)
            created += 1
            if progress and total:
                progress(i + 1, total)
        self.db.commit()
        return created

    # ---------------------------------------------------------------------- rules
    def _match_rule(self, q: SearchQuery) -> str | None:
        """Return the opportunity type if a query matches a detection rule."""
        if q.is_branded:
            return None
        # Rule 1: ranking positions 5-20
        if 5 <= q.position <= 20 and q.impressions >= MIN_IMPRESSIONS:
            # Rule 2 refinement: high impressions, low CTR
            if q.ctr < seo.expected_ctr(q.position) * 0.6 and q.impressions >= MIN_IMPRESSIONS:
                return "low_ctr_high_impression"
            return "position_5_to_20"
        # Rule 2 standalone (any position with strong impressions but weak CTR)
        if q.impressions >= MIN_IMPRESSIONS and q.ctr < seo.expected_ctr(q.position) * 0.5 and q.position <= 30:
            return "low_ctr_high_impression"
        # Rule 3: question-based
        if q.is_question and q.impressions >= MIN_IMPRESSIONS_QUESTION:
            return "question_keyword"
        # Rule 4: long-tail
        if q.is_long_tail and q.position <= 30 and q.impressions >= MIN_IMPRESSIONS_LONGTAIL:
            return "long_tail_keyword"
        return None

    def _recommended_action(self, q: SearchQuery, opp_type: str, content_gap: float) -> str:
        """Decide create/improve/faq/skip (spec section 11)."""
        if q.intent in ("support", "navigational"):
            return "skip"
        if opp_type == "low_ctr_high_impression" and q.page_url:
            return "improve_existing_page"
        if q.is_question and content_gap < 60 and q.page_url:
            return "add_faq_section"
        if content_gap < 40 and q.page_url:
            return "improve_existing_page"
        return "create_new_article"

    # --------------------------------------------------------------------- scoring
    def _score(self, q: SearchQuery, opp_type: str, max_impr: int, content_gap: float) -> dict[str, float]:
        ranking = self._ranking_potential(q.position)
        impression = min(100.0, (q.impressions / max_impr) * 100.0)
        ctr_gap = self._ctr_gap(q)
        business = q.business_relevance_score or 50.0
        priority = (
            ranking * 0.30
            + impression * 0.20
            + ctr_gap * 0.15
            + business * 0.20
            + content_gap * 0.15
        )
        difficulty = self._difficulty(q)
        return {
            "priority": round(priority, 1),
            "difficulty": round(difficulty, 1),
        }

    @staticmethod
    def _ranking_potential(position: float) -> float:
        if position <= 0:
            return 30.0
        if position <= 10:
            return 100.0
        if position <= 20:
            return 80.0
        if position <= 30:
            return 55.0
        return 25.0

    @staticmethod
    def _ctr_gap(q: SearchQuery) -> float:
        exp = seo.expected_ctr(q.position)
        if exp <= 0:
            return 0.0
        gap = max(0.0, exp - q.ctr) / exp
        return round(min(gap, 1.0) * 100.0, 1)

    @staticmethod
    def _difficulty(q: SearchQuery) -> float:
        # Shorter, head queries are harder; long-tail easier.
        wc = seo.word_count(q.query)
        base = 70.0 if wc <= 2 else (50.0 if wc == 3 else 30.0)
        if q.position <= 10:
            base -= 15
        return round(max(10.0, min(base, 90.0)), 1)

    def _content_gap_score(self, q: SearchQuery, pages: Iterable[WebsitePage]) -> float:
        """Higher when no existing page answers the query well."""
        best = 0.0
        for p in pages:
            text = f"{p.title} {p.h1} {p.meta_description} {p.content_text[:2000]}"
            best = max(best, seo.jaccard(q.query, text))
        # No pages crawled -> assume a gap exists (encourage crawling).
        if not pages:
            return 70.0
        return round(max(0.0, (1.0 - best)) * 100.0, 1)

    # ----------------------------------------------------------------- presentation
    def _title_for(self, q: SearchQuery) -> str:
        base = q.query.strip().rstrip("?")
        return base[0].upper() + base[1:] if base else q.query

    def _reason(self, q: SearchQuery, opp_type: str, content_gap: float) -> str:
        parts = [
            f"Query ranks in position {q.position:.1f}",
            f"{q.impressions:,} impressions",
            f"CTR is {q.ctr * 100:.1f}%",
            f"Query is {q.intent or 'unknown'}",
        ]
        if content_gap >= 60:
            parts.append("No existing page fully answers this topic")
        elif content_gap >= 30:
            parts.append("An existing page only partially answers this topic")
        type_label = {
            "position_5_to_20": "Close to page 1 — improvable ranking",
            "low_ctr_high_impression": "High impressions but low CTR",
            "question_keyword": "Question-based — good for an article or FAQ",
            "long_tail_keyword": "Long-tail — can rank quickly with focused content",
        }.get(opp_type, opp_type)
        return "Recommended because:\n- " + "\n- ".join([type_label] + parts)
