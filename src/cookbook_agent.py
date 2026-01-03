"""
Cookbook Agent - Recipe fetching service.

This module provides a simple service for fetching recipes from:
- Existing vector database
- Web search via Tavily

The Cookbook Agent does NOT create new recipes - it only retrieves existing ones.
"""

import asyncio
from typing import List, Dict, Any, Optional

from rich.console import Console

from src.services.vector_db import RecipeVectorDB
from src.tavily_recipe_search import TavilyRecipeSearcher

console = Console()


class CookbookAgent:
    """
    Service for fetching and managing recipes.

    This agent searches for recipes in the local database and on the web,
    but does not create new recipes - that's the Top Chef's job.
    """

    def __init__(
        self,
        vector_db_path: Optional[str] = None,
        storage_dir: str = "./recipe_storage",
    ):
        """
        Initialize the Cookbook Agent.

        Args:
            vector_db_path: Path to persist the vector database
            storage_dir: Directory for storing recipe data
        """
        self.vector_db = RecipeVectorDB(vector_db_path)
        self.searcher = TavilyRecipeSearcher(
            storage_dir=storage_dir,
            vector_db_path=vector_db_path,
        )
        self._loop = None

    def _get_loop(self):
        """Get or create an event loop for async operations."""
        try:
            return asyncio.get_running_loop()
        except RuntimeError:
            if self._loop is None or self._loop.is_closed():
                self._loop = asyncio.new_event_loop()
            return self._loop

    def search_database(
        self,
        query: str,
        n_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search for recipes in the existing database.

        Args:
            query: Natural language search query
            n_results: Number of results to return

        Returns:
            List of matching recipes from the database
        """
        console.print(f"[blue]📚 Searching cookbook for:[/blue] {query}")
        results = self.vector_db.search(query, n_results=n_results)
        console.print(f"[green]Found {len(results)} recipes in database[/green]")
        return results

    def search_web(
        self,
        query: str,
        max_results: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Search the web for new recipes and store them.

        Args:
            query: Search query
            max_results: Maximum number of recipes to fetch

        Returns:
            List of newly fetched recipes
        """
        console.print(f"[blue]🌐 Searching web for:[/blue] {query}")

        loop = self._get_loop()
        try:
            recipes = loop.run_until_complete(
                self.searcher.search_and_store(query, max_results=max_results)
            )
        except RuntimeError:
            # If we're already in an async context
            import nest_asyncio
            nest_asyncio.apply()
            recipes = loop.run_until_complete(
                self.searcher.search_and_store(query, max_results=max_results)
            )

        console.print(f"[green]Found and stored {len(recipes)} new recipes[/green]")
        return recipes

    def search(
        self,
        query: str,
        include_web: bool = True,
        n_database: int = 3,
        n_web: int = 2,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Search both database and web for recipes.

        Args:
            query: Search query
            include_web: Whether to also search the web
            n_database: Number of database results
            n_web: Number of web results to fetch

        Returns:
            Dict with 'database' and 'web' recipe lists
        """
        results = {
            "database": self.search_database(query, n_results=n_database),
            "web": [],
        }

        if include_web:
            results["web"] = self.search_web(query, max_results=n_web)

        return results

    def get_recipe_details(self, recipe_id: str) -> Optional[Dict[str, Any]]:
        """
        Get full details of a specific recipe.

        Args:
            recipe_id: The unique ID of the recipe

        Returns:
            Full recipe data or None if not found
        """
        return self.vector_db.get_recipe_by_id(recipe_id)

    def get_total_recipes(self) -> int:
        """Get the total number of recipes in the database."""
        return self.vector_db.count()

    def format_recipe_summary(self, recipe: Dict[str, Any]) -> str:
        """
        Format a recipe as a readable summary.

        Args:
            recipe: Recipe data dictionary

        Returns:
            Formatted string summary
        """
        title = recipe.get("title", "Unknown Recipe")
        description = recipe.get("description", "")[:200]
        ingredients = recipe.get("ingredients", [])
        instructions = recipe.get("instructions", [])
        source = recipe.get("source_url", recipe.get("url", ""))

        summary = f"**{title}**\n"
        summary += f"{description}...\n"
        summary += f"• {len(ingredients)} ingredients\n"
        summary += f"• {len(instructions)} steps\n"
        if source:
            summary += f"• Source: {source}\n"

        return summary

    def format_recipe_full(self, recipe: Dict[str, Any]) -> str:
        """
        Format a recipe with full details.

        Args:
            recipe: Recipe data dictionary

        Returns:
            Formatted string with complete recipe
        """
        title = recipe.get("title", "Unknown Recipe")
        description = recipe.get("description", "")
        ingredients = recipe.get("ingredients", [])
        instructions = recipe.get("instructions", [])

        output = f"# {title}\n\n"
        output += f"{description}\n\n"

        output += "## Ingredients\n"
        for ing in ingredients:
            output += f"- {ing}\n"

        output += "\n## Instructions\n"
        for i, step in enumerate(instructions, 1):
            output += f"{i}. {step}\n"

        # Add timing info if available
        prep = recipe.get("prep_time")
        cook = recipe.get("cook_time")
        servings = recipe.get("servings")

        if prep or cook or servings:
            output += "\n---\n"
            if prep:
                output += f"**Prep time:** {prep} min | "
            if cook:
                output += f"**Cook time:** {cook} min | "
            if servings:
                output += f"**Servings:** {servings}"
            output += "\n"

        return output

    def close(self):
        """Clean up resources."""
        if self._loop and not self._loop.is_closed():
            self._loop.run_until_complete(self.searcher.close())
            self._loop.close()


# Convenience function
def create_cookbook(vector_db_path: Optional[str] = None) -> CookbookAgent:
    """Create a Cookbook Agent instance."""
    return CookbookAgent(vector_db_path=vector_db_path)
