from typing import Protocol, TypeVar
from pydantic import BaseModel


T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base exception for LLM-related errors."""


class LLMProviderError(LLMError):
    """Raised when an LLM provider request fails."""


class LLMResponseError(LLMError):
    """Raised when an LLM response is invalid."""


class StructuredLLM(Protocol):
    """Contract for LLM providers supporting structured outputs."""

    def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
    ) -> T:
        """Generate and validate a structured LLM response."""
        ...
