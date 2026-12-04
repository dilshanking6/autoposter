"""Multi-provider LLM: Groq / Gemini / OpenRouter. Models khud dhundhta hai (retire hone par bhi chalega)."""
import json
import os
import random
import re
import time

import requests


class HttpError(RuntimeError):
    pass


def _extract_json(text):
    if not text or not str(text).strip():
        raise ValueError("Khaali response aaya")
    text = re.sub(r"^```(?:json)?|```$", "", str(text).strip(), flags=re.M).strip()
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e == -1:
        raise ValueError("Response me JSON nahi mila (shayad beech me kat gaya)")
    return json.loads(text[s:e + 1], strict=False)


def _size_b(model_id):
    m = re.findall(r"(\d+(?:\.\d+)?)b", model_id.lower())
    return max((float(x) for x in m), default=0.0)


# ---------------- model discovery ----------------
def _gemini_models():
    if os.getenv("GEMINI_MODEL"):
        return [os.environ["GEMINI_MODEL"]]
    names = []
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         params={"key": os.environ["GEMINI_API_KEY"], "pageSize": 200}, timeout=30)
        r.raise_for_status()
        names = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception as ex:
        print("[llm] gemini model list fail:", str(ex)[:150])
    bad = re.compile(r"image|tts|embed|live|audio|robotics|computer|aqa|imagen|veo|nano|banana|gemma|learnlm|research|custom")
    cand = [n for n in names if n.startswith("gemini-") and "flash" in n and not bad.search(n)]

    def score(n):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (float(v.group(1)) if v else 0, "lite" not in n, "preview" not in n and "exp" not in n)

    cand.sort(key=score, reverse=True)
    return cand[:3] or ["gemini-3.5-flash", "gemini-3.5-flash-lite"]


def _groq_models():
    if os.getenv("GROQ_MODEL"):
        return [os.environ["GROQ_MODEL"]]
    ids = []
    try:
        r = requests.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"}, timeout=30)
        r.raise_for_status()
        ids = [m["id"] for m in r.json().get("data", []) if m.get("active", True)]
    except Exception as ex:
        print("[llm] groq model list fail:", str(ex)[:150])
    bad = re.compile(r"whisper|guard|tts|orpheus|embed|safeguard|compound|allam|prompt|moderation")
    ids = [i for i in ids if not bad.search(i)]
    pref = [m for m in ("openai/gpt-oss-120b", "openai/gpt-oss-20b") if m in ids]
    rest = sorted([i for i in ids if i not in pref], key=_size_b, reverse=True)
    return (pref + rest)[:3] or ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]


def _openrouter_models():
    if os.getenv("OPENROUTER_MODEL"):
        return [os.environ["OPENROUTER_MODEL"]]
    out = []
    try:
        r = requests.get("https://openrouter.ai/api/v1/models", timeout=30)
        r.raise_for_status()
        bad = re.compile(r"vision|image|audio|embed|guard|moderation|lyria|vl\b|-vl-|ocr|safety")
        for m in r.json().get("data", []):
            pr = m.get("pricing", {})
            if str(pr.get("prompt")) in ("0", "0.0") and str(pr.get("completion")) in ("0", "0.0") \
                    and (m.get("context_length") or 0) >= 32000 and not bad.search(m["id"]) and "router" not in m["id"]:
                out.append(m["id"])
    except Exception as ex:
        print("[llm] openrouter model list fail:", str(ex)[:150])
    out.sort(key=lambda i: (_size_b(i), ":free" in i), reverse=True)
    return out[:3] or ["openai/gpt-oss-120b:free", "openai/gpt-oss-20b:free"]


# ---------------- calls ----------------
def _openai_compat(url, key, model, system, prompt, max_tokens, json_mode=True, extra=None):
    body = {"model": model, "temperature": 0.8, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if extra:
        body.update(extra)
    r = requests.post(url, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=240)
    if not r.ok:
        raise HttpError(f"{r.status_code} {r.text[:250]}")
    msg = r.json()["choices"][0]["message"]
    return msg.get("content") or ""


def _call_groq(model, system, prompt, max_tokens):
    extra = {"reasoning_effort": "low"} if "gpt-oss" in model else None
    return _openai_compat("https://api.groq.com/openai/v1/chat/completions", os.environ["GROQ_API_KEY"],
                          model, system, prompt, min(max_tokens, 8000), True, extra)


def _call_openrouter(model, system, prompt, max_tokens):
    return _openai_compat("https://openrouter.ai/api/v1/chat/completions", os.environ["OPENROUTER_API_KEY"],
                          model, system, prompt, max_tokens, False)


def _call_gemini(model, system, prompt, max_tokens):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json", "maxOutputTokens": max(max_tokens, 16000)}}
    r = requests.post(url, json=body, params={"key": os.environ["GEMINI_API_KEY"]}, timeout=240)
    if not r.ok:
        raise HttpError(f"{r.status_code} {r.text[:250]}")
    parts = r.json()["candidates"][0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts)


def _providers():
    p = []
    if os.getenv("GROQ_API_KEY"):
        p.append(("groq", _groq_models, _call_groq))
    if os.getenv("GEMINI_API_KEY"):
        p.append(("gemini", _gemini_models, _call_gemini))
    if os.getenv("OPENROUTER_API_KEY"):
        p.append(("openrouter", _openrouter_models, _call_openrouter))
    random.shuffle(p)
    return p


def ask_json(system, prompt, validate=None, max_tokens=8000):
    providers = _providers()
    if not providers:
        raise RuntimeError("Koi LLM API key nahi mili (GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY)")
    errors = []
    for name, models_fn, call in providers:
        try:
            models = models_fn()
        except Exception as ex:
            errors.append(f"{name}: models list fail {str(ex)[:100]}")
            continue
        print(f"[llm] {name} models: {models}")
        for model in models:
            feedback = ""
            for attempt in range(2):
                try:
                    data = _extract_json(call(model, system, prompt + feedback, max_tokens))
                    if validate:
                        validate(data)
                    print(f"[llm] {name}/{model} OK")
                    return data
                except HttpError as ex:  # model/quota problem -> agla model
                    errors.append(f"{name}/{model}: {str(ex)[:160]}")
                    print(f"[llm] {name}/{model} http fail: {str(ex)[:160]}")
                    time.sleep(2)
                    break
                except Exception as ex:  # output galat -> galti batake dobara maango
                    errors.append(f"{name}/{model}#{attempt}: {str(ex)[:160]}")
                    print(f"[llm] {name}/{model} output fail: {str(ex)[:160]}")
                    feedback = f"\n\nPICHLI BAAR YE GALTI HUI THI: {str(ex)[:250]}. Isse theek karke poora JSON dobara do."
    raise RuntimeError("Saare LLM providers fail: " + " | ".join(errors))
