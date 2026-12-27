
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
