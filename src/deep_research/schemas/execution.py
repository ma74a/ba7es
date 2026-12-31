"""Pydantic schemas for aggregated search execution results across a research plan.

Responsibility:
    Represent the gathered sources and executed queries for each question and
    across an entire plan, exposing total_questions and total_sources.
Inputs / Outputs:
    Accepts ResearchQuestion, executed_queries: list[str], and
    sources: list[ResearchSource]; produces validated
    ResearchQuestionResult and ResearchExecutionResult instances.
Interactions:
    Depends on ResearchQuestion and ResearchSource; produced by
    ResearchExecutor and consumed by EvidenceProcessor and
    workflows.state.
Out of scope:
    Does not execute queries, deduplicate sources, or extract/chunk text.
"""

from pydantic import BaseModel, Field
from typing import List

from deep_research.schemas.planning import ResearchQuestion
from deep_research.schemas.source import ResearchSource


class ResearchQuestionResult(BaseModel):
    """Research results gathered for a single research question."""
    question: ResearchQuestion
    executed_queries: List[str]=Field(default_factory=list)
    sources: List[ResearchSource]=Field(default_factory=list)

class ResearchExecutionResult(BaseModel):
    """Aggregated results for an entire research plan."""
    research_topic: str
    question_results: List[ResearchQuestionResult]

    @property
    def total_questions(self) -> int:
        """Return the number of processed research questions."""
        return len(self.question_results)

    @property
    def total_sources(self) -> int:
        """Return the total number of gathered sources."""
        return sum(
            len(result.sources)
            for result in self.question_results
        )

