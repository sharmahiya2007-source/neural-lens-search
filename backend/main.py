import time
from typing import List, Optional
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.query_planner import decompose_query
from backend.schemas import SourceItem
from backend.search_engine import run_exa_search
from backend.synthesizer import synthesize_answer

app = FastAPI(title="Neural Lens Search API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {"status": "ok"}


def _execute_search(
    q: str,
    num_results: int = 5,
    recency: Optional[str] = None,
    include_domains: Optional[List[str]] = None,
) -> dict:
    start_time = time.perf_counter()

    # 1. Decompose into date-aware sub-queries
    plan = decompose_query(q)
    sub_queries = plan.sub_queries if plan and plan.sub_queries else [q]

    # 2. Retrieve across sub-queries, deduplicate by URL, and re-number IDs
    seen_urls = set()
    merged_sources: List[SourceItem] = []
    for sub_q in sub_queries:
        items = run_exa_search(
            query=sub_q,
            num_results=num_results,
            include_domains=include_domains,
            recency=recency,
        )
        for item in items:
            if item.url and item.url not in seen_urls:
                seen_urls.add(item.url)
                merged_sources.append(
                    SourceItem(
                        id=len(merged_sources) + 1,
                        title=item.title,
                        url=item.url,
                        snippet=item.snippet,
                    )
                )
                if len(merged_sources) >= 8:
                    break
        if len(merged_sources) >= 8:
            break

    # 3. Synthesize cited answer with Gemini
    answer = synthesize_answer(q, merged_sources)
    latency_ms = round((time.perf_counter() - start_time) * 1000, 1)

    return {
        "query": q,
        "sub_queries": sub_queries,
        "answer": answer,
        "sources": merged_sources,
        "results": merged_sources,  # backward compatibility
        "latency_ms": latency_ms,
    }


@app.post("/search")
def search_post(
    q: str = Query(..., min_length=1),
    num_results: int = 5,
    recency: Optional[str] = None,
    include_domains: Optional[List[str]] = Query(default=None),
):
    return _execute_search(
        q=q,
        num_results=num_results,
        recency=recency,
        include_domains=include_domains,
    )


@app.get("/search")
def search_get(
    q: str = Query(..., min_length=1),
    num_results: int = 5,
    recency: Optional[str] = None,
    include_domains: Optional[List[str]] = Query(default=None),
):
    return _execute_search(
        q=q,
        num_results=num_results,
        recency=recency,
        include_domains=include_domains,
    )