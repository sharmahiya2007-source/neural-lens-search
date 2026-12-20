from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, description="User question or vague thought")
    mode: Literal["quick", "deep", "similar"] = "quick"
    include_domains: Optional[List[str]] = None
    days_back: Optional[int] = None


class SourceItem(BaseModel):
    id: int
    title: str
    url: str
    snippet: str


class SearchResponse(BaseModel):
    query: str
    mode: str
    answer: str
    sources: List[SourceItem]
    latency_ms: int
    cache_hit: bool = False