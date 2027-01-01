# Level 2 — Containers

Zooming inside **ba7es**, the system currently runs as local Python processes managed by `uv` (`Python >=3.13`). There are no web servers, queues, or persistent databases yet.

```mermaid
C4Container
    title Container Diagram — ba7es (Deep Research System)

    Person(researcher, "Researcher / User", "Runs the research workflow CLI.")
    Person(developer, "Developer", "Runs standalone scripts and automated tests.")

    System_Boundary(ba7es, "ba7es") {
        Container(cli_workflow, "Main Workflow CLI", "Python / argparse (scripts/run_research.py)", "Entry point that loads settings, wires LangChainGeminiLLM, ScopingAgent, and ResearchPlanner into the LangGraph workflow, and prints output.")
        Container(cli_standalone, "Standalone Scripts", "Python (scripts/*.py)", "Targeted CLIs for scoping (Gemini/Ollama), planning (Gemini), Tavily search, and Tavily extraction.")
        Container(core_pkg, "deep_research Package", "Python library (src/deep_research/)", "Reusable domain core: config, Pydantic schemas, prompt builders, agents, LangGraph workflow, LLM adapters, and search/extraction services.")
        ContainerDb(env_store, "Environment Config", ".env file (pydantic-settings)", "Stores GEMINI_API_KEY, GEMINI_MODEL, TAVILY_API_KEY, and optional Ollama settings.")
        Container(test_suite, "Automated Test Suite", "pytest (tests/*.py)", "15 offline unit-test modules covering schemas, prompts, agents, LLM adapters, search/extraction services, and the LangGraph workflow using mocks/fakes.")
    }

    System_Ext(gemini_api, "Google Gemini API", "Cloud LLM for structured JSON-schema output.")
    System_Ext(ollama_local, "Ollama Server", "Local LLM runtime (default http://localhost:11434).")
    System_Ext(tavily_api, "Tavily API", "Web search and markdown content extraction.")

    Rel(researcher, cli_workflow, "Executes with query arg or stdin", "CLI")
    Rel(developer, cli_standalone, "Executes manual probes", "CLI")
    Rel(developer, test_suite, "Runs offline tests", "uv run pytest")

    Rel(cli_workflow, core_pkg, "Builds graph & invokes agents", "In-process Python")
    Rel(cli_standalone, core_pkg, "Calls individual agents / providers", "In-process Python")
    Rel(test_suite, core_pkg, "Tests units with mocked providers", "In-process Python")

    Rel(core_pkg, env_store, "Loads & validates settings", "File read / dotenv")
    Rel(core_pkg, gemini_api, "Calls generate_structured()", "HTTPS")
    Rel(core_pkg, ollama_local, "Calls ChatOllama (standalone)", "HTTP")
    Rel(core_pkg, tavily_api, "Calls search() / extract() (standalone)", "HTTPS")
```

## Container Inventory

| Container | Location | Technology | Entry Points / Responsibility |
| :--- | :--- | :--- | :--- |
| **Main Workflow CLI** | [scripts/run_research.py](../../scripts/run_research.py) | Python, `argparse` | End-to-end scoping + planning CLI over LangGraph. |
| **Standalone Scripts** | [scripts/](../../scripts/) | Python | `run_scoping.py` (Gemini), `run_scoping_ollama.py` (Ollama), `run_planner.py` (direct Gemini SDK), `test_tavily.py`, `test_extraction.py`. |
| **deep_research Package** | [src/deep_research/](../../src/deep_research/) | Python 3.13, `langgraph`, `langchain-*`, `google-genai`, `tavily-python`, `pydantic-settings` | Core application library packaged via `uv_build`. |
| **Environment Config** | `.env` (template: [.env.example](../../.env.example)) | dotenv + `pydantic-settings` | Runtime configuration and `SecretStr` API credentials. |
| **Automated Test Suite** | [tests/](../../tests/) | `pytest` (`pythonpath = ["src"]`) | 15 offline unit test files verifying behavior without live API calls. |

## Container Interfaces

- **CLI → Package:** Direct in-process Python imports; `scripts/run_research.py` passes `{"user_query": str}` into the compiled LangGraph `StateGraph`.
- **Package → `.env`:** `get_settings()` instantiates `Settings()` reading `.env` with UTF-8 encoding (`extra="ignore"`).
- **Package → External APIs:** Encapsulated behind `StructuredLLM`, `SearchProvider`, and `ContentExtractor` Python `Protocol` contracts so containers can swap implementations without changing agents or workflows.
- **Note on `run_scoping_ollama.py`:** Bypasses `.env` / `Settings` entirely and hardcodes `OllamaLLM(model="granite4:latest")`.
