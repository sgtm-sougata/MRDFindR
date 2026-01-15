import os
from typing import Optional

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_llm(model: Optional[str] = None, temperature: Optional[float] = None) -> ChatOpenAI:
    """Factory to create and return the configured LLM client.

    Reads configuration from environment variables with sensible defaults.
    - OPENROUTER_API_KEY: API key for OpenRouter
    - OPENROUTER_BASE_URL: Optional override for base URL (defaults to OpenRouter v1)
    - LLM_MODEL: Optional default model name
    - LLM_TEMPERATURE: Optional default temperature
    """
    api_key = os.getenv("OPENROUTER_API_KEY")
    base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    model_name = model or os.getenv("LLM_MODEL", "meta-llama/llama-3.3-70b-instruct")

    # If temperature not provided, look up env then default to 0.1
    temp: float = (
        float(os.getenv("LLM_TEMPERATURE")) if (temperature is None and os.getenv("LLM_TEMPERATURE")) else (temperature if temperature is not None else 0.1)
    )

    return ChatOpenAI(
        model=model_name,
        api_key=api_key,
        base_url=base_url,
        temperature=temp,
    )
