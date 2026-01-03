# Recipe Fetcher MCP

MCP server and LangGraph agent for intelligent recipe search and discovery.

## Architecture

This implementation uses the **langchain-mcp-adapters** pattern where:
1. FastMCP server exposes recipe tools via MCP protocol
2. LangGraph agent connects as MCP client and loads tools dynamically
3. Agent uses `create_react_agent` with MCP tools for conversational interface

## Components

### 1. FastMCP Server (`fast_mcp_server.py`)
MCP server exposing three tools:
- **search_recipes** - Semantic search in vector database
- **scrape_web_recipes** - Fetch new recipes from web
- **get_recipe_by_id** - Get detailed recipe information

### 2. LangGraph Agent (`langgraph_agent.py`)
MCP client that creates conversational agent:
- Connects to FastMCP server via stdio
- Loads tools dynamically from MCP server
- Uses `create_react_agent` for ReAct-style reasoning
- Maintains conversation flow with tool orchestration

## Installation

```bash
uv pip install fastmcp langgraph langchain-core langchain-openai langchain-mcp-adapters mcp
```

## Quick Start

```bash
python -m recipe_fetcher_mcp.quickstart
```

Interactive menu with options:
- 🤖 Chat with AI agent
- 🔌 Run MCP server  
- 🧪 Run tests
- 📖 View examples
- 📊 Check database stats

## Usage

### Run MCP Server

```bash
# From the project root
python -m recipe_fetcher_mcp.fast_mcp_server
```

The server will start and expose MCP tools via stdio.

## Running the LangGraph Agent

```bash
python -m recipe_fetcher_mcp.langgraph_agent
```

### Run Tests

```bash
python -m recipe_fetcher_mcp.test_integration
```

## Tools

1. **search_recipes** - Semantic search in vector database
2. **scrape_web_recipes** - Fetch new recipes from web  
3. **get_recipe_by_id** - Get full recipe details

## Claude Desktop Integration

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "recipe-fetcher": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-m", "recipe_fetcher_mcp.fast_mcp_server"],
      "cwd": "/path/to/culinaryAI"
    }
  }
}
```

## Integration with Claude Desktop

To use with Claude Desktop, add to your MCP config:

```json
{
  "mcpServers": {
    "recipe-fetcher": {
      "command": "python",
      "args": ["-m", "recipe_fetcher_mcp.fast_mcp_server"],
      "cwd": "/path/to/culinaryAI"
    }
  }
}
```
