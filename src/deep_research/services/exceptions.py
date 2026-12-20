class SearchError(Exception):
    """Base exception for search-related errors."""


class SearchProviderError(SearchError):
    """Raised when a search provider fails."""