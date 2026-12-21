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
        if mode == "deep":
            time.sleep(1.5)
            result = {
                "query": query,
                "mode": mode,
                "answer": (
                    f"### Executive Summary\n"
                    f"A multi-source synthesis for **'{query}'** highlights three recurring patterns across recent writeups [1].\n\n"
                    f"### Key Takeaways\n"
                    f"- **Core approach:** Most practitioners favor lightweight, modular setups over monolithic stacks [1, 2].\n"
                    f"- **Performance trade-offs:** Real-world benchmarks show clear gains in latency when caching and filtering are applied early [2].\n"
                    f"- **Ecosystem direction:** Open-source tooling in 2026 emphasizes easier evaluation and transparent citations [3].\n\n"
                    f"### Recommended Next Step\n"
                    f"Start with the primary guide [1] for baseline architecture, then validate edge cases using the community benchmarks [2]."
                ),
                "sources": [
                    {
                        "id": 1,
                        "title": "Primary Guide & Deep Dive",
                        "url": "https://docs.python.org/3/",
                        "snippet": f"Comprehensive breakdown covering architecture and concepts related to {query}.",
                    },
                    {
                        "id": 2,
                        "title": "Framework Documentation & Benchmarks",
                        "url": "https://fastapi.tiangolo.com/",
                        "snippet": "Performance comparisons and best practices for production prototypes.",
                    },
                    {
                        "id": 3,
                        "title": "Open-Source Implementations (2026)",
                        "url": "https://github.com/explore",
                        "snippet": "Community repositories and updated reference patterns.",
                    },
                    {
                        "id": 4,
                        "title": "Comparative Analysis Notes",
                        "url": "https://arxiv.org/",
                        "snippet": "Empirical findings evaluating trade-offs across similar methods.",
                    },
                ],
                "latency_ms": 2180,
                "cache_hit": False,
            }
        else:
            time.sleep(0.6)
            result = {
                "query": query,
                "mode": mode,
                "answer": (
                    f"For **'{query}'**, the consensus points to lightweight, community-vetted approaches [1]. "
                    f"Most sources prioritize speed and simplicity over heavy configuration [2], "
                    f"with active open-source examples available to get started quickly [3]."
                ),
                "sources": [
                    {
                        "id": 1,
                        "title": "Primary Guide & Deep Dive",
                        "url": "https://docs.python.org/3/",
                        "snippet": f"Quick overview covering key concepts related to {query}.",
                    },
                    {
                        "id": 2,
                        "title": "Framework Documentation",
                        "url": "https://fastapi.tiangolo.com/",
                        "snippet": "Concise reference comparing top options.",
                    },
                    {
                        "id": 3,
                        "title": "Open-Source Implementations (2026)",
                        "url": "https://github.com/explore",
                        "snippet": "Updated repositories and practical examples.",
                    },
                ],
                "latency_ms": 740,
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