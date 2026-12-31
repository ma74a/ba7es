"""Pydantic schemas for web search requests, individual results, and responses.

Responsibility:
    Define provider-agnostic models for web search queries and normalized
    provider responses, validating query length, max_results (1-10), topic
    enum, URL format, and 0-1 relevance scores.
Inputs / Outputs:
    Accepts query parameters or raw provider result dicts; produces validated
    SearchRequest, SearchResult, and SearchResponse instances.
Interactions:
    Uses pydantic HttpUrl validation; shared by SearchProvider,
    TavilySearchProvider, QuickSearchService, DeepSearchService,
    ResearchExecutor, and tests.
Out of scope:
    Does not execute web searches, deduplicate URLs, or fetch full page
    content.
"""

from pydantic import BaseModel, Field, HttpUrl
from typing import Literal, List


class SearchRequest(BaseModel):
    """Input parameters for web search"""
    """
    request = SearchRequest(
        query="Latest AI agent frameworks",
        max_results=10,
        topic="general"
    )
    """
    query: str=Field(
        min_length=3,
        description="the query for search"
    )
    max_results: int=Field(
        default=5,
        ge=1,
        le=10,
        description="Maximum number of search results."
    )
    topic: Literal["general", "news", "finance", "ai"] = Field(
        default="general",
        description="Category of the search.",
    )

class SearchResult(BaseModel):
    """A result returned by the provider"""
    """
    result = SearchResult(
        title="Introduction to LangGraph",
        url="https://example.com/langgraph",
        content="LangGraph is a framework for building agents...",
        score=0.95
    )
    """
    title: str
    url: HttpUrl
    content: str
    score: float=Field(
        ge=0,
        le=1,
        description="score for relevance results"
    )
    raw_content: str | None = None

class SearchResponse(BaseModel):
    """The response containing all the results"""
    """
    response = SearchResponse(
        query="Latest AI agent frameworks",
        results=[
            result1,
            result2,
            result3
        ],
        response_time=1.25,
        request_id="req_123"
    )
    """
    query: str
    results: List[SearchResult]
    response_time: float | None = None
    request_id: str | None = None