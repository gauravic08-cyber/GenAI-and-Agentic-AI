"""Configuration: loads API keys from .env and creates the chat models."""
import os

from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model
from langchain_openai import ChatOpenAI

# Load .env from the current directory or any parent directory (repo root)
load_dotenv(find_dotenv(usecwd=True))

REQUIRED_KEYS = ("OPENAI_API_KEY", "TAVILY_API_KEY", "SERPAPI_API_KEY")

MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0.2"))


def missing_keys() -> list[str]:
    """Return the names of required API keys that are not set."""
    return [k for k in REQUIRED_KEYS if not os.getenv(k)]


def ensure_keys() -> None:
    """Fail early with a helpful message if any API key is missing."""
    missing = missing_keys()
    if missing:
        raise RuntimeError(
            f"Missing API key(s): {', '.join(missing)}.\n"
            "Copy .env.example to .env in the repo root and fill in your keys."
        )


def get_llm() -> ChatOpenAI:
    """Chat model used by the router, the agents and the synthesizer."""
    return ChatOpenAI(model=MODEL_NAME, temperature=TEMPERATURE)


def get_deep_agent_model():
    """Chat model used by the itinerary deep-research agent."""
    return init_chat_model(model=MODEL_NAME, model_provider="openai", temperature=TEMPERATURE)
