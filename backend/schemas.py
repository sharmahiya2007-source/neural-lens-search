import re
from typing import List, Optional
from pydantic import BaseModel, Field, model_validator


class SourceItem(BaseModel):
    id: int = Field(ge=1)
    title: str = "Untitled"
    url: str
    snippet: str = ""


class SearchResponse(BaseModel):
    query: str
    sub_queries: List[str] = Field(default_factory=list)
    answer: str
    sources: List[SourceItem] = Field(default_factory=list)
    results: List[SourceItem] = Field(default_factory=list)
    latency_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_citations_and_results(self) -> "SearchResponse":
        # Keep `results` synced with `sources`
        if not self.results and self.sources:
            self.results = self.sources

        valid_ids = {s.id for s in self.sources}

        # Strip any inline [n] citation that doesn't exist in sources
        def _clean_citation(match: re.Match) -> str:
            num = int(match.group(1))
            return match.group(0) if num in valid_ids else ""

        self.answer = re.sub(r"\[(\d+)\]", _clean_citation, self.answer)
        self.answer = re.sub(r"\s{2,}", " ", self.answer).strip()
        return self