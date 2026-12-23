from datetime import datetime, timezone
import os
from typing import List
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Using the current lightweight, fast Gemini model for query routing/splitting
MODEL_NAME = "gemini-3.5-flash-lite"


def _date_context() -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    return now.strftime("%B %d, %Y"), now.strftime("%B %Y")


class QueryPlan(BaseModel):
    original_query: str = Field(description="The user's original question.")
    sub_queries: List[str] = Field(
        description="2 to 3 crisp, standalone web search queries covering different angles of the original question.",
        min_length=1,
        max_length=3,
    )


def decompose_query(user_query: str) -> QueryPlan:
    """Split a complex user question into 2-3 date-aware search sub-queries using Gemini."""
    today_str, month_year = _date_context()

    prompt = (
        f"Today's date is {today_str}.\n"
        "Break the user's question into 2 to 3 short, specific web search queries "
        "that work well for semantic search. If the question is already simple, "
        "return 1 or 2 focused queries.\n"
        f"Rules: If the question asks about recent events, news, releases, or current "
        f"status, include {month_year} or the current year in the relevant sub-queries "
        "rather than relying only on metadata filters.\n\n"
        f"User question: {user_query}"
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": QueryPlan,
        },
    )

    return response.parsed


if __name__ == "__main__":
    test_question = (
        "Compare lightweight Linux distros for a 4GB RAM laptop and explain "
        "whether upgrading to an SSD helps more than switching distros"
    )
    print(f"Original: {test_question}\n")
    plan = decompose_query(test_question)
    print("Generated Sub-Queries:")
    for i, q in enumerate(plan.sub_queries, start=1):
        print(f"  {i}. {q}")