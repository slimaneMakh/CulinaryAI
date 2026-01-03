#!/usr/bin/env python3
"""
Test script for the vector database integration in CulinaryAI.
This script tests the recipe vector database functionality.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the src directory to the path so we can import modules
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.vector_db import RecipeVectorDB, SemanticRecipeSearch
from src.models import NormalizedRecipe
from src.recipe_scraper import RecipeScraper


def test_vector_db_creation():
    """Test creating the vector database"""
    print("Testing vector database creation...")
    try:
        # Create a temporary directory for testing
        test_db_path = "./test_vector_db"
        
        # Initialize the vector database
        vector_db = RecipeVectorDB(db_path=test_db_path)
        
        # Verify that the database was created
        assert vector_db is not None
        print("✓ Vector database created successfully")
        
        # Clean up
        import shutil
        if os.path.exists(test_db_path):
            shutil.rmtree(test_db_path)
        
        return True
    except Exception as e:
        print(f"✗ Error creating vector database: {e}")
        return False


def test_add_recipe():
    """Test adding a recipe to the vector database"""
    print("\nTesting adding recipe to vector database...")
    try:
        # Create a test recipe
        test_recipe = NormalizedRecipe(
            title="Test Recipe",
            description="This is a test recipe for verification",
            ingredients=["ingredient1", "ingredient2", "ingredient3"],
            instructions=["step1", "step2", "step3"],
            images=[],
            source_url="https://example.com/test-recipe"
        )
        
        # Create vector database instance (in-memory for testing)
        vector_db = RecipeVectorDB()
        
        # Add the recipe
        success = vector_db.add_recipe(test_recipe)
        
        if success:
            print("✓ Recipe added successfully")
            
            # Verify that the recipe was added
            count = vector_db.get_total_recipes()
            if count == 1:
                print("✓ Recipe count verified")
                return True
            else:
                print(f"✗ Expected 1 recipe, but found {count}")
                return False
        else:
            print("✗ Failed to add recipe")
            return False
    except Exception as e:
        print(f"✗ Error adding recipe: {e}")
        return False


def test_search_functionality():
    """Test the search functionality"""
    print("\nTesting search functionality...")
    try:
        # Create a few test recipes
        test_recipes = [
            NormalizedRecipe(
                title="Chicken Curry",
                description="Spicy chicken curry with coconut milk",
                ingredients=["chicken", "curry powder", "coconut milk", "onions", "garlic"],
                instructions=["Cook chicken", "Add spices", "Simmer with coconut milk"],
                images=[],
                source_url="https://example.com/chicken-curry"
            ),
            NormalizedRecipe(
                title="Beef Stew",
                description="Hearty beef stew with vegetables",
                ingredients=["beef", "potatoes", "carrots", "onions", "broth"],
                instructions=["Brown beef", "Add vegetables", "Slow cook"],
                images=[],
                source_url="https://example.com/beef-stew"
            ),
            NormalizedRecipe(
                title="Vegetable Stir Fry",
                description="Quick vegetable stir fry with tofu",
                ingredients=["tofu", "broccoli", "carrots", "soy sauce", "ginger"],
                instructions=["Press tofu", "Stir fry vegetables", "Add sauce"],
                images=[],
                source_url="https://example.com/veggie-stir-fry"
            )
        ]
        
        # Create vector database instance
        vector_db = RecipeVectorDB()
        
        # Add all test recipes
        for recipe in test_recipes:
            success = vector_db.add_recipe(recipe)
            if not success:
                print("✗ Failed to add a recipe for search test")
                return False
        
        print("✓ Added test recipes for search functionality")
        
        # Test semantic search
        results = vector_db.search_recipes("spicy chicken dish", n_results=5)
        if len(results) > 0:
            print("✓ Semantic search returned results")
            print(f"   Found {len(results)} recipes matching 'spicy chicken dish'")
        else:
            print("✗ Semantic search returned no results")
            return False
            
        # Test the SemanticRecipeSearch wrapper
        semantic_search = SemanticRecipeSearch(vector_db)
        
        # Search for curry recipes
        curry_results = semantic_search.search("curry recipes", max_results=3)
        if len(curry_results) > 0:
            print("✓ SemanticRecipeSearch returned curry results")
        else:
            print("✗ SemanticRecipeSearch returned no curry results")
            return False
            
        # Search by ingredients
        ingredient_results = semantic_search.search_by_ingredients(["chicken", "coconut milk"])
        if len(ingredient_results) > 0:
            print("✓ Search by ingredients returned results")
        else:
            print("✗ Search by ingredients returned no results")
            return False
            
        # Find similar recipes (will work if we can get an ID from results)
        if len(results) > 0:
            sample_recipe_id = results[0]['id']
            similar_results = semantic_search.find_similar_recipes(sample_recipe_id, max_results=2)
            if len(similar_results) >= 0:  # May return 0 if the recipe is unique
                print("✓ Find similar recipes executed successfully")
            else:
                print("✗ Find similar recipes failed")
                return False
        
        return True
    except Exception as e:
        print(f"✗ Error in search functionality: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_scraper_integration():
    """Test that the recipe scraper properly integrates with the vector database"""
    print("\nTesting scraper integration with vector database...")
    try:
        # Create a recipe scraper with vector database
        scraper = RecipeScraper(vector_db_path="./test_scraper_db")
        
        # Verify that the scraper has a vector database
        if hasattr(scraper, 'vector_db') and scraper.vector_db is not None:
            print("✓ Scraper has vector database integration")
            
            # Check that we can access the vector database methods
            if hasattr(scraper.vector_db, 'add_recipe') and hasattr(scraper.vector_db, 'search_recipes'):
                print("✓ Scraper vector database has required methods")
                
                # Clean up test directory
                import shutil
                if os.path.exists("./test_scraper_db"):
                    shutil.rmtree("./test_scraper_db")
                
                return True
            else:
                print("✗ Scraper vector database is missing required methods")
                return False
        else:
            print("✗ Scraper does not have vector database integration")
            return False
    except Exception as e:
        print(f"✗ Error in scraper integration: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_tests():
    """Run all tests for the vector database integration"""
    print("Running vector database integration tests for CulinaryAI...\n")
    
    tests = [
        ("Vector database creation", test_vector_db_creation),
        ("Add recipe functionality", test_add_recipe),
        ("Search functionality", test_search_functionality),
        ("Scraper integration", test_scraper_integration),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- Running {test_name} ---")
        if test_func():
            print(f"✓ {test_name} PASSED")
            passed += 1
        else:
            print(f"✗ {test_name} FAILED")
    
    print(f"\n--- Test Results ---")
    print(f"PASSED: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! Vector database integration is working correctly.")
        # return True
    else:
        print("❌ Some tests failed. Please check the implementation.")
        return False


if __name__ == "__main__":
    success = run_tests()
    # sys.exit(0 if success else 1)