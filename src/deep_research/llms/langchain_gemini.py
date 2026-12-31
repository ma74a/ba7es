"""StructuredLLM adapter for Gemini using LangChain's ChatGoogleGenerativeAI.

Responsibility:
    Provide a LangChain-backed Gemini implementation of the structured-output
    interface with deterministic decoding (temperature=0).
Inputs / Outputs:
    Initialized with api_key: str and model: str.
    generate_structured receives prompt: str and response_model;
    returns an instance validated via json_schema structured output.
Interactions:
    Uses langchain_google_genai.ChatGoogleGenerativeAI and raises
    LLMProviderError / LLMResponseError from deep_research.llms.base.
Out of scope:
    Does not call the Google GenAI SDK directly, read .env settings, expose
    LangChain runnable chains/callbacks, or handle free-form text responses.
"""

from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from deep_research.llms.base import (
    LLMProviderError,
    LLMResponseError,
)


class LangChainGeminiLLM:
    """Gemini structured-output adapter using LangChain."""

    def __init__(
        self,
        api_key: str,
        model: str,
    ):
        self._llm = ChatGoogleGenerativeAI(
            model=model,
            api_key=api_key,
            temperature=0,
        )

    def generate_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        """Generate and validate structured output."""

        try:
            structured_llm = self._llm.with_structured_output(
                response_model,
                method="json_schema",
            )

            result = structured_llm.invoke(prompt)

        except Exception as exc:
            raise LLMProviderError(
                f"Gemini generation failed: {exc}"
            ) from exc

        if not isinstance(result, response_model):
            raise LLMResponseError(
                "Gemini returned an unexpected response type."
            )

        return result
