"""Tavily-based web search service."""

from typing import Optional

from openai import OpenAI
from rich.console import Console
from tavily import TavilyClient

from src.config import TAVILY_API_KEY, LLM_BASE_API, LLM_API_KEY, LLM_MODEL_NAME
from src.models.search import SearchResult, RecipeListCheck
from src.prompts import LIST_PAGE_DETECTION_PROMPT

console = Console()


class TavilySearchService:
    """Service for searching recipes on the web using Tavily."""

    def __init__(
        self,
        tavily_api_key: Optional[str] = None,
        llm_api_key: Optional[str] = None,
        llm_base_url: Optional[str] = None,
        llm_model: Optional[str] = None,
    ):
        """
        Initialize the search service.

        Args:
            tavily_api_key: Tavily API key
            llm_api_key: LLM API key for list detection
            llm_base_url: LLM base URL
            llm_model: LLM model name
        """
        self._tavily = TavilyClient(api_key=tavily_api_key or TAVILY_API_KEY)
        self._llm = OpenAI(
            api_key=llm_api_key or LLM_API_KEY,
            base_url=llm_base_url or LLM_BASE_API,
        )
        self._llm_model = llm_model or LLM_MODEL_NAME

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        """
        Search for recipes on the web.

        Args:
            query: Search query
            max_results: Maximum number of results

        Returns:
            List of search results
        """
        console.print(f"[blue]Searching for:[/blue] {query}")

        try:
            response = self._tavily.search(
                query=f"{query} recipe",
                search_depth="advanced",
                max_results=max_results,
                include_raw_content=False,
            )

            results = [
                SearchResult(
                    url=r.get("url", ""),
                    title=r.get("title", ""),
                    snippet=r.get("content", ""),
                    score=r.get("score", 0),
                )
                for r in response.get("results", [])
            ]

            console.print(f"[green]Found {len(results)} results[/green]")
            return results

        except Exception as e:
            console.print(f"[red]Search error: {e}[/red]")
            return []

    def is_list_page(self, title: str, snippet: str) -> bool:
        """
        Check if a page is a recipe list rather than a single recipe.

        Args:
            title: Page title
            snippet: Page snippet

        Returns:
            True if it's a list page
        """
        prompt = LIST_PAGE_DETECTION_PROMPT.format(title=title, description=snippet)

        try:
            response = self._llm.chat.completions.create(
                model=self._llm_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "schema": RecipeListCheck.model_json_schema(),
                    },
                },
            )

            result = RecipeListCheck.model_validate_json(
                response.choices[0].message.content
            )
            return result.is_recipe_list

        except Exception as e:
            console.print(f"[yellow]List detection failed: {e}[/yellow]")
            return False
