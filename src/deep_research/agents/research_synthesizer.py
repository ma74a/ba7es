"""Agent that synthesizes question-level analyses into one research answer.

Responsibility:
    Check that analyses map to known plan question IDs, return a no-evidence
    fallback synthesis when no analyses exist, otherwise prompt the LLM for a
    structured ResearchSynthesisResult and verify topic and reference integrity.
Inputs / Outputs:
    ResearchSynthesizer receives a StructuredLLM; synthesize() receives a
    ResearchPlan and ResearchAnalysisResult and returns a validated
    ResearchSynthesisResult, raising ValueError on unknown analysis, evidence,
    or question IDs / topic mismatches.
Interactions:
    Uses prompts.synthesis.build_research_synthesis_prompt, schemas.planning
    ResearchPlan, schemas.analysis ResearchAnalysisResult, and
    schemas.synthesis ResearchSynthesisResult; intended to be called by a
    synthesis service or workflow node after evidence_analysis.
Out of scope:
    Does not build the synthesis prompt, implement the LLM provider, persist
    checkpoints, resolve conflicts itself, or write the final report.
"""

from deep_research.llms.base import StructuredLLM
from deep_research.prompts.synthesis import build_research_synthesis_prompt
from deep_research.schemas.analysis import ResearchAnalysisResult
from deep_research.schemas.planning import ResearchPlan
from deep_research.schemas.synthesis import ResearchSynthesisResult


class ResearchSynthesizer:
    """Combine question-level analyses into an evidence-grounded answer."""
    def __init__(self, llm: StructuredLLM) -> None:
        self._llm = llm

    def synthesize(
        self,
        plan: ResearchPlan,
        analysis: ResearchAnalysisResult,
    ) -> ResearchSynthesisResult:
        """Synthesize the analyses while preserving reference integrity."""

        question_ids = {question.id for question in plan.questions}

        analyzed_question_ids = {
            item.question_id for item in analysis.question_analyses
        }

        unknown_analysis_ids = analyzed_question_ids - question_ids

        if unknown_analysis_ids:
            raise ValueError(
                "Analysis contains unknown question IDs: "
                f"{sorted(unknown_analysis_ids)}"
            )

        # Avoid an LLM call when no question analyses are available.
        if not analysis.question_analyses:
            return ResearchSynthesisResult(
                research_topic=plan.research_topic,
                overall_answer=(
                    "A reliable answer could not be produced because "
                    "no research question analyses were available."
                ),
                evidence_gaps=[
                    "No research question analyses were available."
                ],
            )

        prompt = build_research_synthesis_prompt(
            plan=plan,
            analysis=analysis,
        )

        result = self._llm.generate_structured(
            prompt=prompt,
            response_model=ResearchSynthesisResult,
        )

        self._validate_research_topic(result, plan)
        self._validate_references(result, plan, analysis)

        return result

    @staticmethod
    def _validate_research_topic(
        result: ResearchSynthesisResult,
        plan: ResearchPlan,
    ) -> None:
        """Ensure the synthesis addresses the requested research topic."""

        if result.research_topic != plan.research_topic:
            raise ValueError(
                "Synthesis research topic mismatch: expected "
                f"'{plan.research_topic}', got '{result.research_topic}'."
            )

    @staticmethod
    def _validate_references(
        result: ResearchSynthesisResult,
        plan: ResearchPlan,
        analysis: ResearchAnalysisResult,
    ) -> None:
        """Ensure synthesis references exist in the supplied analyses."""

        available_question_ids = {
            question.id for question in plan.questions
        }

        available_evidence_ids: set[str] = set()

        for question_analysis in analysis.question_analyses:
            for finding in question_analysis.findings:
                available_evidence_ids.update(finding.evidence_ids)

            for conflict in question_analysis.conflicts:
                available_evidence_ids.update(conflict.evidence_ids)

        referenced_evidence_ids: set[str] = set()
        referenced_question_ids: set[str] = set()

        for finding in result.findings:
            referenced_evidence_ids.update(finding.evidence_ids)
            referenced_question_ids.update(finding.question_ids)

        for conflict in result.unresolved_conflicts:
            referenced_evidence_ids.update(conflict.evidence_ids)
            referenced_question_ids.update(conflict.question_ids)

        invalid_evidence_ids = (
            referenced_evidence_ids - available_evidence_ids
        )

        if invalid_evidence_ids:
            raise ValueError(
                "Synthesis contains unknown evidence IDs: "
                f"{sorted(invalid_evidence_ids)}"
            )

        invalid_question_ids = (
            referenced_question_ids - available_question_ids
        )

        if invalid_question_ids:
            raise ValueError(
                "Synthesis contains unknown question IDs: "
                f"{sorted(invalid_question_ids)}"
            )