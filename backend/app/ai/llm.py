"""OpenAI-compatible LLM client with deterministic fallback and AI logging.

Wraps ``litellm`` so any OpenAI-compatible provider (OpenAI, Azure, OpenRouter,
Ollama, LM Studio) works via configuration. Every call is recorded in the ``ai_logs``
table for transparency (spec section 21). When no API key is configured the client
runs in *heuristic mode*: it invokes the caller-supplied ``fallback`` function so the
entire pipeline remains fully functional offline and in tests.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Callable

from sqlmodel import Session

from ..config import settings
from ..models import AILog


def _parse_json(text: str) -> Any:
    """Best-effort extraction of a JSON object/array from a model response."""
    if not text:
        return None
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except ValueError:
        m = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except ValueError:
                return None
    return None


class LLMClient:
    """Thin wrapper around litellm with logging and heuristic fallback."""

    def __init__(self) -> None:
        self.model = settings.LLM_MODEL

    def run_json(
        self,
        *,
        task_type: str,
        system: str,
        user: str,
        fallback: Callable[[], Any],
        db: Session | None = None,
        project_id: int | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Any:
        """Run a JSON-producing task, logging the call and falling back gracefully.

        Args:
            task_type: Logical task name (e.g. ``classify_query``) for ai_logs.
            system: System prompt.
            user: User prompt containing the structured input.
            fallback: Zero-arg callable returning a deterministic result; used when
                no LLM is configured or when the LLM call/parse fails.
            db: Optional session used to persist an ``AILog`` row.
            project_id: Optional owning project for the log row.

        Returns:
            Parsed JSON (dict/list) from the model, or the fallback result.
        """
        mode = "heuristic"
        result: Any = None
        tokens_in = tokens_out = 0
        cost = 0.0

        if settings.llm_enabled:
            try:
                from litellm import completion

                kwargs: dict[str, Any] = dict(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    temperature=settings.LLM_TEMPERATURE if temperature is None else temperature,
                    max_tokens=settings.LLM_MAX_TOKENS if max_tokens is None else max_tokens,
                )
                if settings.LLM_API_KEY:
                    kwargs["api_key"] = settings.LLM_API_KEY
                if settings.LLM_BASE_URL:
                    kwargs["api_base"] = settings.LLM_BASE_URL
                resp = completion(**kwargs)
                text = resp["choices"][0]["message"]["content"] or ""
                parsed = _parse_json(text)
                if parsed is not None:
                    result = parsed
                    mode = "llm"
                    try:
                        usage = resp.get("usage") or {}
                        tokens_in = int(usage.get("prompt_tokens") or 0)
                        tokens_out = int(usage.get("completion_tokens") or 0)
                    except Exception:
                        pass
            except Exception:
                result = None  # fall through to heuristic

        if result is None:
            result = fallback()
            mode = "heuristic"

        if db is not None:
            try:
                db.add(
                    AILog(
                        project_id=project_id,
                        task_type=task_type,
                        model=self.model if mode == "llm" else "heuristic",
                        mode=mode,
                        input_json=json.dumps({"system": system[:2000], "user": user[:6000]}, ensure_ascii=False),
                        output_json=json.dumps(result, ensure_ascii=False)[:20000],
                        tokens_input=tokens_in,
                        tokens_output=tokens_out,
                        cost_estimate=cost,
                    )
                )
                db.commit()
            except Exception:
                db.rollback()

        return result


llm = LLMClient()


def load_prompt(name: str) -> str:
    """Load a prompt template markdown file from ``app/ai/prompts``."""
    import os

    path = os.path.join(os.path.dirname(__file__), "prompts", name)
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""
