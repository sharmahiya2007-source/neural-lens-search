from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

ResearchMode = Literal["quick", "deep", "compare", "similar"]


class SourceItem(BaseModel):
    id: int
    title: str
    url: str
    snippet: str


class SimilarRequest(BaseModel):
    url: str = Field(..., min_length=1)
    num_results: int = Field(default=6, ge=1, le=20)
    include_domains: Optional[List[str]] = None


class SearchResponse(BaseModel):
    query: str
    mode: ResearchMode = "quick"
    sub_queries: List[str] = Field(default_factory=list)
    answer: str
    sections: Dict[str, str] = Field(default_factory=dict)
    sources: List[SourceItem] = Field(default_factory=list)
    results: List[SourceItem] = Field(default_factory=list)
    latency_ms: int = 0