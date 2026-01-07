# CulinaryAI Project: Gemini Agent Instructions

This document provides a comprehensive guide for the Gemini agent to understand and interact with the CulinaryAI codebase. It outlines the project's architecture, key components, development conventions, and operational procedures.

## 1. Project Overview

CulinaryAI is a sophisticated, AI-powered culinary assistant built in Python. Its primary function is to help users discover, create, and manage recipes through a conversational interface.

- **Core Functionality:** The system uses a multi-agent architecture to perform recipe search (from a local vector database and the web) and generate new recipes using large language models.
- **User Interfaces:**
  - **Streamlit Web App:** The primary, user-friendly interface located in `app.py`.
  - **Command-Line Interface (CLI):** A direct terminal interface for interaction, available at `src/recipe_agent.py`.
- **Key Technologies:**
  - **AI/LLM:** LangGraph, LangChain, Google Gemini, Mistral
  - **Search:** Tavily (web search), ChromaDB (vector search)
  - **Web Scraping/Parsing:** BeautifulSoup, httpx
  - **Data Validation:** Pydantic
  - **Dependency Management:** `uv`

---

## 2. Core Architecture & Agent System

The project is built around a multi-agent system where a primary "chef" agent delegates tasks to specialized "tool" agents.

### a. Agent Roles

1.  **`TopChefAgent` (`src/topchef_agent.py`): The "Brain"**
    - **Role:** The main conversational and creative agent. It interacts with the user, understands their request, and decides the overall strategy.
    - **Implementation:** It's a **ReAct (Reason+Act) agent** built with `langgraph.prebuilt.create_react_agent`. It uses `ChatGoogleGenerativeAI` (Gemini) for its reasoning capabilities.
    - **Memory:** Conversation history is managed using `langgraph.checkpoint.memory.MemorySaver` with unique thread IDs for each session, allowing for conversation resets.
    - **Tools:** It uses a set of tools to perform actions:
      - `consult_cookbook`: To search for existing recipes.
      - `get_recipe_details`: To fetch the full content of a specific recipe.
      - `create_original_recipe`: To structure a request for a new, AI-generated recipe.
    - **Prompting:** The agent's personality, workflow, and output format are defined in the `TOP_CHEF_SYSTEM_PROMPT` string within this file.

2.  **`CookbookAgent` (`src/cookbook_agent.py`): The "Library"**
    - **Role:** A service-oriented agent that acts as a tool for the `TopChefAgent`. Its sole responsibility is to fetch and retrieve recipes.
    - **Functionality:** It wraps two main data sources:
      - **Local Vector DB:** Searches for recipes in the local ChromaDB instance.
      - **Web Search:** Uses the `TavilyRecipeSearcher` to find new recipes online.
    - **Async Handling:** It manages its own asyncio event loop (`_get_loop`) with a `nest_asyncio` fallback to handle concurrent web requests within synchronous contexts like Streamlit.

### b. Data & Execution Flow

1.  A user provides a query via the Streamlit UI (`app.py`) or CLI (`src/recipe_agent.py`).
2.  The `RecipeSystem` class (`src/recipe_agent.py`) forwards the message to the `TopChefAgent`.
3.  The `TopChefAgent` (Gemini) reasons about the request and decides which tool to use.
4.  It might call `consult_cookbook`, which triggers the `CookbookAgent`.
5.  The `CookbookAgent` searches its local `vector_db` and (if enabled) calls the `TavilyRecipeSearcher`.
6.  The `TavilyRecipeSearcher` finds recipe URLs and uses the `LLMRecipeExtractor` to parse them.
7.  The `LLMRecipeExtractor` (`src/llm_recipe_extractor.py`) uses **Mistral** to convert raw HTML into a structured `ExtractedRecipe` Pydantic model.
8.  The search results are returned to the `TopChefAgent`.
9.  The `TopChefAgent` either formats an existing recipe for the user or decides to generate a new one based on the inspiration.
10. The final, formatted recipe is returned to the user through the UI.

---

## 3. Key Modules & File Structure

- **`app.py`**: Entry point for the Streamlit UI. Instantiates `RecipeSystem` and manages session state.
- **`pyproject.toml`**: Defines all project dependencies for `uv`.
- **`.env.example`**: Template for all required API keys and environment variables.

- **`src/`**: Main source code directory.
  - **`recipe_agent.py`**: The unified `RecipeSystem` class that brings all components together. Also serves as the CLI entry point.
  - **`config.py`**: Loads and provides access to all environment variables (`GOOGLE_API_KEY`, `TAVILY_API_KEY`, etc.). **Add any new configuration here.**
  - **`models/`**: Contains Pydantic data models.
    - **`recipe.py`**: Defines `RecipeBase`, `NormalizedRecipe` (for stored recipes), and `GeneratedRecipe`.
    - **`search.py`**: Defines models used in the search process.
  - **`services/`**: Contains low-level clients for external services.
    - **`vector_db.py`**: Manages the ChromaDB instance. Uses `all-MiniLM-L6-v2` for embeddings.
    - **`extractor.py`**: Lower-level service for HTML cleaning and invoking the Mistral extractor.
    - **`storage.py`**: Manages file system storage for recipe metadata and images in `recipe_storage/`.
  - **`prompts/`**: Contains prompt templates.
    - **`templates.py`**: Prompts for the Mistral-based recipe extraction from HTML.
    - **`search_prompts.py`**: Prompt to detect if a URL is a "list page" of recipes.

---

## 4. Building and Running

### a. Setup

1.  **Install Dependencies:**
    ```bash
    uv sync
    ```
2.  **Environment Variables:** Create a `.env` file from the example and provide your API keys.
    ```bash
sh
    cp .env.example .env
    # Edit .env and fill in the values
    ```

### b. Running the Application

1.  **Streamlit Web App (Recommended):**
    ```bash
    streamlit run app.py
    ```
2.  **Command-Line Interface:**
    ```bash
    python -m src.recipe_agent
    ```

---

## 5. Development Conventions

- **Data Integrity:** Always use the Pydantic models in `src/models/` when working with recipe data. This ensures type safety and consistency.
- **Agent Roles:** Respect the separation of concerns. The `TopChefAgent` is for reasoning and conversation; the `CookbookAgent` is purely for data retrieval. Do not add retrieval logic to the Top Chef or conversational logic to the Cookbook.
- **Configuration:** Do not hard-code keys or configuration. Add new settings to `.env` and `src/config.py`, then pass them via constructors.
- **Error Handling:** The current pattern is to handle errors gracefully (e.g., logging and returning an empty list) to prevent the user-facing application from crashing. Maintain this non-fatal approach.
- **Prompts:** When modifying LLM behavior, first look for the relevant prompt.
  - For the main agent's behavior: `TOP_CHEF_SYSTEM_PROMPT` in `src/topchef_agent.py`.
  - For web page extraction: `src/prompts/templates.py`.
- **Vector DB:** When adding new fields to recipes that should be searchable, you must update the `add()` method in `src/services/vector_db.py` to include them in the metadata and potentially in the text used for embedding.
- **Testing:** There is no formal test suite. Verify changes by running the CLI or the Streamlit app and manually testing the affected functionality.
