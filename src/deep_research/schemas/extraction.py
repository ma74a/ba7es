"""Pydantic schemas for webpage content extraction requests and provider responses.

Responsibility:
    Define provider-agnostic request and response models for extracting webpage
    text, including bounds on URL count (1-20), depth, and chunks_per_source
    (1-5).
Inputs / Outputs:
    Accepts URLs, optional query, depth, and chunk limits (or provider result
    payloads); produces validated ExtractionRequest, ExtractedPage,
    FailedExtraction, and ExtractionResponse instances.
Interactions:
    Uses pydantic HttpUrl validation; shared by ContentExtractor,
    TavilyContentExtractor, DeepSearchService, and tests.
Out of scope:
    Does not perform HTTP/API extraction calls or merge extracted content into
    ResearchSource objects.
"""

from pydantic import BaseModel, Field, HttpUrl
from typing import List, Literal


class ExtractionRequest(BaseModel):
    """Input parameters for content extraction web page"""
    urls: list[HttpUrl] = Field(min_length=1, max_length=20)
    query: str | None=None
    extract_depth: Literal["basic", "advanced"]="basic"
    chunks_per_source: int = Field(default=3, ge=1, le=5)


class ExtractedPage(BaseModel):
    """Content successfully extracted from a webpage."""
    url: HttpUrl
    raw_content: str


class FailedExtraction(BaseModel):
    """Information about a failed webpage extraction."""
    url: HttpUrl
    error: str | None = None


class ExtractionResponse(BaseModel):
    """Normalized response from a content extraction provider."""
    results: List[ExtractedPage]
    failed_results: List[FailedExtraction]=Field(default_factory=list)
    response_time: float | None = None
    request_id: str | None = None
