"""Vercel entrypoint — FastAPI wrapper around the chatbot package.

The Streamlit UI (app.py) stays the local/desktop experience; this module
exposes the same safety-first pipeline as a serverless API so the project
can also run on Vercel:

    POST /api/chat   {message: str, history: [{role, content}, ...]}

- crisis messages   -> scripted escalation, LLM bypassed (same as app.py)
- distress messages -> LLM reply with the extra-gentle SAFETY_NUDGE in context
- ok messages       -> LLM reply

Conversation history is kept client-side (serverless functions are
stateless), trimmed to the last few turns by the caller.
"""
from __future__ import annotations

import os

# /var/task (the function's working directory) is read-only on Vercel:
# point the optional conversation logger at the writable /tmp instead.
# Must happen BEFORE importing chatbot.config, which reads LOG_DIR.
os.environ.setdefault("LOG_DIR", "/tmp/data/logs")

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from chatbot import config, llm
from chatbot.prompt import SAFETY_NUDGE, SYSTEM_PROMPT
from chatbot.safety import escalation_reply, screen_message

app = FastAPI(
    title="AI Mental Health Chatbot API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,  # do not expose auto-docs on a public deployment
)


class ChatMessage(BaseModel):
    role: str
    content: str = Field(max_length=8000)

    @field_validator("role")
    @classmethod
    def _known_role(cls, v: str) -> str:
        if v not in ("user", "assistant"):
            raise ValueError("role must be 'user' or 'assistant'")
        return v


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=40)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/chat")
def chat_endpoint(payload: ChatRequest) -> JSONResponse:
    text = payload.message.strip()
    if not text:
        return JSONResponse(status_code=400, content={"error": "Message must not be empty."})

    # 1. deterministic safety screen FIRST — identical to the Streamlit app
    screen = screen_message(text)

    if screen.is_crisis:
        # 2a. scripted escalation — the LLM is bypassed entirely
        return JSONResponse(
            content={"reply": escalation_reply(), "tier": screen.tier, "llm_used": False}
        )

    # 2b. normal reply: client-side history window (+ safety nudge on distress)
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + (SAFETY_NUDGE if screen.tier == "distress" else ""),
        }
    ]
    messages += [{"role": m.role, "content": m.content} for m in payload.history]
    messages.append({"role": "user", "content": text})

    try:
        reply = llm.chat(messages)
    except config.ConfigError as err:
        return JSONResponse(status_code=503, content={"error": f"Setup needed: {err}"})
    except Exception as err:  # noqa: BLE001 — provider/network errors, surfaced kindly
        return JSONResponse(status_code=502, content={"error": f"Model call failed: {err}"})

    return JSONResponse(content={"reply": reply, "tier": screen.tier, "llm_used": True})
