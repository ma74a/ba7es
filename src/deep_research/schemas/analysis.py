from typing import Literal
from pydantic import BaseModel, Field


class ResearchFinding(BaseModel):
    """A research conclusion supported by collected evidence."""
    claim: str = Field(min_length=10)
    explanation: str = Field(min_length=10)
    evidence_ids: list[str] = Field(min_length=1)
    confidence: Literal[
        "low",
        "medium",
        "high",
    ]


class EvidenceConflict(BaseModel):
    """A contradiction between pieces of research evidence."""
    description: str = Field(min_length=10)
    evidence_ids: list[str] = Field(min_length=2) # min 2 


class QuestionAnalysis(BaseModel):
    """Analysis of evidence associated with one research question."""
    question_id: str = Field(min_length=1)
    findings: list[ResearchFinding] = Field(
        default_factory=list
    )
    conflicts: list[EvidenceConflict] = Field(
        default_factory=list
    )
    evidence_gaps: list[str] = Field(
        default_factory=list
    )
    insufficient_evidence: bool = False


class ResearchAnalysisResult(BaseModel):
    """Aggregated findings across all research questions."""
    research_topic: str
    question_analyses: list[QuestionAnalysis] = Field(
        default_factory=list
    )
    @property
    def total_findings(self) -> int:
        """Return the total number of research findings."""
        return sum(
            len(analysis.findings)
            for analysis in self.question_analyses
        )

    @property
    def total_conflicts(self) -> int:
        """Return the total number of identified evidence conflicts."""
        return sum(
            len(analysis.conflicts)
            for analysis in self.question_analyses
        )