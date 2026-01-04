# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CulinaryAI is an AI-powered recipe generation system with a multi-agent architecture:
- **Cookbook Agent**: Fetches recipes from the vector database and web
- **Top Chef Agent**: Creates original recipes based on inspirations and user preferences

## Commands

```bash
# Install dependencies
uv sync

# Run the interactive recipe assistant
python -m src.recipe_agent
```

## Environment Variables

Create a `.env` file with:
- `LLM_BASE_API` - OpenAI-compatible API base URL
- `LLM_API_KEY` - API key for the LLM service
- `LLM_MODEL_NAME` - Model name (used for list page detection)
- `MISTRAL_API_KEY` - Mistral API key (used for recipe extraction)
- `TAVILY_API_KEY` - Tavily API key (used for web search)
- `GOOGLE_API_KEY` - Google API key (used for Gemini agent)

## Architecture

### Multi-Agent System

```
User Request
     ↓
┌─────────────────┐
│  Top Chef Agent │  ← Talks to user, creates recipes
└────────┬────────┘
         │ consults
         ↓
┌─────────────────┐
│ Cookbook Agent  │  ← Fetches reference recipes
└────────┬────────┘
         │
    ┌────┴────┐
    ↓         ↓
Vector DB   Tavily
```

### Agent Responsibilities

| Agent | Role | Tools |
|-------|------|-------|
| **Cookbook Agent** | Fetches recipes from DB + web | `search()`, `get_details()` |
| **Top Chef Agent** | Creates recipes, talks to user | `consult_cookbook()`, `create_recipe()` |

### Key Components

| Module | Purpose |
|--------|---------|
| `src/recipe_agent.py` | Main entry point, `RecipeSystem` class |
| `src/topchef_agent.py` | LangChain agent for creative recipe generation |
| `src/cookbook_agent.py` | Service for fetching recipes |
| `src/tavily_recipe_search.py` | Tavily search + extraction pipeline |
| `src/llm_recipe_extractor.py` | Mistral-based recipe extraction |
| `src/vector_db.py` | ChromaDB with sentence-transformers |
| `src/models.py` | `NormalizedRecipe`, `GeneratedRecipe` models |

### Data Models

- `NormalizedRecipe` - Fetched recipes with: title, description, ingredients, instructions, images, step_images, source_url, etc.
- `GeneratedRecipe` - Chef-created recipes with: title, description, ingredients, instructions, tips, inspiration_sources

### Usage

```python
from src.recipe_agent import RecipeSystem

# Create the system
system = RecipeSystem()

# Chat with the chef
response = system.chat("I have chicken and lemon, what can I make?")
print(response)

# Direct cookbook access
recipes = system.search_recipes("pasta carbonara")
```

### Interactive Mode

```bash
python -m src.recipe_agent

# Commands:
#   /stats  - Show database statistics
#   /reset  - Start a new conversation
#   /quit   - Exit
```
