# Supplementary — Deployment & Configuration

**ba7es** is currently deployed as a local CLI tool and Python library executed on a developer workstation using `uv`.

```mermaid
C4Deployment
    title Deployment Diagram — Local Workstation Execution

    Deployment_Node(workstation, "Developer / User Workstation", "Linux / macOS / Windows") {
        Deployment_Node(uv_env, "Python Virtual Environment", "uv / Python >=3.13 (.venv)") {
            Container(cli, "ba7es CLI Scripts", "Python scripts/*.py", "Runs run_research.py or standalone verification scripts.")
            Container(pkg, "deep_research Package", "Editable wheel (uv_build)", "Core LangGraph workflow, agents, adapters, and services.")
            ContainerDb(dotenv, ".env", "Local secret file (gitignored)", "API keys and model selection loaded by pydantic-settings.")
        }

        Deployment_Node(ollama_proc, "Ollama Daemon (Optional)", "Local process (localhost:11434)") {
            Container(ollama_model, "Local LLM", "e.g. granite4:latest", "Used only when running scripts/run_scoping_ollama.py.")
        }
    }

    Deployment_Node(gcp, "Google Cloud", "Managed SaaS") {
        Container(gemini_cloud, "Google Gemini API", "HTTPS REST", "Primary LLM inference endpoint.")
    }

    Deployment_Node(tavily_cloud, "Tavily Cloud", "Managed SaaS") {
        Container(tavily_svc, "Tavily Search & Extract API", "HTTPS REST", "External search/extraction endpoint (used by standalone scripts).")
    }

    Rel(cli, pkg, "Imports & executes", "In-process")
    Rel(pkg, dotenv, "Reads on get_settings()", "Local filesystem")
    Rel(pkg, gemini_cloud, "Structured generation", "HTTPS + GEMINI_API_KEY")
    Rel(pkg, ollama_model, "Local structured generation", "HTTP localhost:11434")
    Rel(pkg, tavily_svc, "Search & extract", "HTTPS + TAVILY_API_KEY")
```

## Runtime Configuration Contract (`.env`)

Defined in [src/deep_research/config.py](../../src/deep_research/config.py) and templated in [.env.example](../../.env.example):

| Env Variable | Type | Required | Default | Used By |
| :--- | :--- | :---: | :--- | :--- |
| `GEMINI_API_KEY` | `SecretStr` | Yes | — | `LangChainGeminiLLM`, `GeminiLLM` |
| `GEMINI_MODEL` | `str` | Yes | — | `LangChainGeminiLLM`, `GeminiLLM` |
| `TAVILY_API_KEY` | `SecretStr` | Yes* | — | `TavilySearchProvider`, `TavilyContentExtractor` |
| `OLLAMA_MODEL` | `str` | No | `"granite4:latest"` | Defined in `Settings` (not yet read by `run_scoping_ollama.py`) |
| `OLLAMA_HOST` | `str` | No | `"http://localhost:11434"` | Defined in `Settings` (not yet read by `run_scoping_ollama.py`) |

*\*Validated eagerly whenever `get_settings()` is called, even for Gemini-only workflows.*

## Runtime Dependencies (`pyproject.toml`)

| Category | Packages |
| :--- | :--- |
| **Orchestration** | `langgraph>=1.3.5`, `langchain>=1.7.0` |
| **LLM Providers** | `google-genai>=3.12.0`, `langchain-google-genai>=4.6.0`, `ollama>=0.6.5`, `langchain-ollama>=1.2.0` |
| **Search & Extraction** | `tavily-python>=0.8.5` |
| **Config & Validation** | `pydantic-settings>=2.16.4`, `python-dotenv>=1.2.4` |
| **Tooling / Dev** | `uv_build`, `pytest>=9.2.0`, `ruff>=0.17.8`, `ipykernel>=7.4.0` |

## Common Commands

```bash
# Sync dependencies and editable package
uv sync

# Run offline unit tests (15 test modules)
uv run pytest

# Run main scoping + planning workflow
uv run scripts/run_research.py "your research question"

# Run standalone probes
uv run scripts/run_scoping.py
uv run scripts/run_scoping_ollama.py
uv run scripts/run_planner.py
uv run scripts/test_tavily.py
uv run scripts/test_extraction.py
```
