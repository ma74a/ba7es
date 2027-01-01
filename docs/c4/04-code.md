# Level 4 — Code Diagrams

Class, protocol, and data-model diagrams for the core abstractions in `src/deep_research/`.

---

## 1. Agents & LLM Abstraction (`agents/`, `llms/`)

```mermaid
classDiagram
    class StructuredLLM {
        <<Protocol>>
        +generate_structured(prompt: str, response_model: type~T~) T
    }

    class LLMError {
        <<Exception>>
    }
    class LLMProviderError {
        <<Exception>>
    }
    class LLMResponseError {
        <<Exception>>
    }
    LLMError <|-- LLMProviderError
    LLMError <|-- LLMResponseError

    class LangChainGeminiLLM {
        -_llm: ChatGoogleGenerativeAI
        +__init__(api_key: str, model: str)
        +generate_structured(prompt: str, response_model: type~BaseModel~) BaseModel
    }

    class GeminiLLM {
        +client: genai.Client
        +model: str
        +__init__(api_key: str, model: str)
        +generate_structured(prompt: str, response_model: type~T~) T
    }

    class OllamaLLM {
        +model: str
        +client: ChatOllama
        +__init__(model: str = "granite4:latest", host: str | None = None)
        +generate_structured(prompt: str, response_model: type~T~) T
    }

    class ScopingAgent {
        +llm: StructuredLLM
        +__init__(llm: StructuredLLM)
        +run(messages: str) ScopingResult
    }

    class ResearchPlanner {
        -_llm: StructuredLLM
        +__init__(llm: StructuredLLM)
        +run(research_brief: str) ResearchPlan
    }

    StructuredLLM <|.. LangChainGeminiLLM : structural
    StructuredLLM <|.. GeminiLLM : structural
    StructuredLLM <|.. OllamaLLM : structural

    ScopingAgent --> StructuredLLM : depends on
    ResearchPlanner --> StructuredLLM : depends on

    LangChainGeminiLLM ..> LLMProviderError : raises
    LangChainGeminiLLM ..> LLMResponseError : raises
    GeminiLLM ..> LLMProviderError : raises
    GeminiLLM ..> LLMResponseError : raises
    OllamaLLM ..> LLMProviderError : raises
    OllamaLLM ..> LLMResponseError : raises
```

> **Type-annotation note:** `LangChainGeminiLLM.generate_structured` currently annotates `BaseModel` rather than `TypeVar T` (bound to `BaseModel`). It works identically at runtime via `isinstance(result, response_model)`, but strict static type checkers may flag it against `StructuredLLM`.

---

## 2. Search & Content Extraction Services (`services/`)

```mermaid
classDiagram
    class SearchProvider {
        <<Protocol>>
        +search(request: SearchRequest) SearchResponse
    }

    class ContentExtractor {
        <<Protocol>>
        +extract(request: ExtractionRequest) ExtractionResponse
    }

    class SearchError {
        <<Exception>>
    }
    class SearchProviderError {
        <<Exception>>
    }
    class ExtractionError {
        <<Exception>>
    }
    class ExtractionProviderError {
        <<Exception>>
    }
    SearchError <|-- SearchProviderError
    ExtractionError <|-- ExtractionProviderError

    class TavilySearchProvider {
        -_client: TavilyClient
        +__init__(api_key: str)
        +search(request: SearchRequest) SearchResponse
    }

    class TavilyContentExtractor {
        -_client: TavilyClient
        +__init__(api_key: str)
        +extract(request: ExtractionRequest) ExtractionResponse
    }

    class QuickSearchService {
        -_search_provider: SearchProvider
        +__init__(search_provider: SearchProvider)
        +run(request: SearchRequest) SearchServiceResponse
    }

    class DeepSearchService {
        -_search_provider: SearchProvider
        -_content_extractor: ContentExtractor
        -_max_sources_to_extract: int
        +__init__(search_provider: SearchProvider, content_extractor: ContentExtractor, max_sources_to_extract: int = 5)
        +run(request: SearchRequest) SearchServiceResponse
        -_deduplicate(results: list~SearchResult~)$ list~SearchResult~
    }

    SearchProvider <|.. TavilySearchProvider : structural
    ContentExtractor <|.. TavilyContentExtractor : structural

    QuickSearchService --> SearchProvider : depends on
    DeepSearchService --> SearchProvider : depends on
    DeepSearchService --> ContentExtractor : depends on

    TavilySearchProvider ..> SearchProviderError : raises
    TavilyContentExtractor ..> ExtractionProviderError : raises
```

---

## 3. Workflow State & Research/Planning Schemas (`workflows/state.py`, `schemas/research.py`, `schemas/planning.py`)

```mermaid
classDiagram
    class ResearchState {
        <<TypedDict>>
        +user_query: str
        +research_brief: NotRequired~str~
        +clarification_question: NotRequired~str~
        +verification: NotRequired~str~
        +research_plan: NotRequired~ResearchPlan~
    }

    class ClarificationDecision {
        <<BaseModel>>
        +need_clarification: bool
        +question: str | None
        +verification: str | None
        +validate_decision()
    }

    class ResearchBrief {
        <<BaseModel>>
        +research_brief: str (min_length=10)
    }

    class ScopingResult {
        <<BaseModel>>
        +clarification: ClarificationDecision
        +research_brief: ResearchBrief | None
        +validate_result()
    }

    class ResearchQuestion {
        <<BaseModel>>
        +id: str
        +question: str
        +objective: str
        +search_queries: list~str~ (1..5, min_length=3)
        +search_strategy: Literal["quick", "deep"]
    }

    class ResearchPlan {
        <<BaseModel>>
        +research_topic: str (min_length=3)
        +questions: list~ResearchQuestion~ (1..10)
        +validate_unique_question_ids()
    }

    ScopingResult *-- ClarificationDecision
    ScopingResult *-- ResearchBrief : optional
    ResearchPlan *-- ResearchQuestion : 1..10
    ResearchState o-- ResearchPlan : optional
```

---

## 4. Search, Extraction & Normalized Source Schemas (`schemas/search.py`, `schemas/extraction.py`, `schemas/source.py`)

```mermaid
classDiagram
    class SearchRequest {
        <<BaseModel>>
        +query: str (min_length=3)
        +max_results: int = 5 (1..10)
        +topic: Literal["general", "news", "finance", "ai"]
    }

    class SearchResult {
        <<BaseModel>>
        +title: str
        +url: HttpUrl
        +content: str
        +score: float (0..1)
        +raw_content: str | None
    }

    class SearchResponse {
        <<BaseModel>>
        +query: str
        +results: list~SearchResult~
        +response_time: float | None
        +request_id: str | None
    }

    class ExtractionRequest {
        <<BaseModel>>
        +urls: list~HttpUrl~ (1..20)
        +query: str | None
        +extract_depth: Literal["basic", "advanced"]
        +chunks_per_source: int = 3 (1..5)
    }

    class ExtractedPage {
        <<BaseModel>>
        +url: HttpUrl
        +raw_content: str
    }

    class FailedExtraction {
        <<BaseModel>>
        +url: HttpUrl
        +error: str | None
    }

    class ExtractionResponse {
        <<BaseModel>>
        +results: list~ExtractedPage~
        +failed_results: list~FailedExtraction~
        +response_time: float | None
        +request_id: str | None
    }

    class ResearchSource {
        <<BaseModel>>
        +title: str
        +url: HttpUrl
        +snippet: str
        +content: str | None
        +score: float
        +extraction_status: Literal["not_requested", "not_selected", "success", "failed"]
        +extraction_error: str | None
    }

    class SearchServiceResponse {
        <<BaseModel>>
        +query: str
        +strategy: Literal["quick", "deep"]
        +sources: list~ResearchSource~
        +successful_extractions: int
        +failed_extractions: int
    }

    SearchResponse *-- SearchResult : many
    ExtractionResponse *-- ExtractedPage : many
    ExtractionResponse *-- FailedExtraction : many
    SearchServiceResponse *-- ResearchSource : many
```
