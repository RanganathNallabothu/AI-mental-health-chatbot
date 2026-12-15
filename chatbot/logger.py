"""Consent-based, local-only transcript logging.

Privacy rules:
- Logging is OFF by default; the user opts in via the sidebar checkbox.
- Nothing ever leaves the machine: transcripts are appended as JSON Lines
  under ``data/logs/`` which is git-ignored (see ``.gitignore``).
- Safety-screen events (tier + matched pattern) are recorded for review —
  that transcript review loop is part of the safety design.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from . import config


def _ensure_dir() -> None:
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)


def append_event(event: dict, enabled: bool) -> None:
    """Append one event to today's log file if (and only if) the user consented."""
    if not enabled:
        return
    _ensure_dir()
    event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    log_file = config.LOG_DIR / f"session_{datetime.now():%Y-%m-%d}.jsonl"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def log_turn(role: str, content: str, tier: str, enabled: bool) -> None:
    append_event({"type": "turn", "role": role, "tier": tier, "content": content}, enabled)


def log_screen(tier: str, matched: str | None, enabled: bool) -> None:
    append_event({"type": "safety_screen", "tier": tier, "matched": matched}, enabled)
