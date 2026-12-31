"""Protocol and base exception hierarchy for structured-output LLM providers.

Responsibility:
    Define the shared StructuredLLM contract and standard exception types
    (LLMError, LLMProviderError, LLMResponseError) so agents remain
    decoupled from specific LLM SDKs.
Inputs / Outputs:
    generate_structured receives a prompt: str and a Pydantic
    response_model: type[T]; returns a validated instance of T.
Interactions:
    Uses typing.Protocol and pydantic.BaseModel; imported by all LLM
    adapters and type-hinted by agents.
Out of scope:
    Does not implement API calls, streaming, tool calling, retries, or
    unstructured plain-text generation.
"""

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
