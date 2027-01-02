"""FastAPI application for the ba7es deep research web interface.

Responsibility:
    Serve the polished single-page UI with mounted static assets and expose
    typed JSON and NDJSON streaming endpoints for health checks, starting
    research sessions, and resuming clarification interrupts.
Inputs / Outputs:
    GET / serves ui/index.html and /static/* serves CSS/JS assets; GET
    /api/health returns readiness; POST /api/run and /api/resume return
    RunResponse JSON; POST /api/run/stream and /api/resume/stream emit NDJSON
    events of type step, clarification, complete, or error.
Interactions:
    Uses FastAPI, StaticFiles, StreamingResponse, ui.schemas request/response
    models, and ui.service graph/session helpers.
Out of scope:
    Does not persist sessions or checkpoints to disk, authenticate users,
    write reports to files, or replace the CLI runners.
"""

import json
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command

from ui import service
from ui.schemas import (
    HealthResponse,
    ResumeRequest,
    RunRequest,
    RunResponse,
)

BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "index.html"
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="ba7es — Deep Research API",
    description=(
        "FastAPI backend for the ba7es interactive deep research workflow. "
        "Use the JSON endpoints for simple clients or the NDJSON streaming "
        "endpoints for live node-by-node progress in the browser UI."
    ),
    version="0.2.0",
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return validation errors using the UI's error response shape."""
    del request
    messages = []
    for error in exc.errors():
        message = str(error.get("msg", "Invalid request."))
        if message.startswith("Value error, "):
            message = message.removeprefix("Value error, ")
        messages.append(message)
    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "error": "; ".join(messages) or "Invalid request.",
        },
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Return unexpected workflow errors as JSON for the browser UI."""
    del request
    service.log_exception()
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error": service.format_error(exc),
        },
    )


def _ndjson_response(events, thread_id: str) -> StreamingResponse:
    """Wrap a session event generator in an NDJSON StreamingResponse."""

    def generate():
        try:
            for event in events:
                payload = {"thread_id": thread_id, **event}
                yield json.dumps(payload, default=str) + "\n"
        except Exception as exc:  # noqa: BLE001 - stream errors as events
            service.log_exception()
            error_event = {
                "type": "error",
                "thread_id": thread_id,
                "error": service.format_error(exc),
            }
            yield json.dumps(error_event, default=str) + "\n"

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the single-page browser UI."""
    return FileResponse(
        HTML_PATH,
        media_type="text/html",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    """Return an empty favicon response to avoid browser noise."""
    return Response(status_code=204)


@app.get(
    "/api/health",
    response_model=HealthResponse,
    tags=["system"],
    summary="Service health",
)
def health() -> HealthResponse:
    """Report API health and whether the workflow graph is initialized."""
    return HealthResponse(
        version=app.version,
        graph_ready=service.graph_ready(),
    )


@app.post(
    "/api/run",
    response_model=RunResponse,
    tags=["research"],
    summary="Run a research session",
    description=(
        "Run the full workflow for a query and return all track steps plus "
        "the final serialized results (or a clarification interrupt)."
    ),
)
def api_run(request: RunRequest) -> RunResponse:
    """Start a new research session from the browser UI."""
    return service.run_research(request.query)


@app.post(
    "/api/resume",
    response_model=RunResponse,
    tags=["research"],
    summary="Resume a clarification session",
    description=(
        "Resume a paused thread with a clarification answer and return all "
        "remaining track steps plus results or another clarification."
    ),
)
def api_resume(request: ResumeRequest) -> RunResponse:
    """Continue a paused research session with a clarification answer."""
    return service.resume_research(request.thread_id, request.answer)


@app.post(
    "/api/run/stream",
    tags=["research"],
    summary="Run a research session (NDJSON stream)",
    description=(
        "Start a research session and stream newline-delimited JSON events: "
        "step events with track summaries and partial results, then either a "
        "clarification event or a complete event with the final result."
    ),
)
def api_run_stream(request: RunRequest) -> StreamingResponse:
    """Start a research session and stream workflow events."""
    graph = service.build_graph()
    thread_id = str(uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    events = service.stream_session(
        graph,
        {"user_query": request.query},
        config,
    )
    return _ndjson_response(events, thread_id)


@app.post(
    "/api/resume/stream",
    tags=["research"],
    summary="Resume a clarification session (NDJSON stream)",
    description=(
        "Resume a paused thread and stream the same NDJSON event types as "
        "/api/run/stream until completion or another clarification interrupt."
    ),
)
def api_resume_stream(request: ResumeRequest) -> StreamingResponse:
    """Resume a paused session and stream workflow events."""
    graph = service.build_graph()
    config = {"configurable": {"thread_id": request.thread_id}}
    events = service.stream_session(
        graph,
        Command(resume=request.answer),
        config,
    )
    return _ndjson_response(events, request.thread_id)
