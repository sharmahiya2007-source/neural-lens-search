from __future__ import annotations

import os
from typing import Dict, List, Tuple

from google import genai

from backend.schemas import SourceItem


def _format_sources_context(sources: List[SourceItem]) -> str:
    if not sources:
        return "No sources retrieved."
    blocks = []
    for src in sources:
        blocks.append(
            f"[{src.id}] {src.title} ({src.url})\nSnippet: {src.snippet}"
        )
    return "\n\n".join(blocks)


def _fallback_sections(query: str, mode: str, sources: List[SourceItem]) -> Dict[str, str]:
    top_titles = ", ".join(f"[{s.id}] {s.title}" for s in sources[:3]) or "no retrieved sources"
    if mode == "compare":
        return {
            "Overview": f"Side-by-side synthesis for '{query}' based on {len(sources)} sources ({top_titles}).",
            "Key Findings": "Review the cited sources for option-specific trade-offs, performance, and ecosystem fit.",
            "Limitations/Gaps": "Automated comparison synthesis was unavailable; verify metrics directly across primary docs.",
        }
    if mode == "similar":
        return {
            "Overview": f"Related pages discovered for '{query}' ({len(sources)} matches).",
            "Key Findings": f"Top matches: {top_titles}.",
            "Limitations/Gaps": "Similarity results depend on source metadata and indexing coverage.",
        }
    return {
        "Overview": f"Research summary for '{query}' grounded in {len(sources)} sources.",
        "Key Findings": f"Primary references include {top_titles}.",
        "Limitations/Gaps": "Synthesis fell back to source snippets; inspect cited links for full context.",
    }


def synthesize_answer(
    query: str,
    sources: List[SourceItem],
    mode: str = "quick",
) -> Tuple[str, Dict[str, str]]:
    """Return (answer_markdown, structured_sections) for the requested research mode."""
    normalized_mode = (mode or "quick").strip().lower()
    sections = _fallback_sections(query, normalized_mode, sources)

    if not sources:
        msg = f"No sources were found for '{query}' in {normalized_mode} mode."
        return msg, {
            "Overview": msg,
            "Key Findings": "No citations available.",
            "Limitations/Gaps": "Try broadening the query, clearing domain filters, or widening recency.",
        }

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        answer = (
            f"{sections['Overview']}\n\n"
            f"Key Findings: {sections['Key Findings']}\n\n"
            f"Limitations/Gaps: {sections['Limitations/Gaps']}"
        )
        return answer, sections

    context = _format_sources_context(sources)

    if normalized_mode == "deep":
        mode_prompt = (
            "Write a thorough deep-research synthesis using inline citations like [1], [2]. "
            "Structure your response with these exact headings:\n"
            "## Overview\n## Key Findings\n## Limitations/Gaps\n"
            "Be specific about trade-offs, evidence gaps, and conflicting claims."
        )
    elif normalized_mode == "compare":
        mode_prompt = (
            "Compare the subjects in the query using inline citations like [1], [2]. "
            "Include a markdown comparison table, then end with these exact headings:\n"
            "## Overview\n## Key Findings\n## Limitations/Gaps"
        )
    elif normalized_mode == "similar":
        mode_prompt = (
            "Summarize what these similar sources cover and how they relate to the target URL "
            "using inline citations like [1], [2]. Include ## Overview, ## Key Findings, and ## Limitations/Gaps."
        )
    else:
        mode_prompt = (
            "Provide a concise, well-cited answer using inline citations like [1], [2]."
        )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=(
                f"{mode_prompt}\n\n"
                f"Query: {query}\n\n"
                f"Sources:\n{context}"
            ),
        )
        answer = (getattr(response, "text", None) or "").strip()
        if not answer:
            answer = sections["Overview"]

        if normalized_mode in {"deep", "compare", "similar"}:
            parsed = _extract_sections_from_markdown(answer, sections)
            return answer, parsed

        return answer, {
            "Overview": answer,
            "Key Findings": sections["Key Findings"],
            "Limitations/Gaps": sections["Limitations/Gaps"],
        }
    except Exception as exc:
        print(f"[synthesizer] Gemini synthesis failed: {exc}")
        fallback_answer = (
            f"## Overview\n{sections['Overview']}\n\n"
            f"## Key Findings\n{sections['Key Findings']}\n\n"
            f"## Limitations/Gaps\n{sections['Limitations/Gaps']}"
        )
        return fallback_answer, sections


def _extract_sections_from_markdown(markdown_text: str, defaults: Dict[str, str]) -> Dict[str, str]:
    buckets: Dict[str, List[str]] = {
        "Overview": [],
        "Key Findings": [],
        "Limitations/Gaps": [],
    }
    current: str | None = None

    for line in markdown_text.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        if lower.startswith("## overview") or lower.startswith("### overview"):
            current = "Overview"
            continue
        if (
            lower.startswith("## key findings")
            or lower.startswith("### key findings")
            or lower.startswith("## findings")
        ):
            current = "Key Findings"
            continue
        if (
            lower.startswith("## limitations")
            or lower.startswith("## gaps")
            or lower.startswith("## limitations/gaps")
            or lower.startswith("### limitations")
        ):
            current = "Limitations/Gaps"
            continue
        if stripped.startswith("## ") or stripped.startswith("### "):
            current = None
            continue
        if current:
            buckets[current].append(line)

    result: Dict[str, str] = {}
    for key in ("Overview", "Key Findings", "Limitations/Gaps"):
        joined = "\n".join(buckets[key]).strip()
        result[key] = joined if joined else defaults[key]
    return result