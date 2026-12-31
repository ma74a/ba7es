"""Service wrapper coordinating the research synthesis stage.

Responsibility:
    Delegate synthesis of a ResearchPlan and ResearchAnalysisResult to a
    configured ResearchSynthesizer and return its validated
    ResearchSynthesisResult.
Inputs / Outputs:
    ResearchSynthesisService receives a ResearchSynthesizer; synthesize()
    receives the plan and analysis and returns the integrated synthesis result.
Interactions:
    Uses agents.research_synthesizer.ResearchSynthesizer, schemas.planning
    ResearchPlan, schemas.analysis ResearchAnalysisResult, and
    schemas.synthesis ResearchSynthesisResult; injectable into
    workflows.research_graph.
Out of scope:
    Does not construct prompts, call the LLM directly, validate references, or
    persist checkpoints.
"""

from deep_research.agents.research_synthesizer import ResearchSynthesizer
from deep_research.schemas.analysis import ResearchAnalysisResult
from deep_research.schemas.planning import ResearchPlan
from deep_research.schemas.synthesis import ResearchSynthesisResult


class ResearchSynthesisService:
    """Coordinate synthesis using the research plan and analysis results."""

    def __init__(self, synthesizer: ResearchSynthesizer) -> None:
        self._synthesizer = synthesizer

    def synthesize(
        self,
        plan: ResearchPlan,
        analysis: ResearchAnalysisResult,
    ) -> ResearchSynthesisResult:
        """Produce an integrated answer for the original research topic."""

        return self._synthesizer.synthesize(
            plan=plan,
            analysis=analysis,
        )