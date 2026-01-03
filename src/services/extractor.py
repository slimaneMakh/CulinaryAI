"""LLM-based recipe extraction service."""

from typing import Optional

from bs4 import BeautifulSoup
from mistralai import Mistral
from rich.console import Console

from src.config import MISTRAL_API_KEY, MISTRAL_MODEL
from src.models import ExtractedRecipe
from src.prompts import RECIPE_EXTRACTION_PROMPT

console = Console()


class RecipeExtractor:
    """Service for extracting recipes from HTML using LLM."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize the extractor.

        Args:
            api_key: Mistral API key (uses settings if not provided)
            model: Model name (uses settings if not provided)
        """
        self._api_key = api_key or MISTRAL_API_KEY
        self._model = model or MISTRAL_MODEL
        self._client = Mistral(api_key=self._api_key)

    def _clean_html(self, html: str) -> str:
        """Extract clean text from HTML."""
        soup = BeautifulSoup(html, "html.parser")

        # Remove unnecessary elements
        for element in soup.find_all(
            [
                "script", "style", "svg", "nav", "header", "footer",
                "aside", "iframe", "noscript", "link", "meta",
            ]
        ):
            element.decompose()

        # Focus on main content areas
        main_content = (
            soup.find("article")
            or soup.find("main")
            or soup.find(
                class_=lambda c: c and ("recipe" in c.lower() or "content" in c.lower())
            )
            or soup.find("body")
            or soup
        )

        # Extract clean text
        page_text = main_content.get_text(separator="\n", strip=True)
        page_text = " ".join(page_text.split())  # Normalize whitespace
        page_text = page_text.encode("ascii", "ignore").decode("ascii")  # Remove non-ASCII

        # Limit text size
        if len(page_text) > 100000:
            page_text = page_text[:100000]

        return page_text

    async def extract(self, html: str, url: str) -> Optional[ExtractedRecipe]:
        """
        Extract recipe from HTML content.

        Args:
            html: Raw HTML content
            url: Source URL

        Returns:
            Extracted recipe or None if extraction fails
        """
        try:
            page_text = self._clean_html(html)
            console.print(f"[dim]Extracting recipe (text size: {len(page_text)} chars)...[/dim]")

            prompt = RECIPE_EXTRACTION_PROMPT.format(html_content=page_text)

            response = self._client.chat.parse(
                model=self._model,
                messages=[
                    {"role": "system", "content": "Extract the recipe information."},
                    {"role": "user", "content": prompt},
                ],
                response_format=ExtractedRecipe,
                max_tokens=100_000,
                temperature=0,
            )

            recipe = ExtractedRecipe.model_validate_json(
                response.choices[0].message.content
            )

            console.print(f"[green]✓[/green] Extracted: {recipe.title}")
            console.print(f"  - {len(recipe.ingredients)} ingredients, {len(recipe.instructions)} steps")

            return recipe

        except Exception as e:
            console.print(f"[red]Extraction error: {e}[/red]")
            return None
