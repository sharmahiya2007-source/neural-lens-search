from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional

from exa_py import Exa

from backend.schemas import SourceItem

RECENCY_DELTAS = {
    "day": timedelta(days=1),
    "week": timedelta(days=7),
    "month": timedelta(days=30),
    "year": timedelta(days=365),
}

DEFAULT_SNIPPET_LIMIT = 400
FALLBACK_SNIPPET = "Preview unavailable (source may restrict automated access)."


def _get_exa_client() -> Optional[Exa]:
    """Initialize and return an Exa client using EXA_API_KEY."""
    api_key = os.getenv("EXA_API_KEY", "").strip()
    if not api_key:
        print("[search_engine] EXA_API_KEY is missing.")
        return None
    return Exa(api_key=api_key)


def _get_start_published_date(recency: Optional[str]) -> Optional[str]:
    """Map recency ('day', 'week', 'month', 'year') to an ISO-8601 UTC date string."""
    if not recency:
        return None

    normalized = recency.strip().lower()
    if normalized in {"any", "all", "none"}:
        return None

    delta = RECENCY_DELTAS.get(normalized)
    if not delta:
        return None

    start_dt = datetime.now(timezone.utc) - delta
    return start_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean_domains(include_domains: Optional[List[str]]) -> Optional[List[str]]:
    """Normalize domain filters and drop empty entries."""
    if not include_domains:
        return None
    cleaned = [d.strip() for d in include_domains if d and d.strip()]
    return cleaned or None


def _extract_snippet(item: Any, limit: int = DEFAULT_SNIPPET_LIMIT) -> str:
    """Extract highlights with fallbacks when a page is blocked or returns empty content."""
    highlights = getattr(item, "highlights", None)
    if isinstance(highlights, list):
        joined = " ".join(str(h).strip() for h in highlights if h and str(h).strip())
        if joined:
            return joined[:limit]
    elif isinstance(highlights, str) and highlights.strip():
        return highlights.strip()[:limit]

    for attr in ("summary", "text"):
        value = getattr(item, attr, None)
        if isinstance(value, str) and value.strip():
            return value.strip()[:limit]

    return FALLBACK_SNIPPET


def run_exa_search(
    query: Any,
    num_results: int = 5,
    recency: Optional[str] = None,
    include_domains: Optional[List[str]] = None,
) -> List[SourceItem]:
    """Run a single Exa search and return normalized SourceItem objects."""
    if isinstance(query, (list, tuple, set)):
        query = " ".join(str(part).strip() for part in query if part and str(part).strip())
    cleaned_query = str(query or "").strip()
    if not cleaned_query:
        return []

    exa = _get_exa_client()
    if exa is None:
        return []

    safe_num_results = max(1, min(int(num_results or 5), 20))
    start_published_date = _get_start_published_date(recency)
    domains = _clean_domains(include_domains)

    search_kwargs: dict[str, Any] = {
        "query": cleaned_query,
        "num_results": safe_num_results,
        "type": "auto",
        "contents": {"highlights": True},
    }
    if start_published_date:
        search_kwargs["start_published_date"] = start_published_date
    if domains:
        search_kwargs["include_domains"] = domains

    try:
        response = exa.search(**search_kwargs)
    except Exception as exc:
        print(f"[search_engine] Exa search failed for '{cleaned_query}': {exc}")
        return []

    raw_results = getattr(response, "results", None) or []
    sources: List[SourceItem] = []

    for index, item in enumerate(raw_results, start=1):
        url = (getattr(item, "url", None) or "").strip()
        if not url:
            continue

        title = (getattr(item, "title", None) or "").strip() or "Untitled"
        snippet = _extract_snippet(item)

        sources.append(
            SourceItem(
                id=index,
                title=title,
                url=url,
                snippet=snippet,
            )
        )

    return sources