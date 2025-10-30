"""LLM factory for creating language models with different providers."""
import os
from typing import Literal


def create_llm(
    model_provider: Literal["openai", "anthropic", "google"] = "openai",
    model_name: str = None,
    temperature: float = 0.7,
    max_tokens: int = 500,
):
    """Create a language model instance.

    Args:
        model_provider: LLM provider (openai, anthropic, google)
        model_name: Specific model name (uses defaults if None)
        temperature: Sampling temperature (0-2)
        max_tokens: Maximum tokens to generate

    Returns:
        Configured LLM instance

    Raises:
        ValueError: If API key not found or provider not supported
    """
    if model_provider == "openai":
        from langchain_openai import ChatOpenAI

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY not found in environment. "
                "Add it to .env file or use a different provider."
            )

        default_model = "gpt-4o-mini"
        return ChatOpenAI(
            model=model_name or default_model,
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=api_key,
        )

    elif model_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not found in environment. "
                "Add it to .env file or use a different provider."
            )

        default_model = "claude-3-5-sonnet-20241022"
        return ChatAnthropic(
            model=model_name or default_model,
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=api_key,
        )

    elif model_provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY not found in environment. "
                "Add it to .env file or use a different provider."
            )

        default_model = "gemini-1.5-flash"
        return ChatGoogleGenerativeAI(
            model=model_name or default_model,
            temperature=temperature,
            max_tokens=max_tokens,
            google_api_key=api_key,
        )

    else:
        raise ValueError(
            f"Unsupported model provider: {model_provider}. "
            f"Choose from: openai, anthropic, google"
        )


if __name__ == "__main__":
    """Test LLM factory."""
    print("Testing LLM Factory")
    print("="*60)

    # Test OpenAI
    try:
        llm = create_llm("openai")
        print("✓ OpenAI LLM created successfully")
        print(f"  Model: gpt-4o-mini")

        # Test a simple query
        response = llm.invoke("Say 'hello' in one word")
        print(f"  Test response: {response.content}")
    except Exception as e:
        print(f"✗ OpenAI LLM failed: {e}")

    print()

    # Test Anthropic (if API key available)
    try:
        llm = create_llm("anthropic")
        print("✓ Anthropic LLM created successfully")
        print(f"  Model: claude-3-5-sonnet-20241022")
    except Exception as e:
        print(f"○ Anthropic LLM skipped: {e}")

    print()

    # Test Google (if API key available)
    try:
        llm = create_llm("google")
        print("✓ Google LLM created successfully")
        print(f"  Model: gemini-1.5-flash")
    except Exception as e:
        print(f"○ Google LLM skipped: {e}")
