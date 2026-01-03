"""
FastMCP Server for Recipe Fetcher
Implements MCP protocol for recipe search and web scraping tools
"""
import os
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.conf import TAVILY_API_KEY

# Add parent directory to path

from fastmcp import FastMCP
from src.vector_db import RecipeVectorDB, SemanticRecipeSearch
from src.recipe_scraper import RecipeScraper

# Initialize FastMCP server
mcp = FastMCP("recipe-fetcher")

# Initialize services
vector_db = RecipeVectorDB(db_path="./vector_db", collection_name="recipes")
semantic_search = SemanticRecipeSearch(vector_db)
recipe_scraper = RecipeScraper(
    storage_dir="./recipe_storage",
    vector_db_path="./vector_db"
)


@mcp.tool()
async def search_recipes(
    query: str,
    max_results: int = 5,
    ingredient_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Search for recipes in the vector database using semantic search.
    
    Args:
        query: Natural language description of the desired recipe
        max_results: Maximum number of results to return (default: 5)
        ingredient_filter: Comma-separated ingredients that must be included
        
    Returns:
        List of recipes matching the search criteria
    """
    # Parse ingredient filter
    ingredients = [ing.strip() for ing in ingredient_filter.split(",")] if ingredient_filter else []
    
    # Build enhanced query if ingredients provided
    if ingredients:
        enhanced_query = f"{query}. Must contain: {', '.join(ingredients)}"
    else:
        enhanced_query = query
    
    results = semantic_search.search(enhanced_query, max_results=max_results)
    
    # Additional filtering by ingredients
    if ingredients:
        filtered_results = []
        for recipe in results:
            recipe_ingredients = recipe.get('ingredients', [])
            recipe_ingredients_lower = [ing.lower() for ing in recipe_ingredients]
            
            all_present = all(
                any(filter_ing.lower() in ing for ing in recipe_ingredients_lower)
                for filter_ing in ingredients
            )
            
            if all_present:
                filtered_results.append(recipe)
        
        return filtered_results[:max_results]
    
    return results


@mcp.tool()
async def scrape_web_recipes(
    description: str,
    ingredients: Optional[str] = None,
    max_results: int = 3
) -> List[Dict[str, Any]]:
    """
    Scrape new recipes from the web and add them to the vector database.
    
    Args:
        description: Description of the recipe to search for
        ingredients: Comma-separated list of ingredients
        max_results: Maximum number of recipes to scrape (default: 3)
        
    Returns:
        List of newly scraped recipes
    """
    # Parse ingredients
    ingredient_list = [ing.strip() for ing in ingredients.split(",")] if ingredients else []
    
    # Scrape recipes
    results = await recipe_scraper.search_and_store_recipes_web(
        ingredients=ingredient_list,
        preferences=description,
        max_results=max_results
    )
    
    return results



from tavily import TavilyClient
tavily = TavilyClient(api_key=TAVILY_API_KEY)

class Tavily_search_result(BaseModel):
    title: str
    url: str
    content: str
    html: Optional[str] = None

@mcp.tool()
def tavily_scrape_web_recipes(
    description: str,
    ingredients: Optional[str] = None,
    max_results: int = 3
) -> List[Tavily_search_result]:
    """
    Use Tavily API to scrape new recipes from the web and add them to the vector database.
    
    Args:
        description: Description of the recipe to search for
        ingredients: Comma-separated list of ingredients
        max_results: Maximum number of recipes to scrape (default: 3)
    Returns:
        List of newly scraped recipes
    """
    query = description
    if ingredients:
        query += " with " + ingredients
    
    response = tavily.search(query=query, number=max_results, include_raw_content=True)
    recipes = []
    for item in response.get("results", []):
        r = {
            "title": item.get("title"),
            "url": item.get("url"),
            "content": item.get("content"),
            "html": item.get("raw_content")
        }
        recipes.append(r)
    return recipes



# @mcp.tool()
# async def get_recipe_by_id(recipe_id: str) -> Optional[Dict[str, Any]]:
#     """
#     Get detailed information about a specific recipe.
    
#     Args:
#         recipe_id: Unique identifier of the recipe¨
        
#     Returns:
#         Recipe details including ingredients and instructions
#     """
#     return vector_db.get_recipe_by_id(recipe_id)


if __name__ == "__main__":
    mcp.run()
    # tavily_scrape_web_recipes(
    #     description="Vegan chocolate cake",
    #     ingredients="cocoa,flour,sugar",
    #     max_results=2
    # )