from deep_research.config import get_settings
from deep_research.schemas.search import SearchRequest
from deep_research.services.tavily import TavilySearchProvider

def main():
    provider = TavilySearchProvider(
        api_key=get_settings().tavily_api_key.get_secret_value()
    )

    response = provider.search(
        SearchRequest(
            query="Recent advances in AI research agents",
            max_results=5,
        )
    )
    for index, result in enumerate(response.results, start=1):
        print(f"\n{index}. {result.title}")
        print(f"URL: {result.url}")
        print(f"Score: {result.score}")
        print(f"Content: {result.content[:300]}")


if __name__ == "__main__":
    main()