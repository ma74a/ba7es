# `scripts/run_research.py` Execution Track (Current State)

This document traces every step executed when running `uv run python scripts/run_research.py`, reflecting the **actual current codebase** from CLI startup through scoping, planning, execution, evidence processing, analysis, synthesis, report writing/assembly, and terminal output.

A tracked sidecar runner, [scripts/track_run_research.py](../scripts/track_run_research.py), runs the same graph and displays the same final sections while streaming each graph node as a numbered `[TRACK]` step; this document describes the shared workflow from `run_research.py`'s perspective.

---

## High-Level Flow

```mermaid
flowchart TD
    CLI["CLI: main() in scripts/run_research.py"] --> Wiring["Load Settings & wire agents, services, InMemorySaver"]
    Wiring --> Invoke["run_interactive_session(): graph.invoke({user_query}, thread_id)"]
    Invoke --> Start((__start__))
    Start --> Scoping["scoping_node<br/>(ScopingAgent.run)"]
    Scoping --> Route{route_after_scoping<br/>clarification_question?}
    Route -- "clarification" --> Clarify["clarification_node<br/>interrupt() -> pause"]
    Clarify -- "Command(resume=answer)<br/>append clarification_history" --> Scoping
    Route -- "planning" --> Plan["planning_node<br/>(ResearchPlanner.run)"]
    Plan --> Exec["research_execution<br/>(ResearchExecutor.run)"]
    Exec --> Proc["evidence_processing<br/>(EvidenceProcessor.process)"]
    Proc --> Analyze["evidence_analysis<br/>(EvidenceAnalysisService.analyze)"]
    Analyze --> Synth["research_synthesis<br/>(ResearchSynthesisService.synthesize)"]
    Synth --> Report["report_writing<br/>(ReportWriter.write + ReportAssemblyService.assemble)"]
    Report --> End((__end__))
    End --> Display["Display plan, execution, evidence processing,<br/>analysis, synthesis & report"]
```

---

## Step-by-Step Breakdown

### Step 0 — CLI Input, Configuration & Wiring
File: [scripts/run_research.py](../scripts/run_research.py)

1. `argparse.ArgumentParser` parses an optional positional `query`. If omitted, `main()` prompts via `input("What would you like to research? ")`. Empty/whitespace input exits with `SystemExit("Research query cannot be empty.")`.
2. `get_settings()` ([config.py](../src/deep_research/config.py)) loads env vars / `.env` (UTF-8, `extra="ignore"`), requiring:
   - `GEMINI_API_KEY` (`SecretStr`)
   - `GEMINI_MODEL` (`str`)
   - `TAVILY_API_KEY` (`SecretStr`)
   - *(Defaults also defined for `ollama_model` and `ollama_host`, unused here.)*
3. Constructs and wires all dependencies:

   | Component | Implementation | Key Defaults / Settings |
   | :--- | :--- | :--- |
   | LLM | `LangChainGeminiLLM` ([langchain_gemini.py](../src/deep_research/llms/langchain_gemini.py)) | `ChatGoogleGenerativeAI`, `temperature=0`, `with_structured_output(..., method="json_schema")` |
   | Scoping | `ScopingAgent(llm)` ([scoping.py](../src/deep_research/agents/scoping.py)) | Shared Gemini LLM |
   | Planning | `ResearchPlanner(llm)` ([planner.py](../src/deep_research/agents/planner.py)) | Shared Gemini LLM |
   | Search provider | `TavilySearchProvider(api_key)` ([tavily.py](../src/deep_research/services/tavily.py)) | `include_raw_content=False` |
   | Content extractor | `TavilyContentExtractor(api_key)` ([tavily_extraction.py](../src/deep_research/services/tavily_extraction.py)) | `format="markdown"`, sends `query` + `chunks_per_source` together when `query` is set |
   | Quick search | `QuickSearchService(search_provider)` ([quick_search.py](../src/deep_research/services/quick_search.py)) | Snippets only (`extraction_status="not_requested"`) |
   | Deep search | `DeepSearchService(search_provider, content_extractor)` ([deep_search.py](../src/deep_research/services/deep_search.py)) | `max_sources_to_extract=5` |
   | Executor | `ResearchExecutor(quick_search, deep_search)` ([research_executor.py](../src/deep_research/services/research_executor.py)) | Sequential per-question / per-query |
   | Evidence processor | `EvidenceProcessor()` ([evidence_processor.py](../src/deep_research/services/evidence_processor.py)) | `max_passage_chars=1200` |
   | Evidence analyzer | `EvidenceAnalyzer(llm)` ([evidence_analyzer.py](../src/deep_research/agents/evidence_analyzer.py)) | Shared Gemini LLM |
   | Analysis service | `EvidenceAnalysisService(analyzer)` ([evidence_analysis.py](../src/deep_research/services/evidence_analysis.py)) | Sequential per-question |
   | Synthesizer | `ResearchSynthesizer(llm)` ([research_synthesizer.py](../src/deep_research/agents/research_synthesizer.py)) | Shared Gemini LLM |
   | Synthesis service | `ResearchSynthesisService(synthesizer)` ([research_synthesis.py](../src/deep_research/services/research_synthesis.py)) | Validates question/evidence references |
   | Report writer | `ReportWriter(llm)` ([report_writer.py](../src/deep_research/agents/report_writer.py)) | Shared Gemini LLM; validates inline evidence references |
   | Report assembly | `ReportAssemblyService()` ([report_assembly.py](../src/deep_research/services/report_assembly.py)) | Deduplicates references by normalized URL and replaces markers |
   | Checkpointer | `InMemorySaver()` | In-memory only (not persisted across restarts) |

4. Calls `build_research_graph(...)` ([research_graph.py](../src/deep_research/workflows/research_graph.py)) with scoping, planner, executor, evidence processor, evidence analysis service, research synthesis service, report writer, report assembly service, and checkpointer; compiles the LangGraph `StateGraph(ResearchState)`.

---

### Step 1 — Interactive Session Bootstrap
Function: `run_interactive_session(graph, user_query)` in [scripts/run_research.py](../scripts/run_research.py)

1. Generates a fresh thread config: `{"configurable": {"thread_id": str(uuid4())}}`.
2. Calls `graph.invoke({"user_query": user_query}, config=config)`.
3. Enters a `while result.get("__interrupt__"):` loop that pauses for terminal input whenever `clarification_node` interrupts, and resumes the same thread with `Command(resume=answer)`.
4. The tracked sidecar ([scripts/track_run_research.py](../scripts/track_run_research.py)) instead iterates `graph.stream(..., stream_mode="updates")`, prints each node's update under `[TRACK] Step N`, and fetches the final state via `graph.get_state(config).values`.

---

### Step 2 — Scoping (`scoping_node`)
Files: [research_graph.py](../src/deep_research/workflows/research_graph.py), [scoping.py](../src/deep_research/agents/scoping.py), [prompts/scoping.py](../src/deep_research/prompts/scoping.py), [schemas/research.py](../src/deep_research/schemas/research.py)

1. `build_scoping_message(state)` formats the conversation history as:
   - `User: <user_query>`
   - followed by `Assistant: <question>` / `User: <answer>` pairs from `clarification_history`.
2. `ScopingAgent.run(messages)`:
   - **LLM Call #1:** `build_clarification_prompt(messages)` → structured `ClarificationDecision` (`need_clarification`, `question`, `verification`).
   - Validates invariant: `question` required if `need_clarification=True`; `verification` required if `False`.
   - If `need_clarification=True`, returns `ScopingResult(clarification=decision, research_brief=None)` immediately.
   - **LLM Call #2 (only when ready):** `build_research_brief_prompt(messages)` → structured `ResearchBrief` (`research_brief`, `min_length=10`).
   - Returns `ScopingResult(clarification=decision, research_brief=research_brief)`.
3. Prints the raw `ScopingResult` to stdout (debug print currently inside `scoping_node`).
4. State update written to `ResearchState`:
   - Needs clarification → `{"clarification_question": ..., "verification": ...}`
   - Ready → `{"research_brief": ..., "clarification_question": None, "verification": ...}`

---

### Step 3 — Routing & Clarification Loop (`route_after_scoping` → `clarification_node`)
File: [research_graph.py](../src/deep_research/workflows/research_graph.py)

- `route_after_scoping(state)` checks `state.get("clarification_question")`:
  - Truthy → `"clarification"` → `clarification_node`
  - Falsy/None → `"planning"` → `planning_node`
- `clarification_node(state)`:
  1. Calls LangGraph `interrupt({"question": ..., "verification": ..., "instruction": "Please provide your clarification."})`.
  2. `run_interactive_session` prints the question (and `Reason: <verification>` if present), collects a non-empty answer via `input()`, and invokes `Command(resume=answer)`.
  3. Validates `answer` is a non-empty string (raises `ValueError` otherwise).
  4. Appends `{"question": ..., "answer": answer.strip()}` to `clarification_history` and resets `clarification_question` to `None`.
  5. Edge goes back to `scoping_node` for re-evaluation. *(There is currently no hard cap on clarification rounds.)*

---

### Step 4 — Planning (`planning_node`)
Files: [planner.py](../src/deep_research/agents/planner.py), [prompts/planning.py](../src/deep_research/prompts/planning.py), [schemas/planning.py](../src/deep_research/schemas/planning.py)

1. Calls `research_planner.run(research_brief=state["research_brief"])`.
2. **LLM Call:** `build_research_planning_prompt(research_brief)` → structured `ResearchPlan`:
   - `research_topic` (`min_length=3`)
   - `questions` (1–10 `ResearchQuestion`s, unique `id` validated by `model_validator`)
   - Each question has: `id`, `question`, `objective`, `search_queries` (1–5 strings, `min_length=3`), `search_strategy` (`"quick" | "deep"`, default `"deep"`).
3. Writes `{"research_plan": research_plan}` to state and transitions to `research_execution`.

---

### Step 5 — Research Execution (`research_execution`)
Files: [research_executor.py](../src/deep_research/services/research_executor.py), [quick_search.py](../src/deep_research/services/quick_search.py), [deep_search.py](../src/deep_research/services/deep_search.py), [schemas/execution.py](../src/deep_research/schemas/execution.py), [schemas/source.py](../src/deep_research/schemas/source.py)

1. Iterates **sequentially** over `plan.questions` (no concurrency).
2. For each question, picks the search service from `question.search_strategy`:
   - **`"quick"` → `QuickSearchService.run(SearchRequest(query=query))`:**
     - Calls `TavilySearchProvider.search` (`max_results=5`, `topic="general"`, `include_raw_content=False`).
     - Wraps each hit as `ResearchSource` with `content=None`, `extraction_status="not_requested"`.
   - **`"deep"` → `DeepSearchService.run(SearchRequest(query=query))`:**
     1. Calls `TavilySearchProvider.search` (`max_results=5`, `topic="general"`, `include_raw_content=False`).
     2. `_deduplicate`: sorts by `score` descending and deduplicates by `str(url).rstrip("/")`.
     3. Selects top `max_sources_to_extract` (default `5`); marks the rest `extraction_status="not_selected"`.
     4. If any selected, calls `TavilyContentExtractor.extract(ExtractionRequest(urls=..., query=request.query))` (`extract_depth="basic"`, `chunks_per_source=3`, `format="markdown"`).
     5. Merges extraction results by normalized URL:
        - Found in `results` → sets `content=raw_content`, `extraction_status="success"`.
        - Found in `failed_results` → `extraction_status="failed"`, `extraction_error=item.error`.
        - Missing from both → `extraction_status="failed"`, `extraction_error="No extraction result returned by provider."`.
3. Deduplicates sources **within each question** across its queries by `str(source.url).rstrip("/")`, keeping the highest `score`. *(No cross-question deduplication.)*
4. Writes `{"research_execution": ResearchExecutionResult}` (with `total_questions` and `total_sources` properties).
5. Note: `ResearchSource.url` uses a `@field_serializer` converting `HttpUrl` → `str` so LangGraph's msgpack checkpointer can serialize state.

---

### Step 6 — Evidence Processing (`evidence_processing`)
Files: [evidence_processor.py](../src/deep_research/services/evidence_processor.py), [schemas/evidence.py](../src/deep_research/schemas/evidence.py)

Pure Python (no LLM or external API calls).

1. Iterates over each `ResearchQuestionResult` and its `sources`.
2. Selects text per source:
   - Prefers `source.content.strip()` → `content_origin="extracted_content"`
   - Falls back to `source.snippet.strip()` → `content_origin="snippet"`
   - If neither has non-whitespace text → skips source and increments `sources_without_content`.
3. Splits text into chunks ≤ `max_passage_chars` (default `1200`):
   - Splits on blank lines (`\n\s*\n`) and packs paragraphs up to the character limit.
   - Any single paragraph exceeding the limit is word-split via `_split_long_paragraph` (a single word longer than the limit is kept intact).
4. Creates `EvidencePassage` objects, each with a freshly generated UUID `evidence_id`, `question_id`, `source_title`, `source_url` (serialized as `str`), `source_score`, `passage_index`, `text`, and `content_origin`.
5. Writes `{"evidence_processing": EvidenceProcessingResult}` (with `total_passages` and `total_sources_processed` properties).

---

### Step 7 — Evidence Analysis (`evidence_analysis`)
Files: [evidence_analysis.py](../src/deep_research/services/evidence_analysis.py), [evidence_analyzer.py](../src/deep_research/agents/evidence_analyzer.py), [prompts/analysis.py](../src/deep_research/prompts/analysis.py), [schemas/analysis.py](../src/deep_research/schemas/analysis.py)

1. `EvidenceAnalysisService.analyze(evidence)` loops **sequentially** over `evidence.question_results`.
2. For each question, `EvidenceAnalyzer.analyze(question, passages)`:
   - **No passages:** skips the LLM and returns `QuestionAnalysis(question_id=question.id, insufficient_evidence=True, evidence_gaps=["No usable evidence was retrieved for this question."])`.
   - **Has passages:**
     - **LLM Call (1 per non-empty question):** `build_evidence_analysis_prompt(question, passages)` → structured `QuestionAnalysis` (`question_id`, `findings`, `conflicts`, `evidence_gaps`, `insufficient_evidence`).
     - Schema rules: each `ResearchFinding` requires `evidence_ids` (`min_length=1`) and `confidence` (`"low" | "medium" | "high"`); each `EvidenceConflict` requires `evidence_ids` (`min_length=2`).
     - Integrity checks (raise `ValueError` on failure):
       - `_validate_question_id`: returned `question_id` must match `question.id`.
       - `_validate_evidence_references`: every cited `evidence_id` across `findings` and `conflicts` must exist in the input passages.
3. Aggregates into `ResearchAnalysisResult` (`research_topic`, `question_analyses`, properties `total_findings` and `total_conflicts`) and writes `{"research_analysis": analysis}`.
4. Transitions to `research_synthesis`.

---

### Step 8 — Research Synthesis (`research_synthesis`)
Files: [research_synthesis.py](../src/deep_research/services/research_synthesis.py), [research_synthesizer.py](../src/deep_research/agents/research_synthesizer.py), [prompts/synthesis.py](../src/deep_research/prompts/synthesis.py), [schemas/synthesis.py](../src/deep_research/schemas/synthesis.py)

1. `research_synthesis_node` reads `state["research_plan"]` and `state["research_analysis"]` and calls `research_synthesis_service.synthesize(plan=..., analysis=...)`.
2. `ResearchSynthesizer.synthesize(plan, analysis)`:
   - Builds known plan question IDs and analyzed question IDs; raises `ValueError` if analyses contain question IDs absent from the plan.
   - **No analyses:** skips the LLM and returns a fallback `ResearchSynthesisResult` with the plan topic, an explanation that no reliable answer could be produced, and an evidence gap noting no analyses were available.
   - **With analyses:**
     - **LLM Call:** `build_research_synthesis_prompt(plan, analysis)` → structured `ResearchSynthesisResult` (`research_topic`, `overall_answer`, `findings`, `unresolved_conflicts`, `evidence_gaps`, `limitations`).
     - `_validate_research_topic`: returned topic must exactly match `plan.research_topic`.
     - `_validate_references`: every cited evidence ID (from findings and unresolved conflicts) must exist in prior analyses, and every cited question ID must exist in the plan; otherwise raises `ValueError`.
3. Writes `{"research_synthesis": synthesis}` and transitions to `report_writing`.

---

### Step 9 — Report Writing & Assembly (`report_writing`)
Files: [report_writer.py](../src/deep_research/agents/report_writer.py), [report_assembly.py](../src/deep_research/services/report_assembly.py), [prompts/report.py](../src/deep_research/prompts/report.py), [schemas/report.py](../src/deep_research/schemas/report.py)

1. `report_writing_node` reads `state["research_synthesis"]` and `state["evidence_processing"]`, then:
   - Calls `report_writer.write(synthesis=..., evidence=...)`.
   - Calls `report_assembly_service.assemble(draft=..., evidence=...)`.
2. `ReportWriter.write(synthesis, evidence)`:
   - Collects all available passage `evidence_id`s from `evidence.question_results`.
   - **LLM Call:** `build_report_writing_prompt(synthesis, evidence)` → structured `ReportDraft` (`title`, `executive_summary`, `sections`, `conclusion`, `limitations`).
   - `_validate_evidence_references`: scans inline `[[evidence_id]]` markers in executive summary, section contents, and conclusion (accepting comma/space-separated IDs inside a marker as a fallback) plus each section's `evidence_ids`; raises `ValueError` if any ID is not among the collected passages.
3. `ReportAssemblyService.assemble(draft, evidence)`:
   - Builds an `evidence_id → EvidencePassage` lookup and re-validates referenced IDs, raising `ValueError` on unknowns.
   - Collects ordered unique evidence IDs from report text markers then section `evidence_ids`.
   - Builds numbered `ReportReference` entries, deduplicating by normalized URL (`str(source_url).rstrip("/")`) while merging evidence IDs per source.
   - Replaces inline `[[evidence_id]]` markers with numeric citations (`[1]` or `[n, m]`).
   - Returns `ResearchReport` (`title`, `executive_summary`, section contents with numeric citations, `conclusion`, `limitations`, `references`). `ReportReference.source_url` serializes to `str` for msgpack checkpoint compatibility.
4. Writes `{"research_report": report}` and transitions to `END`.

---

### Step 10 — Terminal Display
Function: `main()` in [scripts/run_research.py](../scripts/run_research.py)

- If `result.get("research_plan")` is truthy, prints six formatted sections in sequence:
  1. `display_research_plan(result)`
  2. `display_research_execution(result)`
  3. `display_evidence_processing(result)`
  4. `display_research_analysis(result)`
  5. `display_research_synthesis(result)`
  6. `display_research_report(result)`
- Otherwise prints `"The research workflow finished without a plan."`.

---

## `ResearchState` Evolution

| Field | Defined in | Written by |
| :--- | :--- | :--- |
| `user_query` | `state.py` | `run_interactive_session` / `run_tracked_session` (initial input) |
| `clarification_question` | `state.py` | `scoping_node` (set/cleared), `clarification_node` (cleared) |
| `verification` | `state.py` | `scoping_node` |
| `clarification_history` | `state.py` | `clarification_node` (appends `{question, answer}`) |
| `research_brief` | `state.py` | `scoping_node` (when `need_clarification=False`) |
| `research_plan` | `state.py` | `planning_node` |
| `research_execution` | `state.py` | `research_execution` |
| `evidence_processing` | `state.py` | `evidence_processing` |
| `research_analysis` | `state.py` | `evidence_analysis` |
| `research_synthesis` | `state.py` | `research_synthesis` |
| `research_report` | `state.py` | `report_writing` |

---

## LLM & External API Call Summary

For a single run with `R` clarification rounds (before proceeding) and `Q_nonempty` questions that produce ≥ 1 passage:

| Stage | LLM Calls | Tavily Search Calls | Tavily Extract Calls |
| :--- | :--- | :--- | :--- |
| Scoping (asking clarification × `R`) | `R` (`ClarificationDecision`) | 0 | 0 |
| Scoping (final pass) | `2` (`ClarificationDecision` + `ResearchBrief`) | 0 | 0 |
| Planning | `1` (`ResearchPlan`) | 0 | 0 |
| Research Execution | 0 | `sum(len(q.search_queries))` | `sum(len(q.search_queries) for deep q with >=1 result)` |
| Evidence Processing | 0 | 0 | 0 |
| Evidence Analysis | `Q_nonempty` (`QuestionAnalysis`) | 0 | 0 |
| Research Synthesis | `1` (`ResearchSynthesisResult`) when analyses exist, else `0` | 0 | 0 |
| Report Writing | `1` (`ReportDraft`) | 0 | 0 |
| **Total** | **`R + 5 + Q_nonempty`** (minus 1 if no analyses exist) | **1 per planned query** | **up to 1 per deep query** |

---

## Current Boundaries & Known Gaps

- **Terminal-only report output:** The assembled `ResearchReport` is printed to stdout; it is not written to a file or rendered as markdown/HTML.
- **In-memory checkpointing only:** `InMemorySaver` does not persist runs across process restarts.
- **No error recovery / retries in CLI:** `LLMProviderError`, `LLMResponseError`, `SearchProviderError`, `ExtractionProviderError`, and `ValueError` (from `clarification_node`, `EvidenceAnalyzer`, `ResearchSynthesizer`, `ReportWriter`, or `ReportAssemblyService` ID/topic checks) surface directly as tracebacks.
- **No clarification round cap:** The `scoping_node` ↔ `clarification_node` loop continues until `need_clarification=False`.
- **Sequential execution:** Questions and queries run one at a time inside `ResearchExecutor`, `EvidenceAnalysisService`, and synthesis/report stages.
- **Reference integrity checks are structural:** Validators ensure cited IDs/topics exist, but do not verify that a cited passage semantically supports the claim or that the model followed every prompt rule.
- **Other docs may lag behind:** Check [docs/diagrams/README.md](./diagrams/README.md) and [docs/diagrams/research_graph.md](./diagrams/research_graph.md) for the latest diagrams; older C4 dynamic docs may reflect earlier snapshots.
