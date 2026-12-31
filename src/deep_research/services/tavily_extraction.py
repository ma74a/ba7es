"""ContentExtractor adapter backed by the Tavily Extract API.

Responsibility:
    Call Tavily's extraction endpoint requesting markdown output, forward
    optional query/chunk settings together, validate the response, and normalize
    SDK errors into ExtractionProviderError.
Inputs / Outputs:
    Initialized with api_key: str. extract receives an
    ExtractionRequest; produces a validated ExtractionResponse with
    succeeded pages and failed URLs.
Interactions:
    Uses tavily.TavilyClient, ExtractionRequest,
    ExtractionResponse, and ExtractionProviderError.
Out of scope:
    Does not perform web search, select/limit which URLs to extract, load
    credentials from .env, or implement retries.
"""

from tavily import TavilyClient

from deep_research.schemas.extraction import (
    ExtractionRequest,
    ExtractionResponse
)
from deep_research.services.exceptions import ExtractionProviderError


class TavilyContentExtractor:
    """Tavily content extractor using ContentExtractor interface"""
    def __init__(self, api_key: str) -> None:
        self._client = TavilyClient(api_key=api_key)

    def extract(self, request: ExtractionRequest) -> ExtractionResponse:
        """Extract and normalize webpage content."""
        try:
            kwargs = {
                "urls": [str(url) for url in request.urls],
                "extract_depth": request.extract_depth,
                "format": "markdown"
            }
            # tavily use query and chunks_per_source togther
            # using them we can get relevant resources
            if request.query is not None:
                kwargs["query"] = request.query
                kwargs["chunks_per_source"] = request.chunks_per_source

            response = self._client.extract(**kwargs)

            return ExtractionResponse.model_validate(response)

        except Exception as exc:
            raise ExtractionProviderError(
                f"Tavily extraction failed {exc}"
            ) from exc
                