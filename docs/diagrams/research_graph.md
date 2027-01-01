# Research Graph Diagram

Generated directly from `build_research_graph()` in [research_graph.py](../src/deep_research/workflows/research_graph.py) via `graph.get_graph().draw_mermaid()`.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	scoping_node(scoping_node)
	clarification_node(clarification_node)
	planning_node(planning_node)
	evidence_processing(evidence_processing)
	research_execution(research_execution)
	evidence_analysis(evidence_analysis)
	research_synthesis(research_synthesis)
	report_writing(report_writing)
	__end__([<p>__end__</p>]):::last
	__start__ --> scoping_node;
	clarification_node --> scoping_node;
	evidence_analysis --> research_synthesis;
	evidence_processing --> evidence_analysis;
	planning_node --> research_execution;
	research_execution --> evidence_processing;
	research_synthesis --> report_writing;
	scoping_node -. &nbsp;clarification&nbsp; .-> clarification_node;
	scoping_node -. &nbsp;planning&nbsp; .-> planning_node;
	report_writing --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## Regenerating

```bash
uv run python -c "from deep_research.workflows.research_graph import build_research_graph; g = build_research_graph(None, None, None, None, None, None, None, None); print(g.get_graph().draw_mermaid())"
```
