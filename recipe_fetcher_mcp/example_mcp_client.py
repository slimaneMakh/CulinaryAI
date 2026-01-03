"""
Example MCP Client for Recipe Fetcher
Demonstrates how to connect to and use the Recipe Fetcher MCP server
"""
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_mcp_client():
    """Connect to MCP server and demonstrate tool usage"""
    
    # Server parameters - points to our FastMCP server
    server_params = StdioServerParameters(
        command="python",
        args=["-m", "recipe_fetcher_mcp.fast_mcp_server"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize the connection
            await session.initialize()
            
            print("🔌 Connected to Recipe Fetcher MCP Server\n")
            
            # List available tools
            tools = await session.list_tools()
            print(f"📋 Available Tools ({len(tools.tools)}):")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description}")
            print()
            
            # Example 1: Search for recipes
            print("=" * 60)
            print("Example 1: Searching for 'spicy chicken' recipes")
            print("=" * 60)
            
            try:
                # result = await session.call_tool(
                #     "search_recipes",
                #     arguments={
                #         "query": "High cuisine chicken recipe with spicy flavors",
                #         "max_results": 3,
                #         "ingredient_filter": None
                #     }
                # )
                # print("\n✅ Search Results:")
                # if result.content:
                #     for item in result.content:
                #         if hasattr(item, 'text'):
                #             print(item.text)
                #             print()
                result = await session.call_tool(
                    "tavily_scrape_web_recipes",
                    arguments={
                        "description": "High cuisine chicken recipe with spicy flavors",
                        "max_results": 3,
                        "ingredients": None
                    }
                )
                print("\n✅ Search Results:")
                for r in result: 
                    print(f"Title: {r.get('title')}")
                    print(f"URL: {r.get('url')}")
                    print("content:")
                    print(r.get("content"))
                    print("\n" + "-" * 40 + "\n")
            except Exception as e:
                print(f"❌ Error: {e}")
            
            # Example 2: Scrape new recipes (commented out to avoid actual scraping)
            print("\n" + "=" * 60)
            print("Example 2: Scraping new recipes (simulation)")
            print("=" * 60)
            print("ℹ️  Skipping actual web scraping in this demo")
            print("Usage:")
            print("""
            result = await session.call_tool(
                "scrape_web_recipes",
                arguments={
                    "description": "Korean fried chicken",
                    "ingredients": "chicken,gochujang",
                    "max_results": 2
                }
            )
            """)
            
            print("\n✨ MCP Client Demo Complete!")


if __name__ == "__main__":
    print("\n" + "🍳" * 30)
    print("RECIPE FETCHER MCP CLIENT EXAMPLE")
    print("🍳" * 30 + "\n")
    
    asyncio.run(run_mcp_client())
