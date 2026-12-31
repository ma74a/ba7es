"""Pydantic schemas for traceable evidence passages and processed question evidence.

Responsibility:
    Model normalized, traceable text passages (with UUID evidence_id) and
    question/run-level processing containers with total_passages and
    total_sources_processed properties.
Inputs / Outputs:
    Accepts passage metadata, 0-1 source_score, non-whitespace text,
    and content_origin ("snippet" or "extracted_content"); produces
    validated models and serializes source_url as a string.
Interactions:
    Depends on ResearchQuestion from schemas.planning; used by
    EvidenceProcessor, EvidenceAnalyzer, EvidenceAnalysisService,
    prompts.analysis, and workflows.state.
Out of scope:
    Does not clean, split, deduplicate, or clamp scores for source text
    (handled by EvidenceProcessor implementations).
"""

from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    field_serializer,
    field_validator
)
from typing import List, Literal
from uuid import uuid4

from deep_research.schemas.planning import ResearchQuestion


class EvidencePassage(BaseModel):
    """A passage of text collected from a research source"""
    # gives every passage its own identity (Evidence Traceability)
    evidence_id: str=Field(default_factory=lambda: str(uuid4()))
    question_id: str=Field(min_length=1)
    source_title: str
    source_url: HttpUrl
    source_score: float = Field(ge=0, le=1)
    passage_index: int = Field(ge=0)
    text: str = Field(min_length=1)
    content_origin: Literal["snippet","extracted_content"]

    @field_serializer("source_url")
    def serialize_url(self, source_url: HttpUrl) -> str:
        return str(source_url)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text cannot be empty or whitespace only")

        return value.strip()


class QuestionEvidence(BaseModel):
    """Evidence collected for a single research question."""
    question: ResearchQuestion
    passages: List[EvidencePassage]=Field(default_factory=list)
    sources_processed: int = Field(default=0, ge=0)
    sources_without_content: int = Field(default=0, ge=0)

class EvidenceProcessingResult(BaseModel):
    """Evidence collected across all research questions."""
    research_topic: str
    question_results: List[QuestionEvidence] = Field(default_factory=list)

    @property
    def total_passages(self) -> int:
        """Return the total number of collected passages."""
        return sum(
            len(result.passages)
            for result in self.question_results
        )

    @property
    def total_sources_processed(self) -> int:
        """Return the total number of processed sources."""
        return sum(
            result.sources_processed
            for result in self.question_results
        )