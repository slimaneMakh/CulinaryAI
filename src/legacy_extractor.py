"""
Legacy recipe extraction using JSON-LD and DOM heuristics.

This module contains the original complex extraction logic that used:
- schema.org JSON-LD parsing with recursive Recipe finder
- Multiple DOM selector strategies (WPRM, Tasty Recipes, Mediavine)
- Heading-based fallback extraction
- Image filtering with tracker blacklists

Preserved for reference. The active codebase now uses LLM-based extraction.
"""

import re
import json
from typing import Dict, Any, Optional, List
from bs4 import BeautifulSoup
from urllib.parse import urljoin


def parse_schema_org_recipe(soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
    """Find and return the first schema.org Recipe object from JSON-LD blocks."""
    def find_recipe(obj: Any) -> Optional[Dict[str, Any]]:
        if isinstance(obj, dict):
            typ = obj.get('@type')
            if typ:
                if isinstance(typ, list):
                    if any(isinstance(t, str) and t.lower() == 'recipe' for t in typ):
                        return obj
                elif isinstance(typ, str) and 'recipe' in typ.lower():
                    return obj
            # Explore @graph or nested
            for k, v in obj.items():
                res = find_recipe(v)
                if res:
                    return res
        elif isinstance(obj, list):
            for item in obj:
                res = find_recipe(item)
                if res:
                    return res
        return None

    for script in soup.find_all('script', type='application/ld+json'):
        try:
            data = script.string or script.get_text() or ''
            if not data.strip():
                continue
            parsed = json.loads(data)
        except Exception:
            continue

        # Some sites wrap in @graph
        if isinstance(parsed, dict) and '@graph' in parsed:
            res = find_recipe(parsed['@graph'])
            if res:
                return res
        res = find_recipe(parsed)
        if res:
            return res
    return None


def extract_ingredients_from_ld(ld: Dict[str, Any]) -> List[str]:
    """Extract ingredients from JSON-LD Recipe object."""
    ing = ld.get('recipeIngredient')
    result: List[str] = []
    if isinstance(ing, str):
        result = [s.strip() for s in re.split(r'\r?\n+', ing) if s.strip()]
    elif isinstance(ing, list):
        for item in ing:
            if isinstance(item, str):
                result.append(item.strip())
            elif isinstance(item, dict):
                txt = item.get('text') or item.get('name')
                if txt:
                    result.append(str(txt).strip())
    return [i for i in result if i]


def extract_instructions_from_ld(ld: Dict[str, Any]) -> List[str]:
    """Extract instructions from JSON-LD Recipe object."""
    instr = ld.get('recipeInstructions')
    steps: List[str] = []
    if isinstance(instr, str):
        steps = [s.strip() for s in re.split(r'\r?\n+', instr) if s.strip()]
    elif isinstance(instr, list):
        for item in instr:
            if isinstance(item, str):
                steps.append(item.strip())
            elif isinstance(item, dict):
                # HowToStep or HowToSection
                txt = item.get('text') or item.get('name')
                if txt:
                    steps.append(str(txt).strip())
                if 'itemListElement' in item and isinstance(item['itemListElement'], list):
                    for sub in item['itemListElement']:
                        stxt = (sub.get('text') or sub.get('name') or '').strip()
                        if stxt:
                            steps.append(stxt)
    return [s for s in steps if s]


def find_recipe_container(soup: BeautifulSoup) -> Optional[BeautifulSoup]:
    """Find the main recipe container element."""
    # Prefer elements that explicitly claim to be a Recipe
    container = soup.select_one('[itemtype*="schema.org/Recipe" i]')
    if container:
        return container
    # Common recipe plugin classes
    selectors = [
        '.wprm-recipe-container',
        '.tasty-recipes',
        '.recipe, .recipe-card, .recipe-article',
        'article',
        'main',
    ]
    for sel in selectors:
        el = soup.select_one(sel)
        if el:
            return el
    return None


def extract_ingredients_from_dom(container: BeautifulSoup) -> List[str]:
    """Extract ingredients using DOM selectors and heuristics."""
    selectors = [
        '[itemprop="recipeIngredient"]',
        '.wprm-recipe-ingredients',
        '.wprm-recipe-ingredients-container',
        '.wprm-ingredients-container',
        '.mv-ingredients',
        '.mv-create-ingredients',
        '.tasty-recipes-ingredients',
        '.ingredients, .ingredient-list',
        "ingredients-card"
    ]
    items: List[str] = []
    for sel in selectors:
        el = container.select_one(sel)
        if not el:
            continue
        # Collect list items or paragraphs
        for li in el.select('li'):
            txt = li.get_text(' ', strip=True)
            if txt:
                items.append(txt)
        if not items:
            for p in el.select('p'):
                txt = p.get_text(' ', strip=True)
                if txt:
                    items.append(txt)
        if items:
            break
    # Direct item-level selectors (no enclosing container)
    if not items:
        for ing in container.select('.wprm-recipe-ingredient, .tasty-recipes-ingredients li, .mv-ingredient'):
            txt = ing.get_text(' ', strip=True)
            if txt:
                items.append(txt)
    if not items:
        # Heading-based fallback
        items = extract_list_by_heading(container, ["ingredients"]) or extract_list_by_heading(container.find_parent() or container, ["ingredients"]) or []
    return dedupe_preserve_order([i for i in items if i])


def extract_instructions_from_dom(container: BeautifulSoup) -> List[str]:
    """Extract instructions using DOM selectors and heuristics."""
    selectors = [
        '[itemprop="recipeInstructions"]',
        '.wprm-recipe-instructions',
        '.wprm-recipe-instructions-container',
        '.mv-instructions',
        '.mv-create-instructions',
        '.tasty-recipes-instructions',
        '.instructions, .directions, .method',
    ]
    steps: List[str] = []
    for sel in selectors:
        el = container.select_one(sel)
        if not el:
            continue
        # Consider HowToStep items if present
        for step in el.select('[itemprop="itemListElement"], .wprm-recipe-instruction, li, p'):
            txt = step.get_text(' ', strip=True)
            if txt:
                steps.append(txt)
        if steps:
            break
    if not steps:
        for st in container.select('.wprm-recipe-instruction, .tasty-recipes-instructions li, .mv-step'):
            txt = st.get_text(' ', strip=True)
            if txt:
                steps.append(txt)
    if not steps:
        # Heading-based fallback
        steps = extract_list_by_heading(container, ["instructions", "directions", "method"]) or extract_list_by_heading(container.find_parent() or container, ["instructions", "directions", "method"]) or []
    return [s for s in steps if s]


def extract_list_by_heading(root: BeautifulSoup, keywords: List[str]) -> List[str]:
    """Find a list of items following a heading matching any keyword.

    Heuristics:
    - Look for headings h1-h4 whose text contains the keyword
    - Traverse forward (next_elements) collecting li items until the next heading
    - Prefer ul/ol items; fallback to paragraphs if no list found
    """
    if root is None:
        return []
    kw = tuple(k.lower() for k in keywords)
    headings = root.find_all(["h1", "h2", "h3", "h4"]) 
    for h in headings:
        text = (h.get_text(" ", strip=True) or '').lower()
        if any(k in text for k in kw):
            items: List[str] = []
            paras: List[str] = []
            count = 0
            for el in h.next_elements:
                # Stop at next heading of same or higher level
                if getattr(el, 'name', None) in ["h1", "h2", "h3", "h4"]:
                    break
                if getattr(el, 'name', None) in ["ul", "ol"]:
                    for li in el.find_all('li'):
                        txt = li.get_text(' ', strip=True)
                        if txt:
                            items.append(txt)
                elif getattr(el, 'name', None) == 'p':
                    txt = el.get_text(' ', strip=True)
                    if txt:
                        paras.append(txt)
                count += 1
                if count > 1000:  # safety cap
                    break
            if items:
                return items
            if paras:
                return paras
    return []


def extract_description_from_dom(container: BeautifulSoup) -> str:
    """Extract recipe description from DOM."""
    # Attempt to find a brief description around the title or summary blocks
    candidates = container.select('[itemprop="description"], .recipe-summary, .tasty-recipes-description, .summary, .post-excerpt, p')
    for c in candidates:
        txt = c.get_text(' ', strip=True)
        if txt and len(txt.split()) > 6:
            return txt
    return ''


def best_title_fallback(soup: BeautifulSoup) -> str:
    """Extract page title using fallback strategies."""
    og = soup.find('meta', property='og:title') or soup.find('meta', attrs={'name': 'og:title'})
    if og and og.get('content'):
        return og['content'].strip()
    if soup.title and soup.title.get_text():
        return soup.title.get_text(strip=True)
    h1 = soup.find('h1')
    if h1:
        return h1.get_text(strip=True)
    return ''


def normalize_and_filter_image_url(base_url: str, img_url: str) -> Optional[str]:
    """Normalize and filter image URLs, removing trackers."""
    if not img_url:
        return None
    full = urljoin(base_url, img_url)
    if not full.lower().startswith('http'):
        return None
    blacklist_substrings = [
        'facebook.com', 'pinterest.com', 'doubleclick', 'googletagmanager', 'adservice',
        'gravatar.com', '/pixel', 'analytics', 'quantserve', 'scorescardresearch', 'noscript=1'
    ]
    if any(b in full.lower() for b in blacklist_substrings):
        return None
    return full


def dedupe_preserve_order(items: List[str]) -> List[str]:
    """Remove duplicates while preserving order."""
    seen = set()
    out: List[str] = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out
