from deep_research.agents.planner import ResearchPlanner
from deep_research.config import get_settings
from deep_research.llms.gemini import GeminiLLM


def main():
    settings = get_settings()

    llm = GeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
    )

    planner = ResearchPlanner(llm=llm)

    research_brief = """
    Investigate modern RAG (Retrieval-Augmented Generation) architectures,
    focusing on hybrid retrieval (BM25 + dense vectors), reranking methods,
    and evaluation techniques/benchmarks used to measure retrieval and
    generation quality. Highlight recent advances, trade-offs, and practical
    recommendations, prioritizing authoritative sources and primary research.
    """

    plan = planner.run(research_brief)

    print(f"\nResearch topic: {plan.research_topic}")
    print(f"Total questions: {len(plan.questions)}")

    for question in plan.questions:
        print(f"\n[{question.id}] ({question.search_strategy}) {question.question}")
        print(f"Objective: {question.objective}")
        print("Search queries:")
        for query in question.search_queries:
            print(f"  - {query}")


if __name__ == "__main__":
    main()
