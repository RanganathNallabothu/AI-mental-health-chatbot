# Deploying to Render

Quick reference for putting this app online at `https://<your-service>.onrender.com`.
Full walkthrough with screenshots-level detail: see the **Chatbot_Render_Deployment_Guide.pdf**.

## What you need

- A GitHub account (Render builds from a GitHub repo — the repo comes first)
- A Render account: <https://dashboard.render.com>
- An API key from one LLM provider (OpenAI, Google Gemini, or Groq)

## Step 1 — Push the project to GitHub

```bash
cd mental-health-chatbot

# First time on your machine: initialize the repo and commit everything
git init -b main
git add .
git commit -m "AI mental health chatbot: Streamlit app + Render + Vercel deployments"

# Create an EMPTY repo on github.com first (no README wizard), then:
git remote add origin https://github.com/<your-username>/mental-health-chatbot.git
git push -u origin main
```

Safe to push: `.env` and `data/logs/` are excluded by `.gitignore`.
This folder ships with a `render.yaml` blueprint, so Render pre-fills everything.

## Step 2 — Create the service on Render

1. Dashboard → **New +** → **Web Service** → authorize Render on GitHub → pick this repo.
2. Render detects `render.yaml` and pre-fills: Python runtime,
   build `pip install -r requirements.txt`,
   start `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
3. When prompted, fill the secrets:
   - `OPENAI_API_KEY` — your key
   - `OPENAI_BASE_URL` — leave empty for OpenAI; for Gemini use
     `https://generativelanguage.googleapis.com/v1beta/openai/`, for Groq
     `https://api.groq.com/openai/v1`
   - Adjust `MODEL_NAME` to match (e.g. `gemini-2.0-flash`, `llama-3.3-70b-versatile`)
4. Click **Apply** / **Deploy** — first build takes a few minutes.

No blueprint? Same settings exist in the dashboard: Runtime **Python**,
Build command `pip install -r requirements.txt`, Start command as above,
Environment tab for the variables above.

## Step 3 — Verify

Open the service URL and check: a normal chat reply streams, a crisis message
returns the scripted escalation with helplines, and the sidebar shows the
helpline panel. Run `pytest` and the safety eval locally — they need no API key.

## Free-plan behavior (honest expectations)

- Spins down after 15 min idle; the next visit wakes it (~1 min cold start).
- 750 free instance hours/month; ephemeral disk — opt-in conversation logs
  (`data/logs/`) reset on redeploy/spin-down.
- Every `git push` to the connected branch auto-deploys.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Build fails installing packages | Check the build command is `pip install -r requirements.txt`; check `requirements.txt` is at repo root |
| Deploy fails: "No open ports detected" | Start command must bind `$PORT` exactly as above |
| `ModuleNotFoundError` for `chatbot.*` | Start command must run from the repo root (`streamlit run app.py`) |
| Chat errors about the API key | `OPENAI_API_KEY` missing/typo in Environment tab → fix, then **Manual Deploy** |
| Model returns 404 / wrong model | `MODEL_NAME` and `OPENAI_BASE_URL` must belong to the same provider |
| App asleep / slow first load | Free plan spin-down; expected — visit again |

---

## Deploying to Vercel (serverless variant)

The Streamlit UI cannot run on Vercel (serverless platform, no long-running
process), so the repo ships an equivalent serverless variant:

- `main.py` — FastAPI entrypoint: `POST /api/chat` runs the identical
  safety-first pipeline (crisis → scripted escalation, LLM bypassed)
- `public/index.html` — static chat page served from Vercel's CDN at `/`
- conversation history is kept **client-side** (serverless functions are
  stateless); no server-side logging in this variant

Deploy flow: push to GitHub → Vercel dashboard → **Add New… → Project** →
import the repo → FastAPI is auto-detected (entrypoint `main.py`, deps from
`requirements.txt`) → set environment variables → Deploy.

Environment variables (Project Settings → Environment Variables):

| Key | Value |
| --- | --- |
| `OPENAI_API_KEY` | your provider key |
| `OPENAI_BASE_URL` | empty for OpenAI; `https://generativelanguage.googleapis.com/v1beta/openai/` for Gemini; `https://api.groq.com/openai/v1` for Groq |
| `MODEL_NAME` | `gpt-4o-mini` / `gemini-2.0-flash` / `llama-3.3-70b-versatile` |

Ollama is not available on Vercel (no local model server). The same provider
must be used for `OPENAI_BASE_URL` and `MODEL_NAME` together.

Notes: Hobby plan functions run up to 300 seconds; filesystem is ephemeral
(`/tmp` only); the local Streamlit app and the Render deployment keep working
unchanged — all three variants coexist in this one repository.
