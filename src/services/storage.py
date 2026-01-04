"""Image storage service."""

import hashlib
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from rich.console import Console

from src.config import STORAGE_DIR

console = Console()


class ImageStorage:
    """Service for downloading and storing recipe images."""

    def __init__(
        self,
        storage_dir: Optional[str] = None,
        timeout: int = 30,
    ):
        """
        Initialize the image storage service.

        Args:
            storage_dir: Directory to store images
            timeout: Request timeout in seconds
        """
        self._storage_dir = Path(storage_dir or STORAGE_DIR)
        self._images_dir = self._storage_dir / "images"
        self._images_dir.mkdir(parents=True, exist_ok=True)
        self._timeout = timeout

    @staticmethod
    def generate_id(url: str) -> str:
        """Generate a unique ID for a URL."""
        return hashlib.md5(url.encode()).hexdigest()

    @staticmethod
    def extract_images_from_html(html: str, base_url: str) -> list[str]:
        """
        Extract image URLs from HTML.

        Args:
            html: HTML content
            base_url: Base URL for resolving relative URLs

        Returns:
            List of image URLs
        """
        from src.utils.image_utils import extract_images_from_html
        return extract_images_from_html(html, base_url)

    async def download_image(
        self,
        image_url: str,
        recipe_id: str,
        index: int,
    ) -> Optional[str]:
        """
        Download an image and save it locally.

        Args:
            image_url: URL of the image
            recipe_id: ID of the recipe
            index: Image index

        Returns:
            Local file path or None if download fails
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(image_url)
                response.raise_for_status()

                # Determine file extension
                content_type = response.headers.get("content-type", "")
                ext = ".jpg"
                if "png" in content_type:
                    ext = ".png"
                elif "gif" in content_type:
                    ext = ".gif"
                elif "webp" in content_type:
                    ext = ".webp"

                # Skip very small/tracker images
                if len(response.content or b"") < 1024:
                    return None

                # Save image
                filename = f"{recipe_id}_img_{index}{ext}"
                filepath = self._images_dir / filename

                with open(filepath, "wb") as f:
                    f.write(response.content)

                return str(filepath)

        except Exception as e:
            console.print(f"[dim]Image download failed: {e}[/dim]")
            return None

    async def download_images(
        self,
        image_urls: list[str],
        recipe_id: str,
        max_images: int = 5,
    ) -> list[str]:
        """
        Download multiple images.

        Args:
            image_urls: List of image URLs
            recipe_id: ID of the recipe
            max_images: Maximum number of images to download

        Returns:
            List of local file paths
        """
        import asyncio

        tasks = [
            self.download_image(url, recipe_id, i)
            for i, url in enumerate(image_urls[:max_images])
        ]
        results = await asyncio.gather(*tasks)
        return [path for path in results if path]
