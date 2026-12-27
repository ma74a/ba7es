from typing import NotRequired, TypedDict

from deep_research.schemas.planning import ResearchPlan

class ResearchState(TypedDict):
    """State shared between nodes in the research workflow."""
    user_query: str

    research_brief: NotRequired[str]
    clarification_question: NotRequired[str]
    verification: NotRequired[str]

    research_plan: NotRequired[ResearchPlan]