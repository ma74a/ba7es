from typing import TypeVar
from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from deep_research.llms.base import (
    StructuredLLM,
    LLMProviderError,
    LLMResponseError,
)

T = TypeVar("T", bound=BaseModel)


class GeminiLLM:
    """Gemini implementation of the StructuredLLM interface."""

    def __init__(self, api_key: str, model: str) -> None:
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
    ) -> T:
        """Generate a structured response using Gemini."""

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_model,
                    temperature=0.2,
                ),
            )
        except Exception as exc:
            raise LLMProviderError(
                "Failed to generate a response using Gemini."
            ) from exc

        if not response.text:
            raise LLMResponseError(
                "Gemini returned an empty response."
            )

        try:
            return response_model.model_validate_json(response.text)
        except (ValidationError, ValueError) as exc:
            raise LLMResponseError(
                "Gemini returned an invalid response."
            ) from exc
