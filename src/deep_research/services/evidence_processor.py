"""Service that splits retrieved research sources into bounded evidence passages.

Responsibility:
    Transform gathered research sources into traceable, length-bounded
    EvidencePassage chunks via process(), preferring extracted webpage
    content over snippets and counting empty sources.
Inputs / Outputs:
    Receives a ResearchExecutionResult (configured with positive
    max_passage_chars, default 1200); produces an
    EvidenceProcessingResult with per-question passages and counts.
Interactions:
    Uses ResearchExecutionResult, ResearchSource, EvidencePassage,
    QuestionEvidence, and EvidenceProcessingResult; called by
    workflows.research_graph and scripts/run_research.py.
Out of scope:
    Does not reorder sources by score, normalize internal whitespace, apply
    overlapping windows, deduplicate passages, or run LLM analysis.
"""

import re

from deep_research.schemas.evidence import (
    EvidencePassage,
    EvidenceProcessingResult,
    QuestionEvidence,
)
from deep_research.schemas.execution import ResearchExecutionResult
from deep_research.schemas.source import ResearchSource


class EvidenceProcessor:
    """Convert retrieved research sources into structured evidence passages."""
    def __init__(self, max_passage_chars: int = 1200) -> None:
        if max_passage_chars < 1:
            raise ValueError("max_passage_chars must be positive.")

        self._max_passage_chars = max_passage_chars

    def process(
        self,
        execution: ResearchExecutionResult,
    ) -> EvidenceProcessingResult:
        """Process all sources in a research execution result."""
        question_results: list[QuestionEvidence] = []

        for question_result in execution.question_results:
            passages: list[EvidencePassage] = []
            sources_without_content = 0

            for source in question_result.sources:
                source_passages = self._process_source(
                    source=source,
                    question_id=question_result.question.id,
                )

                if not source_passages:
                    sources_without_content += 1
                    continue

                passages.extend(source_passages)

            question_results.append(
                QuestionEvidence(
                    question=question_result.question,
                    passages=passages,
                    sources_processed=len(question_result.sources),
                    sources_without_content=sources_without_content,
                )
            )

        return EvidenceProcessingResult(
            research_topic=execution.research_topic,
            question_results=question_results,
        )

    def _process_source(
        self,
        source: ResearchSource,
        question_id: str,
    ) -> list[EvidencePassage]:
        """Convert one source into zero or more evidence passages."""
        if source.content and source.content.strip():
            text = source.content.strip()
            origin = "extracted_content"
        elif source.snippet and source.snippet.strip():
            text = source.snippet.strip()
            origin = "snippet"
        else:
            return []

        chunks = self._split_text(text)

        return [
            EvidencePassage(
                question_id=question_id,
                source_title=source.title,
                source_url=source.url,
                source_score=source.score,
                passage_index=index,
                text=chunk,
                content_origin=origin,
            )
            for index, chunk in enumerate(chunks)
        ]

    def _split_text(self, text: str) -> list[str]:
        """Split text into passages without exceeding the configured limit."""
        paragraphs = [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", text)
            if paragraph.strip()
        ]

        chunks: list[str] = []
        current_chunk = ""

        for paragraph in paragraphs:
            # A paragraph may be longer than the passage limit.
            if len(paragraph) > self._max_passage_chars:
                if current_chunk:
                    chunks.append(current_chunk)
                    current_chunk = ""

                chunks.extend(self._split_long_paragraph(paragraph))
                continue

            candidate = (
                f"{current_chunk}\n\n{paragraph}"
                if current_chunk
                else paragraph
            )

            if len(candidate) <= self._max_passage_chars:
                current_chunk = candidate
            else:
                chunks.append(current_chunk)
                current_chunk = paragraph

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _split_long_paragraph(self, paragraph: str) -> list[str]:
        """Split a long paragraph into word-preserving chunks."""
        words = paragraph.split()
        chunks: list[str] = []
        current_chunk = ""

        for word in words:
            candidate = (
                f"{current_chunk} {word}"
                if current_chunk
                else word
            )

            if len(candidate) <= self._max_passage_chars:
                current_chunk = candidate
                continue

            if current_chunk:
                chunks.append(current_chunk)

            # A single word longer than the limit cannot be split
            # without modifying its contents.
            if len(word) > self._max_passage_chars:
                chunks.append(word)
                current_chunk = ""
            else:
                current_chunk = word

        if current_chunk:
            chunks.append(current_chunk)

        return chunks