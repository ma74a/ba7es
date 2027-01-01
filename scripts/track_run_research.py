"""Tracked runner for the full deep research workflow.

Responsibility:
    Run the same LangGraph research workflow as ``scripts/run_research.py``
    while streaming each completed node as a numbered, human-readable step so
    progress can be followed live from CLI input through report writing.
Inputs / Outputs:
    Receives a research topic via positional CLI argument or stdin (plus
    interactive clarification answers); prints an execution track as the graph
    runs, then reuses run_research.py's formatted display functions for the
    final plan, execution, evidence-processing, research-analysis,
    research-synthesis, and research-report output.
Interactions:
    Mirrors the dependency wiring in run_research.py and imports its display
    helpers; consumes updates from ``graph.stream(..., stream_mode="updates")``
    and resumes clarification pauses with ``Command(resume=...)``.
Out of scope:
    Does not modify run_research.py, persist the track to disk, or add any new
    workflow nodes beyond those already in build_research_graph().
"""

import argparse
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from deep_research.agents.evidence_analyzer import EvidenceAnalyzer
from deep_research.agents.planner import ResearchPlanner
from deep_research.agents.report_writer import ReportWriter
from deep_research.agents.research_synthesizer import ResearchSynthesizer
from deep_research.agents.scoping import ScopingAgent
from deep_research.config import get_settings
from deep_research.llms.langchain_gemini import LangChainGeminiLLM
from deep_research.services.deep_search import DeepSearchService
from deep_research.services.evidence_analysis import EvidenceAnalysisService
from deep_research.services.evidence_processor import EvidenceProcessor
from deep_research.services.quick_search import QuickSearchService
from deep_research.services.report_assembly import ReportAssemblyService
from deep_research.services.research_executor import ResearchExecutor
from deep_research.services.research_synthesis import ResearchSynthesisService
from deep_research.services.tavily import TavilySearchProvider
from deep_research.services.tavily_extraction import TavilyContentExtractor
from deep_research.workflows.research_graph import build_research_graph

try:
    from run_research import (
        display_evidence_processing,
        display_research_analysis,
        display_research_execution,
        display_research_plan,
        display_research_report,
        display_research_synthesis,
    )
except ImportError:
    from scripts.run_research import (
        display_evidence_processing,
        display_research_analysis,
        display_research_execution,
        display_research_plan,
        display_research_report,
        display_research_synthesis,
    )

NODE_TRACK_DESCRIPTIONS = {
    "scoping_node": "Check whether the query needs clarification",
    "clarification_node": "Record the user's clarification answer",
    "planning_node": "Turn the research brief into a research plan",
    "research_execution": "Run quick/deep searches and content extraction",
    "evidence_processing": "Split collected sources into evidence passages",
    "evidence_analysis": "Analyze evidence into findings and conflicts",
    "research_synthesis": "Synthesize analyses into one answer",
    "report_writing": "Write and assemble the final cited research report",
}


def summarize_track_update(node_name: str, update: dict) -> list[str]:
    """Build concise, human-readable lines describing one node update."""
    if not isinstance(update, dict):
        return []

    lines: list[str] = []

    if node_name == "scoping_node":
        if update.get("clarification_question"):
            lines.append(
                f"Clarification needed: {update['clarification_question']}"
            )
        elif update.get("research_brief"):
            lines.append("Scope is clear; research brief generated.")
        if update.get("verification"):
            lines.append(f"Verification: {update['verification']}")

    elif node_name == "clarification_node":
        history = update.get("clarification_history") or []
        if history:
            last = history[-1]
            lines.append(f"Recorded answer for: {last['question']}")
            lines.append(f"Answer: {last['answer']}")

    elif node_name == "planning_node":
        plan = update.get("research_plan")
        if plan is not None:
            lines.append(f"Topic: {plan.research_topic}")
            lines.append(f"Questions planned: {len(plan.questions)}")
            for question in plan.questions:
                lines.append(
                    f"  - [{question.id}] ({question.search_strategy}) "
                    f"{question.question}"
                )

    elif node_name == "research_execution":
        execution = update.get("research_execution")
        if execution is not None:
            lines.append(f"Questions executed: {execution.total_questions}")
            lines.append(f"Sources gathered: {execution.total_sources}")

    elif node_name == "evidence_processing":
        evidence = update.get("evidence_processing")
        if evidence is not None:
            lines.append(
                f"Sources processed: {evidence.total_sources_processed}"
            )
            lines.append(f"Passages collected: {evidence.total_passages}")

    elif node_name == "evidence_analysis":
        analysis = update.get("research_analysis")
        if analysis is not None:
            lines.append(
                f"Questions analyzed: {len(analysis.question_analyses)}"
            )
            lines.append(f"Findings: {analysis.total_findings}")
            lines.append(f"Conflicts: {analysis.total_conflicts}")

    elif node_name == "research_synthesis":
        synthesis = update.get("research_synthesis")
        if synthesis is not None:
            lines.append(f"Topic: {synthesis.research_topic}")
            lines.append(f"Findings: {len(synthesis.findings)}")
            lines.append(
                "Unresolved conflicts: "
                f"{len(synthesis.unresolved_conflicts)}"
            )
            lines.append(f"Evidence gaps: {len(synthesis.evidence_gaps)}")
            lines.append(f"Limitations: {len(synthesis.limitations)}")

    elif node_name == "report_writing":
        report = update.get("research_report")
        if report is not None:
            lines.append(f"Title: {report.title}")
            lines.append(f"Sections: {len(report.sections)}")
            lines.append(f"References: {len(report.references)}")
            lines.append(f"Limitations: {len(report.limitations)}")

    return lines


def print_track_chunk(chunk: dict, step: int) -> int:
    """Print one streamed graph update and return the updated step count."""
    if "__interrupt__" in chunk:
        interrupt_data = chunk["__interrupt__"][0].value
        print("\n" + "-" * 60)
        print("[TRACK] Workflow paused for clarification")
        print(f"Question: {interrupt_data.get('question')}")
        if interrupt_data.get("verification"):
            print(f"Reason: {interrupt_data['verification']}")
        print("-" * 60)
        return step

    for node_name, update in chunk.items():
        step += 1
        description = NODE_TRACK_DESCRIPTIONS.get(
            node_name, "Execute workflow node"
        )
        print("\n" + "-" * 60)
        print(f"[TRACK] Step {step}: {node_name} — {description}")
        for line in summarize_track_update(node_name, update):
            print(f"  {line}")
        print("-" * 60)

    return step


def stream_until_pause(graph, stream_input, config: dict, step: int):
    """Stream graph updates until completion or a clarification interrupt."""
    interruption = None
    for chunk in graph.stream(
        stream_input,
        config=config,
        stream_mode="updates",
    ):
        step = print_track_chunk(chunk, step)
        if "__interrupt__" in chunk:
            interruption = chunk["__interrupt__"][0].value

    return interruption, step


def run_tracked_session(graph, user_query):
    """Run the workflow with interactive clarification and live step tracking."""
    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    print("\n" + "=" * 60)
    print("EXECUTION TRACK")
    print("=" * 60)

    step = 0
    interruption, step = stream_until_pause(
        graph,
        {"user_query": user_query},
        config,
        step,
    )

    while interruption is not None:
        print("\nClarification required:")
        print(interruption["question"])

        if interruption.get("verification"):
            print(f"Reason: {interruption['verification']}")

        answer = input("\nYour answer: ").strip()

        while not answer:
            print("Please provide a non-empty answer.")
            answer = input("Your answer: ").strip()

        interruption, step = stream_until_pause(
            graph,
            Command(resume=answer),
            config,
            step,
        )

    final_state = graph.get_state(config)
    return dict(final_state.values)


def main():
    parser = argparse.ArgumentParser(
        description="Run and track the Deep Research workflow step by step."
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

    settings = get_settings()

    llm = LangChainGeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
    )

    scoping_agent = ScopingAgent(llm=llm)
    research_planner = ResearchPlanner(llm=llm)

    tavily_api_key = settings.tavily_api_key.get_secret_value()
    search_provider = TavilySearchProvider(api_key=tavily_api_key)
    content_extractor = TavilyContentExtractor(api_key=tavily_api_key)

    quick_search = QuickSearchService(search_provider=search_provider)
    deep_search = DeepSearchService(
        search_provider=search_provider,
        content_extractor=content_extractor,
    )
    research_executor = ResearchExecutor(
        quick_search=quick_search,
        deep_search=deep_search,
    )
    evidence_processor = EvidenceProcessor()
    evidence_analyzer = EvidenceAnalyzer(llm=llm)
    evidence_analysis_service = EvidenceAnalysisService(
        analyzer=evidence_analyzer
    )
    research_synthesizer = ResearchSynthesizer(llm=llm)
    research_synthesis_service = ResearchSynthesisService(
        synthesizer=research_synthesizer
    )
    report_writer = ReportWriter(llm=llm)
    report_assembly_service = ReportAssemblyService()

    checkpointer = InMemorySaver()
    graph = build_research_graph(
        scoping_agent=scoping_agent,
        research_planner=research_planner,
        research_executor=research_executor,
        evidence_processor=evidence_processor,
        evidence_analysis_service=evidence_analysis_service,
        research_synthesis_service=research_synthesis_service,
        report_writer=report_writer,
        report_assembly_service=report_assembly_service,
        checkpointer=checkpointer,
    )

    result = run_tracked_session(
        graph=graph,
        user_query=user_query,
    )

    if result.get("research_plan"):
        display_research_plan(result)
        display_research_execution(result)
        display_evidence_processing(result)
        display_research_analysis(result)
        display_research_synthesis(result)
        display_research_report(result)
    else:
        print("\nThe research workflow finished without a plan.")


if __name__ == "__main__":
    main()
