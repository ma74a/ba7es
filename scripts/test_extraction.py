from deep_research.config import get_settings
from deep_research.services.tavily_extraction import TavilyContentExtractor
from deep_research.schemas.extraction import ExtractionRequest


def main():
    tavily_extractor = TavilyContentExtractor(
        api_key=get_settings().tavily_api_key.get_secret_value()
    )

    request = ExtractionRequest(
        urls=[
            "https://docs.python.org/3/tutorial/",
            "https://docs.pydantic.dev/latest/",
        ],
        query="Python programming and data validation",
        extract_depth="basic",
        chunks_per_source=3,
    )
    response = tavily_extractor.extract(request)
    print(f"Successful: {len(response.results)}")
    print(f"Failed: {len(response.failed_results)}")


    for page in response.results:
        print(f"\nURL: {page.url}")
        print(page.raw_content[:1000])

    for failed in response.failed_results:
        print(f"\nFailed URL: {failed.url}")
        print(f"Reason: {failed.error}")


if __name__ == "__main__":
    main()