"""Conversation memory: sliding window + rolling summarization.

Strategy (see resume bullet: "sliding-window context with older-turn
summarization"):
- The active window keeps only the most recent ``KEEP_RECENT_MESSAGES`` turns
  so replies stay coherent and token cost per call stays predictable.
- When stored history grows past ``SUMMARIZE_AFTER`` messages, the older half
  is compressed into a rolling summary via the LLM and prepended to the window.
- If summarization fails (no API key, network error), we fall back to plain
  windowing — memory never breaks the chat.
"""

from __future__ import annotations

from typing import Callable, Optional

from . import config
from .prompt import SAFETY_NUDGE, SYSTEM_PROMPT

SummarizeFn = Callable[[str], str]


class ConversationMemory:
    """Holds chat history and builds the message list sent to the model."""

    def __init__(
        self,
        keep_recent: int | None = None,
        summarize_after: int | None = None,
        summarize_fn: Optional[SummarizeFn] = None,
    ) -> None:
        self.keep_recent = keep_recent or config.KEEP_RECENT_MESSAGES
        self.summarize_after = summarize_after or config.SUMMARIZE_AFTER
        self.summarize_fn = summarize_fn  # injectable for tests / offline use
        self.messages: list[dict] = []  # {"role": "user"|"assistant", "content": str}
        self.summary: str | None = None

    # ------------------------------------------------------------------ state
    def add(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})
        self._maybe_summarize()

    def reset(self) -> None:
        self.messages.clear()
        self.summary = None

    def __len__(self) -> int:
        return len(self.messages)

    # ----------------------------------------------------------------- window
    def window(self, distress: bool = False) -> list[dict]:
        """Build the message list to send: system prompt [+ summary] + recent turns."""
        system = SYSTEM_PROMPT + (SAFETY_NUDGE if distress else "")
        messages = [{"role": "system", "content": system}]
        if self.summary:
            messages.append({
                "role": "system",
                "content": f"Conversation summary so far (older turns, compressed):\n{self.summary}",
            })
        messages.extend(self.messages[-self.keep_recent:])
        return messages

    # ------------------------------------------------------------ summarization
    def _maybe_summarize(self) -> None:
        if len(self.messages) < self.summarize_after or self.summarize_fn is None:
            return
        cut = len(self.messages) - self.keep_recent
        if cut <= 0:
            return
        older = self.messages[:cut]
        transcript = "\n".join(f"{m['role']}: {m['content']}" for m in older)
        try:
            summary = self.summarize_fn(transcript)
        except Exception:  # noqa: BLE001 — summarization must never break the chat
            self.messages = self.messages[-self.keep_recent:]
            return
        if summary and summary.strip():
            self.summary = ((self.summary + "\n") if self.summary else "") + summary.strip()
            self.messages = self.messages[cut:]
