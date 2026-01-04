"""
Cookbook Agent - Recipe fetching service.

This module provides a simple service for fetching recipes from:
- Existing vector database
- Web search via Tavily

The Cookbook Agent does NOT create new recipes - it only retrieves existing ones.
"""

import asyncio
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from rich.console import Console

from src.models import Task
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
    ) -> Dict[str, Any]:
        """
        Submits a web search task to the queue.

        Args:
            query: Search query
            max_results: Maximum number of recipes to fetch (passed to worker)

        Returns:
            A dictionary with the status and task_id
        """
        console.print(f"[blue]🌐 Queuing web search for:[/blue] {query}")

        task = Task(query=query)
        task_path = Path("task_queue") / "pending" / f"{task.task_id}.json"
        
        with open(task_path, "w") as f:
            f.write(task.model_dump_json(indent=4))
        
        console.print(f"[green]Task {task.task_id} queued.[/green]")
        return {"status": "pending", "task_id": task.task_id}

    def get_task_status(self, task_id: str) -> Optional[Task]:
        """
        Checks the status of a background task.
        
        Searches through all task directories to find the task file.

        Args:
            task_id: The ID of the task to check.

        Returns:
            The Task object if found, otherwise None.
        """
        for status_dir in ["pending", "processing", "completed", "failed"]:
            task_path = Path("task_queue") / status_dir / f"{task_id}.json"
            if task_path.exists():
                with open(task_path, "r") as f:
                    data = json.load(f)
                    return Task(**data)
        return None


    def search(
        self,
        query: str,
        include_web: bool = True,
        n_database: int = 3,
        n_web: int = 2,
    ) -> Dict[str, Any]:
        """
        Search database and optionally queue a web search.

        Args:
            query: Search query
            include_web: Whether to also queue a web search
            n_database: Number of database results
            n_web: Number of web results to fetch in the background

        Returns:
            Dict with 'database' results and 'web' task info.
        """
        results: Dict[str, Any] = {
            "database": self.search_database(query, n_results=n_database),
            "web": None,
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


# Convenience function
def create_cookbook(vector_db_path: Optional[str] = None) -> CookbookAgent:
    """Create a Cookbook Agent instance."""
    return CookbookAgent(vector_db_path=vector_db_path)
