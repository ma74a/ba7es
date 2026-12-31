"""Exception hierarchy for web search and content extraction service failures.

Responsibility:
    Provide domain-specific exception classes (SearchError,
    SearchProviderError, ExtractionError, ExtractionProviderError)
    that decouple callers from vendor SDK exception types.
Inputs / Outputs:
    No runtime data transformation; instantiated with error messages (and
    chained via from exc) when raised by provider adapters.
Interactions:
    Raised by TavilySearchProvider and TavilyContentExtractor; asserted
    in Tavily unit tests.
Out of scope:
    Does not handle LLM errors (defined in deep_research.llms.base), error
    logging, or retry policies.
"""

class SearchError(Exception):
    """Base exception for search-related errors."""


class SearchProviderError(SearchError):
    """Raised when a search provider fails."""


class ExtractionError(Exception):
    """Base exception for content extraction errors."""


class ExtractionProviderError(ExtractionError):
    """Raised when a content extraction provider fails."""
