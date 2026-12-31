"""Pydantic schemas for cross-question research synthesis outputs.

Responsibility:
    Define typed models for synthesized findings, unresolved conflicts, and
    the integrated overall research answer, including evidence/question
    traceability and minimum-length constraints.
Inputs / Outputs:
    Accepts structured dicts/kwargs matching SynthesisFinding,
    SynthesisConflict (min 2 evidence IDs), and ResearchSynthesisResult;
    produces validated Pydantic model instances with default empty lists for
    findings, conflicts, gaps, and limitations.
Interactions:
    Uses pydantic.BaseModel / Field; intended to be consumed by a future
    synthesis agent/service and prompt layer after ResearchAnalysisResult is
    produced by schemas.analysis. Not yet wired into the LangGraph workflow.
Out of scope:
    Does not verify that cited evidence_ids or question_ids exist in prior
    analysis/evidence outputs, deduplicate findings, or enforce conflict
    resolution (expected to be handled by callers or agents).
"""

from typing import List, Literal

from pydantic import BaseModel, Field


class SynthesisFinding(BaseModel):
    """Represent a conclusion synthesized from one or more analyses."""
    claim: str = Field(min_length=10)
    explanation: str = Field(min_length=10)
    evidence_ids: List[str] = Field(min_length=1)
    question_ids: List[str] = Field(min_length=1)
    confidence: Literal["low", "medium", "high"]

class SynthesisConflict(BaseModel):
    """Represent an unresolved conflict across the available evidence."""
    description: str = Field(min_length=10)
    evidence_ids: List[str] = Field(min_length=2)
    question_ids: List[str] = Field(min_length=1)

class ResearchSynthesisResult(BaseModel):
    """Represent the integrated answer to the original research topic."""
    research_topic: str = Field(min_length=3)
    overall_answer: str = Field(min_length=20)
    findings: List[SynthesisFinding] = Field(default_factory=list)
    unresolved_conflicts: List[SynthesisConflict] = Field(
        default_factory=list
    )
    evidence_gaps: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)