"""
Production-style chat API with conversation memory, system prompts, and
OpenAI-compatible providers (Hugging Face router / OpenAI / xAI / Groq).

  export LLM_API_KEY=...
  export LLM_BASE_URL=https://api.groq.com/openai/v1   # example
  export LLM_MODEL=llama-3.1-8b-instant
  python app.py
"""

from __future__ import annotations

import os
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from threading import Lock
from typing import Any, Deque

import requests
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

LLM_API_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("HF_TOKEN") or ""
LLM_BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://api-inference.huggingface.co/v1"
).rstrip("/")
LLM_MODEL = os.environ.get("LLM_MODEL", "microsoft/DialoGPT-medium")
SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    "You are a helpful, concise AI assistant for learning and career questions. "
    "If unsure, say so. Never invent credentials or private data.",
)
MAX_HISTORY = int(os.environ.get("MAX_HISTORY", "12"))
MAX_SESSIONS = int(os.environ.get("MAX_SESSIONS", "200"))
REQUEST_TIMEOUT = float(os.environ.get("REQUEST_TIMEOUT", "45"))


@dataclass
class SessionStore:
    sessions: dict[str, Deque[dict[str, str]]] = field(default_factory=dict)
    lock: Lock = field(default_factory=Lock)

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        with self.lock:
            if session_id not in self.sessions:
                if len(self.sessions) >= MAX_SESSIONS:
                    # drop arbitrary oldest key
                    self.sessions.pop(next(iter(self.sessions)))
                self.sessions[session_id] = deque(maxlen=MAX_HISTORY)
            return list(self.sessions[session_id])

    def append(self, session_id: str, role: str, content: str) -> None:
        with self.lock:
            if session_id not in self.sessions:
                self.sessions[session_id] = deque(maxlen=MAX_HISTORY)
            self.sessions[session_id].append({"role": role, "content": content})

    def reset(self, session_id: str) -> None:
        with self.lock:
            self.sessions.pop(session_id, None)


store = SessionStore()
METRICS = defaultdict(int)
METRICS_LOCK = Lock()


def _bump(key: str) -> None:
    with METRICS_LOCK:
        METRICS[key] += 1


def call_chat_completions(messages: list[dict[str, str]]) -> str:
    """OpenAI-compatible Chat Completions."""
    if not LLM_API_KEY:
        return (
            "[dev-fallback] No LLM_API_KEY configured. "
            "Set LLM_API_KEY and LLM_BASE_URL to enable live model responses. "
            f"You said: {messages[-1]['content'][:200]}"
        )

    url = f"{LLM_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 512,
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
    if resp.status_code != 200:
        _bump("llm_errors")
        # Fallback: HF text-generation style for older endpoints
        return _fallback_hf_generate(messages[-1]["content"], resp.text[:300])

    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as e:
        _bump("llm_parse_errors")
        return f"Unexpected model response format: {e}"


def _fallback_hf_generate(user_message: str, err_hint: str) -> str:
    """Best-effort HF inference API for non-chat models (e.g. DialoGPT)."""
    if not LLM_API_KEY:
        return f"Model call failed. {err_hint}"
    api_url = f"https://api-inference.huggingface.co/models/{LLM_MODEL}"
    headers = {"Authorization": f"Bearer {LLM_API_KEY}"}
    payload = {"inputs": user_message, "parameters": {"max_new_tokens": 100}}
    try:
        r = requests.post(api_url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
        if r.status_code == 200:
            result = r.json()
            if isinstance(result, list) and result:
                return str(result[0].get("generated_text", "")).strip() or user_message
        return (
            f"I received your message but the model endpoint returned an error. "
            f"Hint: {err_hint[:120]}"
        )
    except requests.RequestException as e:
        return f"Network error talking to model: {e}"


@app.get("/")
def home():
    return jsonify(
        {
            "service": "llm-chat-api",
            "status": "ok",
            "model": LLM_MODEL,
            "base_url": LLM_BASE_URL,
            "auth_configured": bool(LLM_API_KEY),
            "endpoints": ["/api/chat", "/api/reset", "/metrics", "/health"],
        }
    )


@app.get("/health")
def health():
    return jsonify({"status": "healthy", "ts": time.time()})


@app.get("/metrics")
def metrics():
    with METRICS_LOCK:
        return jsonify(dict(METRICS))


@app.post("/api/reset")
def reset():
    data = request.get_json(silent=True) or {}
    session_id = data.get("session_id") or request.headers.get("X-Session-Id")
    if not session_id:
        return jsonify({"error": "session_id required"}), 400
    store.reset(session_id)
    _bump("resets")
    return jsonify({"status": "reset", "session_id": session_id})


@app.post("/api/chat")
def chat():
    t0 = time.perf_counter()
    _bump("requests")
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        _bump("bad_requests")
        return jsonify({"error": "message is required"}), 400
    if len(message) > 4000:
        return jsonify({"error": "message too long (max 4000 chars)"}), 400

    session_id = (
        data.get("session_id")
        or request.headers.get("X-Session-Id")
        or str(uuid.uuid4())
    )

    history = store.get_history(session_id)
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": message})

    try:
        reply = call_chat_completions(messages)
        _bump("success")
    except requests.RequestException as e:
        _bump("llm_errors")
        return jsonify({"error": str(e), "status": "error"}), 502

    store.append(session_id, "user", message)
    store.append(session_id, "assistant", reply)

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    return jsonify(
        {
            "response": reply,
            "session_id": session_id,
            "model": LLM_MODEL,
            "latency_ms": latency_ms,
            "status": "success",
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"LLM Chat API on :{port} | model={LLM_MODEL} | auth={bool(LLM_API_KEY)}")
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
