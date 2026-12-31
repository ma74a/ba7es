"""Service that runs EvidenceAnalyzer across all research questions and aggregates results.

Responsibility:
    Orchestrate per-question evidence analysis across an entire research run
    and combine all question analyses into a single result object.
Inputs / Outputs:
    Receives an EvidenceProcessingResult; produces a
    ResearchAnalysisResult preserving research_topic and collecting one
    QuestionAnalysis per question.
Interactions:
    Delegates each question's analysis to EvidenceAnalyzer and uses
    EvidenceProcessingResult and ResearchAnalysisResult.
Out of scope:
    Does not synthesize a cross-question narrative report, build prompts, call
    LLMs directly, or catch/retry per-question analysis errors.
"""

from deep_research.agents.evidence_analyzer import EvidenceAnalyzer
from deep_research.schemas.analysis import ResearchAnalysisResult
from deep_research.schemas.evidence import EvidenceProcessingResult


class EvidenceAnalysisService:
    """Coordinate evidence analysis across all research questions."""

    def __init__(self, analyzer: EvidenceAnalyzer) -> None:
        self._analyzer = analyzer

    def analyze(
        self,
        evidence: EvidenceProcessingResult,
    ) -> ResearchAnalysisResult:
        """Analyze evidence for every question and aggregate the results."""

        question_analyses = []

        for question_evidence in evidence.question_results:
            analysis = self._analyzer.analyze(
                question=question_evidence.question,
                passages=question_evidence.passages,
            )
            question_analyses.append(analysis)

        return ResearchAnalysisResult(
            research_topic=evidence.research_topic,
            question_analyses=question_analyses,
        )