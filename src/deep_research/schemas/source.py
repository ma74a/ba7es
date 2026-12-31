"""Pydantic schemas for normalized research sources and search service responses.

Responsibility:
    Provide a unified source representation across quick and deep search runs,
    tracking extraction status/errors and serializing HttpUrl values as plain
    strings for LangGraph msgpack checkpointing.
Inputs / Outputs:
    Accepts title, URL, snippet, optional extracted content, score, and
    extraction status; produces ResearchSource and SearchServiceResponse
    models with successful_extractions and failed_extractions counts.
Interactions:
    Uses pydantic.field_serializer; consumed by QuickSearchService,
    DeepSearchService, ResearchExecutor, EvidenceProcessor, and
    schemas.execution.
Out of scope:
    Does not perform search/extraction requests, clamp relevance scores, or
    chunk text into evidence passages.
"""

from pydantic import BaseModel, Field, HttpUrl, field_serializer
from typing import List, Literal


class ResearchSource(BaseModel):
    """A normalized source used by the research pipeline."""
    title: str
    url: HttpUrl
    # Short content returned by the search provider.
    snippet: str
    # Full content retrieved by the extraction provider.
    # will be None for quick search
    content: str | None = None

    score: float
    # favicon: HttpUrl | None = None

    extraction_status: Literal[
        "not_requested",
        "not_selected",
        "success",
        "failed",
    ]="not_requested"

    extraction_error: str | None = None

    # LangGraph's msgpack checkpointer calls model_dump() in Python mode,
    # where HttpUrl stays a pydantic_core.Url object that ormsgpack cannot
    # serialize. Keep HttpUrl validation on input, but dump it as a str.
    @field_serializer("url")
    def serialize_url(self, url: HttpUrl) -> str:
        return str(url)


class SearchServiceResponse(BaseModel):
    """Common output returned by quick and deep search"""
    query: str
    strategy: Literal["quick", "deep"]
    sources: list[ResearchSource]

    @property
    def successful_extractions(self) -> int:
        return sum(
            source.extraction_status == "success"
            for source in self.sources
        )

    @property
    def failed_extractions(self) -> int:
        return sum(
            source.extraction_status == "failed"
            for source in self.sources
        )