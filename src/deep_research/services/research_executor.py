"""Service that executes a ResearchPlan via quick/deep search and deduplicates sources.

Responsibility:
    Run every planned research question by dispatching its search queries to
    either QuickSearchService or DeepSearchService and keeping the
    highest-scoring source per normalized URL within each question.
Inputs / Outputs:
    Receives a ResearchPlan; produces a ResearchExecutionResult with
    per-question executed queries and deduplicated ResearchSource lists.
Interactions:
    Depends on QuickSearchService, DeepSearchService,
    SearchRequest, ResearchPlan, ResearchQuestion,
    ResearchSource, ResearchQuestionResult, and
    ResearchExecutionResult; called by workflows.research_graph.
Out of scope:
    Does not generate plans, execute queries concurrently, deduplicate sources
    across different questions, or split text into evidence passages.
"""

from deep_research.schemas.execution import (
    ResearchExecutionResult,
    ResearchQuestionResult,
)
from deep_research.schemas.planning import ResearchPlan, ResearchQuestion
from deep_research.schemas.search import SearchRequest
from deep_research.schemas.source import ResearchSource
from deep_research.services.deep_search import DeepSearchService
from deep_research.services.quick_search import QuickSearchService


class ResearchExecutor:
    """Execute planned research questions using search services."""
    def __init__(
        self,
        quick_search: QuickSearchService,
        deep_search: DeepSearchService,
    ) -> None:
        self._quick_search = quick_search
        self._deep_search = deep_search

    def run(self, plan: ResearchPlan) -> ResearchExecutionResult:
        """Execute all research questions in a research plan."""
        question_results = [
            self._execute_question(question)
            for question in plan.questions
        ]

        return ResearchExecutionResult(
            research_topic=plan.research_topic,
            question_results=question_results,
        )


    def _execute_question(
        self,
        question: ResearchQuestion,
    ) -> ResearchQuestionResult:
        """Execute all search queries associated with one question."""
        # init object for which quick or deep search
        search_service = (
            self._quick_search
            if question.search_strategy == "quick"
            else self._deep_search
        )

        sources_by_url: dict[str, ResearchSource] = {}
        executed_queries: list[str] = []
        for query in question.search_queries:
            response = search_service.run(
                SearchRequest(query=query)
            )

            executed_queries.append(query)

            for source in response.sources:
                normalized_url = str(source.url).rstrip("/")

                existing_source = sources_by_url.get(normalized_url)

                if (
                    existing_source is None
                    or source.score > existing_source.score
                ):
                    sources_by_url[normalized_url] = source

        return ResearchQuestionResult(
            question=question,
            executed_queries=executed_queries,
            sources=list(sources_by_url.values()),
        )