"""Utility functions for image handling."""

from typing import List
from bs4 import BeautifulSoup
from urllib.parse import urljoin


def extract_images_from_html(html: str, base_url: str) -> List[str]:
    """
    Extract image URLs from HTML.

    Args:
        html: HTML content
        base_url: Base URL for resolving relative URLs

    Returns:
        List of image URLs
    """
    soup = BeautifulSoup(html, "html.parser")
    images = []

    # Get og:image first (usually the main recipe image)
    og_img = soup.find("meta", property="og:image")
    if og_img and og_img.get("content"):
        images.append(urljoin(base_url, og_img["content"]))

    # Get all other images
    for img in soup.find_all("img", src=True):
        img_url = urljoin(base_url, img["src"])
        if img_url.startswith("http"):
            images.append(img_url)

    # Remove duplicates, keep first 10
    return list(dict.fromkeys(images))[:10]