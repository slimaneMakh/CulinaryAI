"""
Recipe Agent - Main entry point for the CulinaryAI system.

This module provides a unified interface to the multi-agent recipe system:
- Cookbook Agent: Fetches recipes from database and web
- Top Chef Agent: Creates original recipes and interacts with users

For most use cases, use the TopChefAgent directly for the full experience.
"""

from typing import Optional, Dict, Any

from rich.console import Console

from src.cookbook_agent import CookbookAgent, create_cookbook
from src.topchef_agent import TopChefAgent, set_cookbook

console = Console()


class RecipeSystem:
    """
    Unified interface for the CulinaryAI recipe system.

    Provides access to both the Cookbook (fetching) and Top Chef (creating) agents.
    """

    def __init__(
        self,
        vector_db_path: Optional[str] = None,
        model_name: str = "gemini-2.0-flash",
    ):
        """
        Initialize the recipe system.

        Args:
            vector_db_path: Path to persist the vector database
            model_name: LLM model for the Top Chef agent
        """
        # Initialize the Cookbook Agent
        self.cookbook = CookbookAgent(vector_db_path=vector_db_path)

        # Initialize the Top Chef Agent with the cookbook
        self.chef = TopChefAgent(cookbook=self.cookbook, model_name=model_name)

    def chat(self, message: str) -> Dict[str, Any]:
        """
        Chat with the Top Chef.

        Args:
            message: User's message

        Returns:
            A dictionary containing the chef's text response and an optional task_id
            for background web searches.
        """
        return self.chef.chat(message)

    def get_task_results(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Check the status of a web search task and get results if completed.

        Args:
            task_id: The ID of the task.

        Returns:
            A dictionary with task status and results, or None if task not found.
        """
        task = self.cookbook.get_task_status(task_id)
        if not task:
            return None

        results = {"status": task.status, "recipes": []}
        if task.status == "completed" and task.result:
            for recipe_id in task.result:
                recipe = self.cookbook.get_recipe_details(recipe_id)
                if recipe:
                    results["recipes"].append(recipe)
        return results


    def search_recipes(self, query: str, include_web: bool = True):
        """
        Search for recipes (direct cookbook access).

        Args:
            query: Search query
            include_web: Whether to include web search

        Returns:
            Dict with 'database' and 'web' recipe lists
        """
        return self.cookbook.search(query, include_web=include_web)

    # def get_stats(self) -> dict:
    #     """Get system statistics."""
    #     return {
    #         "total_recipes": self.cookbook.get_total_recipes(),
    #     }

    def reset_conversation(self):
        """Start a fresh conversation with the chef."""
        self.chef.reset_conversation()


def create_recipe_system(
    vector_db_path: Optional[str] = None,
    model_name: str = "gemini-2.0-flash",
) -> RecipeSystem:
    """
    Create a new recipe system instance.

    Args:
        vector_db_path: Path to persist the vector database
        model_name: LLM model for the agent

    Returns:
        Configured RecipeSystem
    """
    return RecipeSystem(vector_db_path=vector_db_path, model_name=model_name)


# Interactive mode
if __name__ == "__main__":
    console.print("\n[bold green]🍳 CulinaryAI Recipe System[/bold green]")
    console.print("=" * 40)
    console.print("\nWelcome! I'm Chef Claude, your personal culinary assistant.")
    console.print("Tell me what you'd like to cook, what ingredients you have,")
    console.print("or ask for recipe suggestions. I can find existing recipes")
    console.print("or create something unique just for you!")
    console.print("\nCommands:")
    console.print("  /stats  - Show database statistics")
    console.print("  /reset  - Start a new conversation")
    console.print("  /quit   - Exit")
    console.print("=" * 40 + "\n")

    system = RecipeSystem()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue

        # Handle commands
        if user_input.lower() in ["/quit", "/exit", "/q", "quit", "exit"]:
            console.print("\n[green]Bon appétit! Happy cooking! 🍳[/green]\n")
            break

        if user_input.lower() == "/stats":
            # stats = system.get_stats()
            # console.print(f"\n[blue]📊 Database Stats:[/blue]")
            # console.print(f"   Total recipes: {stats['total_recipes']}\n")
            continue

        if user_input.lower() == "/reset":
            system.reset_conversation()
            console.print("\n[yellow]🔄 Conversation reset. Fresh start![/yellow]\n")
            continue

        # Chat with the chef
        console.print("\n[dim]Chef is thinking...[/dim]\n")
        response = system.chat(user_input)
        console.print(f"[bold]Chef Claude:[/bold]\n{response}\n")
