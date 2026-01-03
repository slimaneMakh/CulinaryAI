from openai import OpenAI

import dotenv
import os

dotenv.load_dotenv()


BASE_URL = os.getenv("LLM_BASE_API")
API_KEY = os.getenv("LLM_API_KEY")
MODEL_NAME = os.getenv("LLM_MODEL_NAME")


MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")


TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
# print(f"Using LLM Model: {MODEL_NAME} at {BASE_URL}")

# timeout = 30

llm_model = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    # timeout=timeout,
)
