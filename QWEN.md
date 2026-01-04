# CulinaryAI - Project Overview

## Project Purpose
CulinaryAI is an AI-powered culinary assistant that helps users discover and create amazing recipes. Using advanced language models, it can search through a database of existing recipes or generate completely new ones based on your preferences and available ingredients. The system combines vector database technology with AI-powered web scraping to build a comprehensive recipe collection.

## Architecture
The project is built around several key components:

1. **Recipe System** (`src/recipe_agent.py`): The main unified interface that combines both agents
2. **Top Chef Agent** (`src/topchef_agent.py`): The conversational chef assistant that can search for recipes or generate new ones
3. **Cookbook Agent** (`src/cookbook_agent.py`): Handles recipe search and retrieval operations
4. **Vector Database Service** (`src/services/vector_db.py`): Uses ChromaDB and sentence transformers for semantic recipe search
5. **LLM Recipe Extractor** (`src/llm_recipe_extractor.py`): Uses Mistral AI to extract recipe content from HTML pages
6. **Tavily Recipe Searcher** (`src/tavily_recipe_search.py`): Handles web search and recipe discovery
7. **Models** (`src/models/`): Pydantic models for normalized and generated recipes
8. **Web Application** (`app.py`): Streamlit-based web interface for user interaction

## Key Features
- Semantic recipe search using vector embeddings
- Web scraping and recipe extraction using LLMs
- Persistent storage of recipes in a vector database
- Support for recipe metadata (ingredients, instructions, images, prep/cook times, etc.)
- Integration with Tavily for web search and Mistral AI for content extraction
- AI-powered recipe generation based on user requirements
- Streamlit web application for user-friendly interaction
- Ingredient-aware recipe suggestions

## Dependencies
The project uses several key libraries:
- `chromadb`: For vector database storage and similarity search
- `sentence-transformers`: For generating text embeddings
- `mistralai`: For LLM-based recipe extraction
- `tavily-python`: For web search capabilities
- `langchain`/`langgraph`: For AI agent functionality
- `openai`: For additional LLM capabilities
- `langchain-google-genai`: For Google Gemini integration
- `beautifulsoup4`: For HTML parsing
- `streamlit`: For the web application interface

## Building and Running

### Environment Setup
1. Install dependencies: `uv sync` (or `pip install -r requirements.txt` if using pip)
2. Set up environment variables in a `.env` file:
   ```
   GOOGLE_API_KEY=your_google_api_key
   MISTRAL_API_KEY=your_mistral_api_key
   TAVILY_API_KEY=your_tavily_api_key
   LLM_BASE_API=your_llm_base_url
   LLM_API_KEY=your_llm_api_key
   LLM_MODEL_NAME=your_llm_model_name
   ```

### Running the Application
**Web Application (Recommended):**
```bash
streamlit run app.py
```

**Command Line Interface:**
```bash
python -m src.recipe_agent
```

### Basic Usage (Programmatic)
```python
from src.recipe_agent import RecipeSystem

# Initialize the recipe system
system = RecipeSystem()

# Chat with the chef assistant
response = system.chat("I want a vegetarian pasta recipe with tomatoes")

# Search for recipes directly
results = system.search_recipes("chicken curry", include_web=True)

# Get database statistics
stats = system.get_stats()
```

## Development Conventions
- The code follows Python 3.12+ typing conventions
- Pydantic models are used for data validation and serialization
- Async/await patterns are used for I/O operations
- Rich is used for console output formatting
- Configuration is managed through environment variables loaded with python-dotenv
- Proper separation of concerns with services, models, and agents in dedicated directories

## Project Structure
- `app.py`: Streamlit web application
- `src/`: Main source code with core modules
  - `recipe_agent.py`: Unified interface for the recipe system
  - `topchef_agent.py`: Conversational chef assistant
  - `cookbook_agent.py`: Recipe search and retrieval
  - `agents/`: Agent-specific logic (if any)
  - `config/`: Configuration module with environment variable loading
  - `models/`: Data models with proper package structure
  - `services/`: Backend services (vector DB, storage, etc.)
  - `utils/`: Utility functions
- `recipe_storage/`: Storage for recipes, images, and metadata
- `vector_db/`: Vector database files (if using persistent storage)
- `prompts/`: Prompt templates for LLM interactions
- `pyproject.toml`: Project dependencies and configuration

## Core Components Details

### Recipe System (Unified Interface)
The main entry point that combines both agents:
- Provides a simple interface for both search and generation
- Manages conversation state
- Handles statistics and system management

### Top Chef Agent
The conversational assistant that:
- Uses LangGraph to orchestrate recipe search and generation
- Can consult the cookbook for existing recipes
- Creates original recipes when needed
- Provides rich, formatted recipe responses
- Integrates with Google Gemini for advanced reasoning

### Cookbook Agent
Handles recipe search operations:
- Search in the local vector database
- Search the web for new recipes via Tavily
- Format recipes for display
- Retrieve detailed recipe information

### Vector Database Service (RecipeVectorDB)
- Uses ChromaDB for vector storage
- Implements semantic search using sentence transformer embeddings
- Stores recipe metadata in JSON format
- Supports recipe addition, retrieval, and deletion

### LLM Recipe Extractor
- Uses Mistral AI to extract recipe information from HTML content
- Extracts title, description, ingredients, instructions, and images
- Implements fault-tolerant HTML parsing with BeautifulSoup

### Tavily Recipe Searcher
- Performs web searches using Tavily API
- Filters out recipe list pages to focus on individual recipes
- Downloads and stores recipe images locally
- Integrates with the vector database for storage

## Web Application (Streamlit UI)
- Clean, user-friendly interface for recipe discovery
- Input fields for recipe description and available ingredients
- Real-time conversation with the Top Chef agent
- Formatted recipe display with proper styling
- Session state management for conversation history

## Data Models
- `NormalizedRecipe`: Standardized format for recipes extracted from the web
- `GeneratedRecipe`: Format for recipes created by AI (as opposed to extracted)
- `RecipeBase`: Base model with common fields
- Various helper models for search results and validation

## Testing
The project does not appear to have explicit test files in the current structure, but the modular design allows for easy testing of individual components.