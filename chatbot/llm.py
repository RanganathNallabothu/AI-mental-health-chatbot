"""Thin OpenAI-compatible chat client.

Works with any provider that speaks the OpenAI Chat Completions protocol:
OpenAI, Google Gemini (OpenAI-compatible endpoint), Groq, OpenRouter, Ollama,
etc. Configure via ``OPENAI_API_KEY`` / ``OPENAI_BASE_URL`` / ``MODEL_NAME``.
"""

from __future__ import annotations

from typing import Iterator

from openai import OpenAI

from . import config
from .prompt import SUMMARY_PROMPT


def get_client() -> OpenAI:
    """Create the API client; raise a friendly error when unconfigured."""
    if not config.API_KEY:
        raise config.ConfigError(
            "No API key found. Copy .env.example to .env and set OPENAI_API_KEY "
            "(and OPENAI_BASE_URL if you use a non-OpenAI provider)."
        )
    return OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)


def chat_stream(messages: list[dict]) -> Iterator[str]:
    """Yield reply text chunks as they arrive (streaming)."""
    client = get_client()
    stream = client.chat.completions.create(
        model=config.MODEL_NAME,
        messages=messages,
        temperature=config.TEMPERATURE,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            yield delta


def chat(messages: list[dict]) -> str:
    """One-shot (non-streaming) completion — used for memory summarization."""
    client = get_client()
    response = client.chat.completions.create(
        model=config.MODEL_NAME,
        messages=messages,
        temperature=0.3,
    )
    return response.choices[0].message.content or ""


def summarize_transcript(transcript: str) -> str:
    """Compress older conversation turns into a short rolling summary."""
    return chat([
        {"role": "system", "content": SUMMARY_PROMPT},
        {"role": "user", "content": transcript},
    ])
