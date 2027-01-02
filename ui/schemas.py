"""Pydantic request/response schemas for the ba7es FastAPI UI.

Responsibility:
    Define validated request bodies for starting and resuming research
    sessions, typed API response envelopes (track steps, clarification
    payloads, serialized workflow results), and the health-check model used by
    FastAPI OpenAPI documentation and response validation.
Inputs / Outputs:
    RunRequest accepts a non-empty research query; ResumeRequest accepts a
    thread_id and clarification answer; RunResponse combines status,
    thread_id, streamed track steps, optional clarification data, and optional
    serialized workflow results. HealthResponse reports service status.
Interactions:
    Uses pydantic BaseModel/Field/field_validator; consumed by ui.app routes
    and ui.service session runners.
Out of scope:
    Does not build or run the LangGraph workflow, serialize Pydantic workflow
    state models, or perform persistence.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class RunRequest(BaseModel):
    """Request body for starting a research session."""

    query: str = Field(min_length=1)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Query cannot be empty.")
        return stripped


class ResumeRequest(BaseModel):
    """Request body for resuming a paused clarification thread."""

    thread_id: str = Field(min_length=1)
    answer: str = Field(min_length=1)

    @field_validator("thread_id", "answer")
    @classmethod
    def strip_value(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Thread ID and answer are required.")
        return stripped


class TrackStep(BaseModel):
    """One completed workflow node step shown in the execution track."""

    node: str
    description: str
    lines: list[str] = Field(default_factory=list)


class ClarificationPayload(BaseModel):
    """Question and rationale emitted by the clarification interrupt."""

    question: str
    verification: str | None = None
    instruction: str | None = None


class RunResponse(BaseModel):
    """JSON response for a completed or paused research session."""

    status: Literal["clarification", "complete"]
    thread_id: str
    track: list[TrackStep] = Field(default_factory=list)
    clarification: ClarificationPayload | None = None
    result: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    """Service health and readiness information."""

    status: Literal["ok"] = "ok"
    app: str = "ba7es"
    version: str
    graph_ready: bool
