"""
Test script for Recipe Fetcher MCP Server and LangGraph Agent
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain.agents import create_agent
from src.conf import MODEL_NAME


async def test_mcp_tools():
    """Test MCP tools directly"""
    print("🧪 Testing Recipe Fetcher MCP Tools\n")
    print("=" * 60)
    
    # Get the absolute path to the FastMCP server
    server_path = Path(__file__).parent / "fast_mcp_server.py"
    
    # Create server parameters
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_path.absolute())],
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize connection
            await session.initialize()
            
            # Load tools
            tools = await load_mcp_tools(session)
            
            print(f"✅ Loaded {len(tools)} tools from MCP server")
            for tool in tools:
                print(f"   - {tool.name}: {tool.description[:80]}...")
            
            print("\n" + "=" * 60)
            print("✅ MCP tools test complete!\n")


async def test_agent_interaction():
    """Test the full agent with sample interactions"""
    print("🤖 Testing LangGraph Agent with MCP Tools\n")
    print("=" * 60)
    
    # Get the absolute path to the FastMCP server
    server_path = Path(__file__).parent / "fast_mcp_server.py"
    
    # Create server parameters
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_path.absolute())],
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize connection
            await session.initialize()
            
            # Load tools from MCP server
            tools = await load_mcp_tools(session)
            
            # Create agent
            model_string = f"openai/{MODEL_NAME}"
            agent = create_agent(
                model_string,
                tools,
                model_config={
                    "temperature": 0.7,
                    "base_url": "http://127.0.0.1:1234/v1/",
                    "api_key": "not-needed"
                }
            )
            
            # Test queries
            test_queries = [
                "I want a spicy Korean chicken recipe",
                "Do you have any Italian pasta recipes?",
            ]
            
            for i, query in enumerate(test_queries, 1):
                print(f"\n📝 Test Query {i}: {query}")
                print("-" * 60)
                
                try:
                    # Run agent with the query
                    response = await agent.ainvoke({
                        "messages": [{"role": "user", "content": query}]
                    })
                    
                    # Extract the last message
                    if "messages" in response and response["messages"]:
                        last_message = response["messages"][-1]
                        if hasattr(last_message, 'content'):
                            content = last_message.content
                            # Truncate long responses
                            if len(content) > 500:
                                content = content[:500] + "..."
                            print(f"🤖 Agent Response: {content}")
                        else:
                            print(f"🤖 Agent Response: {last_message}")
                    else:
                        print("❌ No response from agent")
                        
                except Exception as e:
                    print(f"❌ Error: {e}")
                    import traceback
                    traceback.print_exc()
            
            print("\n" + "=" * 60)
            print("✅ Agent testing complete!\n")


async def main():
    """Run all tests"""
    print("\n" + "🍳" * 30)
    print("RECIPE FETCHER - INTEGRATION TESTS")
    print("🍳" * 30 + "\n")
    
    # Test MCP tools
    await test_mcp_tools()
    
    # Test agent
    await test_agent_interaction()
    
    print("\n✨ All tests completed!")


if __name__ == "__main__":
    asyncio.run(main())
