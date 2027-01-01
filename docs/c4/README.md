# ba7es — C4 Architecture Framework

This directory defines the **C4 model** architecture documentation for **ba7es** (`deep_research`), a modular Python agentic research system built with LangGraph, Pydantic, Google Gemini, Ollama, and Tavily.

Every diagram reflects the **actual current codebase** and explicitly distinguishes between:
- **Active / Wired**: Implemented and invoked in the main LangGraph workflow (`scripts/run_research.py`).
- **Implemented / Standalone**: Implemented and unit-tested, invoked by standalone scripts, **not yet wired** into `research_graph.py`.
- **Planned**: Documented on the project roadmap (`structure.txt`, M4–M8), **not yet implemented**.

---

## Navigation

| Level | Document | Diagram Type(s) | Audience & Purpose |
| :--- | :--- | :--- | :--- |
| **L1** | [01-context.md](./01-context.md) | `C4Context` | Everyone — system boundary, actors, and external SaaS/local dependencies |
| **L2** | [02-containers.md](./02-containers.md) | `C4Container` | Engineers & operators — runnable CLIs, core package, config store, test suite |
| **L3** | [03-components.md](./03-components.md) | `C4Component` | Developers — internal modules inside `deep_research` + roadmap view |
| **L4** | [04-code.md](./04-code.md) | `classDiagram` | Contributors — protocols, adapters, services, Pydantic schemas, workflow state |
| **Supp.** | [05-dynamic.md](./05-dynamic.md) | `sequenceDiagram` / `C4Dynamic` | Developers — runtime traces for `run_research.py` and `DeepSearchService.run()` |
| **Supp.** | [06-deployment.md](./06-deployment.md) | `C4Deployment` | Operators & developers — local execution topology and `.env` contract |

---

## Implementation Status Matrix

| Capability | Milestone | Status | Primary Modules |
| :--- | :--- | :--- | :--- |
| Config, schemas, prompts, LLM abstraction, `ScopingAgent` | M1 | Active / Wired | [config.py](../../src/deep_research/config.py), [scoping.py](../../src/deep_research/agents/scoping.py), [llms/](../../src/deep_research/llms/) |
| Search & extraction providers, `QuickSearchService`, `DeepSearchService` | M2 | Implemented / Standalone | [services/](../../src/deep_research/services/), [schemas/search.py](../../src/deep_research/schemas/search.py), [schemas/extraction.py](../../src/deep_research/schemas/extraction.py), [schemas/source.py](../../src/deep_research/schemas/source.py) |
| `ResearchPlanner` & `ResearchPlan` schema | M3 | Active / Wired | [planner.py](../../src/deep_research/agents/planner.py), [schemas/planning.py](../../src/deep_research/schemas/planning.py), [prompts/planning.py](../../src/deep_research/prompts/planning.py) |
| Initial LangGraph workflow (scoping → planning) | M3 / M5 | Active / Wired | [research_graph.py](../../src/deep_research/workflows/research_graph.py), [state.py](../../src/deep_research/workflows/state.py) |
| Local LLM adapter (`OllamaLLM`) | — | Implemented / Standalone | [ollama.py](../../src/deep_research/llms/ollama.py), [run_scoping_ollama.py](../../scripts/run_scoping_ollama.py) |
| `ResearcherAgent` (tool-using question investigator) | M4 | Planned | — |
| Multi-agent supervisor & parallel execution graph | M5 | Planned | — |
| Evidence normalization & synthesis | M6 | Planned | — |
| Final report writer (`ReportWriter`) | M7 | Planned | — |
| Evaluation & observability | M8 | Planned | — |

---

## Key Architectural Observations (Current Gaps & Tech Debt)

1. **Search layer is decoupled but unwired:** `QuickSearchService`, `DeepSearchService`, `TavilySearchProvider`, and `TavilyContentExtractor` are ready and unit-tested, but `research_graph.py` ends immediately after generating `ResearchPlan`.
2. **`verification` state branch mismatch:** In [research_graph.py](../../src/deep_research/workflows/research_graph.py#L18-L25), `scoping_node` returns `"verification": result.clarification.verification` only when `need_clarification=True` (where `verification` is `None`), and omits it when `need_clarification=False` (where it holds the confirmation message).
3. **Eager secret validation:** [Settings](../../src/deep_research/config.py#L5-L20) requires `TAVILY_API_KEY` at startup even when running LLM-only scripts (`run_research.py`, `run_scoping.py`, `run_planner.py`).
4. **Hardcoded Ollama settings:** [run_scoping_ollama.py](../../scripts/run_scoping_ollama.py) instantiates `OllamaLLM(model="granite4:latest")` directly rather than reading `Settings.ollama_model` and `Settings.ollama_host`.
5. **Empty placeholder package:** `src/deep_research/state/` contains only an empty `__init__.py`; the active `ResearchState` TypedDict lives in [workflows/state.py](../../src/deep_research/workflows/state.py).
6. **Inconsistent generic typing:** `LangChainGeminiLLM.generate_structured` annotates `response_model: type[BaseModel] -> BaseModel` instead of `type[T] -> T` like `StructuredLLM`, `GeminiLLM`, and `OllamaLLM`.
7. **Unhandled CLI errors:** `run_research.py` and sibling scripts do not catch `LLMProviderError` / `LLMResponseError` (or provider errors), exiting with raw tracebacks on failure.

---

## How to Maintain This Framework

When shipping a new feature or milestone (e.g. wiring M4 `ResearcherAgent` into LangGraph):

1. Update **Level 1** only if a new human actor or external system is introduced (e.g. a vector store, evaluation service, or alternate search provider).
2. Update **Level 2** only if a new runnable container/process is added (e.g. FastAPI backend, web UI, worker process, or database).
3. Update **Level 3** whenever an agent, workflow node, prompt module, LLM adapter, or service is added or wired into `research_graph.py`. Move items from *Planned* / *Standalone* to *Active*.
4. Update **Level 4** when protocols, schemas, or core class contracts change.
5. Update **Dynamic / Deployment** when execution flow, retry/loop behavior, env vars, or hosting topology changes.
6. Update the **Implementation Status Matrix** above in the same PR.

### Diagram Conventions

- Diagrams use **Mermaid** (`C4Context`, `C4Container`, `C4Component`, `C4Dynamic`, `C4Deployment`, `classDiagram`, `sequenceDiagram`) so they render natively on GitHub and in VS Code without external build steps.
- Every element label names the concrete module/class and primary technology.
- Every relationship includes a short verb phrase and protocol/mechanism (e.g. `HTTPS / JSON`, `Python call`, `JSON Schema structured output`).
- Related existing docs: [RUN_RESEARCH_FLOW.md](../../RUN_RESEARCH_FLOW.md) (detailed single-command trace), [PROGRESS.md](../../PROGRESS.md) (milestone log), [structure.txt](../../structure.txt) (target folder blueprint).
