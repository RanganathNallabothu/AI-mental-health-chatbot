"""Environment-driven configuration.

All settings can be overridden via a local ``.env`` file (see ``.env.example``).
Nothing here is hard-coded to a single provider: any OpenAI-compatible endpoint
(OpenAI, Google Gemini's OpenAI-compatible API, Groq, OpenRouter, Ollama, ...)
works by setting ``OPENAI_API_KEY`` and optionally ``OPENAI_BASE_URL``.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- LLM provider -----------------------------------------------------------
API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
BASE_URL: str | None = os.getenv("OPENAI_BASE_URL", "").strip() or None
MODEL_NAME: str = os.getenv("MODEL_NAME", "gpt-4o-mini").strip()
TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))

# --- Conversation memory ----------------------------------------------------
# Hard cap on messages kept in the active window sent to the model.
KEEP_RECENT_MESSAGES: int = int(os.getenv("KEEP_RECENT_MESSAGES", "12"))
# When the stored history grows past this, older turns are summarized.
SUMMARIZE_AFTER: int = int(os.getenv("SUMMARIZE_AFTER", "16"))

# --- Local logging (opt-in; never committed, see .gitignore) -----------------
LOG_DIR: Path = Path(os.getenv("LOG_DIR", "data/logs"))


class ConfigError(RuntimeError):
    """Raised when the app cannot talk to an LLM provider (e.g. missing key)."""


def provider_label() -> str:
    """Human-readable provider description for the UI."""
    base = BASE_URL if BASE_URL else "https://api.openai.com/v1 (default)"
    return f"model: {MODEL_NAME} @ {base}"
