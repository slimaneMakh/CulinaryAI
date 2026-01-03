import asyncio
import datetime
import hashlib
import json
from pathlib import Path
import sys
import httpx
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from pydantic import BaseModel
from rich.console import Console
import traceback


from tavily import TavilyClient

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.conf import MODEL_NAME, TAVILY_API_KEY, llm_model
from src.models import RecipeListCheck_json_schema, RecipeSearchResult, RecipeListCheck, NormalizedRecipe
from src.llm_recipe_extractor import extract_recipe_with_llm
from prompts.search_prompts import is_list_page_prompt
from src.vector_db import RecipeVectorDB

console = Console()

tavily = TavilyClient(api_key=TAVILY_API_KEY)    

class RecipeScraper:
    """
    Scrapes recipe pages from the web, downloads images, and saves for embedding.

    Uses multiple search engines and scraping strategies similar to web-search-mcp.
    """

    def __init__(
        self,
        storage_dir: str = "./recipe_storage",
        vector_db_path: Optional[str] = None,
        timeout: int = 30,
        max_concurrent: int = 3,
    ):
        """
        Initialize the web recipe scraper.

        Args:
            storage_dir: Directory to store downloaded recipes and images
            vector_db_path: Path to persist the vector database. If None, uses in-memory storage
            timeout: Request timeout in seconds
            max_concurrent: Maximum concurrent downloads
        """
        self.storage_dir = Path(storage_dir)
        self.timeout = timeout
        self.max_concurrent = max_concurrent

        # Create storage directories
        self.recipes_dir = self.storage_dir / "recipes"
        self.images_dir = self.storage_dir / "images"
        self.metadata_dir = self.storage_dir / "metadata"

        for directory in [self.recipes_dir, self.images_dir, self.metadata_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Initialize vector database
        self.vector_db = RecipeVectorDB(vector_db_path)

        self.client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )

    def _generate_id(self, url: str) -> str:
        """Generate a unique ID for a URL."""
        return hashlib.md5(url.encode()).hexdigest()

    async def search_and_store_recipes_web(
        self,
        ingredients: List[str],
        preferences: Optional[str] = None,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search for recipe URLs using DuckDuckGo.

        Args:
            ingredients: List of ingredients to search for
            preferences: User preferences for the recipe
            max_results: Maximum number of results to return

        Returns:
            List of recipe URLs with metadata
        """
        # Build search query
        query_parts = [" ".join(ingredients), "recipe"]
        if preferences:
            query_parts.append(preferences)
        query = " ".join(query_parts)

        # Use DuckDuckGo HTML search
        search_url = "https://html.duckduckgo.com/html/"
        params = {"q": query}

        try:
            response = await self.client.post(search_url, data=params)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            results = []

            # Parse search results
            for result in soup.find_all("div", class_="result")[:max_results]:
                # DuckDuckGo HTML uses 'result__a' class for result links
                title_elem = result.find("a", class_="result__a")
                snippet_elem = result.find("a", class_="result__snippet")

                if title_elem and title_elem.get("href"):
                    url = title_elem["href"]
                    # DuckDuckGo uses redirect URLs, extract the actual URL
                    if "uddg=" in url:
                        import urllib.parse

                        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
                        url = parsed.get("uddg", [url])[0]

                    recipe = RecipeSearchResult(
                        url=url,
                        title=title_elem.get_text(strip=True),
                        snippet=(
                            snippet_elem.get_text(strip=True) if snippet_elem else ""
                        ),
                    )

                    if not self._is_recipe_list_page(recipe):

                        recipe_data = await self.extract_recipe_content(url)
                        if recipe_data:
                            # Add search metadata
                            recipe_data['search_title'] = recipe.title
                            recipe_data['search_snippet'] = recipe.snippet

                            # Save recipe
                            recipe_id = await self.save_raw_recipe(recipe_data)
                            results.append({
                                'recipe_id': recipe_id,
                                'url': recipe_data['url'],
                                'title': recipe_data['title'],
                                'local_images': recipe_data['local_images'],
                                'metadata_path': str(self.metadata_dir / f"{recipe_id}.json"),
                                'content_path': str(self.recipes_dir / f"{recipe_id}.html"),
                            })

                    else:
                        console.print(f"Skipped list of recipes page: {url}")

            return results

        except Exception as e:

            console.print(f"Error searching recipes: {e}")
            console.print(traceback.format_exc())
            return []

    def _is_recipe_list_page(self, recipe_search: RecipeSearchResult) -> bool:
        """
        Detect if a page contains a list of recipes rather than a single recipe.

        Args:
            recipe_search: RecipeSearchResult object

        Returns:
            True if this appears to be a recipe list page
        """

        # recipe_list_json_schema = RecipeListCheck.model_json_schema()

        prompt = is_list_page_prompt.format(
            title=recipe_search.title, description=recipe_search.snippet
        )
        # Minimal log for visibility (avoid verbose panels)
        console.print(f"Checking if list page for: {recipe_search.url}")

        response = llm_model.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                # {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
            # max_tokens=10,
            temperature=0.3,
            response_format=RecipeListCheck_json_schema,
        )

        answer = RecipeListCheck.model_validate_json(
            response.choices[0].message.content
        )

        console.print(
            f"Is list page: {answer.is_recipe_list}, Justification: {answer.justification}"
        )
        return answer.is_recipe_list

    async def extract_recipe_content(self, url: str):
        """Extract recipe content using LLM-based parsing.
        
        This is a simpler, more fault-tolerant approach that uses the LLM
        to understand and extract recipe structure from raw HTML.
        """
        try:
            response = await self.client.get(url)
            response.raise_for_status()
            html = response.text
            
            # Use LLM-based extraction
            recipe_data = await extract_recipe_with_llm(html, url)
            
            if not recipe_data:
                console.print(f"[yellow]Warning: Failed to extract recipe from {url}[/yellow]")
                return None
            
            # Extract images from HTML (LLM can't extract these from text)
            images = self.extract_images(html, url)
            recipe_data['images'] = images if images else []
            
            # Create normalized_recipe structure for vector ingestion
            recipe_data['normalized_recipe'] = {
                'title': recipe_data.get('title', ''),
                'description': recipe_data.get('description', ''),
                'ingredients': recipe_data.get('ingredients', []),
                'instructions': recipe_data.get('instructions', []),
            }
            
            return recipe_data
            
        except Exception as e:
            console.print(f"[red]Error extracting recipe from {url}: {e}[/red]")
            console.print(traceback.format_exc())
            return None
    
    def extract_images(self, html: str, url: str) -> List[str]:
        """Extract image URLs from HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        images = []
        
        # Get og:image first (usually the main recipe image)
        og_img = soup.find('meta', property='og:image')
        if og_img and og_img.get('content'):
            images.append(urljoin(url, og_img['content']))
        
        # Get all other images
        for img in soup.find_all('img', src=True):
            img_url = urljoin(url, img['src'])
            if img_url.startswith('http'):
                images.append(img_url)
        
        # Remove duplicates, keep first 10
        return list(dict.fromkeys(images))[:10]
    
    async def save_raw_recipe(self, recipe_data: Dict[str, Any]) -> str:
        """
        Save recipe data and download images.

        Args:
            recipe_data: Recipe data to save

        Returns:
            Recipe ID
        """
        recipe_id = self._generate_id(recipe_data['url'])

        # Download images
        downloaded_images = []
        if recipe_data.get('images'):
            tasks = [
                self.download_image(img_url, recipe_id, i)
                for i, img_url in enumerate(recipe_data['images'][:5])  # Limit to 5 images
            ]
            downloaded_images = await asyncio.gather(*tasks)
            downloaded_images = [img for img in downloaded_images if img]

        # Update recipe data with local image paths
        recipe_data['local_images'] = downloaded_images
        recipe_data['scraped_at'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        recipe_data['recipe_id'] = recipe_id

        # Save HTML content
        html_path = self.recipes_dir / f"{recipe_id}.html"
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(recipe_data.get('content', ''))

        # Save metadata
        metadata_path = self.metadata_dir / f"{recipe_id}.json"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(recipe_data, f, indent=2, ensure_ascii=False)

        # Add recipe to vector database
        normalized_recipe = self._create_normalized_recipe(recipe_data)
        if normalized_recipe:
            success = self.vector_db.add_recipe(normalized_recipe)
            if success:
                console.print(f"[green]Successfully added recipe to vector database: {recipe_data.get('title', '')}[/green]")
            else:
                console.print(f"[red]Failed to add recipe to vector database: {recipe_data.get('title', '')}[/red]")

        return recipe_id

    def _create_normalized_recipe(self, recipe_data: Dict[str, Any]) -> Optional[NormalizedRecipe]:
        """
        Create a NormalizedRecipe object from recipe data.

        Args:
            recipe_data: Raw recipe data dictionary

        Returns:
            NormalizedRecipe object or None if creation fails
        """
        try:
            normalized_recipe = NormalizedRecipe(
                title=recipe_data.get('title', ''),
                description=recipe_data.get('description', ''),
                ingredients=recipe_data.get('ingredients', []),
                instructions=recipe_data.get('instructions', []),
                images=recipe_data.get('images', []),
                source_url=recipe_data.get('url', ''),
                author=recipe_data.get('author', ''),
                prep_time=recipe_data.get('prep_time'),
                cook_time=recipe_data.get('cook_time'),
                total_time=recipe_data.get('total_time'),
                servings=recipe_data.get('servings', ''),
                difficulty=recipe_data.get('difficulty', ''),
                cuisine=recipe_data.get('cuisine', ''),
                course=recipe_data.get('course', ''),
                dietary_info=recipe_data.get('dietary_info', {}),
                tags=recipe_data.get('tags', [])
            )
            return normalized_recipe
        except Exception as e:
            console.print(f"[red]Error creating normalized recipe: {e}[/red]")
            return None


    async def download_image(self, image_url: str, recipe_id: str, img_index: int) -> Optional[str]:
        """
        Download an image and save it locally.

        Args:
            image_url: URL of the image
            recipe_id: ID of the recipe
            img_index: Index of the image for the recipe

        Returns:
            Local path to the downloaded image
        """
        try:
            response = await self.client.get(image_url)
            response.raise_for_status()
            
            # Determine file extension
            content_type = response.headers.get('content-type', '')
            ext = '.jpg'
            if 'png' in content_type:
                ext = '.png'
            elif 'gif' in content_type:
                ext = '.gif'
            elif 'webp' in content_type:
                ext = '.webp'
            
            # Skip very small/tracker images
            try:
                content_length = int(response.headers.get('content-length', '0'))
            except ValueError:
                content_length = 0
            if content_length and content_length < 1024:
                return None
            if len(response.content or b'') < 1024:
                return None

            # Save image
            filename = f"{recipe_id}_img_{img_index}{ext}"
            filepath = self.images_dir / filename
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            return str(filepath)
        
        except Exception as e:
            print(f"Error downloading image {image_url}: {e}")
            return None


#%% Using tavily

class Tavily_search_result(BaseModel):
    title: str
    url: str
    content: str
    html: Optional[str] = None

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


if __name__ == "__main__":
    tavily_scrape_web_recipes("High cuisine chicken recipe with spicy flavors", None, 3)