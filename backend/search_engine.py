from datetime import datetime, timedelta, timezone
import os
from typing import List, Optional
from dotenv import load_dotenv
from exa_py import Exa
from backend.schemas import SourceItem

load_dotenv()

exa = Exa(api_key=os.getenv("EXA_API_KEY"))


def _get_start_date(recency: Optional[str]) -> Optional[str]:
    if not recency or recency.lower() in {"any", "all", "none"}:
        return None
    now = datetime.now(timezone.utc)
    deltas = {
        "day": timedelta(days=1),
        "week": timedelta(days=7),
        "month": timedelta(days=30),
        "year": timedelta(days=365),
    }
    delta = deltas.get(recency.lower())
    return (now - delta).isoformat() if delta else None


def run_exa_search(
    query: str,
    num_results: int = 5,
    include_domains: Optional[List[str]] = None,
    recency: Optional[str] = None,
) -> List[SourceItem]:
    """Run an Exa semantic search and return numbered SourceItem records."""
    search_kwargs = {
        "type": "auto",
        "num_results": num_results,
        "contents": {"highlights": True},
    }

    if include_domains:
        search_kwargs["include_domains"] = include_domains

    start_date = _get_start_date(recency)
    if start_date:
        search_kwargs["start_published_date"] = start_date

    response = exa.search(query, **search_kwargs)

    sources: List[SourceItem] = []
    for index, result in enumerate(response.results, start=1):
        highlights = getattr(result, "highlights", None)
        if isinstance(highlights, list):
            snippet = " ".join(str(item) for item in highlights if item)
        elif highlights:
            snippet = str(highlights)
        else:
            snippet = "No snippet available."

        sources.append(
            SourceItem(
                id=index,
                title=result.title or "Untitled Source",
                url=result.url,
                snippet=snippet[:500],
            )
        )

    return sources


if __name__ == "__main__":
    test_query = "latest AI agent news"
    print(f"Searching for: {test_query} (recency=week)\n")
    results = run_exa_search(test_query, num_results=3, recency="week")

    for src in results:
        print(f"[{src.id}] {src.title}")
        print(f"    URL: {src.url}")
        print(f"    Snippet: {src.snippet[:150]}...\n")