"""
LLM-based recipe extraction from raw HTML.

This module provides a simpler, more fault-tolerant approach to recipe extraction
by leveraging LLM intelligence to parse raw HTML content directly.
"""

import json
from typing import Dict, Any, Optional, List
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
from rich.console import Console
from mistralai import Mistral

from src.conf import MISTRAL_API_KEY
from src.models import NormalizedRecipe

from prompts.search_prompts import RECIPE_EXTRACTION_PROMPT


# from src.conf import MODEL_NAME, llm_model
# Configure Mistral via OpenAI-compatible API
MODEL_NAME = "ministral-8b-latest"  # or "mistral-medium-latest", "mistral-small-latest"
client = Mistral(api_key=MISTRAL_API_KEY)

console = Console()


class NormalizedRecipe(BaseModel):
    title: str
    description: str
    ingredients: list[str]
    instructions: list[str]
    images: list[str]


# JSON schema for structured output
NormalizedRecipe_json_schema = {
    "type": "json_schema",
    "json_schema": {
        "name": "recipe_extraction",
        "strict": True,
        "schema": NormalizedRecipe.model_json_schema()
    }
}


RECIPE_EXTRACTION_PROMPT = """You are a recipe extraction expert. Your task is to analyze text content from a recipe webpage and extract the key recipe information.

Extract the following information:
- **title**: The recipe name/title
- **description**: A brief summary or description of the dish (1-3 sentences)
- **ingredients**: A list of all ingredients with their quantities (each item should be a complete ingredient line like "2 cups flour" or "1 tsp salt")
- **instructions**: Step-by-step cooking instructions (each step should be a separate item in the list)
- **images**: URLs of recipe images if you can find them in the text (often appear as full URLs), otherwise leave empty

Here is the text content extracted from the recipe page:

{html_content}

Please extract the recipe information and return it in the specified JSON format. If any field is not found, use an empty string for text fields or an empty list for array fields.
Focus on finding the actual recipe content - ignore navigation menus, advertisements, comments, and other non-recipe content.

"""
# # JSON schema for structured output
# NormalizedRecipe_json_schema = {
#     "type": "json_schema",
#     "json_schema": {
#         "name": "recipe_extraction",
#         "strict": True,
#         "schema": NormalizedRecipe.model_json_schema()
#     }
# }


async def extract_recipe_with_llm(html: str, url: str) -> Optional[Dict[str, Any]]:
    """
    Extract recipe content using LLM to parse text extracted from HTML.
    
    This is a simpler, more fault-tolerant approach that relies on the LLM's
    understanding of recipe structure from clean text rather than HTML markup.
    
    Args:
        html: Raw HTML content from the recipe page
        url: The source URL (used for image URL normalization)
        
    Returns:
        Dictionary with extracted recipe data, or None if extraction fails
    """
    try:
        # Parse HTML and clean
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove unnecessary elements
        for element in soup.find_all(['script', 'style', 'svg', 'nav', 'header', 'footer', 
                                       'aside', 'iframe', 'noscript', 'link', 'meta']):
            element.decompose()
        
        # Focus on main content areas (article, main, or div with recipe classes)
        main_content = (
            soup.find('article') or 
            soup.find('main') or 
            soup.find(class_=lambda c: c and ('recipe' in c.lower() or 'content' in c.lower())) or
            soup.find('body') or
            soup
        )
        
        # Extract clean text instead of HTML
        # Use get_text with separator to preserve structure
        page_text = main_content.get_text(separator='\n', strip=True)
        # Clean special characters and normalize whitespace
        page_text = ' '.join(page_text.split())  # Normalize whitespace
        page_text = page_text.encode('ascii', 'ignore').decode('ascii')  # Remove non-ASCII chars
        
        # Limit text size to avoid token overflow (keep ~8000 chars, ~2000 tokens)
        if len(page_text) > 100000:
            page_text = page_text[:100000]
        
        console.print(f"[dim]Extracting recipe with LLM (text size: {len(page_text)} chars)...[/dim]")
        
        # Call LLM with structured output
        prompt = RECIPE_EXTRACTION_PROMPT.format(html_content=page_text)
        
        response = client.chat.parse(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": "Extract the recipe information."
                },
                {
                    "role": "user",
                    "content": prompt
                },
            ],
            response_format=NormalizedRecipe,
            max_tokens=100_000,
            temperature=0
        )
        
        # Parse response
        recipe_data = NormalizedRecipe.model_validate_json(
            response.choices[0].message.content
        )
        
        console.print(f"[green]✓[/green] Extracted: {recipe_data.title}")
        console.print(f"  - {len(recipe_data.ingredients)} ingredients, {len(recipe_data.instructions)} steps")
        
        # Convert to dict and add URL
        result = recipe_data.model_dump()
        result['url'] = url
        
        # Build clean HTML representation
        result['content'] = _build_recipe_html(
            title=recipe_data.title,
            description=recipe_data.description,
            ingredients=recipe_data.ingredients,
            instructions=recipe_data.instructions,
        )
        
        return result
        
    except Exception as e:
        console.print(f"[red]Error extracting recipe with LLM: {e}[/red]")
        return None


def _build_recipe_html(title: str, description: str, ingredients: List[str], instructions: List[str]) -> str:
    """Build clean HTML representation of the recipe."""
    def escape_html(s: str) -> str:
        return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    
    parts = ['<article class="extracted-recipe">']
    
    if title:
        parts.append(f'<h1>{escape_html(title)}</h1>')
    
    if description:
        parts.append(f'<p class="description">{escape_html(description)}</p>')
    
    if ingredients:
        parts.append('<section class="ingredients"><h2>Ingredients</h2><ul>')
        for ing in ingredients:
            parts.append(f'<li>{escape_html(ing)}</li>')
        parts.append('</ul></section>')
    
    if instructions:
        parts.append('<section class="instructions"><h2>Instructions</h2><ol>')
        for step in instructions:
            parts.append(f'<li>{escape_html(step)}</li>')
        parts.append('</ol></section>')
    
    parts.append('</article>')
    return ''.join(parts)
