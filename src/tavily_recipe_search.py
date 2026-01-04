"""
Tavily-based recipe search with extraction and vector storage.

This module provides recipe discovery via Tavily web search,
with LLM-based extraction and ChromaDB storage.
"""

import asyncio
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from rich.console import Console
from tavily import TavilyClient

from src.config import TAVILY_API_KEY, LLM_BASE_API, LLM_API_KEY, LLM_MODEL_NAME
from openai import OpenAI
from src.models import NormalizedRecipe, RecipeListCheck_json_schema, RecipeListCheck
from src.llm_recipe_extractor import extract_recipe_with_llm
from src.services.vector_db import RecipeVectorDB
from prompts.search_prompts import is_list_page_prompt

console = Console()


class TavilyRecipeSearcher:
    """
    Recipe searcher using Tavily for web search and LLM for extraction.

    Combines Tavily's AI-optimized search with structured recipe extraction
    and vector database storage.
    """

    def __init__(
        self,
        storage_dir: str = "./recipe_storage",
        vector_db_path: Optional[str] = None,
        timeout: int = 30,
    ):
        """
        Initialize the Tavily recipe searcher.

        Args:
            storage_dir: Directory to store downloaded recipes and images
            vector_db_path: Path to persist the vector database. If None, uses in-memory storage
            timeout: Request timeout in seconds
        """
        self.storage_dir = Path(storage_dir)
        self.timeout = timeout

        # Create storage directories
        self.images_dir = self.storage_dir / "images"
        self.images_dir.mkdir(parents=True, exist_ok=True)

        # Initialize Tavily client
        self.tavily = TavilyClient(api_key=TAVILY_API_KEY)

        # Initialize vector database
        self.vector_db = RecipeVectorDB(vector_db_path)

        # HTTP client for fetching pages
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

    def search_web(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search the web for recipes using Tavily.

        Args:
            query: Search query (e.g., "chicken pasta recipe")
            max_results: Maximum number of results to return

        Returns:
            List of search results with url, title, and content
        """
        console.print(f"[blue]Searching Tavily for:[/blue] {query}")

        try:
            response = self.tavily.search(
                query=f"{query} recipe",
                search_depth="advanced",
                max_results=max_results,
                include_raw_content=False,
            )

            results = []
            for result in response.get("results", []):
                results.append({
                    "url": result.get("url", ""),
                    "title": result.get("title", ""),
                    "snippet": result.get("content", ""),
                    "score": result.get("score", 0),
                })

            console.print(f"[green]Found {len(results)} results[/green]")
            return results

        except Exception as e:
            console.print(f"[red]Tavily search error: {e}[/red]")
            return []

    def _is_recipe_list_page(self, title: str, snippet: str) -> bool:
        """
        Detect if a page contains a list of recipes rather than a single recipe.

        Args:
            title: Page title
            snippet: Page snippet/description

        Returns:
            True if this appears to be a recipe list page
        """
        llm_model = OpenAI(
            base_url=LLM_BASE_API,
            api_key=LLM_API_KEY,
        )

        prompt = is_list_page_prompt.format(title=title, description=snippet)

        try:
            response = llm_model.chat.completions.create(
                model=LLM_MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format=RecipeListCheck_json_schema,
            )

            answer = RecipeListCheck.model_validate_json(
                response.choices[0].message.content
            )
            return answer.is_recipe_list

        except Exception as e:
            console.print(f"[yellow]List detection failed: {e}[/yellow]")
            return False  # Assume not a list page on error

    async def fetch_and_extract(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Fetch a URL and extract recipe data.

        Args:
            url: URL to fetch

        Returns:
            Extracted recipe data or None if extraction fails
        """
        try:
            console.print(f"[dim]Fetching: {url}[/dim]")
            response = await self.client.get(url)
            response.raise_for_status()
            html = response.text

            # Extract recipe using LLM
            recipe_data = await extract_recipe_with_llm(html, url)

            if recipe_data:
                # Extract additional images from HTML
                images = self._extract_images(html, url)
                recipe_data["images"] = images

            return recipe_data

        except Exception as e:
            console.print(f"[red]Fetch error for {url}: {e}[/red]")
            return None

    def _extract_images(self, html: str, url: str) -> List[str]:
        """Extract image URLs from HTML."""
        from src.utils.image_utils import extract_images_from_html
        return extract_images_from_html(html, url)

    async def download_image(
        self, image_url: str, recipe_id: str, img_index: int
    ) -> Optional[str]:
        """
        Download an image and save it locally.

        Args:
            image_url: URL of the image
            recipe_id: ID of the recipe
            img_index: Index of the image

        Returns:
            Local path to the downloaded image or None
        """
        try:
            response = await self.client.get(image_url)
            response.raise_for_status()

            # Determine file extension
            content_type = response.headers.get("content-type", "")
            ext = ".jpg"
            if "png" in content_type:
                ext = ".png"
            elif "gif" in content_type:
                ext = ".gif"
            elif "webp" in content_type:
                ext = ".webp"

            # Skip very small/tracker images
            if len(response.content or b"") < 1024:
                return None

            # Save image
            filename = f"{recipe_id}_img_{img_index}{ext}"
            filepath = self.images_dir / filename

            with open(filepath, "wb") as f:
                f.write(response.content)

            return str(filepath)

        except Exception as e:
            console.print(f"[dim]Image download failed: {e}[/dim]")
            return None

    def _create_normalized_recipe(
        self, recipe_data: Dict[str, Any]
    ) -> Optional[NormalizedRecipe]:
        """Create a NormalizedRecipe object from recipe data."""
        try:
            return NormalizedRecipe(
                title=recipe_data.get("title", ""),
                description=recipe_data.get("description", ""),
                ingredients=recipe_data.get("ingredients", []),
                instructions=recipe_data.get("instructions", []),
                images=recipe_data.get("images", []),
                step_images=recipe_data.get("step_images", []),
                source_url=recipe_data.get("url", ""),
            )
        except Exception as e:
            console.print(f"[red]Error creating normalized recipe: {e}[/red]")
            return None

    async def search_and_store(
        self,
        query: str,
        max_results: int = 5,
        download_images: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Search for recipes, extract them, and store in vector database.

        Args:
            query: Search query
            max_results: Maximum number of results to process
            download_images: Whether to download images locally

        Returns:
            List of processed recipes
        """
        # Search web
        search_results = self.search_web(query, max_results=max_results * 2)

        processed_recipes = []

        for result in search_results:
            if len(processed_recipes) >= max_results:
                break

            url = result["url"]
            canonical_url = self.vector_db._canonicalize_url(url)
            title = result["title"]
            snippet = result["snippet"]

            # Skip list pages
            if self._is_recipe_list_page(title, snippet):
                console.print(f"[yellow]Skipping list page: {title}[/yellow]")
                continue

            # Skip if we already have this URL canonically stored
            if self.vector_db._find_existing_ids_by_url(canonical_url):
                console.print(f"[yellow]Skipping existing URL: {canonical_url}[/yellow]")
                continue

            # Fetch and extract
            recipe_data = await self.fetch_and_extract(url)

            if not recipe_data:
                continue

            recipe_id = self._generate_id(url)

            # Normalize URL before storage so cross-site duplicates can dedup by content.
            recipe_data["url"] = canonical_url

            # Download images if requested
            local_images = []
            if download_images and recipe_data.get("images"):
                tasks = [
                    self.download_image(img_url, recipe_id, i)
                    for i, img_url in enumerate(recipe_data["images"][:5])
                ]
                downloaded = await asyncio.gather(*tasks)
                local_images = [img for img in downloaded if img]

            recipe_data["local_images"] = local_images
            recipe_data["recipe_id"] = recipe_id

            # Store in vector database
            normalized = self._create_normalized_recipe(recipe_data)
            if normalized:
                success = self.vector_db.add(normalized)
                if success:
                    console.print(
                        f"[green]✓ Stored: {recipe_data.get('title', 'Unknown')}[/green]"
                    )
                    processed_recipes.append(recipe_data)

        return processed_recipes

    def search_and_store_sync(
        self,
        query: str,
        max_results: int = 5,
        download_images: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Synchronous wrapper for search_and_store.
        """
        return asyncio.run(self.search_and_store(query, max_results, download_images))

    async def search_existing(
        self, query: str, n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search for recipes in the existing vector database.

        Args:
            query: Search query
            n_results: Number of results to return

        Returns:
            List of matching recipes from the database
        """
        return self.vector_db.search(query, n_results=n_results)

    async def search_combined(
        self,
        query: str,
        ingredients: Optional[List[str]] = None,
        n_existing: int = 3,
        n_new: int = 3,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Search both existing database and web for recipes.

        Args:
            query: Recipe description or name
            ingredients: Optional list of ingredients to include in search
            n_existing: Number of results from existing database
            n_new: Number of new recipes to fetch from web

        Returns:
            Dict with 'existing' and 'new' recipe lists
        """
        # Build search query
        search_query = query
        if ingredients:
            search_query = f"{query} with {', '.join(ingredients)}"

        console.print(f"[blue]Combined search for:[/blue] {search_query}")

        # Search existing database
        existing = self.search_existing(search_query, n_results=n_existing)
        console.print(f"[green]Found {len(existing)} existing recipes[/green]")

        # Search and store new recipes
        new_recipes = await self.search_and_store(search_query, max_results=n_new)
        console.print(f"[green]Added {len(new_recipes)} new recipes[/green]")

        return {
            "existing": existing,
            "new": new_recipes,
        }

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    def close_sync(self):
        """Synchronous wrapper for close."""
        asyncio.run(self.close())


# Convenience function for quick searches
async def search_recipes(
    query: str,
    ingredients: Optional[List[str]] = None,
    vector_db_path: Optional[str] = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Convenience function to search for recipes.

    Args:
        query: Recipe description
        ingredients: Optional ingredients list
        vector_db_path: Path to vector database

    Returns:
        Dict with 'existing' and 'new' recipe lists
    """
    searcher = TavilyRecipeSearcher(vector_db_path=vector_db_path)
    try:
        return await searcher.search_combined(query, ingredients)
    finally:
        await searcher.close()
