"""Prompt templates and builders for clarification checks and research brief creation.

Responsibility:
    Provide CLARIFICATION_PROMPT and RESEARCH_BRIEF_PROMPT along with
    helper functions to inject conversation history and the current ISO date.
Inputs / Outputs:
    build_clarification_prompt and build_research_brief_prompt receive
    messages: str and inject get_current_date(); each returns a
    formatted prompt string.
Interactions:
    Uses datetime.date from the standard library; called by
    ScopingAgent and tested in tests/test_scoping_prompts.py.
Out of scope:
    Does not call an LLM, format multi-turn message arrays into strings, or
    validate ClarificationDecision / ResearchBrief outputs.
"""

from datetime import date


CLARIFICATION_PROMPT = """
You are a research scoping assistant.

Your task is to determine whether the user's research request
contains enough information to begin research.

<conversation_history>
{messages}
</conversation_history>

Today's date: {current_date}

## Decision Guidelines

1. Understand the user's actual research objective.
2. Identify ambiguities that could significantly change the research.
3. Do not ask unnecessary questions.
4. Do not ask for information already provided.
5. If a clarification question was already asked and answered,
   do not repeat it.
6. Broad research topics are acceptable. Do not demand
   unnecessary specificity.
7. Do not invent missing user preferences.

## Output Requirements

Return a structured decision matching the provided schema.

If clarification is needed:
- Set need_clarification to true.
- Provide one concise, useful question.
- Set verification to null.

If clarification is not needed:
- Set need_clarification to false.
- Set question to null.
- Provide a concise verification message summarizing
  your understanding of the request.

Do not generate the research brief yet.
"""


RESEARCH_BRIEF_PROMPT = """
You are a research planning assistant.

Your task is to transform the conversation history into
a detailed research brief for a downstream research agent.

<conversation_history>
{messages}
</conversation_history>

Today's date: {current_date}

## Guidelines

### 1. Preserve the user's intent
Include all important requirements, constraints,
preferences, and objectives explicitly provided by the user.

### 2. Maximize useful specificity
Translate vague requests into concrete research dimensions
where possible without changing the user's intent.

### 3. Separate requirements from considerations
Clearly distinguish:
- Explicit user requirements.
- Additional research dimensions worth investigating.
- Unspecified preferences that must not be assumed.

### 4. Avoid assumptions
Never invent:
- Budgets.
- Geographic restrictions.
- Preferred technologies.
- Time constraints.
- Personal preferences.

Treat unspecified dimensions as open considerations.

### 5. Source preferences
When appropriate:
- Prefer official documentation and primary sources
  for technical research.
- Prefer original academic papers for scientific research.
- Prefer sources in the requested language.

### 6. Make the brief actionable
The downstream researcher must be able to understand:
- What needs to be investigated.
- Which dimensions should be compared.
- What questions need answers.
- Which constraints must be respected.

## Output Requirements

Return a structured response matching the ResearchBrief schema.

Write the brief as a clear, comprehensive research instruction.
Do not answer the research question yourself.
"""


def get_current_date() -> str:
    """Return today's date in ISO format."""
    return date.today().isoformat()


def build_clarification_prompt(messages: str) -> str:
    """Build the clarification prompt from conversation history."""
    return CLARIFICATION_PROMPT.format(
        messages=messages,
        current_date=get_current_date(),
    )


def build_research_brief_prompt(messages: str) -> str:
    """Build the research brief prompt from conversation history."""
    return RESEARCH_BRIEF_PROMPT.format(
        messages=messages,
        current_date=get_current_date(),
    )
