# ba7es — Dark-Mode UML Class Diagrams

SVG class diagrams generated from the current `src/deep_research/` codebase:

## 1. Workflow, Agents & LLM Backends
Covers `build_research_graph()` (including scoping, clarification, planning, execution, evidence processing, evidence analysis, research synthesis, and report writing/assembly), `ResearchState`, the agents and services invoked by the graph, and `StructuredLLM` implementations.

![Workflow, Agents & LLM Backends](./01-workflow-agents.svg)

## 2. Search, Extraction & Execution Services
Covers `ResearchExecutor`, `QuickSearchService`, `DeepSearchService`, `SearchProvider` / `ContentExtractor` protocols, Tavily adapters, and error types.

![Search, Extraction & Execution Services](./02-search-services.svg)

## 3. Core Data Schemas & Pipeline Flow
Covers the Pydantic models moving through scoping, planning, execution, evidence processing, evidence analysis, research synthesis, and final report drafting/assembly.

![Core Data Schemas & Pipeline Flow](./03-schemas-dataflow.svg)
