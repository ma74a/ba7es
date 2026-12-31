"""Deep search service that deduplicates results and extracts top webpage contents.

Responsibility:
    Execute a search, deduplicate URLs keeping the highest-scoring hit, extract
    full content for up to max_sources_to_extract top sources, and merge
    extraction successes, failures, or missing results back into sources.
Inputs / Outputs:
    Receives a SearchRequest (configured with SearchProvider,
    ContentExtractor, and max_sources_to_extract >= 1); produces a
    SearchServiceResponse with strategy="deep" and ResearchSource
    items tagged with extraction_status.
Interactions:
    Depends on SearchProvider, ContentExtractor, SearchRequest,
    SearchResult, ExtractionRequest, ResearchSource, and
    SearchServiceResponse.
Out of scope:
    Does not chunk extracted text into evidence passages, run multiple queries,
    or swallow exceptions raised by the search/extraction providers.
"""

from deep_research.schemas.extraction import ExtractionRequest
from deep_research.schemas.search import SearchRequest, SearchResult
from deep_research.schemas.source import (
    ResearchSource,
    SearchServiceResponse
)
from deep_research.services.extraction import ContentExtractor
from deep_research.services.search import SearchProvider

class DeepSearchService:
    """Deep search and extracting content from webpages"""
    def __init__(
        self,
        search_provider: SearchProvider,
        content_extractor: ContentExtractor,
        max_sources_to_extract: int = 5
    ) -> None:
        if max_sources_to_extract < 1:
            raise ValueError("max_sources_to_extract must be at least 1")

        self._search_provider = search_provider
        self._content_extractor = content_extractor
        self._max_sources_to_extract = max_sources_to_extract

    def run(
        self,
        request: SearchRequest
    ) -> SearchServiceResponse:
        # 1- search
        search_response = self._search_provider.search(request=request)

        # 2- remove duplicates and sort
        unique_results = self._deduplicate(
            search_response.results
        )

        # 3. Select sources for extraction
        selected_results = unique_results[:self._max_sources_to_extract]

        sources = [
            ResearchSource(
                title=result.title,
                url=result.url,
                snippet=result.content,
                score=result.score,
                # favicon=result.favicon,
                extraction_status=(
                    "not_selected"
                    if result not in selected_results
                    else "not_requested"
                ),
            )
            for result in unique_results
        ]

        # 4. Extract selected sources
        if selected_results:
            extraction_response = self._content_extractor.extract(
                ExtractionRequest(
                    urls=[result.url for result in selected_results],
                    query=request.query,
                )
            )

            # 5. Merge extracted content into search results
            extracted_by_url = {
                str(page.url).rstrip("/"): page
                for page in extraction_response.results
            }

            failed_by_url = {
                str(item.url).rstrip("/"): item
                for item in extraction_response.failed_results
            }

            for source in sources:
                if source.extraction_status == "not_selected":
                    continue

                url = str(source.url).rstrip("/")

                if url in extracted_by_url:
                    source.content = extracted_by_url[url].raw_content
                    source.extraction_status = "success"

                elif url in failed_by_url:
                    source.extraction_status = "failed"
                    source.extraction_error = (
                        failed_by_url[url].error
                    )

                elif source.extraction_status == "not_requested":
                    # Selected for extraction, but not returned
                    # in either the successful or failed results.
                    source.extraction_status = "failed"
                    source.extraction_error = (
                        "No extraction result returned by provider."
                    )

        return SearchServiceResponse(
            query=request.query,
            strategy="deep",
            sources=sources,
        )

    @staticmethod
    def _deduplicate(
        results: list[SearchResult],
    ) -> list[SearchResult]:
        """Keep the highest-scoring result for each URL."""
        sorted_results = sorted(
            results,
            key=lambda result: result.score,
            reverse=True,
        )

        unique_results = []
        seen_urls = set()
        for result in sorted_results:
            normalized_url = str(result.url).rstrip("/")
            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)
            unique_results.append(result)

        return unique_results