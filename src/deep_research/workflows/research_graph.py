"""LangGraph state graph builder for the interactive deep research pipeline.

Responsibility:
    Assemble and compile the stateful research workflow coordinating scoping,
    interrupt-driven clarification loops, planning, search execution, evidence
    processing, evidence analysis, research synthesis, and final report
    writing/assembly.
Inputs / Outputs:
    build_research_graph receives scoping_agent, research_planner,
    research_executor, evidence_processor, evidence_analysis_service,
    research_synthesis_service, report_writer, report_assembly_service, and
    optional checkpointer; returns a compiled LangGraph runnable accepting
    ResearchState dicts (or Command(resume=...)) and returning updated state
    or __interrupt__.
Interactions:
    Uses langgraph.graph.StateGraph / interrupt, ResearchState,
    ClarificationMessage, ScopingAgent, ResearchPlanner, ResearchExecutor,
    EvidenceProcessor, EvidenceAnalysisService, ResearchSynthesisService,
    ReportWriter, and ReportAssemblyService.
Out of scope:
    Does not handle terminal/UI I/O, configure LLM or Tavily clients, persist
    checkpoints itself, or render the report to markdown/HTML.
"""

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from typing import Dict

from deep_research.agents.scoping import ScopingAgent
from deep_research.agents.planner import ResearchPlanner
from deep_research.workflows.state import ResearchState, ClarificationMessage
from deep_research.services.research_executor import ResearchExecutor
from deep_research.services.evidence_processor import EvidenceProcessor
from deep_research.services.evidence_analysis import EvidenceAnalysisService
from deep_research.services.research_synthesis import ResearchSynthesisService
from deep_research.agents.report_writer import ReportWriter
from deep_research.services.report_assembly import ReportAssemblyService


def build_research_graph(
    scoping_agent: ScopingAgent,
    research_planner: ResearchPlanner,
    research_executor: ResearchExecutor,
    evidence_processor: EvidenceProcessor,
    evidence_analysis_service: EvidenceAnalysisService,
    research_synthesis_service: ResearchSynthesisService,
    report_writer: ReportWriter,
    report_assembly_service: ReportAssemblyService,
    checkpointer=None
):
    """Build the interactive research workflow."""
    def build_scoping_message(state: ResearchState) -> str:
        """Build the conversation context for the scoping agent."""
        messages = [f"User: {state['user_query']}"]
        for item in state.get("clarification_history", []):
            messages.append(f"Assistant: {item['question']}")
            messages.append(f"User: {item['answer']}")

        return "\n\n".join(messages)

    def scoping_node(state: ResearchState) -> Dict:
        """Analyze the user query and determine its scope."""
        messages = build_scoping_message(state=state)

        result = scoping_agent.run(messages=messages)
        print("result in scoping agent node: \n")
        print(result)
        print(50*"#")

        if result.clarification.need_clarification:
            return {
                "clarification_question": result.clarification.question,
                "verification": result.clarification.verification
            }
        return {
            "research_brief": result.research_brief.research_brief,
            "clarification_question": None,
            "verification": result.clarification.verification,
        }

    def clarification_node(state: ResearchState) -> Dict:
        """Pause execution and collect the user's clarification."""
        answer = interrupt({
            "question": state["clarification_question"],
            "verification": state.get("verification"),
            "instruction": "Please provide your clarification.",
        })
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Clarification answer cannot be empty.")

        history: list[ClarificationMessage] = list(
            state.get("clarification_history", [])
        )

        history.append({
            "question": state["clarification_question"],
            "answer": answer.strip(),
        })

        return {
            "clarification_history": history,
            "clarification_question": None,
        }

    def planning_node(state: ResearchState) -> Dict:
        """Generate a research plan from the research brief."""
        research_plan = research_planner.run(
            research_brief=state["research_brief"]
        )
        return {"research_plan": research_plan}


    def research_execution_node(state: ResearchState) -> dict:
        research_execution = research_executor.run(
            state["research_plan"]
        )

        return {"research_execution": research_execution}

    def evidence_processing_node(state: ResearchState) -> dict:
        evidence = evidence_processor.process(
            state["research_execution"]
        )

        return {"evidence_processing": evidence}

    
    def evidence_analysis_node(
        state: ResearchState,
        evidence_analysis_service: EvidenceAnalysisService,
    ) -> dict:
        """Analyze processed evidence and store the aggregated result."""

        evidence = state["evidence_processing"]

        analysis = evidence_analysis_service.analyze(evidence)

        return {"research_analysis": analysis}


    def research_synthesis_node(
        state: ResearchState,
        research_synthesis_service: ResearchSynthesisService,
    ) -> dict:
        plan = state["research_plan"]
        analysis = state["research_analysis"]

        synthesis = research_synthesis_service.synthesize(
            plan=plan,
            analysis=analysis,
        )

        return {"research_synthesis": synthesis}


    def report_writing_node(
        state: ResearchState,
        report_writer: ReportWriter,
        report_assembly_service: ReportAssemblyService,
    ) -> dict:
        synthesis = state["research_synthesis"]
        evidence = state["evidence_processing"]

        draft = report_writer.write(
            synthesis=synthesis,
            evidence=evidence,
        )

        report = report_assembly_service.assemble(
            draft=draft,
            evidence=evidence,
        )

        return {"research_report": report}



    def route_after_scoping(state: ResearchState) -> str:
        """Choose the next node based on the scoping result."""
        if state.get("clarification_question"):
            return "clarification"

        return "planning"

    graph = StateGraph(ResearchState)

    graph.add_node("scoping_node", scoping_node)
    graph.add_node("clarification_node", clarification_node)
    graph.add_node("planning_node", planning_node)
    graph.add_node("evidence_processing", evidence_processing_node)
    graph.add_node(
        "research_execution",
        research_execution_node,
    )
    graph.add_node(
        "evidence_analysis",
        lambda state: evidence_analysis_node(
            state,
            evidence_analysis_service,
        ),
    )
    graph.add_node(
        "research_synthesis",
        lambda state: research_synthesis_node(
            state,
            research_synthesis_service,
        ),
    )
    graph.add_node(
        "report_writing",
        lambda state: report_writing_node(
            state,
            report_writer,
            report_assembly_service,
        ),
    )

    graph.add_edge(START, "scoping_node")
    graph.add_conditional_edges(
        source="scoping_node",
        path=route_after_scoping,
        path_map={
            "clarification": "clarification_node",
            "planning":"planning_node"
        }
    )
    graph.add_edge("clarification_node", "scoping_node")
    graph.add_edge("planning_node", "research_execution")
    graph.add_edge("research_execution", "evidence_processing")
    graph.add_edge("evidence_processing", "evidence_analysis")
    graph.add_edge("evidence_analysis", "research_synthesis")
    graph.add_edge("research_synthesis", "report_writing")
    graph.add_edge("report_writing", END)

    return graph.compile(checkpointer=checkpointer)