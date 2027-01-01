"""Prompt template and builder for drafting the final research report.

Responsibility:
    Define REPORT_WRITING_PROMPT (grounded writing rules, section structure,
    inline [[evidence_id]] markers, and no invented references) and render it
    with a ResearchSynthesisResult and EvidenceProcessingResult passages.
Inputs / Outputs:
    build_report_writing_prompt receives synthesis and evidence results;
    returns a single formatted prompt string with the topic, overall answer,
    synthesized findings, conflicts, gaps, limitations, and original evidence
    passages.
Interactions:
    Imports ResearchSynthesisResult and EvidenceProcessingResult schemas; called
    by ReportWriter before a structured LLM request for ReportDraft.
Out of scope:
    Does not call an LLM, validate evidence references, replace citation
    markers, or assemble the final reference list.
"""

from deep_research.schemas.evidence import EvidenceProcessingResult
from deep_research.schemas.synthesis import ResearchSynthesisResult

REPORT_WRITING_PROMPT = """
You are an expert research report writer.

Your task is to write a clear, structured research report using only
the supplied research synthesis and evidence passages.

Rules:
1. Preserve the meaning and limitations of the research synthesis.
2. Do not introduce external facts or unsupported claims.
3. Organize the report into logical sections with descriptive titles.
4. Write an informative executive summary and conclusion.
5. Include important disagreements and unresolved conflicts.
6. Distinguish evidence gaps from limitations.
7. Support factual claims with inline evidence markers.
8. Write each marker using this exact format: [[evidence_id]].
   For multiple supporting IDs, write separate markers, for example:
   [[id1]][[id2]].
9. Only use evidence IDs supplied in the evidence passages.
10. Place markers immediately after the claims they support.
11. Do not invent URLs, source titles, authors, or publication dates.
12. Do not use a marker to support a claim that the evidence does not support.
13. The evidence_ids field of each section must contain the IDs used
    in that section.
14. Keep the report focused on the original research topic.
15. Do not include a references section. References will be assembled
    separately by the application.

Return a structured report matching the requested schema.
"""


def build_report_writing_prompt(
    synthesis: ResearchSynthesisResult,
    evidence: EvidenceProcessingResult,
) -> str:
    synthesis_findings = []

    for finding in synthesis.findings:
        synthesis_findings.append(
            f"""
Claim: {finding.claim}
Explanation: {finding.explanation}
Confidence: {finding.confidence}
Evidence IDs: {", ".join(finding.evidence_ids)}
Question IDs: {", ".join(finding.question_ids)}
""".strip()
        )

    conflicts = []

    for conflict in synthesis.unresolved_conflicts:
        conflicts.append(
            f"""
Description: {conflict.description}
Evidence IDs: {", ".join(conflict.evidence_ids)}
Question IDs: {", ".join(conflict.question_ids)}
""".strip()
        )

    passages = []

    for question_result in evidence.question_results:
        for passage in question_result.passages:
            passages.append(
                f"""
Evidence ID: {passage.evidence_id}
Question ID: {passage.question_id}
Source title: {passage.source_title}
Source URL: {passage.source_url}
Content origin: {passage.content_origin}
Text:
{passage.text}
""".strip()
            )

    return f"""
{REPORT_WRITING_PROMPT}

## Original research topic

{synthesis.research_topic}

## Overall answer

{synthesis.overall_answer}

## Synthesized findings

{"\n\n---\n\n".join(synthesis_findings) or "No findings available."}

## Unresolved conflicts

{"\n\n---\n\n".join(conflicts) or "No unresolved conflicts."}

## Evidence gaps

{"\n".join(f"- {gap}" for gap in synthesis.evidence_gaps)
 or "No recorded evidence gaps."}

## Research limitations

{"\n".join(f"- {item}" for item in synthesis.limitations)
 or "No recorded limitations."}

## Original evidence passages

{"\n\n---\n\n".join(passages) or "No evidence passages available."}

Write the report based on this information. Preserve the evidence IDs
in inline markers and in each section's evidence_ids field.
""".strip()