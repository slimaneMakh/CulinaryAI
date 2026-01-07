"""
Cookbook Tool Agent

This module provides a simple tool agent for searching recipes in the local vector database.
"""
from langchain.tools import tool
from src.services.vector_db import RecipeVectorDB

_vector_db = None

def _get_vector_db():
    global _vector_db
    if _vector_db is None:
        _vector_db = RecipeVectorDB()
    return _vector_db

@tool
def search_database(query: str) -> str:
    """
    Search for recipes in the existing database.

    Args:
        query: Natural language search query

    Returns:
        A formatted string of matching recipes from the database.
    """
    vector_db = _get_vector_db()
    results = vector_db.search(query, n_results=5)
    if not results:
        return "No recipes found in the database."
    
    output = "Found the following recipes in the database:\n"
    for recipe in results:
        output += f"- {recipe.get('title', 'Untitled')}\n"
    return output

cookbook_tools = [search_database]

