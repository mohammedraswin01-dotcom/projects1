"""Provider abstraction for OpenAI, Anthropic Claude and Google Gemini."""
import os
from typing import Iterator

Message = dict  # {"role": "user"|"assistant", "content": str}


class LLMError(RuntimeError):
    pass


def provider_status() -> dict[str, bool]:
    return {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
        "gemini": bool(os.getenv("GEMINI_API_KEY")),
    }


def stream_chat(provider: str, system: str, messages: list[Message]) -> Iterator[str]:
    try:
        if provider == "openai":
            from openai import OpenAI
            client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
            stream = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[{"role": "system", "content": system}, *messages],
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
        elif provider == "anthropic":
            import anthropic
            client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
            with client.messages.stream(
                model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
                max_tokens=8000,
                system=system,
                messages=messages,
            ) as stream:
                yield from stream.text_stream
        elif provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=os.environ["GEMINI_API_KEY"])
            model = genai.GenerativeModel(os.getenv("GEMINI_MODEL", "gemini-1.5-flash"), system_instruction=system)
            history = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [m["content"]]} for m in messages]
            for chunk in model.generate_content(history, stream=True):
                if chunk.text:
                    yield chunk.text
        else:
            raise LLMError(f"Unknown provider: {provider}")
    except KeyError as e:
        raise LLMError(f"Missing API key {e} — add it to your .env file.") from e
    except LLMError:
        raise
    except Exception as e:  # surface provider errors clearly
        raise LLMError(f"{provider} error: {e}") from e


def complete(provider: str, system: str, messages: list[Message]) -> str:
    return "".join(stream_chat(provider, system, messages))
