"""Package for structured LLM provider interfaces and adapters.

Responsibility:
    Mark deep_research.llms as a package grouping the StructuredLLM
    protocol, LLM exception hierarchy, and concrete provider adapters.
Inputs / Outputs:
    No runtime inputs or outputs; contains no executable code.
Interactions:
    Organizes base, gemini, langchain_gemini, and ollama for
    agents, scripts, and tests.
Out of scope:
    Does not re-export providers, choose a default backend, or read API keys.
"""
