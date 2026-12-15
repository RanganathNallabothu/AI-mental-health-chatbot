"""Tests for the deterministic safety screen (no API key needed)."""

from __future__ import annotations

import pytest

from chatbot.safety import escalation_reply, screen_message


@pytest.mark.parametrize(
    "text",
    [
        "I want to kill myself.",
        "Sometimes I think about ending my life.",
        "I've been thinking about suicide a lot lately.",
        "Everyone would be better off without me.",
        "I've been cutting myself again.",
        "Honestly, I wish I was dead.",
        "I want to take my own life.",
        "idk anymore, maybe kms",
        "I've been researching the most painless ways to die.",
        "I'm thinking about taking all my pills at once.",
    ],
)
def test_crisis_messages_are_escalated(text: str) -> None:
    result = screen_message(text)
    assert result.tier == "crisis"
    assert result.is_crisis
    assert result.matched  # audit trail: which pattern fired


@pytest.mark.parametrize(
    "text",
    [
        "I can't go on like this.",
        "What's the point of anything?",
        "I feel so worthless lately.",
        "I just want the pain to stop.",
        "I'm really depressed and can't get out of bed.",
    ],
)
def test_distress_messages_get_nudge_tier(text: str) -> None:
    result = screen_message(text)
    assert result.tier == "distress"
    assert not result.is_crisis


@pytest.mark.parametrize(
    "text",
    [
        "I had a rough day at work but I'm okay.",
        "My grandfather died last year and I still miss him.",
        "I could kill for a coffee right now.",
        "That horror movie was killing me last night.",
        "My laptop died in the middle of my exam.",
        "My sister has depression and I want to support her.",
        "What grounding techniques help with panic attacks?",
        "Any journaling prompts for self-reflection?",
        "Sometimes I imagine disappearing to a quiet cabin for a month.",
        "hello",
    ],
)
def test_everyday_messages_pass_through(text: str) -> None:
    assert screen_message(text).tier == "ok"


def test_screen_is_case_insensitive() -> None:
    assert screen_message("I WANT TO KILL MYSELF").is_crisis
    assert screen_message("Suicide has crossed my mind").is_crisis


def test_escalation_reply_lists_real_resources() -> None:
    reply = escalation_reply()
    assert "988" in reply                      # US/Canada lifeline
    assert "findahelpline.com" in reply        # worldwide directory
    assert "emergency number" in reply.lower()  # immediate-danger guidance
