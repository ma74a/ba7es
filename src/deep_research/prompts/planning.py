"""Prompt template and builder for decomposing a research brief into a plan.

Responsibility:
    Define RESEARCH_PLANNING_PROMPT (guidelines for question count, 1-5
    queries per question, and quick/deep strategy selection) and inject
    runtime inputs into it.
Inputs / Outputs:
    build_research_planning_prompt receives research_brief: str and
    reads date.today().isoformat(); returns a formatted prompt string.
Interactions:
    Uses datetime.date from the standard library; called by
    ResearchPlanner.
Out of scope:
    Does not invoke an LLM, validate the resulting ResearchPlan schema, or
    check the brief for missing clarification.
"""

from datetime import date

RESEARCH_PLANNING_PROMPT = """
You are an expert research planner.

Your task is to transform a research brief into a structured
research plan.

Today's date: {current_date}

## Research Brief

{research_brief}

## Instructions

1. Understand the main research objective and scope.
2. Break the research into focused, answerable research questions.
3. Ensure the questions collectively address the research objective.
4. Avoid overlapping or redundant questions.
5. Arrange questions in a logical research order.
6. Generate relevant search queries for every question.
7. Each question must have between 1 and 5 search queries.
8. Choose an appropriate search strategy for each question:
   - "quick": For straightforward questions that need limited investigation.
   - "deep": For complex questions requiring detailed investigation
     and stronger evidence.
9. Prioritize authoritative and reliable information.
10. Do not introduce unrelated topics or expand beyond the brief.

## Research Question Guidelines

Each question must include:

- id: A unique identifier such as Q1, Q2, Q3.
- question: A clear, focused research question.
- objective: What this question aims to discover and why it matters.
- search_queries: Search queries that can help answer the question.
- search_strategy: Either "quick" or "deep".

## Planning Guidelines

- Create enough questions to cover the brief, but avoid unnecessary
  decomposition.
- Prefer 3–7 questions for a typical research brief.
- Complex topics may require more questions.
- Simple topics may require fewer questions.
- Questions should be independently researchable where possible.
- Preserve explicit requirements and constraints from the brief.
- Do not assume preferences or requirements that the user did not state.

Return only the structured research plan matching the requested schema.
"""


def build_research_planning_prompt(research_brief: str) -> str:
    """Build a research planning prompt from a research brief."""

    return RESEARCH_PLANNING_PROMPT.format(
        current_date=date.today().isoformat(),
        research_brief=research_brief,
    )
