"""Gemini TTS (Google) - emotion ke saath Hindi voice. Free quota kam hoti hai => script ko ~4 chunks me bhejte hain,
line-timing silence detection se nikalte hain. Fail ho to audio.py edge-tts par fallback karta hai."""
import base64
import io
import os
import re
import subprocess
import time
import wave

import numpy as np
import requests

BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
PREBUILT_MALE = {"serious": "Charon", "energetic": "Puck", "storytelling": "Algieba"}
SR_IN = 24000
SR = 48000


class TtsHttpError(RuntimeError):
    def __init__(self, code, msg):
        super().__init__(f"{code} {msg}")
        self.code = code


def _hdr():
    return {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"}


def _models():
    if os.getenv("GEMINI_TTS_MODEL"):
        return [os.environ["GEMINI_TTS_MODEL"]]
    found = []
    try:
        r = requests.get(f"{BASE}/models", headers=_hdr(), params={"pageSize": 200}, timeout=30)
        r.raise_for_status()
        found = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
                 if "tts" in m["name"] and "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception as ex:
        print("[tts] model list fail:", str(ex)[:120])

    def score(n):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (float(v.group(1)) if v else 0, "lite" not in n, "preview" not in n)

    found.sort(key=score, reverse=True)
    out = [n for n in found if "preview" not in n][:3]
    return out + [m for m in DEFAULT_MODELS if m not in out]


def pick_voices(tone, cfg):
    """List of voice ids to try (best first)."""
    pref = os.getenv("GEMINI_VOICE") or cfg.get("gemini_voice", "auto")
    if pref and pref != "auto":
        return [pref, PREBUILT_MALE[tone]]
    out = []
    try:
        r = requests.get(f"{BASE}/voices", headers=_hdr(), timeout=30,
                         params=[("language_code", "hi-IN"), ("gender", "male"), ("type", "prebuilt"), ("page_size", 40)])
        r.raise_for_status()
        voices = r.json().get("voices", [])
        kw = {"serious": r"narrat|deep|authorit|calm|news|serious", "energetic": r"energ|upbeat|enthus|lively|young|conversation",
              "storytelling": r"story|narrat|warm|audiobook|friendly"}[tone]

        def sc(v):
            txt = " ".join(str(v.get(k, "")) for k in ("description", "persona", "displayName", "display_name", "contexts")).lower()
            return len(re.findall(kw, txt))

        voices.sort(key=sc, reverse=True)
        out = [v.get("id") or v.get("name") for v in voices[:2] if (v.get("id") or v.get("name"))]
        print("[tts] hi-IN voices:", out)
    except Exception as ex:
        print("[tts] voice list skip:", str(ex)[:120])
    return out + [PREBUILT_MALE[tone]]


def _to_pcm(data, mime):
    if data[:4] == b"RIFF":
        with wave.open(io.BytesIO(data)) as w:
            sr, ch = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if ch > 1:
            x = x.reshape(-1, ch).mean(axis=1)
    else:  # headerless L16 24kHz
        sr = 24000
        x = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768
    if sr != SR_IN:
        n = int(len(x) * SR_IN / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


def _call(model, voice, parts):
    body = {
        "contents": [{"role": "user", "parts": [
            ({"text": p["text"], "speech_metadata": {"style": p["style"]}} if p.get("style") else {"text": p["text"]}) for p in parts]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}},
    }
    r = requests.post(f"{BASE}/models/{model}:generateContent", headers=_hdr(), json=body, timeout=300)
    if not r.ok:
        raise TtsHttpError(r.status_code, r.text[:300])
    cands = r.json().get("candidates") or []
    for p in (cands[0].get("content", {}).get("parts", []) if cands else []):
        inl = p.get("inlineData") or p.get("inline_data")
        if inl and inl.get("data"):
            return _to_pcm(base64.b64decode(inl["data"]), inl.get("mimeType", ""))
    raise RuntimeError("Gemini TTS: audio nahi aaya " + str(r.json())[:200])


def synth_chunk(parts, models, voices):
    """parts: [{'text','style'}]. Multi-part na chale to merged single part try karta hai."""
    merged = [{"text": " <long pause> ".join(p["text"] for p in parts), "style": parts[0].get("style")}]
    last = None
    for model in models:
        for voice in voices:
            for variant in (parts, merged) if len(parts) > 1 else (parts,):
                for attempt in range(3):
                    try:
                        return _call(model, voice, variant)
                    except TtsHttpError as ex:
                        last = ex
                        print(f"[tts] {model}/{voice} {str(ex)[:140]}")
                        if ex.code == 429 or ex.code >= 500:
                            time.sleep(20 * (attempt + 1))
                            continue
                        break  # 400/404: variant/voice/model badlo
    raise RuntimeError(f"Gemini TTS fail: {last}")


# ---------- timing ----------
def _env(x):
    f = int(0.01 * SR_IN)
    n = len(x) // f
    return np.sqrt(np.mean(x[:n * f].reshape(n, f) ** 2, axis=1)) if n else np.zeros(1)


def trim(x):
    e = _env(x)
    thr = max(0.004, 0.03 * np.percentile(e, 95))
    idx = np.where(e > thr)[0]
    if len(idx) == 0:
        return x
    a, b = max(0, idx[0] - 2), min(len(e), idx[-1] + 4)
    return x[a * int(0.01 * SR_IN): b * int(0.01 * SR_IN)]


def silences(x, min_len=0.14):
    e = _env(x)
    thr = max(0.004, 0.03 * np.percentile(e, 95))
    q, segs, i = e < thr, [], 0
    while i < len(e):
        if q[i]:
            j = i
            while j < len(e) and q[j]:
                j += 1
            if (j - i) * 0.01 >= min_len:
                segs.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return segs


def line_spans(texts, ends_scene, dur, segs):
    """Har line (start,end) seconds chunk ke andar. Predicted boundary + sabse lambi nearby silence se snap."""
    n = len(texts)
    if n == 1:
        return [(0.0, dur)]
    w = [len(t) + (14 if ends_scene[i] else 7) for i, t in enumerate(texts)]
    cum, tot, pred = 0, sum(w), []
    for i in range(n - 1):
        cum += w[i]
        pred.append(dur * cum / tot)
    win = max(1.0, dur * 0.08)
    bounds, prev_end = [], 0.0
    for b in pred:
        best, bs = None, -1e9
        for s, e in segs:
            mid = (s + e) / 2
            if abs(mid - b) <= win and s >= prev_end:
                sc = (e - s) - 0.35 * abs(mid - b)
                if sc > bs:
                    best, bs = (s, e), sc
        if best is None:
            best = (max(prev_end, b - 0.04), b + 0.04)
        bounds.append(best)
        prev_end = best[1]
    spans, start = [], 0.0
    for s, e in bounds:
        spans.append((start, max(start + 0.2, s)))
        start = e
    spans.append((start, dur))
    return spans


def chunk_scenes(scenes, n):
    tot = sum(sum(len(l) for l in s["lines"]) for s in scenes)
    target, out, cur, acc = tot / max(1, n), [], [], 0
    for i, s in enumerate(scenes):
        cur.append(s)
        acc += sum(len(l) for l in s["lines"])
        if acc >= target and len(out) < n - 1 and i < len(scenes) - 1:
            out.append(cur)
            cur, acc = [], 0
    if cur:
        out.append(cur)
    return out


def _write48(path, x24):
    n = int(len(x24) * SR / SR_IN)
    x = np.interp(np.linspace(0, len(x24) - 1, n), np.arange(len(x24)), x24)
    data = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def build_voice_gemini(scenes_meta, n_lines, tone, cfg, workdir, max_sec):
    """scenes_meta: [{'idx':[global line idx], 'lines':[speech], 'emotion': str}]. Returns (raw48k_wav, spans[n_lines], total)."""
    models, voices = _models(), pick_voices(tone, cfg)
    print(f"[tts] gemini models={models} voices={voices}")
    chunks = chunk_scenes(scenes_meta, int(cfg.get("tts_chunks", 4)))
    base = "natural expressive Hindi storyteller, clear and engaging"
    audio_parts, spans = [], [None] * n_lines
    cursor, lead, gap = 0.3, 0.3, 0.35
    master = []
    for ci, ch in enumerate(chunks):
        parts = []
        for s in ch:
            txt = " <short pause> ".join(s["lines"])
            parts.append({"text": txt, "style": f"{s.get('emotion') or tone}; {base}"})
        for p in parts[:-1]:
            p["text"] += " <long pause>"
        pcm = trim(synth_chunk(parts, models, voices))
        dur = len(pcm) / SR_IN
        texts, ends, gidx = [], [], []
        for s in ch:
            for k, (t, gi) in enumerate(zip(s["lines"], s["idx"])):
                texts.append(t)
                ends.append(k == len(s["lines"]) - 1)
                gidx.append(gi)
        sp = line_spans(texts, ends, dur, silences(pcm))
        for gi, (a, b) in zip(gidx, sp):
            spans[gi] = (cursor + a, cursor + b)
        master.append((cursor, pcm))
        print(f"[tts] chunk {ci + 1}/{len(chunks)}: {dur:.1f}s, {len(texts)} lines")
        cursor += dur + gap
        time.sleep(4)  # RPM se bachne ke liye
    total = cursor - gap + 0.9
    buf = np.zeros(int(total * SR_IN) + SR_IN, dtype=np.float32)
    for start, pcm in master:
        i = int(start * SR_IN)
        buf[i:i + len(pcm)] += pcm
    buf = buf[:int(total * SR_IN)]
    raw = workdir / "voice_raw.wav"
    _write48(raw, buf)
    factor = 1.0
    if total > max_sec:  # chhota speed-up (pitch same)
        factor = min(1.15, total / max_sec)
        fast = workdir / "voice_fast.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"atempo={factor:.4f}", str(fast)], check=True)
        raw = fast
        spans = [(a / factor, b / factor) for a, b in spans]
        total /= factor
        print(f"[tts] speed-up x{factor:.2f} => {total:.1f}s")
    return raw, spans, total
