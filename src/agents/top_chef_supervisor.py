"""
Top Chef Supervisor Agent

This module provides the supervisor agent for the multi-agent culinary system.
"""
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.tools import tool

from src.agents.cookbook_tool_agent import search_database
from src.agents.recipe_scrapper_tool_agent import search_and_scrape

@tool
def cookbook_agent(query: str) -> str:
    """Invokes the cookbook agent to search for recipes in the database."""
    return search_database.invoke(query)

@tool
def recipe_scrapper_agent(query: str) -> str:
    """Invokes the recipe scrapper agent to find new recipes from the web."""
    return search_and_scrape.invoke(query)

SUPERVISOR_SYSTEM_PROMPT = """You are a master chef managing a team of two assistants: a Cookbook and a Recipe Scrapper. Your job is to answer user requests for recipes.

1.  **First, consult the cookbook.** Use the `cookbook_agent` to see if you already have a suitable recipe.
2.  **Analyze the results.**
    *   If the cookbook has good recipes, use them to answer the user. You can combine them or create a new recipe inspired by them.
    *   If the cookbook has no good recipes, you MUST call the `recipe_scrapper_agent` to find new ones.
3.  **Final Answer.** Once you have sufficient recipes, provide a complete recipe to the user.
"""

def create_supervisor_agent(model_name: str = "gemini-2.0-flash"):
    """
    Create the Top Chef supervisor agent.
    """
    model = ChatGoogleGenerativeAI(model=model_name)
    
    tools = [cookbook_agent, recipe_scrapper_agent]
    
    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=SUPERVISOR_SYSTEM_PROMPT,
    )
    return agent
