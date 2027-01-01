"""Pydantic schemas for research report drafts and assembled reports.

Responsibility:
    Define typed models for LLM-generated report drafts (sections, executive
    summary, conclusion, limitations) and final assembled reports (including
    deduplicated references with source titles, URLs, and cited evidence IDs).
Inputs / Outputs:
    Accepts structured dicts/kwargs matching ReportSection, ReportDraft,
    ReportReference, and ResearchReport; produces validated Pydantic model
    instances with minimum-length constraints on titles/text and non-empty
    sections/draft or reference evidence IDs. ReportReference serializes
    source_url as a string for LangGraph checkpoint compatibility.
Interactions:
    Uses pydantic.BaseModel / Field / HttpUrl; used by ReportWriter,
    ReportAssemblyService, prompts.report, workflows.state, and tests.
Out of scope:
    Does not render markdown/HTML, replace inline evidence markers, verify
    that cited evidence IDs exist in passages, or deduplicate references.
"""

from pydantic import BaseModel, Field, HttpUrl, field_serializer


class ReportSection(BaseModel):
    title: str = Field(min_length=3)
    content: str = Field(min_length=20)
    evidence_ids: list[str] = Field(default_factory=list)


class ReportDraft(BaseModel):
    """LLM's output"""
    title: str = Field(min_length=5)
    executive_summary: str = Field(min_length=20)
    sections: list[ReportSection] = Field(min_length=1)
    conclusion: str = Field(min_length=20)
    limitations: list[str] = Field(default_factory=list)


class ReportReference(BaseModel):
    source_title: str
    source_url: HttpUrl
    evidence_ids: list[str] = Field(min_length=1)

    @field_serializer("source_url")
    def serialize_url(self, source_url: HttpUrl) -> str:
        return str(source_url)


class ResearchReport(BaseModel):
    """final application output"""
    title: str
    executive_summary: str
    sections: list[ReportSection]
    conclusion: str
    limitations: list[str] = Field(default_factory=list)
    references: list[ReportReference] = Field(default_factory=list)