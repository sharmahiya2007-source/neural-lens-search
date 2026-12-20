import os
import time
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
USE_MOCK = True  # Flip to False on Day 8 when connecting to Hiya's FastAPI server


def search_query(query: str, mode: str = "quick", domain_filter: str = "all") -> dict:
    """Calls POST /search on the backend, or returns mock JSON matching the contract."""
    if USE_MOCK:
        time.sleep(0.8)  # Simulates real network latency for testing spinners
        return {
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
                    "domain": "example.com",
                },
                {
                    "id": 2,
                    "title": "Community Discussion & Benchmarks",
                    "url": "https://reddit.com/r/technology",
                    "snippet": "Real user experiences comparing top options side by side.",
                    "domain": "reddit.com",
                },
                {
                    "id": 3,
                    "title": "Recent Technical Writeup (2026)",
                    "url": "https://github.com/explore",
                    "snippet": "Open-source implementations and updated recommendations.",
                    "domain": "github.com",
                },
            ],
            "latency_ms": 840,
            "cache_hit": False,
        }

    response = requests.post(
        f"{API_BASE_URL}/search",
        json={"query": query, "mode": mode, "domain_filter": domain_filter},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def find_similar_urls(url: str, num_results: int = 5) -> dict:
    """Calls POST /similar on the backend, or returns mock similar pages."""
    if USE_MOCK:
        time.sleep(0.7)
        return {
            "query": url,
            "mode": "similar",
            "answer": f"Found {num_results} semantically similar pages related to `{url}` [1][2].",
            "sources": [
                {
                    "id": 1,
                    "title": "Similar Resource #1",
                    "url": "https://example.org/similar-1",
                    "snippet": "Closely matches the core topic and depth of the reference URL.",
                    "domain": "example.org",
                },
                {
                    "id": 2,
                    "title": "Similar Resource #2",
                    "url": "https://example.net/similar-2",
                    "snippet": "An emerging alternative exploring the same concept from a new angle.",
                    "domain": "example.net",
                },
            ],
            "latency_ms": 710,
            "cache_hit": False,
        }

    response = requests.post(
        f"{API_BASE_URL}/similar",
        json={"url": url, "num_results": num_results},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()