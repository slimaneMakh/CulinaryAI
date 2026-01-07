"""
Recipe Agent - Main entry point for the CulinaryAI system.

This module provides a unified interface to the multi-agent recipe system.
"""

from rich.console import Console
from langchain_core.messages import HumanMessage
from src.multi_agent_graph import culinary_graph

console = Console()


class CulinaryAISystem:
    """
    Unified interface for the CulinaryAI multi-agent recipe system.
    """

    def __init__(self):
        """
        Initialize the recipe system.
        """
        self.graph = culinary_graph

    def chat(self, message: str) -> str:
        """
        Chat with the CulinaryAI system.

        Args:
            message: User's message

        Returns:
            The final response from the chef.
        """
        inputs = {"messages": [HumanMessage(content=message)]}
        response = self.graph.invoke(inputs)
        return response['messages'][-1].content

    def reset_conversation(self):
        """
        In a real scenario, you might want to clear the state of the graph.
        For now, we just print a message.
        """
        console.print("\n[yellow]Conversation reset is not fully implemented for the new graph system yet.[/yellow]\n")


# Interactive mode
if __name__ == "__main__":
    console.print("\n[bold green]🍳 CulinaryAI Recipe System[/bold green]")
    console.print("=" * 40)
    console.print("\nWelcome! I'm Chef Claude, your personal culinary assistant.")
    console.print("Tell me what you'd like to cook, what ingredients you have,")
    console.print("or ask for recipe suggestions. I can find existing recipes")
    console.print("or create something unique just for you!")
    console.print("\nCommands:")
    console.print("  /reset  - Start a new conversation")
    console.print("  /quit   - Exit")
    console.print("=" * 40 + "\n")

    system = CulinaryAISystem()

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

        if user_input.lower() == "/reset":
            system.reset_conversation()
            continue

        # Chat with the chef
        console.print("\n[dim]Chef is thinking...[/dim]\n")
        response = system.chat(user_input)
        console.print(f"[bold]Chef Claude:[/bold]\n{response}\n")
