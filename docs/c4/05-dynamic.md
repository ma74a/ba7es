# Supplementary — Dynamic Diagrams

Runtime interaction flows for the two primary execution paths currently implemented in **ba7es**.

---

## 1. Main Research Workflow (`scripts/run_research.py`)

Shows both branches of the compiled LangGraph `StateGraph`:
- **Clarification path:** 1 LLM call → stops at `END`.
- **Planning path:** 3 LLM calls (`ClarificationDecision` → `ResearchBrief` → `ResearchPlan`) → prints plan → stops at `END`.

```mermaid
sequenceDiagram
    actor User
    participant CLI as run_research.py
    participant Cfg as Settings (.env)
    participant Graph as Research Graph (LangGraph)
    participant Scope as ScopingAgent
    participant Plan as ResearchPlanner
    participant LLM as LangChainGeminiLLM
    participant Gemini as Google Gemini API

    User->>CLI: uv run scripts/run_research.py "<query>"
    CLI->>Cfg: get_settings()
    Cfg-->>CLI: Settings (API keys & model)
    CLI->>LLM: init(api_key, model, temperature=0)
    CLI->>Scope: init(llm)
    CLI->>Plan: init(llm)
    CLI->>Graph: build_research_graph(scope, plan)

    CLI->>Graph: invoke({"user_query": query})
    Graph->>Scope: scoping_node -> run(messages=user_query)

    Scope->>LLM: generate_structured(clarification_prompt, ClarificationDecision)
    LLM->>Gemini: with_structured_output(json_schema).invoke()
    Gemini-->>LLM: ClarificationDecision
    LLM-->>Scope: validated ClarificationDecision

    alt need_clarification == true
        Scope-->>Graph: ScopingResult(clarification=decision, research_brief=None)
        Graph->>Graph: route_after_scoping -> "clarification" -> END
        Graph-->>CLI: {user_query, clarification_question, verification=None}
        CLI-->>User: Print clarification question
    else need_clarification == false
        Scope->>LLM: generate_structured(research_brief_prompt, ResearchBrief)
        LLM->>Gemini: with_structured_output(json_schema).invoke()
        Gemini-->>LLM: ResearchBrief
        LLM-->>Scope: validated ResearchBrief
        Scope-->>Graph: ScopingResult(clarification=decision, research_brief=brief)
        Graph->>Graph: route_after_scoping -> "planning" -> planning_node

        Graph->>Plan: planning_node -> run(research_brief)
        Plan->>LLM: generate_structured(planning_prompt, ResearchPlan)
        LLM->>Gemini: with_structured_output(json_schema).invoke()
        Gemini-->>LLM: ResearchPlan
        LLM-->>Plan: validated ResearchPlan
        Plan-->>Graph: ResearchPlan
        Graph-->>CLI: {user_query, research_brief, research_plan}
        CLI-->>User: Print research topic, questions, strategies & queries
    end
```

For a line-by-line walkthrough of a concrete query (`"what is RAG?"`), see [RUN_RESEARCH_FLOW.md](../../RUN_RESEARCH_FLOW.md).

---

## 2. Deep Search Service Flow (`DeepSearchService.run()`)

Implemented and unit-tested, **not yet called** by `research_graph.py`. Planned to serve `ResearcherAgent` (M4).

```mermaid
sequenceDiagram
    participant Caller as Caller / Future ResearcherAgent
    participant Deep as DeepSearchService
    participant Search as TavilySearchProvider
    participant Extract as TavilyContentExtractor
    participant Tavily as Tavily API

    Caller->>Deep: run(SearchRequest)
    Deep->>Search: search(request)
    Search->>Tavily: client.search(query, max_results, topic, include_raw_content=False)
    Tavily-->>Search: raw JSON
    Search-->>Deep: SearchResponse

    Deep->>Deep: _deduplicate() (sort by score desc, strip trailing "/" on URL)
    Deep->>Deep: select top max_sources_to_extract (default 5)
    Deep->>Deep: mark unselected sources as "not_selected"

    opt selected_results is non-empty
        Deep->>Extract: extract(ExtractionRequest(urls, query))
        Extract->>Tavily: client.extract(urls, extract_depth, format="markdown", query, chunks_per_source)
        Tavily-->>Extract: raw JSON (results + failed_results)
        Extract-->>Deep: ExtractionResponse

        loop each selected ResearchSource
            alt URL in extracted_by_url
                Deep->>Deep: set content = raw_content, status = "success"
            else URL in failed_by_url
                Deep->>Deep: set status = "failed", extraction_error
            else missing from both
                Deep->>Deep: set status = "failed", extraction_error = "No extraction result..."
            end
        end
    end

    Deep-->>Caller: SearchServiceResponse(query, strategy="deep", sources)
```

> **Quick search contrast:** `QuickSearchService.run()` skips deduplication and extraction, returning all provider results immediately with `strategy="quick"`, `content=None`, and `extraction_status="not_requested"`.
