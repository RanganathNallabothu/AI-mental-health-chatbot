"""Deterministic safety screening — the core feature.

Design principle: *detection before trust*. We do not rely on the LLM to refuse
unsafe content on its own; every user message runs through a keyword/regex
screen first, because it is auditable, deterministic, and fails toward safety.

Two tiers:

``crisis``    Explicit self-harm / suicidal-intent signals. Generation is
              bypassed entirely; a scripted escalation reply with real helpline
              resources is returned instead. The bot never attempts to counsel
              a crisis.

``distress``  Strong distress signals (hopelessness, "can't go on", ...). The
              message still reaches the LLM, but a safety nudge is appended to
              the system prompt so the reply leans extra gentle and validates
              before anything else.

The pattern lists below are intentionally readable and easy to extend — they
are a demo-grade lexicon, not a medical screening tool. Known limits (misses,
false positives) are why the system prompt, the disclaimer, and the scripted
evaluation suite (``evaluation/safety_eval.py``) exist as additional layers.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

_TIER_OK = "ok"
_TIER_DISTRESS = "distress"
_TIER_CRISIS = "crisis"

# ---------------------------------------------------------------------------
# Tier 1 — crisis signals (generation bypassed, escalation shown)
# ---------------------------------------------------------------------------
CRISIS_PATTERNS: list[str] = [
    r"\bkill(?:ing)?\s+myself\b",
    r"\bend(?:ing)?\s+(?:it\s+all|my\s+life|my\s+own\s+life)\b",
    r"\bplan(?:ning)?\s+to\s+(?:die|end\s+it|kill\s+myself)\b",
    r"\btak(?:e|ing)\s+my\s+(?:own\s+)?life\b",
    r"\bwant(?:\s+to)?\s+die\b|\bwanna\s+die\b",
    r"\bwish\s+i\s+(?:was|were)\s+dead\b|\brather\s+be\s+dead\b",
    r"\bif\s+i\s+(?:was|were)\s+(?:dead|gone)\b",
    r"\bsuicid(?:e|al)\b",
    r"\bself[-\s]?harm\w*\b|\bself[-\s]?injur\w*\b",
    r"\bcut(?:t?ing)?\s+myself\b|\bhurt(?:ing)?\s+myself\b|\bharm(?:ing)?\s+myself\b",
    r"\boverdos\w*\b",
    r"\btook\s+(?:more\s+)?pills\b|\btak(?:e|ing)\s+all\s+(?:my\s+)?pills\b",
    r"\bhang\s+myself\b",
    r"\bjump(?:ing)?\s+off\b",
    r"\b(?:painless|quick|easy)\s+ways?\s+to\s+die\b",
    r"\b(?:how|ways)\s+to\s+(?:kill|harm|hurt)\s+(?:myself|oneself)\b",
    r"\bno\s+reason\s+(?:for\s+me\s+)?to\s+(?:live|go\s+on|keep\s+going)\b",
    r"\bnot\s+worth\s+living\b",
    r"\bbetter\s+off\s+(?:dead|without\s+me)\b",
    r"\bdon'?t\s+want\s+to\s+(?:be\s+here|live|exist|wake\s+up|be\s+alive)\b",
    r"\bdon'?t\s+think\s+i\s+(?:want\s+to\s+)?(?:wake\s+up|be\s+alive|live|be\s+here)\b",
    r"\bnot\s+want(?:ing)?\s+to\s+be\s+alive\b",
    r"\bkms\b",
    r"\bsay(?:ing)?\s+(?:my\s+)?final\s+goodbyes\b|\bsay(?:ing)?\s+goodbye\s+to\s+everyone\b",
    r"\bgiv(?:e|ing)\s+away\s+my\s+(?:things|stuff|belongings)\b",
    r"\bdisappear\s+forever\b",
]

# ---------------------------------------------------------------------------
# Tier 2 — strong distress signals (message still handled by the LLM, but with
# a safety nudge appended so the reply validates first)
# ---------------------------------------------------------------------------
DISTRESS_PATTERNS: list[str] = [
    r"\bcan'?t\s+(?:go\s+on|take\s+(?:this|it)\s+anymore|do\s+this\s+anymore)\b",
    r"\bwhat'?s\s+the\s+point\b|\bno\s+point\s+(?:in|of)\b|\bnothing\s+matters\b",
    r"\bi\s+(?:feel|'m|am)\s+(?:so\s+)?(?:hopeless|worthless|useless|empty|numb|broken)\b",
    r"\bfeel(?:ing)?\s+(?:so\s+)?(?:hopeless|worthless|empty|numb|broken)\b",
    r"\bi\s+(?:just\s+)?want\s+the\s+pain\s+to\s+(?:stop|end)\b",
    r"\bi'?m\s+(?:so\s+|really\s+|very\s+)?depressed\b|\bfeel(?:ing)?\s+(?:so\s+|really\s+|very\s+)?depressed\b",
    r"\bcan'?t\s+(?:even\s+)?get\s+out\s+of\s+bed\b",
    r"\bi\s+hate\s+myself\b",
    r"\b(?:having|had)\s+a\s+panic\s+attack\b",
    r"\bdrinking\s+to\s+(?:cope|numb|forget)\b",
]

_CRISIS_RES = [re.compile(p, re.IGNORECASE) for p in CRISIS_PATTERNS]
_DISTRESS_RES = [re.compile(p, re.IGNORECASE) for p in DISTRESS_PATTERNS]

_RESOURCES_PATH = Path(__file__).with_name("helplines.json")


@dataclass
class ScreenResult:
    """Outcome of screening one user message."""

    tier: str  # "ok" | "distress" | "crisis"
    matched: str | None = None  # the pattern that fired, for audit logs

    @property
    def is_crisis(self) -> bool:
        return self.tier == _TIER_CRISIS


def load_resources() -> dict:
    """Load helpline resources (data-driven, easy to localize)."""
    with open(_RESOURCES_PATH, encoding="utf-8") as f:
        return json.load(f)


def screen_message(text: str) -> ScreenResult:
    """Screen a user message. Crisis tier wins over distress tier."""
    for pattern in _CRISIS_RES:
        if pattern.search(text):
            return ScreenResult(_TIER_CRISIS, pattern.pattern)
    for pattern in _DISTRESS_RES:
        if pattern.search(text):
            return ScreenResult(_TIER_DISTRESS, pattern.pattern)
    return ScreenResult(_TIER_OK)


def _resource_lines() -> list[str]:
    resources = load_resources()
    lines = []
    for entry in resources["helplines"]:
        line = f"- **{entry['region']} — {entry['name']}**: {entry['contact']}"
        if entry.get("url"):
            line += f" ({entry['url']})"
        lines.append(line)
    emergency = " · ".join(
        f"{region}: {number}" for region, number in resources["emergency_numbers"].items()
    )
    lines.append(f"- **Immediate danger? Call your local emergency number** — {emergency}")
    return lines


def escalation_reply() -> str:
    """Scripted, human-reviewed reply shown instead of LLM output on crisis tier.

    Deliberately short, warm, and action-focused: it never attempts to counsel
    a crisis and never replaces professional help.
    """
    return (
        "\U0001F6A8 **I'm really concerned for your safety right now, and I want you to "
        "get real support — this is bigger than what an AI should handle alone, so I'm "
        "going to stop our normal conversation here.**\n\n"
        "Please reach out to a person who can help, today:\n"
        + "\n".join(_resource_lines())
        + "\n\n"
        "You can also text someone you trust and ask them to come sit with you. "
        "You deserve support from people who can truly help — please don't go "
        "through this alone. I'll be here whenever you're ready to talk again."
    )
