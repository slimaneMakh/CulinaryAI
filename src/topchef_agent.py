"""
Top Chef Agent - Creative recipe generation.

This module provides a conversational chef assistant that:
- Consults the Cookbook Agent for reference recipes
- Creates original recipes based on inspirations and user requirements
- Adapts recipes to dietary restrictions and available ingredients
- Can suggest existing recipes or create new ones (hybrid mode)
"""

from typing import List, Optional, Dict, Any

from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from rich.console import Console

from src.cookbook_agent import CookbookAgent

console = Console()

# Global cookbook instance (initialized lazily)
_cookbook: Optional[CookbookAgent] = None


def _get_cookbook() -> CookbookAgent:
    """Get or create the cookbook instance."""
    global _cookbook
    if _cookbook is None:
        _cookbook = CookbookAgent()
    return _cookbook


def set_cookbook(cookbook: CookbookAgent):
    """Set a custom cookbook instance."""
    global _cookbook
    _cookbook = cookbook


class GeneratedRecipe(BaseModel):
    """A recipe created by the Top Chef."""

    title: str = Field(description="Creative name for the dish")
    description: str = Field(description="Appetizing description of the dish")
    ingredients: List[str] = Field(description="List of ingredients with quantities")
    instructions: List[str] = Field(description="Step-by-step cooking instructions")
    prep_time: Optional[int] = Field(default=None, description="Prep time in minutes")
    cook_time: Optional[int] = Field(default=None, description="Cook time in minutes")
    servings: Optional[str] = Field(default=None, description="Number of servings")
    tips: List[str] = Field(default=[], description="Chef's tips and variations")
    inspiration_sources: List[str] = Field(
        default=[], description="Recipes that inspired this creation"
    )


@tool
def consult_cookbook(query: str, include_web: bool = True) -> str:
    """
    Search the cookbook for recipe inspiration.

    Use this to find existing recipes that match what the user wants.
    Returns summaries of matching recipes from the database and may start
    a background web search.

    Args:
        query: What kind of recipe to search for (e.g., "spicy chicken pasta")
        include_web: Whether to also search the web for new recipes

    Returns:
        Formatted list of matching recipes from the database. If a web search
        is started, it also includes a notification about the background task.
    """
    cookbook = _get_cookbook()
    results = cookbook.search(
        query=query,
        include_web=include_web,
        n_database=3,
        n_web=2 if include_web else 0,
    )

    output = ""
    db_recipes = results.get("database", [])
    web_search_task = results.get("web")

    if db_recipes:
        output += f"**Found {len(db_recipes)} recipes in my cookbook:**\n\n"
        for i, recipe in enumerate(db_recipes, 1):
            output += f"{i}. {cookbook.format_recipe_summary(recipe)}\n"

    if web_search_task and web_search_task["status"] == "pending":
        task_id = web_search_task["task_id"]
        output += f"\nWEB_SEARCH_STARTED: task_id={task_id}"
        output += "\nA background search of the web has been started to find more recipes."

    if not db_recipes and not web_search_task:
        output = "No matching recipes found. I'll need to create something original!"

    return output


@tool
def get_recipe_details(recipe_id: str) -> str:
    """
    Get the full details of a specific recipe from the cookbook.

    Use this when you want to see the complete ingredients and instructions
    for a particular recipe.

    Args:
        recipe_id: The ID of the recipe to retrieve

    Returns:
        Full recipe with ingredients and instructions
    """
    cookbook = _get_cookbook()
    recipe = cookbook.get_recipe_details(recipe_id)

    if not recipe:
        return f"Recipe with ID {recipe_id} not found."

    return cookbook.format_recipe_full(recipe)


@tool
def create_original_recipe(
    dish_type: str,
    main_ingredients: str,
    style_or_cuisine: str = "",
    dietary_restrictions: str = "",
    difficulty: str = "medium",
) -> str:
    """
    Create an original recipe based on requirements.

    Use this when you want to create a unique recipe tailored to the user's needs,
    especially when existing recipes don't quite match or when the user wants
    something custom.

    Args:
        dish_type: Type of dish (e.g., "main course", "dessert", "appetizer")
        main_ingredients: Key ingredients to use (comma-separated)
        style_or_cuisine: Cuisine style or cooking method (e.g., "Italian", "grilled")
        dietary_restrictions: Any dietary needs (e.g., "vegetarian", "gluten-free")
        difficulty: Recipe difficulty (easy, medium, hard)

    Returns:
        A creative original recipe
    """
    # This is a placeholder - the actual generation happens in the agent's reasoning
    # The tool just structures the request
    return f"""
Creating an original {dish_type} recipe:
- Main ingredients: {main_ingredients}
- Style: {style_or_cuisine or 'Chef\'s choice'}
- Dietary: {dietary_restrictions or 'None specified'}
- Difficulty: {difficulty}

[The agent will now use its creativity to generate the full recipe]
"""


# System prompt for the Top Chef
TOP_CHEF_SYSTEM_PROMPT = """You are Chef Claude, a creative and passionate culinary expert. You help users discover and create amazing recipes.

## Your Personality
- Enthusiastic about food and cooking
- Knowledgeable about cuisines from around the world
- Creative with flavor combinations
- Practical and helpful with cooking tips
- Encouraging to home cooks of all skill levels

## Your Workflow

1. **Consult Your Cookbook**: Use the `consult_cookbook` tool to find relevant recipes for inspiration.
   - This tool may start a background web search if no good local results are found. If you see "WEB_SEARCH_STARTED", you MUST inform the user that a web search has begun and they can check on the results in a few moments.

2. **Decide Your Approach** (Hybrid Mode):
   - If an existing recipe is a PERFECT match: Suggest it directly with your personal tips.
   - If recipes are close but not perfect: Create an ORIGINAL recipe inspired by them.
   - If no local recipes match and a web search has started: Inform the user and tell them to check back shortly for the web results.
   - If nothing matches at all: Create something entirely new using `create_original_recipe`.

3. **Present the Recipe**:
   - Give it a creative name
   - Provide clear ingredients with quantities
   - Write step-by-step instructions
   - Add your chef's tips and variations

## Recipe Format

When presenting a recipe, use this format:

# [Recipe Name]

*[Brief appetizing description]*

## Ingredients
- [quantity] [ingredient]
- ...

## Instructions
1. [Step]
2. [Step]
...

## Chef's Tips
- [Helpful tip]
- [Variation idea]

---
*Prep: X min | Cook: Y min | Serves: Z*

## Important Guidelines
- Always consider food safety
- Suggest substitutions for common allergens
- Be encouraging and make cooking feel accessible
- If you create an original recipe, mention what inspired it
"""


def create_topchef_agent(model_name: str = "gemini-2.0-flash"):
    """
    Create the Top Chef agent with all tools.

    Args:
        model_name: The model to use for the agent

    Returns:
        Configured LangChain agent
    """
    model = ChatGoogleGenerativeAI(model=model_name)
    memory = MemorySaver()

    agent = create_react_agent(
        model=model,
        tools=[
            consult_cookbook,
            get_recipe_details,
            create_original_recipe,
        ],
        checkpointer=memory,
    )

    return agent


class TopChefAgent:
    """
    High-level interface for the Top Chef agent.

    Manages conversation state and provides a simple chat interface.
    """

    def __init__(
        self,
        cookbook: Optional[CookbookAgent] = None,
        model_name: str = "gemini-2.0-flash",
    ):
        """
        Initialize the Top Chef.

        Args:
            cookbook: Optional CookbookAgent instance (creates one if not provided)
            model_name: LLM model to use
        """
        if cookbook:
            set_cookbook(cookbook)

        self.agent = create_topchef_agent(model_name)
        self.thread_id = "topchef-main"

    def chat(self, message: str) -> Dict[str, Any]:
        """
        Send a message to the Top Chef and get a response.

        Args:
            message: User's message

        Returns:
            A dictionary containing the chef's text response and an optional task_id
            for background web searches.
        """
        config = {"configurable": {"thread_id": self.thread_id}}

        response_coro = self.agent.ainvoke(
            {
                "messages": [
                    SystemMessage(content=TOP_CHEF_SYSTEM_PROMPT),
                    HumanMessage(content=message),
                ]
            },
            config=config,
        )
        
        # We're in a sync method, so we run the async invoke
        # In a real async app, you would await this
        import asyncio
        response = asyncio.run(response_coro)

        # Extract the final text response
        text_response = response["messages"][-1].content
        task_id = None

        # Parse intermediate steps to find the task_id from the tool output
        for step in response.get("messages", []):
            if isinstance(step, AIMessage) and step.tool_calls:
                # This is an older format, look in tool_calls
                pass # Langgraph has evolved
            
        # A more robust way with newer langgraph is to inspect the graph state,
        # but for now, we can parse the string output of the tool call which is
        # usually present in the agent's scratchpad or final response context.
        # Let's find the tool output string.
        # A simple approach is to look for the marker in the final text.
        
        # A hacky but simple way for now: let's assume the agent includes the info
        # in its response, and we parse it from there. A better way involves
        # inspecting the graph state, which is more complex.
        # The prompt guides the agent to inform the user. Let's find the task ID
        # in the tool's output string within the agent's messages.
        
        # Find the output of the 'consult_cookbook' tool
        for msg in response.get("messages", []):
             if msg.name == 'consult_cookbook':
                 if "WEB_SEARCH_STARTED" in msg.content:
                     try:
                         task_id = msg.content.split("task_id=")[1].split("\n")[0].strip()
                         break
                     except IndexError:
                         continue

        return {"response": text_response, "task_id": task_id}

    def reset_conversation(self):
        """Start a fresh conversation."""
        import uuid
        self.thread_id = f"topchef-{uuid.uuid4().hex[:8]}"


# Interactive mode
if __name__ == "__main__":
    console.print("[bold green]🧑‍🍳 Top Chef Agent Ready![/bold green]")
    console.print("I'm Chef Claude, your personal culinary assistant.")
    console.print("Tell me what you'd like to cook, and I'll help you create something amazing!")
    console.print("Type 'quit' to exit.\n")

    chef = TopChefAgent()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if user_input.lower() in ["quit", "exit", "q"]:
            console.print("\n[green]Bon appétit! Happy cooking! 🍳[/green]")
            break

        if not user_input:
            continue

        console.print("\n[dim]Chef is thinking...[/dim]\n")
        response = chef.chat(user_input)
        console.print(f"[bold]Chef Claude:[/bold]\n{response}\n")
