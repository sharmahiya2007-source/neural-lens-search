from __future__ import annotations

import os
import time
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.query_planner import decompose_query
from backend.schemas import SearchResponse, SourceItem
from backend.search_engine import run_exa_search
from backend.synthesizer import synthesize_answer

load_dotenv()

MAX_SOURCES = 8
PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_INDEX = PROJECT_ROOT / "web" / "index.html"

app = FastAPI(title="Neural Lens Search API", version="0.6.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    q: str = Field(..., min_length=1)
    num_results: int = Field(default=5, ge=1, le=20)
    recency: Optional[str] = None
    include_domains: Optional[List[str]] = None


def _normalize_domains(include_domains: Optional[List[str]]) -> Optional[List[str]]:
    if not include_domains:
        return None
    cleaned: List[str] = []
    for entry in include_domains:
        if not entry:
            continue
        for part in entry.split(","):
            domain = part.strip()
            if domain:
                cleaned.append(domain)
    return cleaned or None


def _execute_search_pipeline(
    q: str,
    num_results: int = 5,
    recency: Optional[str] = None,
    include_domains: Optional[List[str]] = None,
) -> SearchResponse:
    query = (q or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query parameter 'q' cannot be empty.")

    started_at = time.perf_counter()
    domains = _normalize_domains(include_domains)

    try:
        plan = decompose_query(query)
        sub_queries = list(plan.sub_queries) if hasattr(plan, "sub_queries") else [query]
    except Exception as exc:
        print(f"[main] Query decomposition failed, falling back to raw query: {exc}")
        sub_queries = [query]

    sub_queries = [s.strip() for s in sub_queries if isinstance(s, str) and s.strip()] or [query]
    seen_urls: set[str] = set()
    deduped_sources: List[SourceItem] = []

    for sub_q in sub_queries:
        results = run_exa_search(
            query=sub_q,
            num_results=num_results,
            recency=recency,
            include_domains=domains,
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
            if len(deduped_sources) >= MAX_SOURCES:
                break
        if len(deduped_sources) >= MAX_SOURCES:
            break

    try:
        answer = synthesize_answer(query=query, sources=deduped_sources)
    except Exception as exc:
        print(f"[main] Synthesis failed: {exc}")
        answer = (
            "Unable to generate a synthesized answer right now. "
            "Please review the returned sources directly."
        )

    latency_ms = int((time.perf_counter() - started_at) * 1000)

    payload = {
        "query": query,
        "sub_queries": sub_queries,
        "answer": answer,
        "sources": deduped_sources,
        "results": deduped_sources,
        "latency_ms": latency_ms,
    }
    return SearchResponse.model_validate(payload)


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
    num_results: int = Query(default=5, ge=1, le=20),
    recency: Optional[str] = Query(default=None),
    include_domains: Optional[List[str]] = Query(default=None),
) -> SearchResponse:
    return _execute_search_pipeline(
        q=q,
        num_results=num_results,
        recency=recency,
        include_domains=include_domains,
    )


@app.post("/search", response_model=SearchResponse)
def search_post(payload: SearchRequest) -> SearchResponse:
    return _execute_search_pipeline(
        q=payload.q,
        num_results=payload.num_results,
        recency=payload.recency,
        include_domains=payload.include_domains,
    )