from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

ResearchMode = Literal["quick", "deep", "compare", "similar"]


class LinkedRepo(BaseModel):
    url: str
    full_name: str
    stars: Optional[int] = None
    match_type: Optional[str] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class ClaimItem(BaseModel):
    claim: str
    status: str = "unverified"
    source_ids: List[int] = Field(default_factory=list)
    evidence: Optional[str] = None


class SourceItem(BaseModel):
    id: int
    title: str
    url: str
    snippet: str
    linked_repo: Optional[LinkedRepo] = None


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
    claims: List[ClaimItem] = Field(default_factory=list)
    follow_ups: List[str] = Field(default_factory=list)
    cache_hit: bool = False
    latency_ms: int = 0