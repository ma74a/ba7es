"""Protocol defining the contract for web search providers.

Responsibility:
    Declare the SearchProvider structural interface so search services stay
    decoupled from any concrete search backend.
Inputs / Outputs:
    search receives a SearchRequest and is expected to return a
    SearchResponse.
Interactions:
    Uses typing.Protocol and search schemas; consumed by
    QuickSearchService and DeepSearchService, and implemented by
    TavilySearchProvider.
Out of scope:
    Does not perform network queries, extract full page content, deduplicate
    URLs, or wrap provider errors.
"""

from typing import Protocol

from deep_research.schemas.search import SearchRequest, SearchResponse


class SearchProvider(Protocol):
    """Contract for web search providers."""
    """Find relevant webpages"""

    def search(self, request: SearchRequest) -> SearchResponse:
        """Search the web and return normalized results."""
        ...
