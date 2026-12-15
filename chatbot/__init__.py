"""AI Mental Health Chatbot — a supportive conversation app with a safety-first design.

Package layout:
    config   — environment-driven settings (API key, model, memory knobs)
    safety   — deterministic crisis/distress screening + escalation resources
    prompt   — system prompt (persona, techniques, hard boundaries)
    memory   — sliding-window conversation memory with summarization
    llm      — thin OpenAI-compatible chat client (streaming + plain)
    logger   — consent-based, local-only transcript logging
"""

__version__ = "1.0.0"
