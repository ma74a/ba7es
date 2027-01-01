# Level 3 — Components (`deep_research` Package)

This diagram decomposes the **`deep_research` Package** container into its logical components, highlighting the boundary between the **active LangGraph path** and the **implemented-but-unwired** modules.

## Component Diagram (Current Codebase)

```mermaid
C4Component
    title Component Diagram — deep_research Package

    Container(cli_main, "Main Workflow CLI", "scripts/run_research.py", "Runs the LangGraph scoping & planning workflow.")
    Container(cli_other, "Standalone Scripts", "scripts/*.py", "Exercises scoping, planning, Ollama, and Tavily individually.")

    Container_Boundary(pkg, "deep_research Package (src/deep_research/)") {
        Component(config, "Settings / Config", "config.py (pydantic-settings)", "Loads and validates env vars and SecretStr keys.")

        Component(graph, "Research Graph", "workflows/research_graph.py (LangGraph)", "StateGraph orchestrating scoping_node, conditional routing, and planning_node.")
        Component(state, "ResearchState", "workflows/state.py (TypedDict)", "Shared state passed between LangGraph nodes.")

        Component(scoping_agent, "ScopingAgent", "agents/scoping.py", "Decides if clarification is needed; otherwise generates a ResearchBrief.")
        Component(planner_agent, "ResearchPlanner", "agents/planner.py", "Decomposes a ResearchBrief into a structured ResearchPlan.")

        Component(prompts_scoping, "Scoping Prompts", "prompts/scoping.py", "Builds date-aware clarification and brief prompts.")
        Component(prompts_planning, "Planning Prompts", "prompts/planning.py", "Builds date-aware research planning prompts.")

        Component(llm_port, "StructuredLLM Protocol", "llms/base.py", "Contract and LLMError hierarchy for structured output generation.")
        Component(llm_lc_gemini, "LangChainGeminiLLM", "llms/langchain_gemini.py", "Active adapter wrapping ChatGoogleGenerativeAI (temp=0, json_schema).")
        Component(llm_gemini, "GeminiLLM", "llms/gemini.py", "Direct google-genai SDK adapter (temp=0.2, response_schema).")
        Component(llm_ollama, "OllamaLLM", "llms/ollama.py", "Local ChatOllama adapter (temp=0.2, include_raw=True).")

        Component(quick_search, "QuickSearchService", "services/quick_search.py", "UNWIRED: Fast search returning snippet-only ResearchSource items.")
        Component(deep_search, "DeepSearchService", "services/deep_search.py", "UNWIRED: Search, URL dedup/sort, top-N extraction, and result merge.")
        Component(search_port, "SearchProvider Protocol", "services/search.py", "Contract for web search providers.")
        Component(extract_port, "ContentExtractor Protocol", "services/extraction.py", "Contract for webpage content extractors.")
        Component(tavily_search, "TavilySearchProvider", "services/tavily.py", "UNWIRED: TavilyClient search adapter.")
        Component(tavily_extract, "TavilyContentExtractor", "services/tavily_extraction.py", "UNWIRED: TavilyClient markdown extraction adapter.")
        Component(svc_errors, "Service Exceptions", "services/exceptions.py", "SearchError and ExtractionError hierarchies.")

        Component(schemas, "Domain Schemas", "schemas/*.py (Pydantic v2)", "Validated models for research, planning, search, extraction, and sources.")
    }

    System_Ext(gemini_api, "Google Gemini API", "Cloud LLM")
    System_Ext(ollama_local, "Ollama Server", "Local LLM")
    System_Ext(tavily_api, "Tavily API", "Search & Extract")

    Rel(cli_main, config, "Calls get_settings()")
    Rel(cli_main, llm_lc_gemini, "Instantiates")
    Rel(cli_main, scoping_agent, "Injects LLM")
    Rel(cli_main, planner_agent, "Injects LLM")
    Rel(cli_main, graph, "Builds & invokes")

    Rel(cli_other, config, "Calls get_settings() (except Ollama)")
    Rel(cli_other, llm_gemini, "Uses (run_planner.py)")
    Rel(cli_other, llm_ollama, "Uses (run_scoping_ollama.py)")
    Rel(cli_other, tavily_search, "Uses (test_tavily.py)")
    Rel(cli_other, tavily_extract, "Uses (test_extraction.py)")

    Rel(graph, state, "Reads / writes")
    Rel(graph, scoping_agent, "Executes in scoping_node")
    Rel(graph, planner_agent, "Executes in planning_node")

    Rel(scoping_agent, prompts_scoping, "Builds prompts")
    Rel(scoping_agent, llm_port, "Calls generate_structured()")
    Rel(scoping_agent, schemas, "Validates ClarificationDecision, ResearchBrief, ScopingResult")

    Rel(planner_agent, prompts_planning, "Builds prompt")
    Rel(planner_agent, llm_port, "Calls generate_structured()")
    Rel(planner_agent, schemas, "Validates ResearchPlan")

    Rel(llm_lc_gemini, llm_port, "Implements / raises LLM errors")
    Rel(llm_gemini, llm_port, "Implements / raises LLM errors")
    Rel(llm_ollama, llm_port, "Implements / raises LLM errors")

    Rel(llm_lc_gemini, gemini_api, "HTTPS")
    Rel(llm_gemini, gemini_api, "HTTPS")
    Rel(llm_ollama, ollama_local, "HTTP")

    Rel(quick_search, search_port, "Uses")
    Rel(deep_search, search_port, "Uses")
    Rel(deep_search, extract_port, "Uses")
    Rel(tavily_search, search_port, "Implements")
    Rel(tavily_search, svc_errors, "Raises SearchProviderError")
    Rel(tavily_extract, extract_port, "Implements")
    Rel(tavily_extract, svc_errors, "Raises ExtractionProviderError")
    Rel(tavily_search, tavily_api, "HTTPS")
    Rel(tavily_extract, tavily_api, "HTTPS")

    Rel(quick_search, schemas, "Uses SearchRequest, SearchServiceResponse")
    Rel(deep_search, schemas, "Uses Search*, Extraction*, SearchServiceResponse")
    Rel(tavily_search, schemas, "Validates SearchResponse")
    Rel(tavily_extract, schemas, "Validates ExtractionResponse")
```

## Component-to-Module Map

| Component | Path | Status | Wired in `research_graph`? |
| :--- | :--- | :--- | :---: |
| Settings / Config | [config.py](../../src/deep_research/config.py) | Implemented | Called by CLI |
| Research Graph | [workflows/research_graph.py](../../src/deep_research/workflows/research_graph.py) | Implemented | Yes |
| ResearchState | [workflows/state.py](../../src/deep_research/workflows/state.py) | Implemented | Yes |
| Empty placeholder | [state/\_\_init\_\_.py](../../src/deep_research/state/__init__.py) | Empty | No |
| ScopingAgent | [agents/scoping.py](../../src/deep_research/agents/scoping.py) | Implemented | Yes |
| ResearchPlanner | [agents/planner.py](../../src/deep_research/agents/planner.py) | Implemented | Yes |
| Scoping Prompts | [prompts/scoping.py](../../src/deep_research/prompts/scoping.py) | Implemented | Yes |
| Planning Prompts | [prompts/planning.py](../../src/deep_research/prompts/planning.py) | Implemented | Yes |
| StructuredLLM & errors | [llms/base.py](../../src/deep_research/llms/base.py) | Implemented | Yes |
| LangChainGeminiLLM | [llms/langchain_gemini.py](../../src/deep_research/llms/langchain_gemini.py) | Implemented | Yes (default) |
| GeminiLLM | [llms/gemini.py](../../src/deep_research/llms/gemini.py) | Implemented | No (standalone) |
| OllamaLLM | [llms/ollama.py](../../src/deep_research/llms/ollama.py) | Implemented | No (standalone) |
| SearchProvider & ContentExtractor | [services/search.py](../../src/deep_research/services/search.py), [services/extraction.py](../../src/deep_research/services/extraction.py) | Implemented | No |
| TavilySearchProvider & TavilyContentExtractor | [services/tavily.py](../../src/deep_research/services/tavily.py), [services/tavily_extraction.py](../../src/deep_research/services/tavily_extraction.py) | Implemented | No |
| QuickSearchService & DeepSearchService | [services/quick_search.py](../../src/deep_research/services/quick_search.py), [services/deep_search.py](../../src/deep_research/services/deep_search.py) | Implemented | No |
| Service Exceptions | [services/exceptions.py](../../src/deep_research/services/exceptions.py) | Implemented | No |
| Domain Schemas | [schemas/](../../src/deep_research/schemas/) | Implemented | Partial (`research`, `planning`) |

## Target Roadmap Components (M4–M7, Not Yet Implemented)

Based on [structure.txt](../../structure.txt), the planned extensions inside `deep_research` are:

```mermaid
flowchart LR
    subgraph Implemented["Implemented & Wired (M1, M3)"]
        S["ScopingAgent"] --> P["ResearchPlanner"]
    end

    subgraph Unwired["Implemented, Not Yet Wired (M2)"]
        QS["QuickSearchService"]
        DS["DeepSearchService"]
    end

    subgraph Planned["Planned (M4-M7)"]
        SUP["Supervisor / Orchestrator\n(agents/supervisor.py)"]
        RES["ResearcherAgent\n(agents/researcher.py)"]
        NORM["SourceNormalizer &\nEvidenceProcessor"]
        REP["ReportWriter\n(agents/report_writer.py)"]
    end

    P --> SUP
    SUP --> RES
    RES -.-> QS
    RES -.-> DS
    RES --> NORM
    NORM --> REP
```

- **Planned schemas:** `schemas/evidence.py`, `schemas/report.py`.
- **Planned prompts:** `prompts/researcher.py`, `prompts/synthesis.py`, `prompts/report.py`.
- **Planned services:** `services/source_normalizer.py`, `services/evidence_processor.py`.
- **Planned agents:** `agents/researcher.py`, `agents/supervisor.py`, `agents/report_writer.py`.
