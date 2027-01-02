"""Workflow wiring and session streaming service for the ba7es FastAPI UI.

Responsibility:
    Lazily build the production LangGraph workflow, summarize node updates for
    the execution track, serialize workflow state into JSON-safe dictionaries,
    and provide both streaming event generators and accumulated run/resume
    helpers for the API layer.
Inputs / Outputs:
    stream_session yields typed event dicts ("step", "clarification",
    "complete"); run_research and resume_research return RunResponse models;
    serialize_state converts ResearchState values into public result keys.
Interactions:
    Uses get_settings, LangChainGeminiLLM, production agents/services,
    build_research_graph, InMemorySaver, LangGraph Command, and ui.schemas.
Out of scope:
    Does not expose HTTP routes, serve static files, persist checkpoints to
    disk, or format terminal/UI output.
"""

import threading
import traceback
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
from ui.schemas import RunResponse

NODE_DESCRIPTIONS = {
    "scoping_node": "Check whether the query needs clarification",
    "clarification_node": "Record the user's clarification answer",
    "planning_node": "Turn the research brief into a research plan",
    "research_execution": "Run quick/deep searches and content extraction",
    "evidence_processing": "Split collected sources into evidence passages",
    "evidence_analysis": "Analyze evidence into findings and conflicts",
    "research_synthesis": "Synthesize analyses into one answer",
    "report_writing": "Write and assemble the final cited report",
}

_GRAPH = None
_GRAPH_LOCK = threading.Lock()


def build_graph():
    """Create the production workflow graph once per server process."""
    global _GRAPH
    if _GRAPH is not None:
        return _GRAPH

    with _GRAPH_LOCK:
        if _GRAPH is not None:
            return _GRAPH

        settings = get_settings()
        llm = LangChainGeminiLLM(
            api_key=settings.gemini_api_key.get_secret_value(),
            model=settings.gemini_model,
        )

        tavily_api_key = settings.tavily_api_key.get_secret_value()
        search_provider = TavilySearchProvider(api_key=tavily_api_key)
        content_extractor = TavilyContentExtractor(api_key=tavily_api_key)

        evidence_analyzer = EvidenceAnalyzer(llm=llm)
        research_synthesizer = ResearchSynthesizer(llm=llm)
        report_writer = ReportWriter(llm=llm)

        _GRAPH = build_research_graph(
            scoping_agent=ScopingAgent(llm=llm),
            research_planner=ResearchPlanner(llm=llm),
            research_executor=ResearchExecutor(
                quick_search=QuickSearchService(
                    search_provider=search_provider
                ),
                deep_search=DeepSearchService(
                    search_provider=search_provider,
                    content_extractor=content_extractor,
                ),
            ),
            evidence_processor=EvidenceProcessor(),
            evidence_analysis_service=EvidenceAnalysisService(
                analyzer=evidence_analyzer
            ),
            research_synthesis_service=ResearchSynthesisService(
                synthesizer=research_synthesizer
            ),
            report_writer=report_writer,
            report_assembly_service=ReportAssemblyService(),
            checkpointer=InMemorySaver(),
        )
        return _GRAPH


def graph_ready() -> bool:
    """Return whether the workflow graph has been initialized."""
    return _GRAPH is not None


def summarize_update(node_name: str, update: dict) -> list[str]:
    """Turn one node update into concise human-readable lines."""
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

    elif node_name == "planning_node":
        plan = update.get("research_plan")
        if plan is not None:
            lines.append(f"Topic: {plan.research_topic}")
            lines.append(f"Questions planned: {len(plan.questions)}")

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
            lines.append(f"Findings: {len(synthesis.findings)}")
            lines.append(
                f"Unresolved conflicts: {len(synthesis.unresolved_conflicts)}"
            )

    elif node_name == "report_writing":
        report = update.get("research_report")
        if report is not None:
            lines.append(f"Title: {report.title}")
            lines.append(f"Sections: {len(report.sections)}")
            lines.append(f"References: {len(report.references)}")

    return lines


def serialize_state(state: dict) -> dict:
    """Convert workflow state Pydantic models into JSON-safe dictionaries."""
    mapping = {
        "plan": "research_plan",
        "execution": "research_execution",
        "evidence": "evidence_processing",
        "analysis": "research_analysis",
        "synthesis": "research_synthesis",
        "report": "research_report",
    }
    result = {}
    for public_key, state_key in mapping.items():
        value = state.get(state_key)
        if value is None:
            continue
        data = (
            value.model_dump(mode="json")
            if hasattr(value, "model_dump")
            else value
        )
        if public_key == "execution" and hasattr(value, "total_sources"):
            data["total_questions"] = value.total_questions
            data["total_sources"] = value.total_sources
        elif public_key == "evidence" and hasattr(value, "total_passages"):
            data["total_sources_processed"] = value.total_sources_processed
            data["total_passages"] = value.total_passages
        elif public_key == "analysis" and hasattr(value, "total_findings"):
            data["total_findings"] = value.total_findings
            data["total_conflicts"] = value.total_conflicts
        result[public_key] = data
    return result


def stream_session(graph, stream_input, config):
    """Yield stream events for one graph invocation until pause or completion."""
    interruption = None

    for chunk in graph.stream(
        stream_input,
        config=config,
        stream_mode="updates",
    ):
        if "__interrupt__" in chunk:
            interruption = chunk["__interrupt__"][0].value
            continue

        for node_name, update in chunk.items():
            partial = (
                serialize_state(update)
                if isinstance(update, dict)
                else {}
            )
            yield {
                "type": "step",
                "step": {
                    "node": node_name,
                    "description": NODE_DESCRIPTIONS.get(
                        node_name, "Execute workflow node"
                    ),
                    "lines": summarize_update(node_name, update),
                },
                "partial": partial,
            }

    if interruption is not None:
        yield {
            "type": "clarification",
            "clarification": interruption,
        }
        return

    state = graph.get_state(config).values
    yield {
        "type": "complete",
        "result": serialize_state(state),
    }


def _consume_session(graph, stream_input, config, thread_id: str) -> RunResponse:
    """Accumulate stream events into a single RunResponse."""
    track = []
    for event in stream_session(graph, stream_input, config):
        event_type = event["type"]
        if event_type == "step":
            track.append(event["step"])
        elif event_type == "clarification":
            return RunResponse(
                status="clarification",
                thread_id=thread_id,
                track=track,
                clarification=event["clarification"],
            )
        elif event_type == "complete":
            return RunResponse(
                status="complete",
                thread_id=thread_id,
                track=track,
                result=event["result"],
            )

    raise RuntimeError("Research workflow ended without a result.")


def run_research(query: str) -> RunResponse:
    """Start a new research session and return its response."""
    graph = build_graph()
    thread_id = str(uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    return _consume_session(
        graph,
        {"user_query": query},
        config,
        thread_id,
    )


def resume_research(thread_id: str, answer: str) -> RunResponse:
    """Resume a paused research session with a clarification answer."""
    graph = build_graph()
    config = {"configurable": {"thread_id": thread_id}}
    return _consume_session(
        graph,
        Command(resume=answer),
        config,
        thread_id,
    )


def format_error(exc: Exception) -> str:
    """Format an exception for JSON/NDJSON error events."""
    return f"{type(exc).__name__}: {exc}"


def log_exception() -> None:
    """Print the current exception traceback for server-side diagnostics."""
    traceback.print_exc()
