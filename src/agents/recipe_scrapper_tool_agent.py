"""
Recipe Scrapper Tool Agent

This module provides a tool agent for searching and scraping recipes from the web.
"""
from langchain.tools import tool
from src.tavily_recipe_search import TavilyRecipeSearcher

_recipe_searcher = None

def _get_recipe_searcher():
    global _recipe_searcher
    if _recipe_searcher is None:
        _recipe_searcher = TavilyRecipeSearcher()
    return _recipe_searcher

@tool
def search_and_scrape(query: str) -> str:
    """
    Search the web for recipes, extract them, and store them in the vector database.

    Args:
        query: Search query

    Returns:
        A summary of the recipes that were found and stored.
    """
    searcher = _get_recipe_searcher()
    recipes = searcher.search_and_store_sync(query, max_results=3)
    
    if not recipes:
        return "No new recipes found on the web."
        
    output = f"Found and stored {len(recipes)} new recipes:\n"
    for recipe in recipes:
        output += f"- {recipe.get('title', 'Untitled')}\n"
        
    return output

recipe_scrapper_tools = [search_and_scrape]
