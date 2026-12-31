"""Package for Pydantic data models shared across the research pipeline.

Responsibility:
    Mark deep_research.schemas as a package grouping data validation models
    for scoping, planning, search, extraction, execution, evidence, and analysis.
Inputs / Outputs:
    No runtime inputs or outputs; contains no executable code.
Interactions:
    Organizes schema modules imported across agents, prompts, services,
    workflows, scripts, and tests.
Out of scope:
    Does not re-export model classes or perform I/O/persistence operations.
"""
