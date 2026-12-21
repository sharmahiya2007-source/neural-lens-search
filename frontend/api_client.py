import os
import time
from typing import List, Optional
from urllib.parse import urlparse
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
USE_MOCK = True  # Flip to False when connecting to Hiya's FastAPI server

DOMAIN_MAP = {
    "all": None,
    "github": ["github.com"],
    "reddit": ["reddit.com"],
    "arxiv": ["arxiv.org"],
}


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "") or "web"
    except Exception:
        return "web"


def _attach_domains(result: dict) -> dict:
    """Adds a display 'domain' field derived from each source's URL."""
    for s in result.get("sources", []):
        if "domain" not in s:
            s["domain"] = _extract_domain(s.get("url", ""))
    return result


def search_query(
    query: str,
    mode: str = "quick",
    domain_filter: str = "all",
    days_back: Optional[int] = None,
) -> dict:
    """Calls POST /search matching backend/schemas.py SearchRequest & SearchResponse."""
    include_domains: Optional[List[str]] = DOMAIN_MAP.get(domain_filter)

    if USE_MOCK:
        time.sleep(0.8)
        result = {
            "query": query,
            "mode": mode,
            "answer": (
                f"Based on live semantic retrieval for **'{query}'**, the most relevant "
                "matches focus on lightweight, community-vetted approaches [1]. "
                "Multiple sources highlight real-world trade-offs in speed and usability [2], "
                "while recent discussions point to newer alternatives worth exploring [3]."
            ),
            "sources": [
                {
                    "id": 1,
                    "title": "Primary Guide & Deep Dive",
                    "url": "https://example.com/guide",
                    "snippet": f"Detailed breakdown covering key concepts related to {query}.",
                },
                {
                    "id": 2,
                    "title": "Community Discussion & Benchmarks",
                    "url": "https://reddit.com/r/technology",
                    "snippet": "Real user experiences comparing top options side by side.",
                },
                {
                    "id": 3,
                    "title": "Recent Technical Writeup (2026)",
                    "url": "https://github.com/explore",
                    "snippet": "Open-source implementations and updated recommendations.",
                },
            ],
            "latency_ms": 840,
            "cache_hit": False,
        }
        return _attach_domains(result)

    payload = {
        "query": query,
        "mode": mode,
        "include_domains": include_domains,
        "days_back": days_back,
    }
    response = requests.post(f"{API_BASE_URL}/search", json=payload, timeout=30)
    response.raise_for_status()
    return _attach_domains(response.json())


def find_similar_urls(url: str, days_back: Optional[int] = None) -> dict:
    """Calls POST /search with mode='similar' to match SearchRequest."""
    return search_query(query=url, mode="similar", domain_filter="all", days_back=days_back)