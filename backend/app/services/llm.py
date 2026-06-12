"""Provider abstraction — the multi-AI layer.
Same interface for every provider; LLM_PROVIDER in .env decides which one runs.
Phase 1 providers: gemini (free tier), mistral. Add openai/anthropic the same way.
"""
import json
import urllib.request
from ..config import settings


class LLMError(Exception):
    pass


def _post(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise LLMError(f"{url.split('/')[2]} HTTP {e.code}: {e.read().decode()[:300]}")
    except urllib.error.URLError as e:
        raise LLMError(f"network error: {e.reason}")


def _gemini(prompt: str, system: str) -> str:
    if not settings.gemini_api_key:
        raise LLMError("GEMINI_API_KEY not set in backend/.env")
    model = settings.gemini_model
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:generateContent?key={settings.gemini_api_key}")
    data = _post(url, {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }, {})
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        raise LLMError(f"unexpected Gemini response: {json.dumps(data)[:300]}")


def _mistral(prompt: str, system: str) -> str:
    if not settings.mistral_api_key:
        raise LLMError("MISTRAL_API_KEY not set in backend/.env")
    data = _post("https://api.mistral.ai/v1/chat/completions", {
        "model": settings.mistral_model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
        "temperature": 0.2,
    }, {"Authorization": f"Bearer {settings.mistral_api_key}"})
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise LLMError(f"unexpected Mistral response: {json.dumps(data)[:300]}")


PROVIDERS = {"gemini": _gemini, "mistral": _mistral}


def complete(prompt: str, system: str = "You are a helpful assistant.") -> str:
    provider = settings.llm_provider
    if provider not in PROVIDERS:
        raise LLMError(f"unknown LLM_PROVIDER '{provider}' (use: {list(PROVIDERS)})")
    return PROVIDERS[provider](prompt, system)


def complete_json(prompt: str, system: str) -> dict | list:
    """Ask for strict JSON, strip code fences, parse."""
    text = complete(prompt, system).strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())
