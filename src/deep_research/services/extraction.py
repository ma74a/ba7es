"""Protocol defining the contract for webpage content extraction providers.

Responsibility:
    Declare the ContentExtractor structural interface so extraction callers
    do not depend on a specific vendor client.
Inputs / Outputs:
    extract receives an ExtractionRequest and is expected to return an
    ExtractionResponse.
Interactions:
    Uses typing.Protocol and extraction schemas; consumed by
    DeepSearchService and implemented by TavilyContentExtractor.
Out of scope:
    Does not implement HTTP requests, HTML/markdown parsing, URL deduplication,
    or error translation.
"""

from typing import Protocol

from deep_research.schemas.extraction import (
    ExtractionRequest,
    ExtractionResponse,
)


class ContentExtractor(Protocol):
    """Contract for webpage content extraction providers."""
    """Retrieve webpage content"""

    def extract(
        self,
        request: ExtractionRequest,
    ) -> ExtractionResponse:
        """Extract content from the requested webpages."""
        ...
