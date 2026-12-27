from langgraph.graph import StateGraph, START, END
from typing import Dict

from deep_research.agents.scoping import ScopingAgent
from deep_research.agents.planner import ResearchPlanner
from deep_research.workflows.state import ResearchState


def build_research_graph(
    scoping_agent: ScopingAgent,
    research_planner: ResearchPlanner
):
    """Build the initial research planning workflow."""
    def scoping_node(state: ResearchState) -> Dict:
        """Analyze the user query and determine its scope."""
        result = scoping_agent.run(messages=state["user_query"])

        if result.clarification.need_clarification:
            return {
                "clarification_question": result.clarification.question,
                "verification": result.clarification.verification
            }
        return {
            "research_brief": result.research_brief.research_brief
        }

    def planning_node(state: ResearchState) -> Dict:
        """Generate a research plan from the research brief."""
        research_plan = research_planner.run(
            research_brief=state["research_brief"]
        )
        return {"research_plan": research_plan}


    def route_after_scoping(state: ResearchState) -> str:
        """Choose the next node based on the scoping result."""
        if state.get("clarification_question"):
            return "clarification"

        return "planning"

    graph = StateGraph(ResearchState)

    graph.add_node("scoping_node", scoping_node)
    graph.add_node("planning_node", planning_node)

    graph.add_edge(START, "scoping_node")
    graph.add_conditional_edges(
        source="scoping_node",
        path=route_after_scoping,
        path_map={
            "clarification": END,
            "planning":"planning_node"
        }
    )
    graph.add_edge("planning_node", END)

    return graph.compile()