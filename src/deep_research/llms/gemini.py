"""StructuredLLM adapter backed directly by the Google GenAI (Gemini) SDK.

Responsibility:
    Implement StructuredLLM using google.genai.Client with JSON schema
    constrained output and validate responses into Pydantic models.
Inputs / Outputs:
    Initialized with api_key: str and model: str.
    generate_structured receives prompt: str and response_model;
    returns a validated instance of response_model (using temperature=0.2).
Interactions:
    Uses google.genai / google.genai.types, pydantic, and raises
    LLMProviderError / LLMResponseError from deep_research.llms.base.
Out of scope:
    Does not load environment settings, manage retries/backoff, support
    streaming or multi-turn chat objects, or use LangChain wrappers.
"""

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
            # print("\n========== RAW GEMINI RESPONSE ==========")
            # print(response.model_dump_json(indent=2))
            # print("\n========== RESPONSE TEXT ==========")
            # print(response.text)
            # print("=========================================\n")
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
