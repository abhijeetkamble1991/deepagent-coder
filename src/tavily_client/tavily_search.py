from tavily import TavilyClient
from typing import Literal
import os
from dotenv import load_dotenv

load_dotenv(verbose=True)

class TavilySearchClient:
    def __init__(self):
        self.client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

    def search(
        self,
        query: str,
        max_results: int = 5,
        topic: Literal["general", "news", "finance"] = "general",
        include_raw_content: bool = False,
    ):
        """Run a web search"""
        return self.client.search(
            query,
            max_results=max_results,
            include_raw_content=include_raw_content,
            topic=topic,
        )

tavily_client = TavilySearchClient()


def internet_search(
    query: str,
    max_results: int = 5,
    topic: Literal["devops", "coding", "ai"] = "devops",
    include_raw_content: bool = False,
):
    """Run a web search"""
    return tavily_client.search(
        query,
        max_results=max_results,
        include_raw_content=include_raw_content,
        topic=topic,
    )