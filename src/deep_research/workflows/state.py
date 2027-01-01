"""Shared state definition for the ba7es LangGraph workflow.

Responsibility:
    Define the TypedDict state passed between LangGraph workflow nodes so nodes
    can return partial updates preserving fields written by earlier stages.
Inputs / Outputs:
    Declares ClarificationMessage (question, answer) and ResearchState
    (required user_query plus optional scoping, clarification history, plan,
    execution, evidence, analysis, synthesis, and report fields).
Interactions:
    Imports ResearchPlan, ResearchExecutionResult, EvidenceProcessingResult,
    ResearchAnalysisResult, ResearchSynthesisResult, and ResearchReport;
    consumed by workflows.research_graph.
Out of scope:
    Does not perform runtime validation (handled by Pydantic schemas), define
    state reducers, or implement workflow node logic.
"""

from typing import NotRequired, TypedDict

from deep_research.schemas.analysis import ResearchAnalysisResult
from deep_research.schemas.evidence import EvidenceProcessingResult
from deep_research.schemas.execution import ResearchExecutionResult
from deep_research.schemas.planning import ResearchPlan
from deep_research.schemas.synthesis import ResearchSynthesisResult
from deep_research.schemas.report import ResearchReport



class ClarificationMessage(TypedDict):
    """Store one clarification question and the user's answer."""

    question: str
    answer: str


class ResearchState(TypedDict):
    """Represent all data shared across the research workflow."""

    user_query: str
    research_brief: NotRequired[str]
    clarification_question: NotRequired[str | None]
    verification: NotRequired[str | None]
    clarification_history: NotRequired[list[ClarificationMessage]]
    research_plan: NotRequired[ResearchPlan]
    research_execution: NotRequired[ResearchExecutionResult]
    evidence_processing: NotRequired[EvidenceProcessingResult]
    research_analysis: NotRequired[ResearchAnalysisResult]
    research_synthesis: NotRequired[ResearchSynthesisResult]
    research_report: NotRequired[ResearchReport]
