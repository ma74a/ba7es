"""Service that assembles a final report with normalized citations/references.

Responsibility:
    Validate draft evidence references against collected evidence passages,
    deduplicate cited sources by normalized URL into numbered ReportReferences,
    replace inline [[evidence_id]] markers with numeric citations, and produce a
    ResearchReport.
Inputs / Outputs:
    ReportAssemblyService.assemble() receives a ReportDraft and
    EvidenceProcessingResult; returns a ResearchReport, raising ValueError on
    unknown evidence IDs.
Interactions:
    Uses schemas.report ReportDraft/ReportReference/ReportSection/ResearchReport
    and schemas.evidence EvidenceProcessingResult; called by the report_writing
    workflow node after ReportWriter.write().
Out of scope:
    Does not call an LLM, write report prose, verify claim-level support, or
    render markdown/HTML.
"""

import re

from deep_research.schemas.evidence import EvidenceProcessingResult
from deep_research.schemas.report import (
    ReportDraft,
    ReportReference,
    ReportSection,
    ResearchReport,
)

EVIDENCE_MARKER_PATTERN = re.compile(r"\[\[([^\[\]]+)\]\]")


def _parse_marker_ids(marker_content: str) -> list[str]:
    """Split a marker body into IDs, accepting comma/space-separated lists."""
    return [
        part
        for part in re.split(r"[\s,]+", marker_content.strip())
        if part
    ]


class ReportAssemblyService:
    def assemble(
        self,
        draft: ReportDraft,
        evidence: EvidenceProcessingResult,
    ) -> ResearchReport:
        evidence_lookup = self._build_evidence_lookup(evidence)

        referenced_ids = self._collect_referenced_ids(draft)

        unknown_ids = referenced_ids - evidence_lookup.keys()
        if unknown_ids:
            raise ValueError(
                "Report contains unknown evidence IDs: "
                f"{sorted(unknown_ids)}"
            )

        references, citation_numbers = self._build_references(
            referenced_ids=referenced_ids,
            evidence_lookup=evidence_lookup,
            draft=draft,
        )

        sections = [
            ReportSection(
                title=section.title,
                content=self._replace_markers(
                    section.content,
                    citation_numbers,
                ),
                evidence_ids=section.evidence_ids,
            )
            for section in draft.sections
        ]

        return ResearchReport(
            title=draft.title,
            executive_summary=self._replace_markers(
                draft.executive_summary,
                citation_numbers,
            ),
            sections=sections,
            conclusion=self._replace_markers(
                draft.conclusion,
                citation_numbers,
            ),
            limitations=draft.limitations,
            references=references,
        )

    @staticmethod
    def _build_evidence_lookup(
        evidence: EvidenceProcessingResult,
    ) -> dict:
        return {
            passage.evidence_id: passage
            for question_result in evidence.question_results
            for passage in question_result.passages
        }

    @staticmethod
    def _collect_referenced_ids(draft: ReportDraft) -> set[str]:
        referenced_ids = set()

        report_text = [
            draft.executive_summary,
            *[section.content for section in draft.sections],
            draft.conclusion,
        ]

        for content in report_text:
            for marker_content in EVIDENCE_MARKER_PATTERN.findall(content):
                referenced_ids.update(_parse_marker_ids(marker_content))

        for section in draft.sections:
            referenced_ids.update(section.evidence_ids)

        return referenced_ids

    @staticmethod
    def _build_references(
        referenced_ids: set[str],
        evidence_lookup: dict,
        draft: ReportDraft,
    ) -> tuple[list[ReportReference], dict[str, int]]:
        ordered_ids = ReportAssemblyService._get_ordered_evidence_ids(
            draft
        )

        references = []
        citation_numbers = {}
        url_to_reference = {}

        for evidence_id in ordered_ids:
            passage = evidence_lookup[evidence_id]
            url = str(passage.source_url).rstrip("/")

            if url not in url_to_reference:
                reference_number = len(references) + 1
                url_to_reference[url] = reference_number

                references.append(
                    ReportReference(
                        source_title=passage.source_title,
                        source_url=passage.source_url,
                        evidence_ids=[evidence_id],
                    )
                )
            else:
                reference_number = url_to_reference[url]
                references[reference_number - 1].evidence_ids.append(
                    evidence_id
                )

            citation_numbers[evidence_id] = reference_number

        return references, citation_numbers

    @staticmethod
    def _get_ordered_evidence_ids(draft: ReportDraft) -> list[str]:
        ordered_ids = []

        report_text = [
            draft.executive_summary,
            *[section.content for section in draft.sections],
            draft.conclusion,
        ]

        for content in report_text:
            for marker_content in EVIDENCE_MARKER_PATTERN.findall(content):
                for evidence_id in _parse_marker_ids(marker_content):
                    if evidence_id not in ordered_ids:
                        ordered_ids.append(evidence_id)

        for section in draft.sections:
            for evidence_id in section.evidence_ids:
                if evidence_id not in ordered_ids:
                    ordered_ids.append(evidence_id)

        return ordered_ids

    @staticmethod
    def _replace_markers(
        content: str,
        citation_numbers: dict[str, int],
    ) -> str:
        def replace(match: re.Match) -> str:
            numbers: list[int] = []
            for evidence_id in _parse_marker_ids(match.group(1)):
                number = citation_numbers[evidence_id]
                if number not in numbers:
                    numbers.append(number)
            return "[" + ", ".join(str(number) for number in numbers) + "]"

        return EVIDENCE_MARKER_PATTERN.sub(replace, content)