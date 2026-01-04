"""Vector database service using ChromaDB."""

import json
import logging
import os
import uuid
from typing import Optional

import chromadb
from sentence_transformers import SentenceTransformer

from src.config import VECTOR_DB_PATH
from src.models import NormalizedRecipe

logger = logging.getLogger(__name__)


class RecipeVectorDB:
    """Repository for storing and searching recipes in ChromaDB."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        collection_name: str = "recipes",
        embedding_model: str = "all-MiniLM-L6-v2",
    ):
        """
        Initialize the repository.

        Args:
            db_path: Path to persist the database (None for in-memory)
            collection_name: Name of the collection
            embedding_model: Sentence transformer model name
        """
        self._db_path = db_path or VECTOR_DB_PATH
        self._embedding_model_name = embedding_model
        self._embedding_model: Optional[SentenceTransformer] = None

        # Initialize ChromaDB
        if self._db_path:
            os.makedirs(self._db_path, exist_ok=True)
            self._client = chromadb.PersistentClient(path=self._db_path)
        else:
            self._client = chromadb.Client()

        # Get or create collection
        try:
            self._collection = self._client.get_collection(collection_name)
        except Exception:
            self._collection = self._client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )

    @property
    def embedding_model(self) -> SentenceTransformer:
        """Lazy load the embedding model."""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer(self._embedding_model_name)
        return self._embedding_model

    def _generate_embedding(self, text: str) -> list[float]:
        """Generate embedding for text."""
        return self.embedding_model.encode(text).tolist()

    def _create_embedding_text(self, recipe: NormalizedRecipe) -> str:
        """Create text representation for embedding."""
        parts = [
            recipe.title or "",
            recipe.description or "",
            " ".join(recipe.ingredients) if recipe.ingredients else "",
            " ".join(recipe.instructions) if recipe.instructions else "",
            " ".join(recipe.tags) if recipe.tags else "",
        ]
        return " ".join(part.strip() for part in parts if part.strip())

    def add(self, recipe: NormalizedRecipe) -> Optional[str]:
        """
        Add a recipe to the database.

        Args:
            recipe: Recipe to add

        Returns:
            Recipe ID or None if failed
        """
        try:
            text = self._create_embedding_text(recipe)
            embedding = self._generate_embedding(text)

            metadata = {
                "title": recipe.title or "",
                "description": recipe.description or "",
                "source_url": recipe.source_url or "",
                "author": recipe.author or "",
                "prep_time": str(recipe.prep_time) if recipe.prep_time else "",
                "cook_time": str(recipe.cook_time) if recipe.cook_time else "",
                "total_time": str(recipe.total_time) if recipe.total_time else "",
                "servings": recipe.servings or "",
                "difficulty": recipe.difficulty or "",
                "cuisine": recipe.cuisine or "",
                "course": recipe.course or "",
                "dietary_info": json.dumps(recipe.dietary_info) if recipe.dietary_info else "{}",
                "ingredients": json.dumps(recipe.ingredients) if recipe.ingredients else "[]",
                "instructions": json.dumps(recipe.instructions) if recipe.instructions else "[]",
                "tags": json.dumps(recipe.tags) if recipe.tags else "[]",
                "step_images": json.dumps(recipe.step_images) if recipe.step_images else "[]",
            }

            recipe_id = str(uuid.uuid5(
                uuid.NAMESPACE_DNS,
                recipe.source_url or recipe.title or str(uuid.uuid4())
            ))

            self._collection.add(
                documents=[text],
                embeddings=[embedding],
                metadatas=[metadata],
                ids=[recipe_id],
            )

            logger.info(f"Added recipe: {recipe.title}")
            return recipe_id

        except Exception as e:
            logger.error(f"Failed to add recipe: {e}")
            return None

    def search(self, query: str, n_results: int = 5) -> list[dict]:
        """
        Search for recipes by semantic similarity.

        Args:
            query: Search query
            n_results: Number of results

        Returns:
            List of matching recipes
        """
        try:
            embedding = self._generate_embedding(query)

            results = self._collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
            )

            recipes = []
            for i in range(len(results["ids"][0])):
                meta = results["metadatas"][0][i]
                recipes.append({
                    "id": results["ids"][0][i],
                    "distance": results["distances"][0][i],
                    "title": meta.get("title", ""),
                    "description": meta.get("description", ""),
                    "source_url": meta.get("source_url", ""),
                    "ingredients": json.loads(meta.get("ingredients", "[]")),
                    "instructions": json.loads(meta.get("instructions", "[]")),
                    "step_images": json.loads(meta.get("step_images", "[]")),
                    "author": meta.get("author", ""),
                    "prep_time": meta.get("prep_time", ""),
                    "cook_time": meta.get("cook_time", ""),
                    "servings": meta.get("servings", ""),
                    "difficulty": meta.get("difficulty", ""),
                    "cuisine": meta.get("cuisine", ""),
                })

            return recipes

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    def get_by_id(self, recipe_id: str) -> Optional[dict]:
        """
        Get a recipe by ID.

        Args:
            recipe_id: Recipe ID

        Returns:
            Recipe data or None
        """
        try:
            results = self._collection.get(
                ids=[recipe_id],
                include=["metadatas", "documents"],
            )

            if not results["ids"]:
                return None

            meta = results["metadatas"][0]
            return {
                "id": results["ids"][0],
                "document": results["documents"][0],
                "title": meta.get("title", ""),
                "description": meta.get("description", ""),
                "source_url": meta.get("source_url", ""),
                "ingredients": json.loads(meta.get("ingredients", "[]")),
                "instructions": json.loads(meta.get("instructions", "[]")),
                "step_images": json.loads(meta.get("step_images", "[]")),
                "author": meta.get("author", ""),
                "prep_time": meta.get("prep_time", ""),
                "cook_time": meta.get("cook_time", ""),
                "servings": meta.get("servings", ""),
                "difficulty": meta.get("difficulty", ""),
                "cuisine": meta.get("cuisine", ""),
            }

        except Exception as e:
            logger.error(f"Get by ID failed: {e}")
            return None

    def delete(self, recipe_id: str) -> bool:
        """Delete a recipe by ID."""
        try:
            self._collection.delete(ids=[recipe_id])
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False

    def count(self) -> int:
        """Get total number of recipes."""
        try:
            return self._collection.count()
        except Exception:
            return 0
