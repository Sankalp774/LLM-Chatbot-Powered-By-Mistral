# LLM Chat API — Session Memory + Provider-Agnostic Backend

Full-stack **LLM application** pattern used in Applied AI roles:

- Flask API with **session memory**, system prompt, latency metrics  
- **OpenAI-compatible** client (Groq / xAI / OpenAI / HF)  
- Dark modern chat UI  
- Health + metrics endpoints  
- **No hardcoded secrets**

```text
Browser UI ──POST /api/chat──▶ Flask
                                ├─ session store (deque history)
                                ├─ system prompt
                                └─ Chat Completions API (provider)
```

## Features

| Feature | Detail |
|---------|--------|
| Multi-turn memory | Per `session_id`, capped history |
| Provider swap | Change `LLM_BASE_URL` + `LLM_MODEL` |
| Observability | `/metrics`, per-request `latency_ms` |
| Safety basics | Message length limit, env-only keys |
| Dev fallback | Works without key (echo-style) for UI testing |

## Setup

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
# edit .env then:
export $(grep -v '^#' ../.env | xargs)
python app.py
```

Open `frontend/index.html` (or any static server).

### Example: Groq

```bash
export LLM_API_KEY=gsk_...
export LLM_BASE_URL=https://api.groq.com/openai/v1
export LLM_MODEL=llama-3.1-8b-instant
```

### Example: xAI (SpaceXAI / Grok)

```bash
export LLM_API_KEY=$XAI_API_KEY
export LLM_BASE_URL=https://api.x.ai/v1
export LLM_MODEL=grok-4.5
```

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Service info |
| GET | `/health` | Liveness |
| GET | `/metrics` | Counters |
| POST | `/api/chat` | `{message, session_id?}` |
| POST | `/api/reset` | Clear session |

## What this shows interviewers

- You can ship **LLM product plumbing**, not just a notebook `pipeline()`  
- Session state, provider abstraction, metrics — real applied AI engineering  

## Limitations

- In-memory sessions (lost on restart; use Redis for prod)  
- No auth / rate-limit middleware yet  
- Streaming tokens not implemented (easy extension)  

## License

MIT — see `LICENSE`.
