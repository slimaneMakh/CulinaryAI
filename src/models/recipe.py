"""Recipe data models."""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional


class RecipeBase(BaseModel):
    """Base fields shared by all recipe types."""

    title: str
    description: str
    ingredients: list[str]
    instructions: list[str]
    prep_time: int | None = None
    cook_time: int | None = None
    total_time: int | None = None
    servings: str = ""
    difficulty: str = ""
    cuisine: str = ""


class ExtractedRecipe(RecipeBase):
    """Recipe extracted from a webpage by LLM."""

    images: list[str] = []
    step_images: list[str] = []


class NormalizedRecipe(RecipeBase):
    """A recipe fetched from the web and stored in the database."""

    images: list[str] = []
    step_images: list[str] = []
    source_url: str = ""
    author: str = ""
    course: str = ""
    dietary_info: dict[str, str] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class GeneratedRecipe(RecipeBase):
    """A recipe created by the Top Chef agent."""

    tips: list[str] = Field(default_factory=list)
    inspiration_sources: list[str] = Field(default_factory=list)

    @property
    def is_generated(self) -> bool:
        """Flag to distinguish from fetched recipes."""
        return True


class RecipeSearchResult(BaseModel):
    url: str
    title: str
    snippet: str


class RecipeListCheck(BaseModel):
    is_recipe_list: bool
    justification: str


RecipeListCheck_json_schema = {
    "type": "json_schema",
    "json_schema": {
        "schema": {
            "type": "object",
            "properties": {
                "justification": {
                    "title": "Justification",
                    "type": "string",
                    "description": "Justification to the is_recipe_list field",
                },
                "is_recipe_list": {
                    "title": "Is List Page",
                    "type": "boolean",
                    "description": "True if it is a list of recipe",
                },
            },
            "required": ["justification", "is_recipe_list"],
        }
    },
}
