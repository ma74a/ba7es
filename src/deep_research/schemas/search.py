from pydantic import BaseModel, Field, HttpUrl
from typing import Literal, List


class SearchRequest(BaseModel):
    """Input parameters for web search"""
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
    query: str
    results: List[SearchResult]
    response_time: float | None = None
    request_id: str | None = None