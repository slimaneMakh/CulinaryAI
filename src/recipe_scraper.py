import hashlib
from pathlib import Path
import httpx
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from rich.console import Console
from rich.panel import Panel

from ollama import chat

from src.conf import MODEL_NAME , llm_model
from src.models import RecipeSearchResult, RecipeListCheck

from prompts.search_prompts import is_list_page_prompt
import traceback

console = Console()


class RecipeScraper:
    """
    Scrapes recipe pages from the web, downloads images, and saves for embedding.

    Uses multiple search engines and scraping strategies similar to web-search-mcp.
    """

    def __init__(
        self,
        storage_dir: str = "./recipe_storage",
        timeout: int = 30,
        max_concurrent: int = 3,
    ):
        """
        Initialize the web recipe scraper.

        Args:
            storage_dir: Directory to store downloaded recipes and images
            timeout: Request timeout in seconds
            max_concurrent: Maximum concurrent downloads
        """
        self.storage_dir = Path(storage_dir)
        self.timeout = timeout
        self.max_concurrent = max_concurrent

        # Create storage directories
        self.recipes_dir = self.storage_dir / "recipes"
        self.images_dir = self.storage_dir / "images"
        self.metadata_dir = self.storage_dir / "metadata"

        for directory in [self.recipes_dir, self.images_dir, self.metadata_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        self.client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )

    def _generate_id(self, url: str) -> str:
        """Generate a unique ID for a URL."""
        return hashlib.md5(url.encode()).hexdigest()

    async def search_recipes_web(
        self,
        ingredients: List[str],
        preferences: Optional[str] = None,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search for recipe URLs using DuckDuckGo.

        Args:
            ingredients: List of ingredients to search for
            preferences: User preferences for the recipe
            max_results: Maximum number of results to return

        Returns:
            List of recipe URLs with metadata
        """
        # Build search query
        query_parts = [" ".join(ingredients), "recipe"]
        if preferences:
            query_parts.append(preferences)
        query = " ".join(query_parts)

        # Use DuckDuckGo HTML search
        search_url = "https://html.duckduckgo.com/html/"
        params = {"q": query}

        try:
            response = await self.client.post(search_url, data=params)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            results = []

            # Parse search results
            for result in soup.find_all("div", class_="result")[:max_results]:
                # DuckDuckGo HTML uses 'result__a' class for result links
                title_elem = result.find("a", class_="result__a")
                snippet_elem = result.find("a", class_="result__snippet")

                if title_elem and title_elem.get("href"):
                    url = title_elem["href"]
                    # DuckDuckGo uses redirect URLs, extract the actual URL
                    if "uddg=" in url:
                        import urllib.parse

                        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
                        url = parsed.get("uddg", [url])[0]

                    if not self._is_recipe_list_page(
                        RecipeSearchResult(
                            url=url,
                            title=title_elem.get_text(strip=True),
                            snippet=(
                                snippet_elem.get_text(strip=True)
                                if snippet_elem
                                else ""
                            ),
                        )
                    ):
                        results.append(
                            RecipeSearchResult(
                                url=url,
                                title=title_elem.get_text(strip=True),
                                snippet=(
                                    snippet_elem.get_text(strip=True)
                                    if snippet_elem
                                    else ""
                                ),
                            )
                        )
                    else:
                        console.print(f"Skipped list of recipes page: {url}")

            return results

        except Exception as e:

            console.print(f"Error searching recipes: {e}")
            console.print(traceback.format_exc())
            return []

    def _is_recipe_list_page(self, recipe_search: RecipeSearchResult) -> bool:
        """
        Detect if a page contains a list of recipes rather than a single recipe.

        Args:
            recipe_search: RecipeSearchResult object

        Returns:
            True if this appears to be a recipe list page
        """

        recipe_list_json_schema = RecipeListCheck.model_json_schema()

        prompt = is_list_page_prompt.format(
            title=recipe_search.title, description=recipe_search.snippet
        )
        console.print(f"Checking if list page for: {recipe_search.url}")
        console.print(Panel(recipe_search.snippet, title=recipe_search.title))
        # console.print(recipe_list_json_schema)
        json_schema = {
            "type": "json_schema",
                "json_schema": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "justification": {
                            "title": "Justification",
                            "type": "string",
                            "description": "Justification to the is_recipe_list field"
                            },
                            "is_recipe_list": {
                            "title": "Is List Page",
                            "type": "boolean",
                            "description": "True if it is a list of recipe"
                            }
                        },
                        "required": [
                            "justification",
                            "is_recipe_list"
                        ]
                    }
                }
        }
        response = llm_model.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                # {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
            # max_tokens=10,
            temperature=0.3,
            response_format=json_schema,
        )

        # response = chat(
        #     model=MODEL_NAME,
        #     messages=[
        #         # {"role": "system", "content": "You are a helpful assistant."},
        #         {"role": "user", "content": prompt}
        #     ],
        #     format=RecipeListCheck.model_json_schema(),
        # )
        console.print(f"LLM Response: {response}")
        answer = RecipeListCheck.model_validate_json(response.choices[0].message.content)
        # console.print(f"Is list page: {answer.is_recipe_list}, Justification: {answer.justification}")
        return answer.is_recipe_list
