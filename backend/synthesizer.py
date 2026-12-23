import os
from typing import List
from dotenv import load_dotenv
from google import genai
from backend.schemas import SourceItem

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_NAME = "gemini-3.5-flash-lite"


def synthesize_answer(query: str, sources: List[SourceItem]) -> str:
    """Generate a concise, grounded answer with inline [n] citations."""
    if not sources:
        return "No relevant sources were found for this query."

    context_blocks = []
    for src in sources:
        context_blocks.append(
            f"[{src.id}] {src.title} ({src.url})\n{src.snippet}"
        )

    context_text = "\n\n".join(context_blocks)

    prompt = (
        "You are NeuralLens, an accurate, concise AI search assistant.\n"
        "Answer the user's question using ONLY the provided sources below.\n"
        "Cite sources inline using bracketed numbers like [1] or [2].\n"
        "If the sources don't fully answer the question, briefly state what is missing.\n\n"
        f"Question: {query}\n\n"
        f"Sources:\n{context_text}\n\n"
        "Answer:"
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )
    return (response.text or "").strip()


if __name__ == "__main__":
    sample_sources = [
        SourceItem(
            id=1,
            title="Linux Mint Official Docs",
            url="https://linuxmint.com",
            snippet="Linux Mint Xfce edition is lightweight and runs smoothly on 4GB RAM laptops.",
        ),
        SourceItem(
            id=2,
            title="SSD vs RAM Upgrade Guide",
            url="https://example.com/ssd-guide",
            snippet="Upgrading from an HDD to an SSD dramatically improves boot times and app responsiveness on older laptops.",
        ),
    ]
    print(synthesize_answer("Is Linux Mint or an SSD better for a 4GB RAM laptop?", sample_sources))