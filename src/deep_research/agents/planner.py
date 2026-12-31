"""Agent that converts a research brief into a structured research plan.

Responsibility:
    Decompose a natural-language research brief into focused questions, search
    queries, and per-question search strategies via a single structured LLM
    call.
Inputs / Outputs:
    Receives a research_brief: str; produces a validated ResearchPlan.
Interactions:
    Depends on the StructuredLLM protocol,
    build_research_planning_prompt, and the ResearchPlan schema.
Out of scope:
    Does not decide whether clarification is needed, execute search queries,
    or retry/repair invalid LLM outputs.
"""

from deep_research.llms.base import StructuredLLM
from deep_research.prompts.planning import build_research_planning_prompt
from deep_research.schemas.planning import ResearchPlan


class ResearchPlanner:
    """Generate a structured research plan from a research brief."""
    def __init__(self, llm: StructuredLLM) -> None:
        self._llm = llm

    def run(self, research_brief: str) -> ResearchPlan:
        """Convert a research brief into a structured research plan."""
        prompt = build_research_planning_prompt(research_brief=research_brief)

        response = self._llm.generate_structured(
            prompt=prompt,
            response_model=ResearchPlan
        )

        return response