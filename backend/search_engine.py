import os
from typing import List, Optional
from dotenv import load_dotenv
from exa_py import Exa
from backend.schemas import SourceItem

load_dotenv()

exa = Exa(api_key=os.getenv("EXA_API_KEY"))


def run_exa_search(
    query: str,
    num_results: int = 5,
    include_domains: Optional[List[str]] = None,
) -> List[SourceItem]:
    """Run an Exa semantic search and return numbered SourceItem records."""
    search_kwargs = {
        "type": "auto",
        "num_results": num_results,
        "contents": {"highlights": True},
    }

    if include_domains:
        search_kwargs["include_domains"] = include_domains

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
    test_query = "lightweight Linux distros for old laptops"
    print(f"Searching for: {test_query}\n")
    results = run_exa_search(test_query, num_results=3)

    for src in results:
        print(f"[{src.id}] {src.title}")
        print(f"    URL: {src.url}")
        print(f"    Snippet: {src.snippet[:150]}...\n")