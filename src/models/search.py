"""Search-related data models."""

from pydantic import BaseModel


class SearchResult(BaseModel):
    """A search result from Tavily."""

    url: str
    title: str
    snippet: str
    score: float = 0.0


class RecipeListCheck(BaseModel):
    """Result of checking if a page is a recipe list."""

    is_recipe_list: bool
    justification: str
