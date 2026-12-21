
class SearchError(Exception):
    """Base exception for search-related errors."""


class SearchProviderError(SearchError):
    """Raised when a search provider fails."""


class ExtractionError(Exception):
    """Base exception for content extraction errors."""


class ExtractionProviderError(ExtractionError):
    """Raised when a content extraction provider fails."""
