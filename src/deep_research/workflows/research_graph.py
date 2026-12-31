"""LangGraph state graph builder for the interactive deep research pipeline.

Responsibility:
    Assemble and compile the stateful research workflow coordinating scoping,
    interrupt-driven clarification loops, planning, search execution, and
    evidence processing.
Inputs / Outputs:
    build_research_graph receives scoping_agent, research_planner,
    research_executor, evidence_processor, and optional checkpointer;
    returns a compiled LangGraph runnable accepting ResearchState dicts
    (or Command(resume=...)) and returning updated state or __interrupt__.
Interactions:
    Uses langgraph.graph.StateGraph / interrupt, ResearchState,
    ClarificationMessage, ScopingAgent, ResearchPlanner,
    ResearchExecutor, and EvidenceProcessor.
Out of scope:
    Does not handle terminal/UI I/O, configure LLM or Tavily clients, persist
    checkpoints itself, or include an evidence-analysis/reporting node.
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


def build_research_graph(
    scoping_agent: ScopingAgent,
    research_planner: ResearchPlanner,
    research_executor: ResearchExecutor,
    evidence_processor: EvidenceProcessor,
    evidence_analysis_service: EvidenceAnalysisService,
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
    graph.add_edge("evidence_analysis", END)

    return graph.compile(checkpointer=checkpointer)