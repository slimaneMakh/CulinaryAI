"""Vector database service using ChromaDB."""

import json
import logging
import os
import uuid
from typing import Optional
from urllib.parse import urlparse

import chromadb
from sentence_transformers import SentenceTransformer

from src.config import VECTOR_DB_PATH
from src.models import NormalizedRecipe

logger = logging.getLogger(__name__)


class RecipeVectorDB:
    """Repository for storing and searching recipes in ChromaDB."""

    # Reuse a single embedding model instance across RecipeVectorDB objects to avoid
    # repeated downloads and memory churn.
    _shared_embedding_model: Optional[SentenceTransformer] = None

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
        # Default to a persistent on-disk path to preserve deduplication across runs.
        self._db_path = db_path if db_path is not None else (VECTOR_DB_PATH or "./vector_db")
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
            if RecipeVectorDB._shared_embedding_model is None:
                RecipeVectorDB._shared_embedding_model = SentenceTransformer(self._embedding_model_name)
            self._embedding_model = RecipeVectorDB._shared_embedding_model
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

    def _canonicalize_url(self, url: str) -> str:
        """Normalize URLs so deterministic IDs remain stable across runs."""
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()
        path = (parsed.path.rstrip("/") or "/").lower()
        # Collapse http/https and drop query/fragment to avoid duplicate IDs for the same page.
        scheme = "https"
        return f"{scheme}://{host}{path}"

    def _resolve_recipe_id(self, recipe: NormalizedRecipe) -> str:
        """Deterministically derive an ID from the recipe source URL."""
        if recipe.source_url:
            canonical_url = self._canonicalize_url(recipe.source_url)
            return str(uuid.uuid5(uuid.NAMESPACE_URL, canonical_url))

        # Without a URL we cannot guarantee deduplication; raise to let callers decide.
        raise ValueError("source_url is required to generate a deterministic recipe ID")

    def _find_existing_ids_by_url(self, source_url: str) -> list[str]:
        """Return existing IDs that match the given source URL (canonicalized)."""
        canonical_url = self._canonicalize_url(source_url)
        try:
            results = self._collection.get(where={"source_url": canonical_url})
            return results.get("ids", []) or []
        except Exception:
            return []

    def _find_near_duplicate_by_embedding(self, embedding: list[float], threshold: float = 0.12) -> Optional[tuple[str, float]]:
        """Find an existing recipe whose embedding is very close to the candidate.

        Returns (id, distance) when a match is within the threshold.
        """
        try:
            results = self._collection.query(
                query_embeddings=[embedding],
                n_results=1,
            )
            if results.get("ids") and results["ids"][0]:
                distance = results["distances"][0][0]
                if distance <= threshold:
                    return results["ids"][0][0], distance
        except Exception:
            return None
        return None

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

            canonical_url = self._canonicalize_url(recipe.source_url) if recipe.source_url else ""

            metadata = {
                "title": recipe.title or "",
                "description": recipe.description or "",
                "source_url": canonical_url,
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

            recipe_id = self._resolve_recipe_id(recipe)

            # Embedding-based near-duplicate check (cross-domain dedup)
            dup = self._find_near_duplicate_by_embedding(embedding)
            if dup:
                dup_id, distance = dup
                self._collection.update(
                    ids=[dup_id],
                    documents=[text],
                    embeddings=[embedding],
                    metadatas=[metadata],
                )
                logger.info(
                    "Updated recipe by embedding similarity: %s (match distance=%.4f, matched_id=%s)",
                    recipe.title or recipe_id,
                    distance,
                    dup_id,
                )
                return dup_id

            existing_ids = self._find_existing_ids_by_url(canonical_url)

            if existing_ids:
                # Upsert to keep one canonical record per source URL and refresh stale fields/embeddings.
                target_id = existing_ids[0]
                self._collection.update(
                    ids=[target_id],
                    documents=[text],
                    embeddings=[embedding],
                    metadatas=[metadata],
                )
                logger.info(f"Updated recipe: {recipe.title or recipe_id}")
                return target_id

            self._collection.add(
                documents=[text],
                embeddings=[embedding],
                metadatas=[metadata],
                ids=[recipe_id],
            )

            logger.info(f"Added recipe: {recipe.title or recipe_id}")
            return recipe_id

        except Exception as e:
            logger.error(f"Failed to add recipe '{recipe.title}': {e}")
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
