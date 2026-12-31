"""Quick search service returning snippet-only sources without webpage extraction.

Responsibility:
    Execute a lightweight search pass and convert provider results directly
    into ResearchSource objects without requesting full webpage content.
Inputs / Outputs:
    Receives a SearchRequest; produces a SearchServiceResponse with
    strategy="quick" and sources marked
    extraction_status="not_requested" (content=None).
Interactions:
    Depends on SearchProvider, SearchRequest, ResearchSource, and
    SearchServiceResponse; called by ResearchExecutor.
Out of scope:
    Does not invoke a ContentExtractor, deduplicate URLs, sort results, or
    chunk snippets into passages.
"""

from deep_research.schemas.search import SearchRequest
from deep_research.schemas.source import (
    ResearchSource,
    SearchServiceResponse
)
from deep_research.services.search import SearchProvider


class QuickSearchService:
    """Fast search without extraction all content"""
    def __init__(self, search_provider: SearchProvider) -> None:
        self._search_provider = search_provider

    def run(
        self,
        request: SearchRequest
    ) -> SearchServiceResponse:
        response = self._search_provider.search(request=request)

        sources = [
            ResearchSource(
                title=result.title,
                url=result.url,
                snippet=result.content,
                score=result.score,
                # favicon=result.favicon,
                extraction_status="not_requested",
            )
            for result in response.results
        ]

        return SearchServiceResponse(
            query=request.query,
            strategy="quick",
            sources=sources
        )
        