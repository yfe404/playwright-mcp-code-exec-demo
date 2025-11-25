"""
OpenRouter LLM configuration for the experiment.
"""
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_openrouter_llm(model: str = "anthropic/claude-sonnet-4.5") -> ChatOpenAI:
    """
    Get an OpenRouter-backed ChatOpenAI instance.

    Args:
        model: Model identifier on OpenRouter (default: Claude 3.5 Sonnet 4.5)

    Returns:
        ChatOpenAI instance configured for OpenRouter
    """
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY environment variable is not set. "
            "Please set it in your .env file."
        )

    base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

    return ChatOpenAI(
        model=model,
        openai_api_key=api_key,
        openai_api_base=base_url,
        temperature=0,  # Deterministic for reproducibility
        model_kwargs={
            "extra_headers": {
                "HTTP-Referer": "https://github.com/your-experiment",  # Optional
                "X-Title": "MCP Playwright Experiment",  # Optional
            }
        }
    )
