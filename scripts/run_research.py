import argparse

from deep_research.agents.scoping import ScopingAgent
from deep_research.agents.planner import ResearchPlanner
from deep_research.config import get_settings
from deep_research.llms.langchain_gemini import LangChainGeminiLLM
from deep_research.workflows.research_graph import build_research_graph


def main():
    parser = argparse.ArgumentParser(
        description="Run the Deep Research workflow."
    )
    parser.add_argument(
        "query",
        nargs="?",
        help="Research topic or question.",
    )
    args = parser.parse_args()

    user_query = args.query or input("What would you like to research? ")

    if not user_query.strip():
        raise SystemExit("Research query cannot be empty.")

    # 1- get config
    settings = get_settings()

    # 2- llm
    llm = LangChainGeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model
    )

    # 3- agents
    scoping_agent = ScopingAgent(llm=llm)
    planner_agent = ResearchPlanner(llm=llm)

    # 4- build langgraph workflow
    workflow = build_research_graph(
        scoping_agent=scoping_agent,
        research_planner=planner_agent
    )

    # 5- excute workflow
    result = workflow.invoke({
        "user_query": user_query
    })

    # print(result)
    # 6. Display the result
    print("\n" + "=" * 60)
    print("DEEP RESEARCH WORKFLOW")
    print("=" * 60)

    if result.get("clarification_question"):
        print("\nClarification required:")
        print(result["clarification_question"])

        verification = result.get("verification")
        if verification:
            print(f"\nReason: {verification}")

    elif result.get("research_plan"):
        print("\nResearch Topic:")
        print(result["research_plan"].research_topic)

        print("\nResearch Questions:")

        for question in result["research_plan"].questions:
            print(f"\n[{question.id}] {question.question}")
            print(f"Objective: {question.objective}")
            print(f"Strategy: {question.search_strategy}")

            print("Search Queries:")
            for query in question.search_queries:
                print(f"  - {query}")

    print("\n" + "=" * 60)




if __name__ == "__main__":
    main()