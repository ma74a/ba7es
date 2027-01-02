# ba7es

An interactive deep research assistant built with Python, LangGraph, Gemini/Ollama, and Tavily.

It takes a research question, asks for clarification when needed, searches the web, analyzes the collected evidence, and produces a cited research report.

## How It Works

```mermaid
flowchart LR
    A[Question] --> B[Scoping]
    B --> C[Clarification<br/>if needed]
    C --> B
    B --> D[Planning]
    D --> E[Web Search & Extraction]
    E --> F[Evidence Processing]
    F --> G[Analysis]
    G --> H[Synthesis]
    H --> I[Final Report]
```

1. **Scoping** — Checks whether the request is clear, asks questions if needed, and creates a research brief.
2. **Planning** — Breaks the brief into research questions and search queries.
3. **Search** — Runs quick or deep Tavily searches and extracts page content.
4. **Evidence** — Splits sources into traceable passages.
5. **Analysis & Synthesis** — Finds conclusions, conflicts, and gaps, then combines them into one answer.
6. **Report** — Writes a structured report with numbered references.

## Setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env
```

Add your API keys to `.env`.

## Usage

Run the full workflow:

```bash
uv run python scripts/run_research.py "Your research topic"
```

Run it with live step-by-step progress:

```bash
uv run python scripts/track_run_research.py "Your research topic"
```

Run the local web UI (FastAPI backend in `ui/app.py`):

```bash
uv run python -m ui
```

Then open <http://127.0.0.1:8000>. The UI runs the same workflow with live streamed progress, asks clarification questions inline, and shows the report, synthesis, analysis, evidence, execution, and plan in tabbed views.

FastAPI API documentation is available at <http://127.0.0.1:8000/docs>. The UI uses the NDJSON streaming endpoints (`POST /api/run/stream` and `POST /api/resume/stream`), while `POST /api/run`, `POST /api/resume`, and `GET /api/health` provide standard JSON endpoints.

For development with auto-reload:

```bash
uv run uvicorn ui.app:app --reload
```



## Project Layout

- `src/deep_research/agents/` — Scoping, planning, analysis, synthesis, and report agents.
- `src/deep_research/services/` — Search providers, evidence processing, and workflow services.
- `src/deep_research/schemas/` — Pydantic data models.
- `src/deep_research/prompts/` — LLM prompt builders.
- `src/deep_research/workflows/` — LangGraph workflow and shared state.
- `ui/` — FastAPI backend (`app.py`, `service.py`, `schemas.py`) and web frontend (`index.html`, `static/`).
- `scripts/` — Runnable demo and workflow scripts.
- `docs/` — Architecture notes and diagrams.

## Documentation

- [Workflow diagrams](docs/diagrams/README.md)
- [Execution track](docs/RUN_RESEARCH_TRACK.md)
- [Research graph](docs/diagrams/research_graph.md)
