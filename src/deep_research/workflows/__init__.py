"""Package for LangGraph research workflow definitions and shared state.

Responsibility:
    Mark deep_research.workflows as a package containing the graph builder
    and TypedDict workflow state schemas.
Inputs / Outputs:
    No runtime inputs or outputs; contains no executable code.
Interactions:
    Groups research_graph and state modules used by
    scripts/run_research.py and workflow tests.
Out of scope:
    Does not re-export symbols, instantiate agents/checkpointers, or execute a
    compiled graph.
"""
