from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.query_planner import decompose_query
from backend.schemas import ResearchMode, SearchResponse, SimilarRequest, SourceItem
from backend.search_engine import _get_exa_client, resolve_domains, run_exa_search
from backend.synthesizer import synthesize_answer

load_dotenv()

MODE_MAX_SOURCES: Dict[str, int] = {
    "quick": 6,
    "deep": 14,
    "compare": 10,
    "similar": 8,
}

CACHE_TTL_SECONDS = 900  # 15 minutes
CACHE_MAX_ENTRIES = 128

_CACHE_LOCK = threading.Lock()
_SEARCH_CACHE: Dict[
    Tuple[str, str, str, Tuple[str, ...], str, int, Tuple[str, ...]],
    Tuple[float, SearchResponse],
] = {}

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_INDEX = PROJECT_ROOT / "web" / "index.html"

app = FastAPI(title="Neural Lens Search API", version="0.8.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    q: str = Field(..., min_length=1)
    mode: ResearchMode = "quick"
    num_results: int = Field(default=5, ge=1, le=20)
    recency: Optional[str] = None
    source_focus: Optional[str] = None
    include_domains: Optional[List[str]] = None


def _normalize_mode(mode: Optional[str]) -> ResearchMode:
    normalized = (mode or "quick").strip().lower()
    if normalized in {"quick", "deep", "compare", "similar"}:
        return normalized  # type: ignore[return-value]
    raise HTTPException(
        status_code=400,
        detail="Invalid mode. Expected one of: quick, deep, compare, similar.",
    )


def _normalize_include_domains(include_domains: Optional[List[str]]) -> Tuple[str, ...]:
    if not include_domains:
        return ()
    cleaned: List[str] = []
    for entry in include_domains:
        if not entry:
            continue
        for part in entry.split(","):
            item = part.strip().lower()
            if item.startswith("https://"):
                item = item[8:]
            elif item.startswith("http://"):
                item = item[7:]
            item = item.split("/")[0]
            if item and item not in cleaned:
                cleaned.append(item)
    return tuple(cleaned)


def _build_cache_key(
    query: str,
    mode: ResearchMode,
    num_results: int,
    recency: Optional[str],
    source_focus: Optional[str],
    domains: Optional[List[str]],
    include_domains: Optional[List[str]],
) -> Tuple[str, str, str, Tuple[str, ...], str, int, Tuple[str, ...]]:
    return (
        query.strip().lower(),
        mode,
        (source_focus or "").strip().lower(),
        tuple(domains or ()),
        (recency or "").strip().lower(),
        max(1, min(num_results, 20)),
        _normalize_include_domains(include_domains),
    )


def _get_cached_response(
    key: Tuple[str, str, str, Tuple[str, ...], str, int, Tuple[str, ...]],
) -> Optional[SearchResponse]:
    now = time.monotonic()
    with _CACHE_LOCK:
        entry = _SEARCH_CACHE.get(key)
        if entry is None:
            return None
        expires_at, cached_response = entry
        if expires_at <= now:
            _SEARCH_CACHE.pop(key, None)
            return None
        return cached_response.model_copy(deep=True)


def _set_cached_response(
    key: Tuple[str, str, str, Tuple[str, ...], str, int, Tuple[str, ...]],
    response: SearchResponse,
) -> None:
    now = time.monotonic()
    expires_at = now + CACHE_TTL_SECONDS
    snapshot = response.model_copy(deep=True)
    snapshot.cache_hit = False

    with _CACHE_LOCK:
        expired_keys = [k for k, (exp, _) in _SEARCH_CACHE.items() if exp <= now]
        for k in expired_keys:
            _SEARCH_CACHE.pop(k, None)

        if key in _SEARCH_CACHE:
            _SEARCH_CACHE.pop(key, None)
        elif len(_SEARCH_CACHE) >= CACHE_MAX_ENTRIES:
            oldest_key = next(iter(_SEARCH_CACHE))
            _SEARCH_CACHE.pop(oldest_key, None)

        _SEARCH_CACHE[key] = (expires_at, snapshot)


def _normalize_sub_queries(raw_sub_queries: Any, fallback_query: str) -> List[str]:
    sub_queries: List[str] = []

    if isinstance(raw_sub_queries, str):
        cleaned = raw_sub_queries.strip()
        if cleaned:
            sub_queries.append(cleaned)
    elif isinstance(raw_sub_queries, (list, tuple, set)):
        for item in raw_sub_queries:
            if isinstance(item, str):
                cleaned = item.strip()
                if cleaned:
                    sub_queries.append(cleaned)
            elif isinstance(item, (list, tuple)):
                nested = " ".join(
                    str(part).strip()
                    for part in item
                    if part is not None and str(part).strip()
                )
                if nested:
                    sub_queries.append(nested)
            elif item is not None:
                cleaned = str(item).strip()
                if cleaned:
                    sub_queries.append(cleaned)

    return sub_queries or [fallback_query]


def _build_follow_ups(query: str, mode: ResearchMode, sub_queries: List[str]) -> List[str]:
    suggestions: List[str] = []
    for sub_q in sub_queries:
        cleaned = sub_q.strip()
        if cleaned and cleaned.lower() != query.strip().lower() and cleaned not in suggestions:
            suggestions.append(cleaned)
    if suggestions:
        return suggestions[:3]

    short_q = query.strip()[:50]
    if mode == "compare":
        return [
            f"{short_q} benchmarks and latency",
            f"{short_q} production trade-offs",
        ]
    if mode == "similar":
        return [
            f"GitHub implementations related to {short_q}",
            f"Key limitations of {short_q}",
        ]
    return [
        f"Compare trade-offs for {short_q}",
        f"Limitations and failure modes of {short_q}",
    ]


def _validate_http_url(raw_url: str) -> str:
    cleaned = (raw_url or "").strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Provide a valid http/https URL.")
    return cleaned


def _run_similar_search(
    url: str,
    num_results: int = 6,
    include_domains: Optional[List[str]] = None,
    source_focus: Optional[str] = None,
) -> List[SourceItem]:
    exa = _get_exa_client()
    if exa is None:
        return []

    domains = resolve_domains(source_focus=source_focus, include_domains=include_domains)
    kwargs: Dict[str, Any] = {
        "url": url,
        "num_results": max(1, min(num_results, 20)),
        "contents": {"highlights": True},
    }
    if domains:
        kwargs["include_domains"] = domains

    try:
        response = exa.find_similar_and_contents(**kwargs)
    except AttributeError:
        response = exa.find_similar(url=url, num_results=max(1, min(num_results, 20)))
    except Exception as exc:
        print(f"[main] Exa find_similar failed for '{url}': {exc}")
        return run_exa_search(
            query=url,
            num_results=num_results,
            include_domains=domains,
            source_focus=source_focus,
        )

    raw_results = getattr(response, "results", None) or []
    sources: List[SourceItem] = []
    for item in raw_results:
        item_url = (getattr(item, "url", None) or "").strip()
        if not item_url:
            continue
        title = (getattr(item, "title", None) or "").strip() or "Untitled"
        highlights = getattr(item, "highlights", None)
        if isinstance(highlights, list):
            snippet = " ".join(str(h).strip() for h in highlights if h)[:400]
        else:
            snippet = (
                getattr(item, "summary", None)
                or getattr(item, "text", None)
                or "Similar source returned by Exa."
            )
        sources.append(
            SourceItem(
                id=len(sources) + 1,
                title=title,
                url=item_url,
                snippet=str(snippet)[:400],
            )
        )
    return sources


def _execute_search_pipeline(
    q: str,
    mode: str = "quick",
    num_results: int = 5,
    recency: Optional[str] = None,
    source_focus: Optional[str] = None,
    include_domains: Optional[List[str]] = None,
) -> SearchResponse:
    query = (q or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query parameter 'q' cannot be empty.")

    research_mode = _normalize_mode(mode)
    started_at = time.perf_counter()
    domains = resolve_domains(source_focus=source_focus, include_domains=include_domains)
    max_sources = MODE_MAX_SOURCES[research_mode]

    cache_key = _build_cache_key(
        query=query,
        mode=research_mode,
        num_results=num_results,
        recency=recency,
        source_focus=source_focus,
        domains=domains,
        include_domains=include_domains,
    )
    cached = _get_cached_response(cache_key)
    if cached is not None:
        cached.cache_hit = True
        cached.latency_ms = int((time.perf_counter() - started_at) * 1000)
        return cached

    if research_mode == "similar":
        validated_url = _validate_http_url(query)
        sub_queries = [validated_url]
        deduped_sources = _run_similar_search(
            url=validated_url,
            num_results=max(num_results, 6),
            include_domains=domains,
            source_focus=source_focus,
        )[:max_sources]
    else:
        try:
            raw_sub_queries = decompose_query(query, mode=research_mode)
        except TypeError:
            raw_sub_queries = decompose_query(query)
        except Exception as exc:
            print(f"[main] Query decomposition failed, falling back to raw query: {exc}")
            raw_sub_queries = [query]

        sub_queries = _normalize_sub_queries(raw_sub_queries, fallback_query=query)
        if research_mode == "deep":
            sub_queries = sub_queries[:5]
        elif research_mode == "compare":
            sub_queries = sub_queries[:3]
        else:
            sub_queries = sub_queries[:1]

        per_query_results = max(num_results, 5 if research_mode == "deep" else num_results)
        seen_urls: set[str] = set()
        deduped_sources = []

        for sub_q in sub_queries:
            results = run_exa_search(
                query=sub_q,
                num_results=per_query_results,
                recency=recency,
                include_domains=domains,
                fallback_unfiltered=True,
            )
            for item in results:
                normalized_url = item.url.strip()
                if not normalized_url or normalized_url in seen_urls:
                    continue
                seen_urls.add(normalized_url)
                deduped_sources.append(
                    SourceItem(
                        id=len(deduped_sources) + 1,
                        title=item.title,
                        url=normalized_url,
                        snippet=item.snippet,
                    )
                )
                if len(deduped_sources) >= max_sources:
                    break
            if len(deduped_sources) >= max_sources:
                break

    try:
        answer, sections = synthesize_answer(
            query=query,
            sources=deduped_sources,
            mode=research_mode,
        )
    except TypeError:
        answer = synthesize_answer(query=query, sources=deduped_sources)
        sections = {}
    except Exception as exc:
        print(f"[main] Synthesis failed: {exc}")
        answer = (
            "Unable to generate a synthesized answer right now. "
            "Please review the returned sources directly."
        )
        sections = {}

    follow_ups = _build_follow_ups(query=query, mode=research_mode, sub_queries=sub_queries)
    latency_ms = int((time.perf_counter() - started_at) * 1000)

    payload = {
        "query": query,
        "mode": research_mode,
        "sub_queries": sub_queries,
        "answer": answer,
        "sections": sections,
        "sources": deduped_sources,
        "results": deduped_sources,
        "claims": [],
        "follow_ups": follow_ups,
        "cache_hit": False,
        "latency_ms": latency_ms,
    }
    validated = SearchResponse.model_validate(payload)

    if deduped_sources:
        _set_cached_response(cache_key, validated)

    return validated


@app.get("/")
def serve_frontend():
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX)
    return {"status": "ok", "service": "neural-lens-search"}


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "has_exa_key": bool(os.getenv("EXA_API_KEY", "").strip()),
        "has_gemini_key": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.get("/search", response_model=SearchResponse)
def search_get(
    q: str = Query(..., min_length=1),
    mode: ResearchMode = Query(default="quick"),
    num_results: int = Query(default=5, ge=1, le=20),
    recency: Optional[str] = Query(default=None),
    source_focus: Optional[str] = Query(default=None),
    include_domains: Optional[List[str]] = Query(default=None),
) -> SearchResponse:
    return _execute_search_pipeline(
        q=q,
        mode=mode,
        num_results=num_results,
        recency=recency,
        source_focus=source_focus,
        include_domains=include_domains,
    )


@app.post("/search", response_model=SearchResponse)
def search_post(payload: SearchRequest) -> SearchResponse:
    return _execute_search_pipeline(
        q=payload.q,
        mode=payload.mode,
        num_results=payload.num_results,
        recency=payload.recency,
        source_focus=payload.source_focus,
        include_domains=payload.include_domains,
    )


@app.post("/similar", response_model=SearchResponse)
def search_similar(payload: SimilarRequest) -> SearchResponse:
    return _execute_search_pipeline(
        q=payload.url,
        mode="similar",
        num_results=payload.num_results,
        include_domains=payload.include_domains,
    )