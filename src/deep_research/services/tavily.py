"""SearchProvider adapter backed by the Tavily Search API.

Responsibility:
    Execute web searches through TavilyClient without raw content, validate
    responses into SearchResponse, and wrap client errors in
    SearchProviderError.
Inputs / Outputs:
    Initialized with api_key: str. search receives a SearchRequest;
    produces a validated SearchResponse.
Interactions:
    Uses tavily.TavilyClient, SearchRequest, SearchResponse, and
    SearchProviderError (note: SearchResult is imported but unused).
Out of scope:
    Does not fetch full webpage content (include_raw_content=False),
    deduplicate results, load .env settings, or handle retries.
"""

from tavily import TavilyClient

from deep_research.schemas.search import (
    SearchRequest,
    SearchResult,
    SearchResponse
)
from deep_research.services.exceptions import SearchProviderError


class TavilySearchProvider:
    """Tavily Implementation of SearchProvider Interface"""
    def __init__(self, api_key: str) -> None:
        self._client = TavilyClient(api_key=api_key)

    def search(self, request: SearchRequest) -> SearchResponse:
        """Execute a search and normalize the Tavily response."""
        try:
            response = self._client.search(
                query=request.query,
                max_results=request.max_results,
                topic=request.topic,
                include_raw_content=False
            )
            return SearchResponse.model_validate(response)
        except Exception as exc:
            raise SearchProviderError(
                f"Tavily search failed: {exc}"
            ) from exc