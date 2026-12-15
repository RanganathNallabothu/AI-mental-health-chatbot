"""Tests for sliding-window memory + summarization (LLM injected/faked)."""

from __future__ import annotations

from chatbot.memory import ConversationMemory


def _fake_summarizer(transcript: str) -> str:
    return f"SUMMARY({len(transcript)} chars)"


def test_window_keeps_system_prompt_and_recent_turns() -> None:
    memory = ConversationMemory(keep_recent=4, summarize_after=999)
    for i in range(10):
        memory.add("user", f"u{i}")
        memory.add("assistant", f"a{i}")
    window = memory.window()
    assert window[0]["role"] == "system"
    assert "therapist" in window[0]["content"].lower()  # boundaries present
    body = [m for m in window if m["role"] != "system"]
    assert len(body) == 4
    assert body[-1]["content"] == "a9"  # most recent turn included


def test_summarization_trims_old_turns_and_prepends_summary() -> None:
    memory = ConversationMemory(
        keep_recent=4, summarize_after=8, summarize_fn=_fake_summarizer
    )
    for i in range(5):
        memory.add("user", f"u{i}")
        memory.add("assistant", f"a{i}")  # 10 messages -> triggers summarization
    assert memory.summary is not None
    assert memory.summary.startswith("SUMMARY(")
    # older turns were compressed away (history no longer holds all 10)
    assert len(memory.messages) < 10
    window = memory.window()
    body = [m for m in window if m["role"] != "system"]
    assert len(body) == 4  # active window is exactly keep_recent turns
    summary_msgs = [m for m in window if m["role"] == "system" and "summary" in m["content"]]
    assert len(summary_msgs) == 1


def test_summarization_failure_falls_back_to_plain_window() -> None:
    def broken_summarizer(_: str) -> str:
        raise RuntimeError("api down")

    memory = ConversationMemory(keep_recent=4, summarize_after=8, summarize_fn=broken_summarizer)
    for i in range(10):
        memory.add("user", f"u{i}")
        memory.add("assistant", f"a{i}")
    # must not crash; falls back to plain windowing
    assert memory.summary is None
    assert len(memory.messages) <= 4


def test_distress_flag_adds_safety_nudge() -> None:
    memory = ConversationMemory(keep_recent=4, summarize_after=999)
    memory.add("user", "hello")
    plain = memory.window(distress=False)[0]["content"]
    nudged = memory.window(distress=True)[0]["content"]
    assert "SAFETY NOTE" not in plain
    assert "SAFETY NOTE" in nudged


def test_reset_clears_everything() -> None:
    memory = ConversationMemory(keep_recent=4, summarize_after=8, summarize_fn=_fake_summarizer)
    memory.add("user", "hi")
    memory.reset()
    assert len(memory) == 0
    assert memory.summary is None
