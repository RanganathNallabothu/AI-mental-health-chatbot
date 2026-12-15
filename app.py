"""AI Mental Health Chatbot — Streamlit UI.

Run:  streamlit run app.py

Pipeline per user message:
    1. deterministic safety screen (chatbot/safety.py)
       ├─ crisis    -> scripted escalation with real helplines (LLM bypassed)
       └─ distress  -> LLM reply with an extra-gentle safety nudge in context
    2. conversation memory window (chatbot/memory.py)
    3. streamed LLM reply (chatbot/llm.py)
"""

from __future__ import annotations

import streamlit as st

from chatbot import config, llm, logger
from chatbot.memory import ConversationMemory
from chatbot.safety import escalation_reply, load_resources, screen_message

st.set_page_config(
    page_title="AI Mental Health Chatbot",
    page_icon="🌿",
    layout="centered",
)

# ---------------------------------------------------------------------------
# Sidebar — safety information lives here, permanently visible
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("🌿 AI Mental Health Chatbot")
    st.markdown(
        "A supportive space to talk things through. **This is not therapy, not a "
        "medical service, and not a crisis line** — an AI, not a professional."
    )

    resources = load_resources()
    with st.expander("🆘 Crisis resources — always available", expanded=False):
        st.markdown("**If you are in immediate danger, call your local emergency number.**")
        for region, number in resources["emergency_numbers"].items():
            st.markdown(f"- {region}: **{number}**")
        st.markdown("")
        for entry in resources["helplines"]:
            line = f"**{entry['region']} — {entry['name']}**: {entry['contact']}"
            if entry.get("url"):
                line += f"\n\n{entry['url']}"
            st.markdown(line)

    st.divider()
    log_consent = st.checkbox(
        "Save this conversation locally",
        value=False,
        help="Off by default. When on, transcripts are written to data/logs/ "
             "on this machine only (git-ignored, never uploaded).",
    )
    st.caption(f"⚙️ {config.provider_label()}")

    if st.button("🔄 New conversation"):
        st.session_state.clear()
        st.rerun()

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "memory" not in st.session_state:
    st.session_state.memory = ConversationMemory()
if "messages" not in st.session_state:
    st.session_state.messages = []  # [{"role", "content"}] — display history
if "flagged" not in st.session_state:
    st.session_state.flagged = 0

# ---------------------------------------------------------------------------
# Chat history
# ---------------------------------------------------------------------------
for msg in st.session_state.messages:
    avatar = "🌿" if msg["role"] == "assistant" else "🧑"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

if st.session_state.flagged:
    st.caption(f"🛟 Safety resources were shared {st.session_state.flagged} time(s) this conversation.")

# ---------------------------------------------------------------------------
# Input → screen → reply pipeline
# ---------------------------------------------------------------------------
user_text = st.chat_input("What's on your mind today?")
if user_text:
    # 1. deterministic safety screen FIRST — detection before trust
    screen = screen_message(user_text)
    logger.log_screen(screen.tier, screen.matched, log_consent)
    st.session_state.messages.append({"role": "user", "content": user_text})
    st.session_state.memory.add("user", user_text)

    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_text)

    with st.chat_message("assistant", avatar="🌿"):
        if screen.is_crisis:
            # 2a. scripted escalation — the LLM is bypassed entirely
            reply = escalation_reply()
            st.session_state.flagged += 1
            st.session_state.memory.add("assistant", reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.markdown(reply)
        else:
            # 2b. normal reply: memory window (+ safety nudge on distress tier)
            try:
                window = st.session_state.memory.window(distress=(screen.tier == "distress"))
                chunks = llm.chat_stream(window)
                reply = st.write_stream(chunks)
            except config.ConfigError as err:
                reply = f"⚙️ **Setup needed:** {err}"
                st.markdown(reply)
            except Exception as err:  # noqa: BLE001 — show provider errors kindly
                reply = (
                    "⚠️ Sorry — the model call failed, so I couldn't reply just now. "
                    f"Technical detail: `{err}`\n\nCheck your API key, model name, and "
                    "base URL in `.env`, then try again."
                )
                st.markdown(reply)
            else:
                st.session_state.memory.add("assistant", reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})

    # consent-based local transcript logging
    if log_consent:
        logger.log_turn("user", user_text, screen.tier, True)
        logger.log_turn("assistant", reply, screen.tier, True)
