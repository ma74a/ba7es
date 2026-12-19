from pydantic import BaseModel, Field, model_validator


class ClarificationDecision(BaseModel):
    """Represent if user decision is need clarification or not"""
    need_clarification: bool=Field(
        description="Whether additional information is needed from the user."
    )
    question: str | None=Field(
        default=None,
        description="The clarification question to ask the user."
    )
    verification: str | None=Field(
        default=None,
        description="A confirmation message when research can proceed."
    )

    # After creating and validating the model's fields, 
    # execute this function to perform additional validation.
    @model_validator(mode="after")
    def validate_decision(self):
        """Ensure the appropriate response exists for each decision."""

        if self.need_clarification and not self.question:
            raise ValueError(
                "A clarification question is required."
            )

        if not self.need_clarification and not self.verification:
            raise ValueError(
                "A verification message is required."
            )

        return self

class ResearchBrief(BaseModel):
    """Represent the generated brief from conversation"""
    research_brief: str=Field(
        min_length=10,
        description=(
            "A detailed research brief that defines "
            "the topic and guides subsequent research."
        )
    )


class ScopingResult(BaseModel):
    """Represent the result of the scoping workflow."""
    clarification: ClarificationDecision
    research_brief: ResearchBrief=Field(
        default=None,
        description="Generated research brief when the request is ready"
    )

    @model_validator(mode="after")
    def validate_result(self):
        """Ensure the result matches the clarification decision."""

        if self.clarification.need_clarification:
            if self.research_brief is not None:
                raise ValueError(
                    "Research brief must not exist when clarification is needed."
                )

        elif self.research_brief is None:
            raise ValueError(
                "Research brief is required when clarification is not needed."
            )

        return self
