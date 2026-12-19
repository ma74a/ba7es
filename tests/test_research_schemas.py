
import pytest
from pydantic import ValidationError

from deep_research.schemas.research import (
    ClarificationDecision,
    ResearchBrief,
)


def test_valid_clarification_decision():
    decision = ClarificationDecision(
        need_clarification=True,
        question="Which AI domain?",
    )

    assert decision.need_clarification is True


def test_missing_clarification_question():
    with pytest.raises(ValidationError):
        ClarificationDecision(
            need_clarification=True,
        )


def test_valid_research_decision():
    decision = ClarificationDecision(
        need_clarification=False,
        verification="I'll start researching.",
    )

    assert decision.verification is not None


def test_valid_research_brief():
    brief = ResearchBrief(
        research_brief="Investigate modern RAG architectures."
    )

    assert len(brief.research_brief) >= 10
