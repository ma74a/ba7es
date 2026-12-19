from deep_research.config import get_settings
from deep_research.llms.gemini import GeminiLLM
from deep_research.agents.scoping import ScopingAgent


def main():
    settings = get_settings()

    llm = GeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
    )

    agent = ScopingAgent(llm=llm)

    conversation = """
    User: I want to research modern RAG architectures.
    I am particularly interested in hybrid retrieval,
    reranking, and evaluation techniques.
    """

    result = agent.run(conversation)

    if result.clarification.need_clarification:
        print("\nClarification required:")
        print(result.clarification.question)

    else:
        print("\nVerification:")
        print(result.clarification.verification)

        print("\nResearch brief:")
        print(result.research_brief.research_brief)


if __name__ == "__main__":
    main()