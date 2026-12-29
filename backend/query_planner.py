from __future__ import annotations

import os
import re
from typing import List

from google import genai


def _split_comparison_subjects(query: str) -> List[str]:
    parts = re.split(r"\b(?:vs\.?|versus|compared to|compare)\b", query, flags=re.IGNORECASE)
    cleaned = [p.strip(" ,?-") for p in parts if p.strip(" ,?-")]
    return cleaned[:2]


def _fallback_sub_queries(query: str, mode: str) -> List[str]:
    q = query.strip()
    if mode == "compare":
        subjects = _split_comparison_subjects(q)
        if len(subjects) == 2:
            a, b = subjects
            return [
                f"{a} overview architecture pros cons benchmarks",
                f"{b} overview architecture pros cons benchmarks",
                f"{a} vs {b} differences limitations comparison",
            ]
        return [
            f"{q} pros cons trade-offs",
            f"{q} benchmarks and real-world adoption",
        ]

    if mode == "deep":
        return [
            f"{q} overview definitions and core concepts",
            f"{q} recent research findings and empirical results",
            f"{q} practical architectures and real-world deployments",
            f"{q} limitations failure modes and open challenges",
            f"{q} future directions and comparisons",
        ]

    return [q]


def decompose_query(query: str, mode: str = "quick") -> List[str]:
    """Generate mode-aware sub-queries for quick, deep, compare, or similar flows."""
    cleaned = (query or "").strip()
    if not cleaned:
        return []

    normalized_mode = (mode or "quick").strip().lower()
    if normalized_mode == "similar":
        return [cleaned]

    if normalized_mode == "quick":
        return [cleaned]

    fallback = _fallback_sub_queries(cleaned, normalized_mode)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return fallback

    target_count = 5 if normalized_mode == "deep" else 3
    mode_instruction = (
        "Break this research query into 4-5 distinct, non-overlapping search sub-queries covering "
        "overview, empirical evidence/findings, real-world usage, limitations/gaps, and trade-offs."
        if normalized_mode == "deep"
        else "Break this comparison query into 3 focused search sub-queries covering each option "
        "individually plus a direct side-by-side comparison."
    )

    try:
        client = genai.Client(api_key=api_key)
        prompt = (
            f"{mode_instruction}\n"
            f"Return ONLY one sub-query per line, no numbering, no bullets, no markdown.\n"
            f"Query: {cleaned}"
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = (getattr(response, "text", None) or "").strip()
        lines = [
            re.sub(r"^[-*•\d.)\s]+", "", line).strip()
            for line in text.splitlines()
            if line.strip()
        ]
        deduped: List[str] = []
        seen = set()
        for line in lines:
            key = line.lower()
            if key not in seen:
                seen.add(key)
                deduped.append(line)
        return deduped[:target_count] if deduped else fallback
    except Exception as exc:
        print(f"[query_planner] Falling back to heuristic sub-queries: {exc}")
        return fallback