"""Agent that analyzes retrieved evidence passages for a single research question.

Responsibility:
    Run LLM-based evidence analysis for one question and enforce output
    integrity by validating the returned question ID and all cited evidence IDs.
Inputs / Outputs:
    Receives a ResearchQuestion and list[EvidencePassage]; produces a
    validated QuestionAnalysis (or an insufficient_evidence=True result
    with an evidence gap when given no passages).
Interactions:
    Depends on the StructuredLLM protocol,
    build_evidence_analysis_prompt, and the ResearchQuestion,
    EvidencePassage, and QuestionAnalysis schemas.
Out of scope:
    Does not iterate over multiple questions, aggregate cross-question
    analyses, retrieve/chunk sources, or judge factual truth beyond ID checks.
"""

from deep_research.llms.base import StructuredLLM
from deep_research.schemas.planning import ResearchQuestion
from deep_research.schemas.evidence import EvidencePassage
from deep_research.schemas.analysis import QuestionAnalysis
from deep_research.prompts.analysis import build_evidence_analysis_prompt


class EvidenceAnalyzer:
    """Analyze evidence passages for an individual research question."""
    def __init__(self, llm: StructuredLLM) -> None:
        self._llm = llm

    def analyze(
        self,
        question: ResearchQuestion,
        passages: list[EvidencePassage]
    ) -> QuestionAnalysis:
        """Analyze passages and validate the returned evidence references."""
        # No evidence means there is nothing meaningful to send to the LLM.
        if not passages:
            return QuestionAnalysis(
                question_id=question.id,
                insufficient_evidence=True,
                evidence_gaps=[
                    "No usable evidence was retrieved for this question."
                ],
            )

        prompt = build_evidence_analysis_prompt(
            question=question,
            passages=passages
        )
        analysis = self._llm.generate_structured(
            prompt=prompt,
            response_model=QuestionAnalysis
        )
        self._validate_question_id(analysis, question)
        self._validate_evidence_references(analysis, passages)

        return analysis

    
    @staticmethod
    def _validate_question_id(
        analysis: QuestionAnalysis,
        question: ResearchQuestion,
    ) -> None:
        """Ensure the analysis belongs to the requested question."""

        if analysis.question_id != question.id:
            raise ValueError(
                f"Analysis question ID mismatch: expected "
                f"'{question.id}', got '{analysis.question_id}'."
            )

    @staticmethod
    def _validate_evidence_references(
        analysis: QuestionAnalysis,
        passages: list[EvidencePassage],
    ) -> None:
        """Ensure all referenced evidence IDs exist in the input."""

        available_ids = {
            passage.evidence_id for passage in passages
        }

        referenced_ids = {
            evidence_id
            for finding in analysis.findings
            for evidence_id in finding.evidence_ids
        }

        referenced_ids.update(
            evidence_id
            for conflict in analysis.conflicts
            for evidence_id in conflict.evidence_ids
        )

        invalid_ids = referenced_ids - available_ids

        if invalid_ids:
            raise ValueError(
                "Analysis contains unknown evidence IDs: "
                f"{sorted(invalid_ids)}"
            )