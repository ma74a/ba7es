"""StructuredLLM adapter for local Ollama models using LangChain's ChatOllama.

Responsibility:
    Provide a local Ollama implementation of StructuredLLM with strict
    checks on raw content, parsing errors, and output model type.
Inputs / Outputs:
    Initialized with model (default "granite4:latest") and optional
    host (mapped to base_url). generate_structured receives
    prompt: str and response_model; returns a validated T instance
    using temperature=0.2 and include_raw=True.
Interactions:
    Uses langchain_ollama.ChatOllama and raises LLMProviderError /
    LLMResponseError from deep_research.llms.base.
Out of scope:
    Does not start or manage the Ollama daemon, pull models, read config from
    .env, or handle unstructured text/streaming calls.
"""

from typing import TypeVar

from langchain_ollama import ChatOllama
from pydantic import BaseModel

from deep_research.llms.base import (
    LLMProviderError,
    LLMResponseError,
)

T = TypeVar("T", bound=BaseModel)


class OllamaLLM:
    """Ollama implementation of the StructuredLLM interface using LangChain."""

    def __init__(
        self,
        model: str = "granite4:latest",
        host: str | None = None,
    ) -> None:
        self.model = model
        self.client = ChatOllama(
            model=model,
            base_url=host,
            temperature=0.2,
        )

    def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
    ) -> T:
        """Generate a structured response using LangChain's ChatOllama."""

        try:
            structured_llm = self.client.with_structured_output(
                response_model,
                method="json_schema",
                include_raw=True,
            )
            response = structured_llm.invoke(prompt)
        except Exception as exc:
            raise LLMProviderError(
                "Failed to generate a response using Ollama."
            ) from exc

        raw = response.get("raw")
        if raw is None or not raw.content:
            raise LLMResponseError(
                "Ollama returned an empty response."
            )

        parsing_error = response.get("parsing_error")
        parsed = response.get("parsed")
        if parsing_error is not None:
            raise LLMResponseError(
                "Ollama returned an invalid response."
            ) from parsing_error

        if not isinstance(parsed, response_model):
            raise LLMResponseError(
                "Ollama returned an invalid response."
            )

        return parsed
