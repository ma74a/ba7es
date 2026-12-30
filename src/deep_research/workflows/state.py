from typing import NotRequired, TypedDict, List

from deep_research.schemas.planning import ResearchPlan
from deep_research.schemas.execution import ResearchExecutionResult
from deep_research.schemas.evidence import EvidenceProcessingResult

class ClarificationMessage(TypedDict):
    question: str
    answer: str

class ResearchState(TypedDict):
    """State shared between nodes in the research workflow."""
    user_query: str

    research_brief: NotRequired[str]
    clarification_question: NotRequired[str | None]
    verification: NotRequired[str | None]
    clarification_history: NotRequired[List[ClarificationMessage]]

    research_plan: NotRequired[ResearchPlan]
    research_execution: NotRequired[ResearchExecutionResult]
    evidence_processing: NotRequired[EvidenceProcessingResult]