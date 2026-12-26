from pydantic import BaseModel, Field, model_validator
from typing import Literal, List, Annotated


class ResearchQuestion(BaseModel):
    """Focused question that contribute the overall search"""
    """Defines one focused research task"""
    id: str
    question: str
    objective: str
    search_queries: list[Annotated[str, Field(min_length=3)]] = Field(
        min_length=1,
        max_length=5,
    )
    search_strategy: Literal["quick", "deep"] = "deep"


class ResearchPlan(BaseModel):
    """A structured plan that guides the research process."""
    """Organizes all research tasks for a topic"""
    research_topic: str = Field(min_length=3)
    questions: List[ResearchQuestion] = Field(
        min_length=1,
        max_length=10,
    )

    @model_validator(mode="after")
    def validate_unique_question_ids(self):
        """Ensure every research question has a unique ID."""
        question_ids = [question.id for question in self.questions]

        if len(question_ids) != len(set(question_ids)):
            raise ValueError("Research question IDs must be unique.")

        return self