from deep_research.agents.scoping import ScopingAgent
from deep_research.llms.ollama import OllamaLLM


def main():
    llm = OllamaLLM(model="granite4:latest")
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
