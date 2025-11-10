import hashlib
from pathlib import Path
import httpx

from typing import List, Dict, Any, Optional

from bs4 import BeautifulSoup


class RecipeScraper:
    """
    Scrapes recipe pages from the web, downloads images, and saves for embedding.
    
    Uses multiple search engines and scraping strategies similar to web-search-mcp.
    """

    def __init__(
        self, 
        storage_dir: str = "./recipe_storage",
        timeout: int = 30,
        max_concurrent: int = 3
    ):
        """
        Initialize the web recipe scraper.

        Args:
            storage_dir: Directory to store downloaded recipes and images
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
        
        self.client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        )

    def _generate_id(self, url: str) -> str:
        """Generate a unique ID for a URL."""
        return hashlib.md5(url.encode()).hexdigest()
    

    async def search_recipes_web(
        self, 
        ingredients: List[str], 
        preferences: Optional[str] = None,
        max_results: int = 5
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
            
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []
            
            # Parse search results
            for result in soup.find_all('div', class_='result')[:max_results]:
                # DuckDuckGo HTML uses 'result__a' class for result links
                title_elem = result.find('a', class_='result__a')
                snippet_elem = result.find('a', class_='result__snippet')
                
                if title_elem and title_elem.get('href'):
                    url = title_elem['href']
                    # DuckDuckGo uses redirect URLs, extract the actual URL
                    if 'uddg=' in url:
                        import urllib.parse
                        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
                        url = parsed.get('uddg', [url])[0]
                    
                    results.append({
                        'url': url,
                        'title': title_elem.get_text(strip=True),
                        'snippet': snippet_elem.get_text(strip=True) if snippet_elem else '',
                    })
            
            return results
        
        except Exception as e:
            print(f"Error searching recipes: {e}")
            return []