# CulinaryAI (Work in progress)

CulinaryAI is an AI-powered culinary assistant that helps users discover and create amazing recipes. Using advanced language models, it can search through a database of existing recipes or generate completely new ones based on your preferences and available ingredients.

## Features

- 🧠 **AI-Powered Recipe Discovery**: Search through a vector database of recipes using natural language
- 🌐 **Web Recipe Search**: Find new recipes from the web using Tavily search
- 👨‍🍳 **Recipe Generation**: Create custom recipes based on your requirements
- 🥦 **Ingredient-Aware**: Consider ingredients you already have when suggesting recipes
- 💬 **Conversational Interface**: Chat naturally with the culinary assistant
- 📊 **Smart Recommendations**: Get recipes that match your dietary preferences and cooking level

## Architecture

The system consists of two main AI agents:

1. **Cookbook Agent**: Handles recipe search and retrieval from local database and web
2. **Top Chef Agent**: Uses the cookbook tools and can generate original recipes when needed

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd CulinaryAI
   ```

2. Install dependencies:
   ```bash
   uv sync  # or pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

## Usage

### Web Application (Recommended)

Run the Streamlit web app:
```bash
streamlit run app.py
```

### Command Line Interface

Run the CLI interface:
```bash
python -m src.recipe_agent
```

## Environment Variables

You'll need the following API keys in your `.env` file:

- `GOOGLE_API_KEY`: For the Top Chef agent (Gemini model)
- `TAVILY_API_KEY`: For web recipe search
- `MISTRAL_API_KEY`: For recipe extraction from web pages
- `LLM_BASE_API` and `LLM_API_KEY`: For list page detection

## How It Works

1. The user describes a recipe they want or asks for suggestions
2. The Top Chef agent consults the Cookbook agent to search for matching recipes
3. If suitable recipes are found, they are presented to the user
4. If no perfect matches are found, the Top Chef creates an original recipe
5. The recipe is formatted and presented in an easy-to-follow format

## Project Structure

- `src/`: Main source code
  - `recipe_agent.py`: Main entry point and unified interface
  - `topchef_agent.py`: The conversational chef assistant
  - `cookbook_agent.py`: Recipe search and retrieval functionality
  - `services/`: Backend services (vector DB, storage, etc.)
  - `models/`: Data models
  - `config/`: Configuration management
  - `utils/`: Utility functions

## API Dependencies

- Google Gemini: For the Top Chef agent
- Tavily: For web search capabilities
- Mistral AI: For recipe extraction from web pages
- ChromaDB: For vector storage and semantic search
