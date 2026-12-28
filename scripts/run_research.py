from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from uuid import uuid4
import argparse

from deep_research.agents.scoping import ScopingAgent
from deep_research.agents.planner import ResearchPlanner
from deep_research.config import get_settings
from deep_research.llms.langchain_gemini import LangChainGeminiLLM
from deep_research.workflows.research_graph import build_research_graph


def display_research_plan(result: dict) -> None:
    """Display the generated research plan."""

    plan = result["research_plan"]

    print("\n" + "=" * 60)
    print("RESEARCH PLAN")
    print("=" * 60)

    print(f"\nTopic: {plan.research_topic}")

    for question in plan.questions:
        print(f"\n[{question.id}] {question.question}")
        print(f"Objective: {question.objective}")
        print(f"Strategy: {question.search_strategy}")

        print("Search queries:")
        for query in question.search_queries:
            print(f"  - {query}")

    print("\n" + "=" * 60)

def run_interactive_session(graph, user_query):
    """Run a research workflow with interactive clarification."""
    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    # start the workflow
    result = graph.invoke({"user_query": user_query}, config=config)

    # Continue whenever the graph requests clarification.
    while result.get("__interrupt__"):
        interrupt_data = result["__interrupt__"][0].value

        print("\nClarification required:")
        print(interrupt_data["question"])

        if interrupt_data.get("verification"):
            print(f"Reason: {interrupt_data['verification']}")

        answer = input("\nYour answer: ").strip()

        while not answer:
            print("Please provide a non-empty answer.")
            answer = input("Your answer: ").strip()

        # Resume the same graph execution.
        result = graph.invoke(
            Command(resume=answer),
            config=config,
        )

    return result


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

    user_query = args.query or input("What would you like to research? "
    )

    if not user_query.strip():
        raise SystemExit("Research query cannot be empty.")

    settings = get_settings()

    llm = LangChainGeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
    )

    scoping_agent = ScopingAgent(llm=llm)
    research_planner = ResearchPlanner(llm=llm)

    checkpointer = InMemorySaver()
    graph = build_research_graph(
        scoping_agent=scoping_agent,
        research_planner=research_planner,
        checkpointer=checkpointer,
    )

    result = run_interactive_session(
        graph=graph,
        user_query=user_query,
    )

    if result.get("research_plan"):
        display_research_plan(result)
    else:
        print("\nThe research workflow finished without a plan.")


if __name__ == "__main__":
    main()