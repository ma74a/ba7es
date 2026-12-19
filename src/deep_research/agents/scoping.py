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

        # Step 2: Ask the LLM for a structured decision
        decision = self.llm.generate_structured(
            prompt=clarification_prompt,
            response_model=ClarificationDecision,
        )

        # Step 3: Stop if clarification is required
        if decision.need_clarification:
            return ScopingResult(
                clarification=decision,
            )

        # Step 4: Generate research brief
        research_prompt = build_research_brief_prompt(messages)

        research_brief = self.llm.generate_structured(
            prompt=research_prompt,
            response_model=ResearchBrief,
        )

        # Step 5: Return unified result
        return ScopingResult(
            clarification=decision,
            research_brief=research_brief,
        )
