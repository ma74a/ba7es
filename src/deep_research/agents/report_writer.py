"""Agent that drafts a structured research report from synthesis and evidence.

Responsibility:
    Build the report-writing prompt, request a structured ReportDraft from the
    configured StructuredLLM, and verify every referenced evidence ID (inline
    [[evidence_id]] markers and section evidence_ids) exists in the supplied
    EvidenceProcessingResult.
Inputs / Outputs:
    ReportWriter receives a StructuredLLM; write() receives a
    ResearchSynthesisResult and EvidenceProcessingResult and returns a validated
    ReportDraft, raising ValueError on unknown evidence IDs.
Interactions:
    Uses prompts.report.build_report_writing_prompt, schemas.report.ReportDraft,
    schemas.synthesis.ResearchSynthesisResult, and schemas.evidence
    EvidenceProcessingResult; called by the report_writing workflow node.
Out of scope:
    Does not assemble references, renumber citations, render markdown/HTML, or
    persist the report.
"""

import re

from deep_research.llms.base import StructuredLLM
from deep_research.prompts.report import build_report_writing_prompt
from deep_research.schemas.evidence import EvidenceProcessingResult
from deep_research.schemas.report import ReportDraft
from deep_research.schemas.synthesis import ResearchSynthesisResult

EVIDENCE_MARKER_PATTERN = re.compile(r"\[\[([^\[\]]+)\]\]")


def _parse_marker_ids(marker_content: str) -> list[str]:
    """Split a marker body into IDs, accepting comma/space-separated lists."""
    return [
        part
        for part in re.split(r"[\s,]+", marker_content.strip())
        if part
    ]


class ReportWriter:
    def __init__(self, llm: StructuredLLM) -> None:
        self._llm = llm

    def write(
        self,
        synthesis: ResearchSynthesisResult,
        evidence: EvidenceProcessingResult,
    ) -> ReportDraft:
        available_evidence_ids = {
            passage.evidence_id
            for question_result in evidence.question_results
            for passage in question_result.passages
        }

        prompt = build_report_writing_prompt(
            synthesis=synthesis,
            evidence=evidence,
        )

        draft = self._llm.generate_structured(
            prompt=prompt,
            response_model=ReportDraft,
        )

        self._validate_evidence_references(
            draft=draft,
            available_evidence_ids=available_evidence_ids,
        )

        return draft

    @staticmethod
    def _validate_evidence_references(
        draft: ReportDraft,
        available_evidence_ids: set[str],
    ) -> None:
        referenced_ids = set()

        report_text = [
            draft.executive_summary,
            draft.conclusion,
            *[section.content for section in draft.sections],
        ]

        for content in report_text:
            for marker_content in EVIDENCE_MARKER_PATTERN.findall(content):
                referenced_ids.update(_parse_marker_ids(marker_content))

        for section in draft.sections:
            referenced_ids.update(section.evidence_ids)

        unknown_ids = referenced_ids - available_evidence_ids

        if unknown_ids:
            raise ValueError(
                "Report contains unknown evidence IDs: "
                f"{sorted(unknown_ids)}"
            )