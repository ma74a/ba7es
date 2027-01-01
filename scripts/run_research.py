"""Interactive CLI runner for the full LangGraph deep research workflow.

Responsibility:
    Wire together all production agents, search/extraction services, evidence
    analysis, research synthesis, report writing/assembly, and the LangGraph
    workflow, then drive interactive clarification turns and display the final
    outputs in the terminal.
Inputs / Outputs:
    Receives a research topic via positional CLI argument or stdin (plus
    interactive clarification answers); prints formatted plan, execution,
    evidence-processing, research-analysis, research-synthesis, and
    research-report sections to stdout.
Interactions:
    Connects get_settings, LangChainGeminiLLM, ScopingAgent, ResearchPlanner,
    EvidenceAnalyzer, ResearchSynthesizer, ReportWriter, TavilySearchProvider,
    TavilyContentExtractor, QuickSearchService, DeepSearchService,
    ResearchExecutor, EvidenceProcessor, EvidenceAnalysisService,
    ResearchSynthesisService, ReportAssemblyService, build_research_graph,
    and InMemorySaver.
Out of scope:
    Does not write the report to a file, persist checkpoints across process
    restarts, or expose a non-interactive API/UI.
"""

import argparse
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from deep_research.agents.evidence_analyzer import EvidenceAnalyzer
from deep_research.agents.planner import ResearchPlanner
from deep_research.agents.report_writer import ReportWriter
from deep_research.agents.research_synthesizer import ResearchSynthesizer
from deep_research.agents.scoping import ScopingAgent
from deep_research.config import get_settings
from deep_research.llms.langchain_gemini import LangChainGeminiLLM
from deep_research.services.deep_search import DeepSearchService
from deep_research.services.evidence_analysis import EvidenceAnalysisService
from deep_research.services.evidence_processor import EvidenceProcessor
from deep_research.services.quick_search import QuickSearchService
from deep_research.services.report_assembly import ReportAssemblyService
from deep_research.services.research_executor import ResearchExecutor
from deep_research.services.research_synthesis import ResearchSynthesisService
from deep_research.services.tavily import TavilySearchProvider
from deep_research.services.tavily_extraction import TavilyContentExtractor
from deep_research.workflows.research_graph import build_research_graph


def display_research_plan(result: dict) -> None:
    """Display the generated research plan."""

    plan = result["research_plan"]

    print("\n" + "=" * 60)
    print("RESEARCH PLAN")
    print("=" * 60)

    print(f"\nTopic: {plan.research_topic}")

    for question in plan.questions:
        print(f"\n[{question.id}] {question.question}")
        print(f"Objective: {question.objective}")
        print(f"Strategy: {question.search_strategy}")

        print("Search queries:")
        for query in question.search_queries:
            print(f"  - {query}")

    print("\n" + "=" * 60)


def display_research_execution(result: dict) -> None:
    """Display executed search results for the research plan."""
    execution = result.get("research_execution")
    if execution is None:
        print("\nNo research execution results were returned.")
        return

    print("\n" + "=" * 60)
    print("RESEARCH EXECUTION")
    print("=" * 60)
    print(f"\nTopic: {execution.research_topic}")
    print(f"Questions executed: {execution.total_questions}")
    print(f"Sources gathered: {execution.total_sources}")

    for question_result in execution.question_results:
        question = question_result.question
        print(f"\n[{question.id}] {question.question}")
        print(f"Executed queries: {len(question_result.executed_queries)}")
        for query in question_result.executed_queries:
            print(f"  - {query}")

        print(f"Sources: {len(question_result.sources)}")
        for index, source in enumerate(question_result.sources, start=1):
            print(f"  {index}. {source.title}")
            print(f"     URL: {source.url}")
            print(f"     Score: {source.score:.2f}")
            if source.snippet:
                print(f"     Snippet: {source.snippet[:200]}")

    print("\n" + "=" * 60)


def display_evidence_processing(result: dict) -> None:
    """Display processed evidence passages for the research plan."""
    evidence = result.get("evidence_processing")
    if evidence is None:
        print("\nNo evidence processing results were returned.")
        return

    print("\n" + "=" * 60)
    print("EVIDENCE PROCESSING")
    print("=" * 60)
    print(f"\nTopic: {evidence.research_topic}")
    print(f"Sources processed: {evidence.total_sources_processed}")
    print(f"Passages collected: {evidence.total_passages}")

    for question_result in evidence.question_results:
        question = question_result.question
        print(f"\n[{question.id}] {question.question}")
        print(f"Sources processed: {question_result.sources_processed}")
        print(
            f"Sources without content: "
            f"{question_result.sources_without_content}"
        )
        print(f"Passages: {len(question_result.passages)}")

        for index, passage in enumerate(question_result.passages, start=1):
            print(
                f"  {index}. {passage.source_title} "
                f"(passage {passage.passage_index}, {passage.content_origin})"
            )
            print(f"     URL: {passage.source_url}")
            print(f"     Score: {passage.source_score:.2f}")
            print(f"     Text: {passage.text[:200]}")

    print("\n" + "=" * 60)


def display_research_analysis(result: dict) -> None:
    """Display analyzed findings, conflicts, and gaps for the research plan."""
    analysis = result.get("research_analysis")
    if analysis is None:
        print("\nNo research analysis results were returned.")
        return

    print("\n" + "=" * 60)
    print("RESEARCH ANALYSIS")
    print("=" * 60)
    print(f"\nTopic: {analysis.research_topic}")
    print(f"Questions analyzed: {len(analysis.question_analyses)}")
    print(f"Total findings: {analysis.total_findings}")
    print(f"Total conflicts: {analysis.total_conflicts}")

    for question_analysis in analysis.question_analyses:
        print(f"\n[{question_analysis.question_id}]")
        if question_analysis.insufficient_evidence:
            print("Insufficient evidence: True")

        print(f"Findings: {len(question_analysis.findings)}")
        for index, finding in enumerate(question_analysis.findings, start=1):
            print(f"  {index}. ({finding.confidence}) {finding.claim}")
            print(f"     Explanation: {finding.explanation}")
            print(f"     Evidence IDs: {', '.join(finding.evidence_ids)}")

        print(f"Conflicts: {len(question_analysis.conflicts)}")
        for index, conflict in enumerate(question_analysis.conflicts, start=1):
            print(f"  {index}. {conflict.description}")
            print(f"     Evidence IDs: {', '.join(conflict.evidence_ids)}")

        if question_analysis.evidence_gaps:
            print("Evidence gaps:")
            for gap in question_analysis.evidence_gaps:
                print(f"  - {gap}")

    print("\n" + "=" * 60)


def display_research_synthesis(result: dict) -> None:
    """Display the synthesized answer, findings, conflicts, and gaps."""
    synthesis = result.get("research_synthesis")
    if synthesis is None:
        print("\nNo research synthesis results were returned.")
        return

    print("\n" + "=" * 60)
    print("RESEARCH SYNTHESIS")
    print("=" * 60)
    print(f"\nTopic: {synthesis.research_topic}")
    print(f"\nOverall answer:\n{synthesis.overall_answer}")

    print(f"\nFindings: {len(synthesis.findings)}")
    for index, finding in enumerate(synthesis.findings, start=1):
        print(f"  {index}. ({finding.confidence}) {finding.claim}")
        print(f"     Explanation: {finding.explanation}")
        print(f"     Evidence IDs: {', '.join(finding.evidence_ids)}")
        print(f"     Question IDs: {', '.join(finding.question_ids)}")

    print(f"\nUnresolved conflicts: {len(synthesis.unresolved_conflicts)}")
    for index, conflict in enumerate(synthesis.unresolved_conflicts, start=1):
        print(f"  {index}. {conflict.description}")
        print(f"     Evidence IDs: {', '.join(conflict.evidence_ids)}")
        print(f"     Question IDs: {', '.join(conflict.question_ids)}")

    if synthesis.evidence_gaps:
        print("\nEvidence gaps:")
        for gap in synthesis.evidence_gaps:
            print(f"  - {gap}")

    if synthesis.limitations:
        print("\nLimitations:")
        for limitation in synthesis.limitations:
            print(f"  - {limitation}")

    print("\n" + "=" * 60)


def display_research_report(result: dict) -> None:
    """Display the assembled final research report and references."""
    report = result.get("research_report")
    if report is None:
        print("\nNo research report was returned.")
        return

    print("\n" + "=" * 60)
    print("RESEARCH REPORT")
    print("=" * 60)
    print(f"\nTitle: {report.title}")
    print(f"\nExecutive summary:\n{report.executive_summary}")

    for section in report.sections:
        print(f"\n## {section.title}\n{section.content}")
        if section.evidence_ids:
            print(f"Evidence IDs: {', '.join(section.evidence_ids)}")

    print(f"\nConclusion:\n{report.conclusion}")

    if report.limitations:
        print("\nLimitations:")
        for limitation in report.limitations:
            print(f"  - {limitation}")

    print(f"\nReferences: {len(report.references)}")
    for index, reference in enumerate(report.references, start=1):
        print(f"  [{index}] {reference.source_title}")
        print(f"      URL: {reference.source_url}")
        print(f"      Evidence IDs: {', '.join(reference.evidence_ids)}")

    print("\n" + "=" * 60)


def run_interactive_session(graph, user_query):
    """Run a research workflow with interactive clarification."""
    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    # start the workflow
    result = graph.invoke({"user_query": user_query}, config=config)

    # Continue whenever the graph requests clarification.
    while result.get("__interrupt__"):
        interrupt_data = result["__interrupt__"][0].value

        print("\nClarification required:")
        print(interrupt_data["question"])

        if interrupt_data.get("verification"):
            print(f"Reason: {interrupt_data['verification']}")

        answer = input("\nYour answer: ").strip()

        while not answer:
            print("Please provide a non-empty answer.")
            answer = input("Your answer: ").strip()

        # Resume the same graph execution.
        result = graph.invoke(
            Command(resume=answer),
            config=config,
        )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Run the Deep Research workflow."
    )

    parser.add_argument(
        "query",
        nargs="?",
        help="Research topic or question.",
    )

    args = parser.parse_args()

    user_query = args.query or input("What would you like to research? "
    )

    if not user_query.strip():
        raise SystemExit("Research query cannot be empty.")

    settings = get_settings()

    llm = LangChainGeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
    )

    scoping_agent = ScopingAgent(llm=llm)
    research_planner = ResearchPlanner(llm=llm)

    tavily_api_key = settings.tavily_api_key.get_secret_value()
    search_provider = TavilySearchProvider(api_key=tavily_api_key)
    content_extractor = TavilyContentExtractor(api_key=tavily_api_key)

    quick_search = QuickSearchService(search_provider=search_provider)
    deep_search = DeepSearchService(
        search_provider=search_provider,
        content_extractor=content_extractor,
    )
    research_executor = ResearchExecutor(
        quick_search=quick_search,
        deep_search=deep_search,
    )
    evidence_processor = EvidenceProcessor()
    evidence_analyzer = EvidenceAnalyzer(llm=llm)
    evidence_analysis_service = EvidenceAnalysisService(
        analyzer=evidence_analyzer
    )
    research_synthesizer = ResearchSynthesizer(llm=llm)
    research_synthesis_service = ResearchSynthesisService(
        synthesizer=research_synthesizer
    )
    report_writer = ReportWriter(llm=llm)
    report_assembly_service = ReportAssemblyService()

    checkpointer = InMemorySaver()
    graph = build_research_graph(
        scoping_agent=scoping_agent,
        research_planner=research_planner,
        research_executor=research_executor,
        evidence_processor=evidence_processor,
        evidence_analysis_service=evidence_analysis_service,
        research_synthesis_service=research_synthesis_service,
        report_writer=report_writer,
        report_assembly_service=report_assembly_service,
        checkpointer=checkpointer,
    )

    result = run_interactive_session(
        graph=graph,
        user_query=user_query,
    )

    if result.get("research_plan"):
        display_research_plan(result)
        display_research_execution(result)
        display_evidence_processing(result)
        display_research_analysis(result)
        display_research_synthesis(result)
        display_research_report(result)
    else:
        print("\nThe research workflow finished without a plan.")


if __name__ == "__main__":
    main()