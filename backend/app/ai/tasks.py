"""Structured AI task functions.

Each function builds a prompt from a template, supplies a deterministic heuristic
``fallback`` (used when no LLM is configured or the call fails), and delegates to
``LLMClient.run_json`` which also records the call in ``ai_logs``. Heuristics are
intentionally non-trivial so the product is genuinely useful offline and in tests.
"""
from __future__ import annotations

import json
from typing import Any

from sqlmodel import Session

from ..models import Project
from ..utils import seo
from .llm import llm, load_prompt


def _csv_terms(raw: str) -> list[str]:
    return [t.strip() for t in (raw or "").replace("\n", ",").split(",") if t.strip()]


def _relevance_heuristic(query: str, project: Project) -> int:
    """Token-overlap relevance of a query to the project's offering (0-100)."""
    target = " ".join(
        [project.name or "", project.target_products_services or ""]
    )
    q_tokens = set(seo.tokens(query))
    t_tokens = set(seo.tokens(target))
    if not q_tokens or not t_tokens:
        return 40
    overlap = len(q_tokens & t_tokens)
    base = 30 + min(overlap, 5) * 12
    if seo.is_branded(query, _csv_terms(project.brand_terms)):
        base = max(base - 10, 10)
    return min(base, 95)


# --------------------------------------------------------------- classify query
def classify_query(db: Session, project: Project, q: dict[str, Any]) -> dict[str, Any]:
    """Classify a single query (branded/question/long-tail/intent/relevance)."""
    query = q.get("query", "")
    brand_terms = _csv_terms(project.brand_terms)

    def fallback() -> dict[str, Any]:
        intent = seo.detect_intent(query)
        return {
            "is_branded": seo.is_branded(query, brand_terms),
            "is_question": seo.is_question(query),
            "is_long_tail": seo.is_long_tail(query),
            "intent": intent,
            "topic": " ".join(seo.tokens(query)[:4]) or query,
            "business_relevance_score": _relevance_heuristic(query, project),
            "reasoning": "Rule-based classification (no LLM configured).",
        }

    user = json.dumps(
        {
            "query": query,
            "page_url": q.get("page_url"),
            "clicks": q.get("clicks"),
            "impressions": q.get("impressions"),
            "ctr": q.get("ctr"),
            "position": q.get("position"),
            "products_services": project.target_products_services,
            "brand_terms": project.brand_terms,
        },
        ensure_ascii=False,
    )
    return llm.run_json(
        task_type="classify_query",
        system=load_prompt("classify_query.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
    )


# ----------------------------------------------------------- validate a cluster
def validate_cluster(db: Session, project: Project, queries: list[str], intent: str) -> dict[str, Any]:
    """Validate/name a candidate cluster of queries that share intent."""
    primary = max(queries, key=len) if queries else ""

    def _title(q: str) -> str:
        words = [w.capitalize() for w in (q or "").split()]
        return "How to " + q if seo.is_question(q) and not q.lower().startswith("how") else " ".join(words) or q

    def fallback() -> dict[str, Any]:
        action = "create_new_article"
        if intent in ("support", "navigational"):
            action = "skip"
        elif intent == "transactional":
            action = "improve_existing_page"
        return {
            "cluster_name": " ".join(seo.tokens(primary)[:5]).title() or primary,
            "primary_query": primary,
            "secondary_queries": [x for x in queries if x != primary],
            "search_intent": intent,
            "recommended_article_title": _title(primary),
            "recommended_action": action,
            "reason_for_grouping": "Queries share the same root tokens and search intent.",
        }

    user = json.dumps({"queries": queries, "intent": intent, "products_services": project.target_products_services}, ensure_ascii=False)
    return llm.run_json(
        task_type="cluster_queries",
        system=load_prompt("cluster_queries.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
    )


# ------------------------------------------------------------- create the brief
def create_brief(
    db: Session,
    project: Project,
    *,
    primary_query: str,
    secondary_queries: list[str],
    search_intent: str,
    recommended_action: str,
    existing_page: str = "",
    title_hint: str = "",
) -> dict[str, Any]:
    """Produce a structured content brief for a topic."""
    def _title() -> str:
        if title_hint:
            return title_hint
        base = primary_query.strip().rstrip("?")
        if seo.is_question(primary_query):
            return base[0].upper() + base[1:]
        return " ".join(w.capitalize() for w in base.split())

    def fallback() -> dict[str, Any]:
        title = _title()
        kw = primary_query
        audience = (project.target_products_services or "the target audience").split(".")[0]
        outline = [
            {"heading": f"What is {kw}?", "notes": "Define the topic clearly and answer the primary query."},
            {"heading": f"Why {kw} matters", "notes": "Explain benefits and common problems."},
            {"heading": "Step-by-step approach", "notes": "Give an actionable, example-led walkthrough."},
            {"heading": "Best practices and examples", "notes": "Include concrete examples relevant to the client."},
            {"heading": "Common mistakes to avoid", "notes": "List pitfalls and how to prevent them."},
        ]
        faq = [
            {"question": sq if sq.endswith("?") else f"What about {sq}?",
             "answer": f"Short, direct answer addressing '{sq}'."}
            for sq in secondary_queries[:4]
        ] or [{"question": f"How do I get started with {kw}?", "answer": "Begin with the step-by-step section above."}]
        return {
            "title": title,
            "slug": seo.slugify(title),
            "primary_keyword": kw,
            "secondary_keywords": secondary_queries,
            "search_intent": search_intent or f"The user wants practical guidance on {kw}.",
            "target_audience": audience,
            "outline": outline,
            "internal_links": [],
            "recommended_cta": f"Learn how {project.name or 'we'} can help with {kw}." if project.name else "",
            "meta_title": (title[:57] + "…") if len(title) > 60 else title,
            "meta_description": f"Learn about {kw}: practical steps, examples, and best practices.",
            "faq": faq,
            "schema_type": "Article + FAQPage",
        }

    user = json.dumps(
        {
            "primary_query": primary_query,
            "secondary_queries": secondary_queries,
            "search_intent": search_intent,
            "existing_page_content": existing_page[:3000],
            "tone_of_voice": project.tone_of_voice,
            "products_services": project.target_products_services,
            "recommended_action": recommended_action,
        },
        ensure_ascii=False,
    )
    return llm.run_json(
        task_type="create_content_brief",
        system=load_prompt("create_content_brief.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
        max_tokens=2500,
    )


# ----------------------------------------------------------------- write article
def write_article(db: Session, project: Project, brief: dict[str, Any]) -> dict[str, Any]:
    """Generate the full Markdown article from a brief."""
    title = brief.get("title", "")
    primary = brief.get("primary_keyword", "")
    secondary = brief.get("secondary_keywords", []) or []
    outline = brief.get("outline", []) or []
    faq = brief.get("faq", []) or []
    tone = project.tone_of_voice or "clear, helpful, and professional"

    def fallback() -> dict[str, Any]:
        lines: list[str] = [f"# {title}", ""]
        intro = (
            f"{primary.capitalize()} is something many readers want to get right. "
            f"This guide answers it directly and gives practical, example-led steps "
            f"you can apply today."
        )
        lines += [intro, ""]
        for sec in outline:
            heading = sec.get("heading", "")
            notes = sec.get("notes", "")
            lines += [f"## {heading}", ""]
            body = notes or f"Here we cover {heading.lower()} in practical terms."
            lines += [body, ""]
            # weave a secondary keyword naturally where possible
            if secondary:
                kw = secondary.pop(0) if secondary else ""
                if kw:
                    lines += [f"This also relates to *{kw}*, which we address here.", ""]
        if faq:
            lines += ["## Frequently Asked Questions", ""]
            for item in faq:
                lines += [f"### {item.get('question','')}", "", item.get("answer", ""), ""]
        lines += [
            "## Next steps", "",
            brief.get("recommended_cta") or "Apply these steps and review your results over the next few weeks.",
            "",
            "<!-- internal-link -->",
            "",
        ]
        markdown = "\n".join(lines).strip() + "\n"
        return {
            "markdown": markdown,
            "meta_title": brief.get("meta_title") or title,
            "meta_description": brief.get("meta_description") or f"A practical guide to {primary}.",
        }

    user = json.dumps({"brief": brief, "tone_of_voice": tone, "products_services": project.target_products_services}, ensure_ascii=False)
    return llm.run_json(
        task_type="write_article",
        system=load_prompt("write_article.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
        max_tokens=settings_max_tokens(),
    )


def settings_max_tokens() -> int:
    from ..config import settings

    return max(settings.LLM_MAX_TOKENS, 2500)


# ---------------------------------------------------------------- review article
def review_article(db: Session, project: Project, brief: dict[str, Any], markdown: str) -> dict[str, Any]:
    """Run an AI quality/SEO review of an article (spec section 22)."""
    primary = (brief.get("primary_keyword") or "").lower()
    secondary = [s.lower() for s in (brief.get("secondary_keywords") or [])]

    def fallback() -> dict[str, Any]:
        text = (markdown or "").lower()
        wc = seo.word_count(markdown)
        issues: list[str] = []
        fixes: list[str] = []
        seo_score = 60
        if primary and primary in text:
            seo_score += 15
        else:
            issues.append("Primary keyword is not used prominently.")
            fixes.append("Use the primary keyword in the intro and a heading.")
        covered = sum(1 for s in secondary if s and s in text)
        if secondary:
            seo_score += int(15 * covered / max(len(secondary), 1))
            if covered < len(secondary):
                issues.append("Some secondary keywords are missing.")
                fixes.append("Weave remaining secondary keywords naturally.")
        if wc < 500:
            issues.append("Article is fairly short for the topic.")
            fixes.append("Expand sections with concrete examples.")
        quality = min(60 + min(wc // 100, 25) + (10 if "##" in markdown else 0), 95)
        return {
            "quality_score": float(quality),
            "seo_score": float(min(seo_score, 95)),
            "issues": issues,
            "recommended_fixes": fixes,
            "ready_for_review": True,
        }

    user = json.dumps({"brief": brief, "article_markdown": markdown[:8000]}, ensure_ascii=False)
    return llm.run_json(
        task_type="review_article",
        system=load_prompt("review_article.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
    )


# ----------------------------------------------------------- image prompt gen
def generate_image_prompt(db: Session, project: Project, title: str, primary_keyword: str, intent: str) -> dict[str, Any]:
    """Generate hero/social/diagram image prompts and alt text."""
    def fallback() -> dict[str, Any]:
        subject = primary_keyword or title
        return {
            "hero_image_prompt": f"A clean, modern illustration representing {subject}, professional SaaS style, soft colors, no text",
            "social_image_prompt": f"Social sharing graphic for an article about {subject}, bold simple shapes, brand-neutral, no text",
            "diagram_prompt": f"A simple diagram explaining {subject}, flat vector style, labelled boxes and arrows",
            "alt_text": f"Illustration representing {subject}",
            "recommended_style": "modern SaaS illustration",
        }

    user = json.dumps({"title": title, "primary_keyword": primary_keyword, "intent": intent}, ensure_ascii=False)
    return llm.run_json(
        task_type="generate_image_prompt",
        system=load_prompt("generate_image_prompt.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
    )


# -------------------------------------------------------- internal link suggest
def suggest_internal_links(db: Session, project: Project, topic: str, pages: list[dict[str, str]]) -> dict[str, Any]:
    """Suggest internal links to existing pages relevant to the article topic."""
    def fallback() -> dict[str, Any]:
        scored = []
        for p in pages:
            sim = seo.jaccard(topic, (p.get("title") or "") + " " + (p.get("url") or ""))
            if sim > 0.05:
                scored.append((sim, p))
        scored.sort(key=lambda x: x[0], reverse=True)
        links = [
            {"url": p.get("url"), "anchor": (p.get("title") or topic)[:60], "reason": "Topically related existing page."}
            for _, p in scored[:5]
        ]
        return {"internal_links": links}

    user = json.dumps({"topic": topic, "pages": pages[:50]}, ensure_ascii=False)
    return llm.run_json(
        task_type="suggest_internal_links",
        system=load_prompt("suggest_internal_links.md"),
        user=user,
        fallback=fallback,
        db=db,
        project_id=project.id,
    )
