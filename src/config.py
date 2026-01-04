"""Simple configuration module using dotenv to load environment variables."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Define configuration variables
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
LLM_BASE_API = os.getenv("LLM_BASE_API", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "gpt-4")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
MISTRAL_MODEL = os.getenv("MISTRAL_MODEL", "ministral-8b-latest")
STORAGE_DIR = os.getenv("STORAGE_DIR", "./recipe_storage")
VECTOR_DB_PATH = os.getenv("VECTOR_DB_PATH")


def get_api_keys():
    """Return a dictionary of all API keys."""
    return {
        "google_api_key": GOOGLE_API_KEY,
        "tavily_api_key": TAVILY_API_KEY,
        "mistral_api_key": MISTRAL_API_KEY,
        "llm_base_api": LLM_BASE_API,
        "llm_api_key": LLM_API_KEY,
    }