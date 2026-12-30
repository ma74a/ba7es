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