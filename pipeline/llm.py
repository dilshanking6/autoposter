"""Multi-provider LLM with automatic switching: Groq / Gemini / OpenRouter (jo keys available ho)."""
import json
import os
import re
import time

import requests


def _extract_json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e == -1:
        raise ValueError("Response me JSON nahi mila")
    return json.loads(text[s:e + 1], strict=False)


def _openai_compat(url, key, model, system, prompt, max_tokens, json_mode=True):
    body = {"model": model, "temperature": 0.8, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = requests.post(url, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=180)
    if not r.ok:
        raise RuntimeError(f"{r.status_code} ({model}) {r.text[:300]}")
    return r.json()["choices"][0]["message"]["content"]


def _gemini(system, prompt, max_tokens):
    model = "gemini-3.5-flash-lite"
    base = "https://generativelanguage.googleapis.com"
    url = base + "/v1beta/models/" + model + ":generateContent"
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json", "maxOutputTokens": min(max_tokens, 8192)}}
    r = requests.post(url, json=body, params={"key": os.environ["GEMINI_API_KEY"]}, timeout=180)
    if not r.ok:
        raise RuntimeError(f"{r.status_code} ({model}) {r.text[:300]}")
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _providers():
    p = []
    if os.getenv("GEMINI_API_KEY"):
        p.append(("gemini", _gemini))
    if os.getenv("OPENROUTER_API_KEY"):
        or_url = "https://openrouter.ai" + "/api/v1/chat/completions"
        p.append(("openrouter", lambda s, u, m: _openai_compat(
            or_url, os.environ["OPENROUTER_API_KEY"],
            "openrouter/free", s, u, m, json_mode=False)))
    if os.getenv("GROQ_API_KEY"):
        gq_url = "https://api.groq.com" + "/openai/v1/chat/completions"
        p.append(("groq", lambda s, u, m: _openai_compat(
            gq_url, os.environ["GROQ_API_KEY"],
            "llama-3.1-8b-instant", s, u, min(m, 8000))))
    return p


def ask_json(system, prompt, validate=None, max_tokens=8000):
    providers = _providers()
    if not providers:
        raise RuntimeError("Koi LLM API key nahi mili (GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY)")
    errors = []
    for name, fn in providers:
        for attempt in range(2):
            try:
                data = _extract_json(fn(system, prompt, max_tokens))
                if validate:
                    validate(data)
                print(f"[llm] {name} OK")
                return data
            except Exception as ex:
                errors.append(f"{name}#{attempt}: {str(ex)[:200]}")
                print(f"[llm] {name} fail: {str(ex)[:200]}")
                time.sleep(3)
    raise RuntimeError("Saare LLM providers fail: " + " | ".join(errors))
