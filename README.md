# LLM Chat App (Hugging Face Inference API)

Beginner **full-stack LLM chat** demo:

- Frontend: HTML / CSS / JS  
- Backend: Flask + CORS  
- Model: Hugging Face Inference API (default `microsoft/DialoGPT-medium`)

> Repo name mentions “Mistral” historically; the **default wired model is DialoGPT**.  
> Swap the model id in `backend/app.py` to try other HF conversational models.

## Security fix

API tokens are **never** hardcoded. Set:

```bash
export HF_TOKEN=hf_...
```

or copy `.env.example` → `.env` and load it in your shell.  
If you ever committed a real token, **revoke it immediately** on Hugging Face.

## Features

- Simple chat UI with typing indicator  
- `POST /api/chat` JSON API  
- Health page at `/`  
- Fallback messages when the HF API is cold or errors  

## Layout

```text
frontend/index.html
backend/app.py
backend/requirements.txt
.env.example
```

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export HF_TOKEN=your_token_here
python app.py
```

Open `frontend/index.html` in a browser (or serve it statically).  
Backend defaults to `http://localhost:5000`.

## API

| Method | Path | Body | Response |
|--------|------|------|----------|
| GET | `/` | — | Status HTML |
| POST | `/api/chat` | `{"message":"..."}` | `{"response":"...","status":"success"}` |

## What I learned

- Separating frontend from a Python API  
- Calling hosted LLM inference APIs  
- Basic CORS, validation, and error handling  

## Limitations

- Tutorial-level product (not production multi-user chat)  
- DialoGPT quality is limited vs modern chat models  
- No conversation memory store / auth / rate limiting  

## License

MIT (see `LICENSE`).
