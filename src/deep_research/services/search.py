from typing import Protocol

from deep_research.schemas.search import SearchRequest, SearchResponse


class SearchProvider(Protocol):
    """Contract for web search providers."""
    """Find relevant webpages"""

    def search(self, request: SearchRequest) -> SearchResponse:
        """Search the web and return normalized results."""
        ...
