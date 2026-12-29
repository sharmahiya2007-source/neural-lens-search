from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from exa_py import Exa

from backend.schemas import SourceItem

DOMAIN_PRESETS: Dict[str, List[str]] = {
    "academic": [
        "arxiv.org",
        "scholar.google.com",
        "semanticscholar.org",
        "ieee.org",
        "nature.com",
    ],
    "code": [
        "github.com",
        "huggingface.co",
        "docs.python.org",
    ],
    "reddit": [
        "reddit.com",
    ],
}


def resolve_domains(
    source_focus: Optional[str] = None,
    include_domains: Optional[List[str]] = None,
) -> Optional[List[str]]:
    """Combine explicit include_domains with a named source_focus preset."""
    domains: List[str] = []

    if source_focus:
        key = source_focus.strip().lower()
        if key in DOMAIN_PRESETS:
            domains.extend(DOMAIN_PRESETS[key])

    if include_domains:
        for entry in include_domains:
            if not entry:
                continue
            for part in entry.split(","):
                cleaned = part.strip().lower()
                if cleaned.startswith("https://"):
                    cleaned = cleaned[8:]
                elif cleaned.startswith("http://"):
                    cleaned = cleaned[7:]
                cleaned = cleaned.split("/")[0]
                if cleaned:
                    domains.append(cleaned)

    deduped: List[str] = []
    seen = set()
    for d in domains:
        if d not in seen:
            seen.add(d)
            deduped.append(d)
    return deduped or None


def _get_exa_client() -> Optional[Exa]:
    api_key = os.getenv("EXA_API_KEY", "").strip()
    if not api_key:
        return None
    return Exa(api_key=api_key)


def _recency_to_start_date(recency: Optional[str]) -> Optional[str]:
    if not recency:
        return None
    key = recency.strip().lower()
    days_map = {
        "day": 1,
        "24h": 1,
        "week": 7,
        "7d": 7,
        "month": 30,
        "30d": 30,
        "year": 365,
    }
    days = days_map.get(key)
    if not days:
        return None
    dt = datetime.now(timezone.utc) - timedelta(days=days)
    return dt.strftime("%Y-%m-%dT00:00:00.000Z")


def _parse_exa_results(raw_results: Any, limit: int) -> List[SourceItem]:
    items: List[SourceItem] = []
    for raw in raw_results or []:
        url = (getattr(raw, "url", None) or "").strip()
        if not url:
            continue
        title = (getattr(raw, "title", None) or "").strip() or "Untitled"
        highlights = getattr(raw, "highlights", None)
        if isinstance(highlights, list) and highlights:
            snippet = " ".join(str(h).strip() for h in highlights if h)
        else:
            snippet = (
                getattr(raw, "summary", None)
                or getattr(raw, "text", None)
                or "Retrieved from Exa."
            )
        items.append(
            SourceItem(
                id=len(items) + 1,
                title=title,
                url=url,
                snippet=str(snippet).strip()[:450],
            )
        )
        if len(items) >= limit:
            break
    return items


def run_exa_search(
    query: str,
    num_results: int = 5,
    recency: Optional[str] = None,
    include_domains: Optional[List[str]] = None,
    source_focus: Optional[str] = None,
    fallback_unfiltered: bool = True,
) -> List[SourceItem]:
    exa = _get_exa_client()
    if exa is None:
        print("[search_engine] EXA_API_KEY missing; returning empty results.")
        return []

    domains = resolve_domains(source_focus=source_focus, include_domains=include_domains)
    start_published_date = _recency_to_start_date(recency)
    clamped_num = max(1, min(num_results, 20))

    def _call(active_domains: Optional[List[str]]) -> List[SourceItem]:
        kwargs: Dict[str, Any] = {
            "query": query,
            "num_results": clamped_num,
            "type": "auto",
            "contents": {"highlights": True},
        }
        if active_domains:
            kwargs["include_domains"] = active_domains
        if start_published_date:
            kwargs["start_published_date"] = start_published_date

        response = exa.search(**kwargs)
        return _parse_exa_results(getattr(response, "results", None), clamped_num)

    try:
        results = _call(domains)
        if not results and domains and fallback_unfiltered:
            print(
                f"[search_engine] 0 results for '{query}' with domains={domains}; "
                "retrying without domain restriction."
            )
            results = _call(None)
        return results
    except Exception as exc:
        print(f"[search_engine] Exa search failed for '{query}': {exc}")
        if domains and fallback_unfiltered:
            try:
                return _call(None)
            except Exception as retry_exc:
                print(f"[search_engine] Fallback Exa search failed: {retry_exc}")
        return []