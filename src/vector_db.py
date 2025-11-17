import uuid
import logging
from typing import List, Optional, Dict, Any
# from chromadb import Client
import chromadb
from sentence_transformers import SentenceTransformer
from pydantic import BaseModel
from .models import NormalizedRecipe
import json
import os

logger = logging.getLogger(__name__)

class RecipeEmbedding(BaseModel):
    """Model for storing recipe embeddings with metadata"""
    recipe_id: str
    title: str
    description: str
    ingredients: List[str]
    instructions: List[str]
    source_url: str
    embedding: List[float]
    tags: Optional[List[str]] = None

class RecipeVectorDB:
    """A vector database class to handle recipe embeddings and storage using ChromaDB"""
    
    def __init__(self, db_path: Optional[str] = None, collection_name: str = "recipes", embedding_model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize the vector database

        Args:
            db_path: Path to persist the database. If None, uses in-memory storage
            collection_name: Name of the collection to store recipes
            embedding_model_name: Name of the sentence transformer model to use
        """
        self.embedding_model_name = embedding_model_name
        self._embedding_model = None  # Lazy load the model

        # Initialize ChromaDB client
        if db_path:
            # Make sure the directory exists
            os.makedirs(db_path, exist_ok=True)
            self.client = chromadb.PersistentClient(path=db_path)
        else:
            self.client = chromadb.Client()

        # Create or get the collection
        try:
            self.collection = self.client.get_collection(collection_name)
        except:
            # Collection doesn't exist, create it
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}  # Use cosine similarity
            )

        self.collection_name = collection_name

    @property
    def embedding_model(self):
        """Lazy load the embedding model when needed"""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer(self.embedding_model_name)
        return self._embedding_model
    
    def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a given text using the transformer model"""
        embedding = self.embedding_model.encode(text)
        return embedding.tolist()
    
    def _create_text_for_embedding(self, recipe: NormalizedRecipe) -> str:
        """Create a text representation of the recipe for embedding generation"""
        # Combine title, description, and ingredients for a comprehensive embedding
        text_parts = [
            recipe.title or "",
            recipe.description or "",
            " ".join(recipe.ingredients) if recipe.ingredients else "",
            " ".join(recipe.instructions) if recipe.instructions else "",
            " ".join(recipe.tags) if recipe.tags else ""
        ]
        
        # Filter out empty strings and join
        text = " ".join([part.strip() for part in text_parts if part.strip()])
        return text
    
    def add_recipe(self, recipe: NormalizedRecipe) -> bool:
        """
        Add a single recipe to the vector database
        
        Args:
            recipe: NormalizedRecipe object to add
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Generate embedding for the recipe
            text_for_embedding = self._create_text_for_embedding(recipe)
            embedding = self._generate_embedding(text_for_embedding)
            
            # Create metadata for the recipe
            metadata = {
                "title": recipe.title or "",
                "description": recipe.description or "",
                "source_url": recipe.source_url or "",
                "author": recipe.author or "",
                "prep_time": str(recipe.prep_time) if recipe.prep_time else "",
                "cook_time": str(recipe.cook_time) if recipe.cook_time else "",
                "total_time": str(recipe.total_time) if recipe.total_time else "",
                "servings": str(recipe.servings) if recipe.servings else "",
                "difficulty": recipe.difficulty or "",
                "cuisine": recipe.cuisine or "",
                "course": recipe.course or "",
                "dietary_info": json.dumps(recipe.dietary_info) if recipe.dietary_info else ""
            }
            
            # Create ingredients and instructions metadata as strings
            if recipe.ingredients:
                metadata["ingredients"] = json.dumps(recipe.ingredients)
            else:
                metadata["ingredients"] = "[]"
                
            if recipe.instructions:
                metadata["instructions"] = json.dumps(recipe.instructions)
            else:
                metadata["instructions"] = "[]"
                
            if recipe.tags:
                metadata["tags"] = json.dumps(recipe.tags)
            else:
                metadata["tags"] = "[]"
            
            # Generate a unique ID for the recipe
            recipe_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, recipe.source_url or recipe.title or str(uuid.uuid4())))
            
            # Add to ChromaDB
            self.collection.add(
                documents=[text_for_embedding],
                embeddings=[embedding],
                metadatas=[metadata],
                ids=[recipe_id]
            )
            
            logger.info(f"Successfully added recipe '{recipe.title}' to vector database")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add recipe to vector database: {e}")
            return False
    
    def add_recipes(self, recipes: List[NormalizedRecipe]) -> int:
        """
        Add multiple recipes to the vector database
        
        Args:
            recipes: List of NormalizedRecipe objects to add
            
        Returns:
            int: Number of successfully added recipes
        """
        successful_additions = 0
        
        for recipe in recipes:
            if self.add_recipe(recipe):
                successful_additions += 1
        
        logger.info(f"Successfully added {successful_additions}/{len(recipes)} recipes to vector database")
        return successful_additions
    
    def search_recipes(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search for recipes using semantic similarity
        
        Args:
            query: Search query string
            n_results: Number of results to return
            
        Returns:
            List of dictionaries containing recipe information and similarity scores
        """
        try:
            # Generate embedding for the query
            query_embedding = self._generate_embedding(query)
            
            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            
            # Format the results
            formatted_results = []
            for i in range(len(results['ids'][0])):
                recipe_data = {
                    "id": results['ids'][0][i],
                    "distance": results['distances'][0][i],
                    "title": results['metadatas'][0][i].get('title', ''),
                    "description": results['metadatas'][0][i].get('description', ''),
                    "source_url": results['metadatas'][0][i].get('source_url', ''),
                    "ingredients": json.loads(results['metadatas'][0][i].get('ingredients', '[]')),
                    "instructions": json.loads(results['metadatas'][0][i].get('instructions', '[]')),
                    "author": results['metadatas'][0][i].get('author', ''),
                    "prep_time": results['metadatas'][0][i].get('prep_time', ''),
                    "cook_time": results['metadatas'][0][i].get('cook_time', ''),
                    "total_time": results['metadatas'][0][i].get('total_time', ''),
                    "servings": results['metadatas'][0][i].get('servings', ''),
                    "difficulty": results['metadatas'][0][i].get('difficulty', ''),
                    "cuisine": results['metadatas'][0][i].get('cuisine', ''),
                    "course": results['metadatas'][0][i].get('course', ''),
                    "dietary_info": results['metadatas'][0][i].get('dietary_info', '{}')
                }
                formatted_results.append(recipe_data)
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def get_recipe_by_id(self, recipe_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a recipe by its ID
        
        Args:
            recipe_id: The unique ID of the recipe
            
        Returns:
            Recipe data or None if not found
        """
        try:
            results = self.collection.get(
                ids=[recipe_id],
                include=['metadatas', 'documents']
            )
            
            if results['ids'] and len(results['ids']) > 0:
                recipe_data = {
                    "id": results['ids'][0],
                    "document": results['documents'][0],
                    "title": results['metadatas'][0].get('title', ''),
                    "description": results['metadatas'][0].get('description', ''),
                    "source_url": results['metadatas'][0].get('source_url', ''),
                    "ingredients": json.loads(results['metadatas'][0].get('ingredients', '[]')),
                    "instructions": json.loads(results['metadatas'][0].get('instructions', '[]')),
                    "author": results['metadatas'][0].get('author', ''),
                    "prep_time": results['metadatas'][0].get('prep_time', ''),
                    "cook_time": results['metadatas'][0].get('cook_time', ''),
                    "total_time": results['metadatas'][0].get('total_time', ''),
                    "servings": results['metadatas'][0].get('servings', ''),
                    "difficulty": results['metadatas'][0].get('difficulty', ''),
                    "cuisine": results['metadatas'][0].get('cuisine', ''),
                    "course": results['metadatas'][0].get('course', ''),
                    "dietary_info": json.loads(results['metadatas'][0].get('dietary_info', '{}'))
                }
                return recipe_data
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get recipe by ID: {e}")
            return None
    
    def delete_recipe(self, recipe_id: str) -> bool:
        """
        Delete a recipe by its ID
        
        Args:
            recipe_id: The unique ID of the recipe to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.collection.delete(ids=[recipe_id])
            logger.info(f"Successfully deleted recipe with ID: {recipe_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete recipe: {e}")
            return False
    
    def get_total_recipes(self) -> int:
        """
        Get the total number of recipes in the database

        Returns:
            int: Total number of recipes
        """
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"Failed to get total recipe count: {e}")
            return 0


class SemanticRecipeSearch:
    """A high-level interface for semantic recipe search functionality"""

    def __init__(self, vector_db: RecipeVectorDB):
        """
        Initialize the semantic search interface

        Args:
            vector_db: An instance of RecipeVectorDB
        """
        self.vector_db = vector_db

    def search(self, query: str, max_results: int = 5, min_similarity: float = 0.0) -> List[Dict[str, Any]]:
        """
        Perform semantic search for recipes based on a query

        Args:
            query: Natural language query for recipes
            max_results: Maximum number of results to return
            min_similarity: Minimum similarity threshold (lower means more results)

        Returns:
            List of recipe results with similarity scores
        """
        results = self.vector_db.search_recipes(query=query, n_results=max_results)

        # Filter by minimum similarity if specified
        if min_similarity > 0:
            results = [r for r in results if r['distance'] <= (1 - min_similarity)]

        return results

    def find_similar_recipes(self, recipe_id: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Find recipes similar to a given recipe

        Args:
            recipe_id: ID of the recipe to find similar recipes for
            max_results: Maximum number of similar recipes to return

        Returns:
            List of similar recipes with similarity scores
        """
        # Get the recipe by ID
        original_recipe = self.vector_db.get_recipe_by_id(recipe_id)
        if not original_recipe:
            return []

        # Create a query based on the original recipe's content
        query_parts = [
            original_recipe.get('title', ''),
            original_recipe.get('description', ''),
            " ".join(original_recipe.get('ingredients', [])),
        ]

        query = " ".join([part for part in query_parts if part.strip()])
        return self.search(query, max_results=max_results)

    def search_by_ingredients(self, ingredients: List[str], max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search for recipes containing specific ingredients

        Args:
            ingredients: List of ingredients to search for
            max_results: Maximum number of results to return

        Returns:
            List of recipe results
        """
        query = f"Recipes containing {' and '.join(ingredients)}"
        return self.search(query, max_results=max_results)

    def search_by_cuisine(self, cuisine: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search for recipes of a specific cuisine

        Args:
            cuisine: Cuisine type to search for
            max_results: Maximum number of results to return

        Returns:
            List of recipe results
        """
        query = f"{cuisine} recipes"
        return self.search(query, max_results=max_results)

    def search_by_dietary_restrictions(self, restrictions: List[str], max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search for recipes that meet dietary restrictions

        Args:
            restrictions: List of dietary restrictions (e.g., 'vegetarian', 'gluten-free')
            max_results: Maximum number of results to return

        Returns:
            List of recipe results
        """
        query = f"Recipes that are {' and '.join(restrictions)}"
        return self.search(query, max_results=max_results)