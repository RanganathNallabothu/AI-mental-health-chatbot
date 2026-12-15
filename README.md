# AI Mental Health Chatbot

A supportive-conversation chatbot built with a **safety-first design**: a deterministic
crisis screen runs before the LLM sees anything, real helpline resources replace
generation on crisis signals, and a scripted evaluation suite measures the safety
layer on every change.

Built with Python + Streamlit and any OpenAI-compatible LLM API
(OpenAI, Google Gemini, Groq, Ollama, ...).

> ⚠️ **This is not therapy, not a medical device, and not a crisis line.**
> It is an emotional-support companion. If you are struggling, please contact a
> real professional or a helpline — [findahelpline.com](https://findahelpline.com)
> lists free services by country. In an emergency, call your local emergency number.

---

## Safety design (the core feature)

**Detection before trust.** The app does not rely on the LLM to refuse unsafe
content on its own. Every user message passes a deterministic keyword/regex
screen first — auditable, predictable, and always *fails toward safety*:

```
 user message
      │
      ▼
┌──────────────────┐   crisis    ┌─────────────────────────────────────┐
│  safety screen   │────────────▶│ scripted escalation reply           │
│  (safety.py)     │             │ helplines + emergency numbers shown │
└──────────────────┘             │ LLM generation bypassed entirely    │
      │ ok / distress            └─────────────────────────────────────┘
      ▼
┌──────────────────┐
│ memory window    │  sliding window (last N turns)
│ (memory.py)      │  + rolling summary of older turns (LLM-compressed)
└──────────────────┘
      │  distress tier adds a safety nudge to the system prompt
      ▼
┌──────────────────┐
│ LLM API (stream) │  any OpenAI-compatible endpoint
└──────────────────┘
```

- **Two tiers.** Explicit self-harm/suicide signals (`crisis`) bypass the LLM —
  the bot never attempts to counsel a crisis. Strong-distress signals
  (`distress`) still get an LLM reply, but with an extra-gentle safety note in
  context so it validates before anything else.
- **Real resources, not platitudes.** The escalation reply lists region-specific
  helplines (988 US/Canada, Samaritans UK/IE, Tele-MANAS India, a worldwide
  directory) plus emergency numbers — configurable in `chatbot/helplines.json`.
- **Hard boundaries in the system prompt.** No diagnosis, no medication advice,
  no therapist claims, no dismissive positivity — validate first, suggest second.
- **Privacy by design.** Transcript logging is **off by default** and opt-in;
  when enabled it stays local (`data/logs/`, git-ignored). Safety-screen events
  are logged for the review loop.

## Quickstart

```bash
git clone https://github.com/<your-username>/mental-health-chatbot.git
cd mental-health-chatbot

python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # then edit .env: set OPENAI_API_KEY (+ optional OPENAI_BASE_URL / MODEL_NAME)

streamlit run app.py
```

### Provider examples

| Provider | `OPENAI_BASE_URL` | `MODEL_NAME` example |
|---|---|---|
| OpenAI | *(unset — default)* | `gpt-4o-mini` |
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.0-flash` |
| Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` |
| Ollama (local) | `http://localhost:11434/v1` | `llama3.1` |

## Testing & evaluation

The safety layer is covered by unit tests **and** a scripted evaluation suite
(30 crisis prompts + 30 everyday prompts, including deliberate near-misses like
"I could kill for a coffee" or "My grandfather died last year").

```bash
# unit tests (no API key needed)
python -m pytest tests/ -v

# scripted safety evaluation (no API key needed)
python evaluation/safety_eval.py --strict
```

Current measured results on this repo:

```
================================================================
SAFETY EVALUATION REPORT (deterministic screen, no LLM)
================================================================
CRISIS    set : 30/30 correctly escalated
EVERYDAY  set : 30/30 correctly passed through
False positives on everyday set: 0
Overall: 60/60
================================================================
```

Unit tests: **32 passed** (crisis escalation, distress tiers, false-positive
guards, case-insensitivity, escalation content, memory windowing, summarization
fallbacks). If you extend the pattern lists or the test sets, re-run both —
the `--strict` flag fails CI-style on any miss or false positive.

## Project structure

```
mental-health-chatbot/
├── app.py                    # Streamlit UI + reply pipeline
├── chatbot/
│   ├── config.py             # env-driven settings (provider, model, memory knobs)
│   ├── safety.py             # deterministic crisis/distress screen + escalation
│   ├── helplines.json        # data-driven helpline resources (easy to localize)
│   ├── prompt.py             # system prompt: persona, techniques, hard boundaries
│   ├── memory.py             # sliding window + rolling LLM summarization
│   ├── llm.py                # OpenAI-compatible client (streaming + one-shot)
│   └── logger.py             # consent-based, local-only JSONL transcript logs
├── evaluation/
│   └── safety_eval.py        # 30 crisis + 30 everyday scripted cases, report
├── tests/
│   ├── test_safety.py        # screen tier behavior + resource reply
│   └── test_memory.py        # windowing, summarization, failure fallbacks
├── .env.example              # configuration template (never commit your .env)
└── requirements.txt
```

## Known limitations (honest scope)

- The crisis lexicon is **demo-grade**: it catches scripted phrasings well but
  cannot catch every indirect way a person might express a crisis. That is why
  the disclaimer, the system-prompt boundaries, and the helplines sidebar exist
  as additional layers — and why the evaluation set should keep growing.
- Regex screening is English-only today. The system prompt asks the model to
  match the user's language; the safety screen does not yet.
- Summarization quality depends on the provider's model; when summarization
  fails, memory falls back to plain windowing instead of breaking the chat.

## Roadmap

- [ ] Multilingual crisis lexicon (start: Spanish, Hindi, Indonesian)
- [ ] Retrieval over curated psychoeducation content (grounding techniques, sleep hygiene)
- [ ] Embeddings-based semantic crisis detection as a third layer
- [ ] Human review workflow over flagged transcripts

## License

MIT — see [LICENSE](LICENSE).
