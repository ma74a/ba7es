# Adding Academic Search Sources (arXiv, PubMed, Google Scholar)

This guide explains how to add academic search providers to the existing
`deep_research` search layer and how to use LangChain message types
(`SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage`) with those
sources.

## 1. Current Search Architecture

The project already has a provider abstraction:

```text
SearchRequest
     |
     v
SearchProvider (Protocol)
     |
     +-- TavilySearchProvider
     |
     v
SearchResponse (normalized list[SearchResult])
     |
     +-- QuickSearchService  -> SearchServiceResponse (snippets only)
     +-- DeepSearchService   -> SearchServiceResponse (search + extraction)
```

Relevant files:

| File | Responsibility |
| --- | --- |
| `src/deep_research/schemas/search.py` | `SearchRequest`, `SearchResult`, `SearchResponse` |
| `src/deep_research/schemas/source.py` | `ResearchSource`, `SearchServiceResponse` |
| `src/deep_research/services/search.py` | `SearchProvider` protocol |
| `src/deep_research/services/tavily.py` | Existing web search provider |
| `src/deep_research/services/quick_search.py` | Snippet-only search workflow |
| `src/deep_research/services/deep_search.py` | Search + extraction workflow |

Academic providers should implement the same protocol:

```python
from deep_research.schemas.search import SearchRequest, SearchResponse


class SearchProvider(Protocol):
    def search(self, request: SearchRequest) -> SearchResponse:
        ...
```

Every provider must return normalized `SearchResult` items:

```python
SearchResult(
    title="Paper title",
    url="https://example.org/paper",
    content="Abstract or snippet",
    score=0.9,                 # must be between 0 and 1
    raw_content=None,
)
```

`url` must be a valid URL (`HttpUrl`). Use a stable public landing page,
not a temporary API redirect, when possible.

## 2. Provider Implementations

### 2.1 arXiv

arXiv exposes a public Atom API without an API key:

```text
https://export.arxiv.org/api/query
    ?search_query=all:<query>
    &start=0
    &max_results=<n>
    &sortBy=relevance
```

Create `src/deep_research/services/arxiv.py`:

```python
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from deep_research.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from deep_research.services.exceptions import SearchProviderError


class ArxivSearchProvider:
    """Search academic papers using the arXiv Atom API."""

    BASE_URL = "https://export.arxiv.org/api/query"
    ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}

    def search(self, request: SearchRequest) -> SearchResponse:
        started = time.perf_counter()
        search_query = f'all:"{request.query}"'
        params = urllib.parse.urlencode(
            {
                "search_query": search_query,
                "start": 0,
                "max_results": request.max_results,
                "sortBy": "relevance",
            }
        )
        url = f"{self.BASE_URL}?{params}"

        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                xml_data = response.read()
        except Exception as exc:
            raise SearchProviderError(f"arXiv search failed: {exc}") from exc

        try:
            root = ET.fromstring(xml_data)
            results: list[SearchResult] = []
            entries = root.findall("atom:entry", self.ATOM_NS)

            total = max(len(entries), 1)
            for index, entry in enumerate(entries):
                paper_url = entry.findtext("atom:id", default="", namespaces=self.ATOM_NS)
                title = " ".join(
                    entry.findtext("atom:title", default="", namespaces=self.ATOM_NS).split()
                )
                summary = " ".join(
                    entry.findtext("atom:summary", default="", namespaces=self.ATOM_NS).split()
                )

                if not paper_url or not title:
                    continue

                results.append(
                    SearchResult(
                        title=title,
                        url=paper_url,
                        content=summary,
                        score=max(0.0, 1.0 - (index / (total + 1))),
                    )
                )

            return SearchResponse(
                query=request.query,
                results=results,
                response_time=time.perf_counter() - started,
            )
        except SearchProviderError:
            raise
        except Exception as exc:
            raise SearchProviderError(
                f"Failed to parse arXiv response: {exc}"
            ) from exc
```

Notes:

- arXiv asks clients to avoid rapid repeated requests; wait about 3 seconds
  between calls when batching searches.
- `request.topic` is a web-search concept; arXiv ignores it.
- `request.max_results` is limited to `10` by the existing `SearchRequest`
  schema.

### 2.2 PubMed

PubMed uses the NCBI E-utilities API. A typical flow is:

1. `esearch.fcgi` to obtain PMIDs matching the query.
2. `efetch.fcgi` to fetch article XML, including title and abstract.

Optional NCBI credentials (`api_key`, `email`, `tool`) are recommended for
higher rate limits.

Create `src/deep_research/services/pubmed.py`:

```python
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from deep_research.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from deep_research.services.exceptions import SearchProviderError


class PubMedSearchProvider:
    """Search biomedical literature using NCBI E-utilities."""

    ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

    def __init__(
        self,
        api_key: str | None = None,
        email: str | None = None,
    ) -> None:
        self._api_key = api_key
        self._email = email

    def _request(self, url: str, params: dict[str, object]) -> bytes:
        if self._api_key:
            params["api_key"] = self._api_key
        if self._email:
            params["email"] = self._email

        full_url = f"{url}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(full_url, timeout=20) as response:
            return response.read()

    def search(self, request: SearchRequest) -> SearchResponse:
        started = time.perf_counter()

        try:
            search_xml = self._request(
                self.ESEARCH_URL,
                {
                    "db": "pubmed",
                    "term": request.query,
                    "retmode": "xml",
                    "retmax": request.max_results,
                    "sort": "relevance",
                },
            )
            search_root = ET.fromstring(search_xml)
            pmids = [
                node.text
                for node in search_root.findall(".//IdList/Id")
                if node.text
            ]

            if not pmids:
                return SearchResponse(
                    query=request.query,
                    results=[],
                    response_time=time.perf_counter() - started,
                )

            fetch_xml = self._request(
                self.EFETCH_URL,
                {
                    "db": "pubmed",
                    "id": ",".join(pmids),
                    "retmode": "xml",
                },
            )
            fetch_root = ET.fromstring(fetch_xml)

            results: list[SearchResult] = []
            total = max(len(pmids), 1)

            for index, article in enumerate(fetch_root.findall(".//PubmedArticle")):
                pmid = article.findtext(".//PMID", default="")
                title = "".join(article.find(".//ArticleTitle").itertext()).strip()
                abstract = " ".join(
                    text.strip()
                    for text in (
                        node.text or ""
                        for node in article.findall(".//AbstractText")
                    )
                    if text.strip()
                )

                if not pmid or not title:
                    continue

                results.append(
                    SearchResult(
                        title=title,
                        url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                        content=abstract or title,
                        score=max(0.0, 1.0 - (index / (total + 1))),
                    )
                )

            return SearchResponse(
                query=request.query,
                results=results,
                response_time=time.perf_counter() - started,
            )
        except Exception as exc:
            raise SearchProviderError(f"PubMed search failed: {exc}") from exc
```

Notes:

- Without an API key, NCBI allows about 3 requests per second; with a key,
  about 10 per second.
- `ArticleTitle` can contain inline XML markup, so use `itertext()` instead
  of `.text`.
- For large batches, split PMIDs into chunks instead of sending all IDs in
  one `efetch` call.

### 2.3 Google Scholar

Google Scholar does **not** provide an official public API, and scraping the
website is unreliable and may violate Google's Terms of Service. Do not build
a scraper around `scholar.google.com` HTML.

Use one of these options instead:

1. **SerpAPI Google Scholar engine** (paid API, returns structured results).
2. **Free scholarly APIs** such as OpenAlex, Semantic Scholar, or Crossref.
3. **Tavily search with academic site filters**, for example
   `site:arxiv.org` or `site:pubmed.ncbi.nlm.nih.gov`.

A SerpAPI-based provider skeleton:

```python
import time
import urllib.parse
import urllib.request
import json

from deep_research.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from deep_research.services.exceptions import SearchProviderError


class GoogleScholarSearchProvider:
    """Search Google Scholar via SerpAPI."""

    ENDPOINT = "https://serpapi.com/search.json"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def search(self, request: SearchRequest) -> SearchResponse:
        started = time.perf_counter()
        params = urllib.parse.urlencode(
            {
                "engine": "google_scholar",
                "q": request.query,
                "num": request.max_results,
                "api_key": self._api_key,
            }
        )

        try:
            with urllib.request.urlopen(
                f"{self.ENDPOINT}?{params}", timeout=20
            ) as response:
                payload = json.loads(response.read())

            raw_results = payload.get("organic_results", [])
            results: list[SearchResult] = []
            total = max(len(raw_results), 1)

            for index, item in enumerate(raw_results):
                url = item.get("link")
                title = item.get("title")
                if not url or not title:
                    continue

                results.append(
                    SearchResult(
                        title=title,
                        url=url,
                        content=item.get("snippet", "") or title,
                        score=max(0.0, 1.0 - (index / (total + 1))),
                    )
                )

            return SearchResponse(
                query=request.query,
                results=results,
                response_time=time.perf_counter() - started,
            )
        except Exception as exc:
            raise SearchProviderError(
                f"Google Scholar search failed: {exc}"
            ) from exc
```

Add the API key to `Settings` in `src/deep_research/config.py`:

```python
class Settings(BaseSettings):
    ...
    serpapi_api_key: SecretStr | None = None
    pubmed_api_key: SecretStr | None = None
    pubmed_email: str | None = None
```

Also document the new variables in `.env.example`:

```dotenv
# Optional academic source credentials
SERPAPI_API_KEY=
PUBMED_API_KEY=
PUBMED_EMAIL=
```

## 3. Combining Multiple Providers

To query several sources at once, wrap them in an aggregator that implements
the same `SearchProvider` protocol:

```python
class MultiSearchProvider:
    """Query multiple search providers and combine their results."""

    def __init__(self, providers: list[SearchProvider]) -> None:
        self._providers = providers

    def search(self, request: SearchRequest) -> SearchResponse:
        started = time.perf_counter()
        combined: list[SearchResult] = []

        for provider in self._providers:
            try:
                response = provider.search(request)
                combined.extend(response.results)
            except SearchProviderError:
                # Optional: log provider failures and continue with others.
                continue

        # Keep the best result per URL, then sort by score.
        best_by_url: dict[str, SearchResult] = {}
        for result in sorted(combined, key=lambda item: item.score, reverse=True):
            url_key = str(result.url).rstrip("/")
            best_by_url.setdefault(url_key, result)

        results = list(best_by_url.values())[: request.max_results]
        return SearchResponse(
            query=request.query,
            results=results,
            response_time=time.perf_counter() - started,
        )
```

Wiring example:

```python
from deep_research.config import get_settings
from deep_research.services.arxiv import ArxivSearchProvider
from deep_research.services.pubmed import PubMedSearchProvider
from deep_research.services.google_scholar import GoogleScholarSearchProvider
from deep_research.services.tavily import TavilySearchProvider
from deep_research.services.quick_search import QuickSearchService

settings = get_settings()

search_provider = MultiSearchProvider(
    [
        ArxivSearchProvider(),
        PubMedSearchProvider(
            api_key=(
                settings.pubmed_api_key.get_secret_value()
                if settings.pubmed_api_key
                else None
            ),
            email=settings.pubmed_email,
        ),
        GoogleScholarSearchProvider(
            api_key=settings.serpapi_api_key.get_secret_value()
        ),
        TavilySearchProvider(
            api_key=settings.tavily_api_key.get_secret_value()
        ),
    ]
)

quick_search = QuickSearchService(search_provider=search_provider)
```

Recommendations:

- Academic providers return abstracts, so `QuickSearchService` is often
  enough for initial discovery.
- For `DeepSearchService`, extraction may fail on publisher paywalls or
  Google Scholar redirect pages. Prefer direct publisher/abstract URLs or
  keep academic sources at the snippet stage.
- Scores from different providers are rank-based approximations, not
  directly comparable metrics. Deduplication by URL is still useful.

## 4. Applying LangChain Message Types

The search provider layer returns Pydantic models, **not** LangChain
messages. Use message objects at the agent/LLM conversation layer instead.

### Clarification history in scoping

Instead of formatting a single transcript string, build typed messages:

```python
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)


def build_scoping_messages(state: ResearchState) -> list[BaseMessage]:
    messages: list[BaseMessage] = [
        SystemMessage(content=CLARIFICATION_SYSTEM_PROMPT),
        HumanMessage(content=state["user_query"]),
    ]

    for item in state.get("clarification_history", []):
        messages.append(AIMessage(content=item["question"]))
        messages.append(HumanMessage(content=item["answer"]))

    return messages
```

To use this, update `StructuredLLM.generate_structured` to accept
`str | list[BaseMessage]` and pass the value directly to `.invoke(...)`.
`ChatGoogleGenerativeAI` and LangChain structured output already accept
message lists.

### Exposing academic search as a tool

If an agent calls academic search as a LangChain tool, the model emits a tool
call (`AIMessage` with `tool_calls`) and your graph returns a `ToolMessage`:

```python
from langchain_core.tools import tool
from deep_research.schemas.search import SearchRequest


@tool
def search_arxiv_tool(query: str, max_results: int = 5) -> str:
    """Search arXiv for academic papers related to the query."""
    provider = ArxivSearchProvider()
    response = provider.search(
        SearchRequest(query=query, max_results=max_results)
    )
    return response.model_dump_json()
```

In LangGraph, a `ToolNode` automatically converts tool outputs into
`ToolMessage` objects and appends them to the conversation. Typical message
roles are:

| Message type | Used for |
| --- | --- |
| `SystemMessage` | Agent instructions and output requirements |
| `HumanMessage` | User query and clarification answers |
| `AIMessage` | Model responses, clarification questions, tool calls |
| `ToolMessage` | Results returned by search/extraction tools |

### Connecting search to the workflow

The current `build_research_graph` stops after `planning_node`. To actually
execute academic searches:

1. Add a search state field, for example:
   `search_results: NotRequired[list[SearchServiceResponse]]`.
2. Add a node after `planning_node` that loops over
   `state["research_plan"].questions`.
3. Build a `SearchRequest` for each query, choosing `QuickSearchService`
   or `DeepSearchService` based on `question.search_strategy`.
4. Store the resulting `SearchServiceResponse` objects in state.
5. Optionally add a synthesis/answer node after search.

Keep provider calls out of `scoping_node` and `planning_node`; they should
only run after a plan has been produced.

## 5. Testing Checklist

- Unit-test parsers with saved XML/JSON fixtures; do not call live APIs in
  tests.
- Mock `urllib.request.urlopen` or inject an HTTP client.
- Test malformed responses and missing fields.
- Test `score` bounds (`0 <= score <= 1`) and valid URLs.
- Test `MultiSearchProvider` deduplication and partial provider failures.
- Add tests under `tests/test_arxiv_provider.py`,
  `tests/test_pubmed_provider.py`, and
  `tests/test_google_scholar_provider.py`, following the style of
  `tests/test_tavily_provider.py`.
