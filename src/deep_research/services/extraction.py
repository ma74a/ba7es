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
