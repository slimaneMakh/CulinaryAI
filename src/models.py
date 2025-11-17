from pydantic import BaseModel

# class Recipe(BaseModel):
# class RecipeSearch(BaseModel):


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


class NormalizedRecipe(BaseModel):
    title: str
    description: str
    ingredients: list[str]
    instructions: list[str]
    images: list[str]
    source_url: str = ""
    author: str = ""
    prep_time: int | None = None
    cook_time: int | None = None
    total_time: int | None = None
    servings: str = ""
    difficulty: str = ""
    cuisine: str = ""
    course: str = ""
    dietary_info: dict[str, str] = {}
    tags: list[str] = []