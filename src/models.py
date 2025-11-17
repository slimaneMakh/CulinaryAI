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