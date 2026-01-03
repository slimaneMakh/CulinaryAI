"""
LangGraph Agent for Recipe Fetcher
A conversational agent that helps users find and discover recipes using MCP tools
"""
import sys
from pathlib import Path
import asyncio

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain.agents import create_agent

from src.conf import MODEL_NAME


async def run_recipe_agent():
    """Run the interactive recipe agent using MCP tools"""
    
    # Get the absolute path to the FastMCP server
    server_path = Path(__file__).parent / "fast_mcp_server.py"
    
    # Create server parameters for stdio connection
    server_params = StdioServerParameters(
        command=sys.executable,  # Use the same Python interpreter
        args=[str(server_path.absolute())],
    )
    
    print("\n🍳 Recipe Agent - Your Personal Recipe Assistant")
    print("=" * 50)
    print("Connecting to MCP server...\n")
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize the MCP connection
            await session.initialize()
            
            # Load tools from MCP server
            tools = await load_mcp_tools(session)
            
            print(f"✅ Connected! Loaded {len(tools)} tools from MCP server")
            print("Ask me about recipes! Type 'quit' to exit.\n")
            
            # Create the LangGraph agent with MCP tools
            # Using the model from conf.py with local endpoint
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
            
            # Interactive chat loop
            while True:
                try:
                    user_input = input("\nYou: ").strip()
                    
                    if user_input.lower() in ['quit', 'exit', 'bye']:
                        print("\n👋 Goodbye! Happy cooking!")
                        break
                    
                    if not user_input:
                        continue
                    
                    # Run the agent
                    print("\n🤖 Agent: ", end="", flush=True)
                    
                    response = await agent.ainvoke({"messages": [{"role": "user", "content": user_input}]})
                    
                    # Extract the last message from the response
                    if "messages" in response and response["messages"]:
                        last_message = response["messages"][-1]
                        if hasattr(last_message, 'content'):
                            print(last_message.content)
                        else:
                            print(last_message)
                    
                except KeyboardInterrupt:
                    print("\n\n👋 Goodbye! Happy cooking!")
                    break
                except Exception as e:
                    print(f"\n❌ Error: {e}")
                    import traceback
                    traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(run_recipe_agent())
