from typing import TypeVar

import ollama
from pydantic import BaseModel, ValidationError

from deep_research.llms.base import (
    LLMProviderError,
    LLMResponseError,
)

T = TypeVar("T", bound=BaseModel)


class OllamaLLM:
    """Ollama implementation of the StructuredLLM interface."""

    def __init__(
        self,
        model: str = "granite4:latest",
        host: str | None = None,
    ) -> None:
        self.client = ollama.Client(host=host)
        self.model = model

    def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
    ) -> T:
        """Generate a structured response using Ollama."""

        try:
            response = self.client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                format=response_model.model_json_schema(),
                options={"temperature": 0.2},
            )
        except Exception as exc:
            raise LLMProviderError(
                "Failed to generate a response using Ollama."
            ) from exc

        content = response.message.content
        if not content:
            raise LLMResponseError(
                "Ollama returned an empty response."
            )

        try:
            return response_model.model_validate_json(content)
        except (ValidationError, ValueError) as exc:
            raise LLMResponseError(
                "Ollama returned an invalid response."
            ) from exc
