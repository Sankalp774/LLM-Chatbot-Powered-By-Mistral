# LLM Chat API — Session Memory + Provider-Agnostic Backend

> **Academic stage:** **3rd / 4th year** GenAI · **Created:** September 2025  
> **Learning focus:** LLM APIs · chat completions · **conversation memory** · system prompts · Flask REST · CORS · secrets via env · latency metrics · front-end/back-end split

## About

Full-stack chat app pattern used in Applied AI roles:

- Flask API with session memory  
- OpenAI-compatible providers (Groq / xAI / OpenAI / HF)  
- Modern chat UI  
- No hardcoded secrets  

## What I learned

| Topic | How this project taught it |
|-------|----------------------------|
| LLM product plumbing | Messages, system prompt, max tokens |
| Multi-turn chat | Session store with capped history |
| Provider abstraction | Swap `LLM_BASE_URL` + `LLM_MODEL` |
| API design | `/api/chat`, `/health`, `/metrics` |
| Security hygiene | Env-only API keys |
| Full-stack | HTML/JS client + Python API |

## Quickstart

```bash
cd backend && pip install -r requirements.txt
export LLM_API_KEY=...
export LLM_BASE_URL=https://api.groq.com/openai/v1
export LLM_MODEL=llama-3.1-8b-instant
python app.py
# open frontend/index.html
```

## Author

Sankalp Sahu
