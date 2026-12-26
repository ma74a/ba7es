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