#!/usr/bin/env python3
"""
Quick Start Script for Recipe Fetcher MCP
Sets up the environment and provides easy access to the system
"""
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def print_banner():
    """Print welcome banner"""
    print("\n" + "🍳" * 30)
    print("        RECIPE FETCHER MCP - QUICK START")
    print("🍳" * 30 + "\n")


def print_menu():
    """Print main menu"""
    print("\n📋 What would you like to do?\n")
    print("  1. 🤖 Start Interactive Agent (Chat with AI to find recipes)")
    print("  2. 🔌 Run MCP Server (Expose tools via MCP protocol)")
    print("  3. 🧪 Run Tests (Validate installation)")
    print("  4. 📖 View Example MCP Client")
    print("  5. 📊 Check Database Stats")
    print("  6. ❌ Exit")
    print()


async def check_db_stats():
    """Display database statistics"""
    from src.vector_db import RecipeVectorDB
    
    print("\n📊 Database Statistics\n" + "=" * 50)
    
    try:
        vector_db = RecipeVectorDB(db_path="./vector_db", collection_name="recipes")
        total = vector_db.get_total_recipes()
        
        print(f"  Total Recipes: {total}")
        print(f"  Collection: {vector_db.collection_name}")
        print(f"  Embedding Model: {vector_db.embedding_model_name}")
        print(f"  Database Path: ./vector_db")
        
        if total == 0:
            print("\n⚠️  No recipes in database yet!")
            print("   Try option 1 (Interactive Agent) and ask it to scrape some recipes.")
        
    except Exception as e:
        print(f"\n❌ Error accessing database: {e}")
        print("   The database may not be initialized yet.")
    
    print("=" * 50)


def run_interactive_agent():
    """Start the interactive LangGraph agent"""
    print("\n🤖 Starting Interactive Recipe Agent...")
    print("=" * 50)
    
    from recipe_fetcher_mcp.langgraph_agent import run_recipe_agent
    asyncio.run(run_recipe_agent())


def run_mcp_server():
    """Start the MCP server"""
    print("\n🔌 Starting FastMCP Server...")
    print("=" * 50)
    print("\nServer will run in stdio mode.")
    print("Connect to it using an MCP client or Claude Desktop.\n")
    
    from recipe_fetcher_mcp.fast_mcp_server import mcp
    mcp.run()


def run_tests():
    """Run integration tests"""
    print("\n🧪 Running Integration Tests...")
    print("=" * 50)
    
    from recipe_fetcher_mcp.test_integration import main
    asyncio.run(main())


def run_example_client():
    """Run example MCP client"""
    print("\n📖 Running Example MCP Client...")
    print("=" * 50)
    
    from recipe_fetcher_mcp.example_mcp_client import run_mcp_client
    asyncio.run(run_mcp_client())


async def main():
    """Main entry point"""
    print_banner()
    
    # Check if running from correct directory
    if not Path("src").exists():
        print("❌ Error: Please run this script from the project root directory")
        print("   Example: python -m recipe_fetcher_mcp.quickstart")
        return
    
    while True:
        print_menu()
        
        choice = input("Enter your choice (1-6): ").strip()
        
        if choice == "1":
            run_interactive_agent()
        elif choice == "2":
            run_mcp_server()
        elif choice == "3":
            run_tests()
        elif choice == "4":
            run_example_client()
        elif choice == "5":
            await check_db_stats()
        elif choice == "6":
            print("\n👋 Goodbye! Happy cooking! 🍽️\n")
            break
        else:
            print("\n❌ Invalid choice. Please enter 1-6.\n")
        
        if choice in ["1", "2", "3", "4"]:
            # After running a command, ask if user wants to continue
            continue_choice = input("\nPress Enter to return to menu (or 'q' to quit): ")
            if continue_choice.lower() == 'q':
                print("\n👋 Goodbye! Happy cooking! 🍽️\n")
                break


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye! Happy cooking! 🍽️\n")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
