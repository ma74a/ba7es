# ba7es

An interactive deep research workflow built with Python, LangGraph, Gemini/Ollama, and Tavily.

## What We Built

- **Configuration & Schemas** — Pydantic settings (`src/deep_research/config.py`) and structured models (`src/deep_research/schemas/`) for scoping, planning, search, extraction, sources, execution, and evidence (in progress).
- **LLM Providers** — A common LLM interface (`src/deep_research/llms/`) with Google Gemini (`google-genai` and LangChain) and local Ollama backends.
- **Agents & Prompts** —
  - `ScopingAgent` (`src/deep_research/agents/scoping.py`): asks clarifying questions when needed or produces a structured research brief.
  - `ResearchPlanner` (`src/deep_research/agents/planner.py`): turns a research brief into sub-questions, search strategies (`quick` / `deep`), and search queries.
- **Search & Execution Services** (`src/deep_research/services/`) —
  - Tavily web search and content extraction providers.
  - `QuickSearchService` for fast snippet search.
  - `DeepSearchService` for deduplicated search plus full-page content extraction.
  - `ResearchExecutor` to run each planned question with its assigned strategy and deduplicate sources by URL.
- **LangGraph Workflow** (`src/deep_research/workflows/research_graph.py`) — Connects scoping, interactive clarification (`interrupt`/`resume`), planning, and research execution (see [docs/research_graph.md](docs/research_graph.md)).
- **Tests** (`tests/`) — Unit tests for schemas, prompts, LLMs, agents, search/extraction services, and the workflow graph.

## Workflow

```mermaid
flowchart TD
    start([Start]) --> scoping["scoping_node (Scoping Agent)"]
    scoping -->|clarification| clarification["clarification_node (User Interrupt)"]
    clarification --> scoping
    scoping -->|planning| planning["planning_node (Research Planner)"]
    planning --> execution["research_execution (Quick / Deep Search)"]
    execution --> finish([End])
```

See [docs/research_graph.md](docs/research_graph.md) for the raw graph export from `build_research_graph()`.

## Setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env
```

Fill in your API keys in `.env` (see [.env.example](.env.example)).

## Usage

Run the full interactive research workflow (requires `GEMINI_API_KEY`, `GEMINI_MODEL`, and `TAVILY_API_KEY`):

```bash
uv run python scripts/run_research.py "Your research topic"
```

Run individual scripts:

```bash
uv run python scripts/run_scoping.py
uv run python scripts/run_scoping_ollama.py
uv run python scripts/run_planner.py
uv run python scripts/test_tavily.py
uv run python scripts/test_extraction.py
```

Run the test suite:

```bash
uv run pytest
```
