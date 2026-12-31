"""Agent that checks if user clarification is needed and produces a research brief.

Responsibility:
    Gate research entry by asking the LLM whether the user's conversation is
    clear enough to proceed, generating a detailed research brief only when no
    clarification is required.
Inputs / Outputs:
    Receives formatted conversation history (messages: str); produces a
    ScopingResult containing a ClarificationDecision and, when ready,
    a ResearchBrief.
Interactions:
    Depends on the StructuredLLM protocol, build_clarification_prompt,
    build_research_brief_prompt, and schemas in
    deep_research.schemas.research.
Out of scope:
    Does not manage conversation state or user I/O interrupts, execute
    planning/search, or loop over multiple clarification rounds itself.
"""

from deep_research.schemas.research import (
    ClarificationDecision,
    ResearchBrief,
    ScopingResult
)
from deep_research.prompts.scoping import (
    build_clarification_prompt,
    build_research_brief_prompt
)
from deep_research.llms.base import StructuredLLM


class ScopingAgent:
    """Handle user clarification and research brief generation."""
    def __init__(self, llm: StructuredLLM):
        self.llm = llm

    def run(self, messages: str) -> ScopingResult:
        """
        Determine whether clarification is needed.
        If the request is sufficiently clear, generate a research brief.
        """
        # Step 1: Build clarification prompt
        clarification_prompt = build_clarification_prompt(messages)
        # print("Clarification prompt")
        # print(clarification_prompt)
        # print(30*"=")

        # Step 2: Ask the LLM for a structured decision
        decision = self.llm.generate_structured(
            prompt=clarification_prompt,
            response_model=ClarificationDecision,
        )
        # print("decision")
        # print(decision)
        # print(30*"=")

        # Step 3: Stop if clarification is required
        if decision.need_clarification:
            return ScopingResult(
                clarification=decision,
            )

        # Step 4: Generate research brief
        research_prompt = build_research_brief_prompt(messages)
        # print("research prompt")
        # print(research_prompt)
        # print(30*"=")

        research_brief = self.llm.generate_structured(
            prompt=research_prompt,
            response_model=ResearchBrief,
        )
        # print("research brief")
        # print(research_brief)
        # print(30*"=")

        # Step 5: Return unified result
        return ScopingResult(
            clarification=decision,
            research_brief=research_brief,
        )
