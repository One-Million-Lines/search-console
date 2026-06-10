"""Text + SEO heuristics shared across services.

Provides query normalization, slugification, tokenization (stop-word removal),
question/long-tail/branded detection, the expected-CTR-by-position table, and a
Jaccard token-similarity used by the clustering service as the embedding-free
default. These rules implement the spec's "simple rules first" guidance and act as
the deterministic fallback whenever an LLM is not configured.
"""
from __future__ import annotations

import re
from typing import Iterable

# Question / informational lead words (spec section 7, Workflow 3).
QUESTION_WORDS = {
    "how", "what", "why", "when", "where", "which", "who", "whom", "whose",
    "can", "could", "does", "do", "did", "is", "are", "was", "were",
    "should", "would", "will", "best", "examples", "example", "guide",
    "tutorial", "tips", "ideas", "vs", "versus",
}

# Common long-tail / specificity modifiers.
LONG_TAIL_MODIFIERS = {
    "best", "top", "cheap", "free", "online", "near", "for", "without",
    "step", "guide", "tutorial", "examples", "ideas", "template", "checklist",
    "how", "why", "vs", "alternative", "alternatives", "review", "reviews",
}

# Transactional / commercial intent signals.
TRANSACTIONAL_WORDS = {"buy", "price", "pricing", "cost", "deal", "discount", "coupon", "order", "purchase", "subscription", "plan", "plans", "demo", "trial", "quote"}
COMMERCIAL_WORDS = {"best", "top", "review", "reviews", "vs", "versus", "comparison", "compare", "alternative", "alternatives", "software", "tool", "tools", "service", "services", "company", "agency"}
NAVIGATIONAL_WORDS = {"login", "log", "sign", "signin", "account", "dashboard", "download", "app", "portal"}
SUPPORT_WORDS = {"support", "help", "contact", "refund", "cancel", "error", "fix", "troubleshoot", "not working", "problem"}

STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "to", "of", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "been", "being", "do", "does", "did",
    "i", "you", "my", "your", "it", "its", "this", "that", "these", "those",
    "how", "what", "why", "when", "where", "which", "who", "can", "should",
    "would", "could", "will", "at", "by", "from", "as", "about", "into",
}

# Expected CTR by average position (spec section 8). Used for CTR-gap scoring.
EXPECTED_CTR = {
    1: 0.28, 2: 0.15, 3: 0.11, 4: 0.08, 5: 0.06,
    6: 0.045, 7: 0.04, 8: 0.035, 9: 0.03, 10: 0.03,
}


def normalize(text: str) -> str:
    """Lowercase, strip punctuation, and collapse whitespace."""
    text = (text or "").lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokens(text: str, keep_stop: bool = False) -> list[str]:
    """Return word tokens, optionally removing stop words."""
    words = normalize(text).split()
    if keep_stop:
        return words
    return [w for w in words if w not in STOP_WORDS]


def slugify(text: str, max_len: int = 80) -> str:
    """Turn a title into a URL slug."""
    s = normalize(text).replace(" ", "-")
    s = re.sub(r"-+", "-", s).strip("-")
    return s[:max_len].strip("-")


def word_count(text: str) -> int:
    return len(normalize(text).split())


def is_question(query: str) -> bool:
    """Rule-based question detection (spec Workflow 3)."""
    words = normalize(query).split()
    if not words:
        return False
    if words[0] in QUESTION_WORDS:
        return True
    return query.strip().endswith("?")


def is_long_tail(query: str) -> bool:
    """Rule-based long-tail detection: >=4 words OR contains a modifier."""
    words = normalize(query).split()
    if len(words) >= 4:
        return True
    return any(w in LONG_TAIL_MODIFIERS for w in words)


def is_branded(query: str, brand_terms: Iterable[str]) -> bool:
    """True when the query contains any of the project's brand terms."""
    q = normalize(query)
    for term in brand_terms:
        term = normalize(term)
        if term and term in q:
            return True
    return False


def detect_intent(query: str) -> str:
    """Heuristic search-intent classification.

    Returns one of: transactional, commercial, navigational, support,
    informational, unknown.
    """
    q = normalize(query)
    words = set(q.split())
    if words & TRANSACTIONAL_WORDS:
        return "transactional"
    if words & NAVIGATIONAL_WORDS:
        return "navigational"
    if any(w in q for w in SUPPORT_WORDS) or (words & SUPPORT_WORDS):
        return "support"
    if words & COMMERCIAL_WORDS:
        return "commercial"
    if is_question(query):
        return "informational"
    if not q:
        return "unknown"
    return "informational"


def expected_ctr(position: float) -> float:
    """Expected CTR for an average position (spec section 8 table)."""
    if position <= 0:
        return 0.0
    p = int(round(position))
    if p <= 10:
        return EXPECTED_CTR.get(max(p, 1), 0.03)
    if p <= 20:
        return 0.015
    if p <= 30:
        return 0.008
    return 0.004


def jaccard(a: str, b: str) -> float:
    """Token-set Jaccard similarity (stop words removed) between two queries.

    Used as an embedding-free semantic-similarity proxy for clustering.
    """
    sa, sb = set(tokens(a)), set(tokens(b))
    if not sa or not sb:
        return 0.0
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union else 0.0
