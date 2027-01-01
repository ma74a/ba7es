# Level 1 — System Context

The System Context diagram shows **ba7es** as a single black-box system, who interacts with it, and which external AI and web-data systems it depends on.

```mermaid
C4Context
    title System Context Diagram — ba7es (Deep Research System)

    Person(researcher, "Researcher / User", "Submits research topics or questions and reviews clarification prompts or structured research plans via CLI.")
    Person(developer, "Developer", "Runs standalone agent/provider scripts and offline unit tests while building out research milestones.")

    System(ba7es, "ba7es Deep Research System", "Python CLI and agentic research library that scopes user intent, generates structured research plans, and provides web search & content extraction services.")

    System_Ext(gemini_api, "Google Gemini API", "Cloud LLM service providing JSON-schema structured generation for scoping and planning.")
    System_Ext(ollama_local, "Ollama Server", "Optional local LLM runtime (e.g. granite4:latest) for offline/private scoping experiments.")
    System_Ext(tavily_api, "Tavily Search & Extract API", "Cloud web search and markdown content extraction API. Implemented and standalone; not yet wired into the main workflow.")
    System_Ext(target_web, "Public Web", "External webpages indexed and fetched indirectly through Tavily.")

    Rel(researcher, ba7es, "Submits query, reads plan or clarification prompt", "CLI stdin/stdout")
    Rel(developer, ba7es, "Runs manual scripts and pytest suite", "CLI / uv")

    Rel(ba7es, gemini_api, "Generates ClarificationDecision, ResearchBrief, and ResearchPlan", "HTTPS / google-genai or LangChain")
    Rel(ba7es, ollama_local, "Generates structured scoping outputs (standalone script)", "HTTP localhost:11434 / LangChain")
    Rel(ba7es, tavily_api, "Executes web search and URL extraction (standalone services)", "HTTPS / tavily-python")
    Rel(tavily_api, target_web, "Searches and extracts webpage content", "HTTPS")
```

## Actors & Systems

| Element | Role | Status |
| :--- | :--- | :--- |
| **Researcher / User** | Primary end user passing a topic to `run_research.py` (CLI arg or interactive prompt). | Active |
| **Developer** | Runs isolated harness scripts (`run_scoping*.py`, `run_planner.py`, `test_tavily.py`, `test_extraction.py`) and `pytest`. | Active |
| **ba7es** | Core Python application (`deep_research` package + CLI scripts). | Active |
| **Google Gemini API** | Default structured-output LLM provider used by `run_research.py`, `run_scoping.py`, and `run_planner.py`. | Active |
| **Ollama Server** | Optional local LLM endpoint (`http://localhost:11434`), used only by `run_scoping_ollama.py`. | Standalone |
| **Tavily API** | External search and webpage extraction provider used by `TavilySearchProvider` and `TavilyContentExtractor`. | Standalone (unwired) |
| **Public Web** | Source webpages retrieved indirectly via Tavily. | Indirect (via Tavily) |

## Trust & Data Boundaries

- **Credentials:** API keys (`GEMINI_API_KEY`, `TAVILY_API_KEY`) stay in a local `.env` file wrapped in Pydantic `SecretStr`.
- **Outbound data:** Only user research queries and prompts are sent to Gemini (or local Ollama). Only search queries and selected URLs are sent to Tavily when standalone search/extraction scripts are invoked.
- **No persistent database:** All workflow state is held in memory for the lifetime of a single CLI invocation.
