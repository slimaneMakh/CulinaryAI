import asyncio
from pathlib import Path
import sys
from rich.console import Console

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.recipe_scraper import RecipeScraper

console = Console()

async def main():
     
    scraper = RecipeScraper()
    ingredients = ["Poulet frit", "goshujang"]
    recipe_data = await scraper.search_and_store_recipes_web(ingredients)
    console.print(recipe_data)


if __name__ == "__main__":
    asyncio.run(main())