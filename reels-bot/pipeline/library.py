"""Ek jagah (git me) saari images / materials / search-results save: dobara wahi type aaye to wahi se uthao => API rate-limit kam."""
import hashlib
import json
import re
import shutil
import time
from pathlib import Path

from PIL import Image

from .config import ROOT

LIB = ROOT / "assets" / "library"
IMG, MAT = LIB / "img", LIB / "materials"
IDX, CACHE = LIB / "index.json", LIB / "cache.json"
MAX_IMAGES, MAX_MATERIALS, MAX_CACHE = 1500, 600, 60


def _h(key):
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:14]


def _tok(q):
    return set(re.findall(r"[a-z0-9]{3,}", q.lower()))


def _rd(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def _wr(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


# ---------------- images ----------------
def find_image(key, dest):
    """key = search query ya 'url:...'. Mil jaye to dest me copy karke credit return karta hai."""
    idx = _rd(IDX, {"images": []})
    best, score = None, 0.0
    t = _tok(key)
    for e in idx["images"]:
        if not (IMG / e["file"]).exists():
            continue
        if e["key"] == key:
            best, score = e, 9
            break
        if not key.startswith("url:") and not e["key"].startswith("url:") and len(t) >= 2:
            et = set(e.get("tokens", []))
            j = len(t & et) / max(1, len(t | et))
            if j >= 0.67 and j > score:
                best, score = e, j
    if not best:
        return None
    best["uses"] = best.get("uses", 0) + 1
    best["last"] = time.strftime("%Y-%m-%d")
    _wr(IDX, idx)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(IMG / best["file"], dest)
    print(f"[library] image reuse: '{key[:50]}'")
    return best.get("credit") or {"source": "library"}


def add_image(key, src, credit, category=None):
    try:
        idx = _rd(IDX, {"images": []})
        if any(e["key"] == key for e in idx["images"]):
            return
        IMG.mkdir(parents=True, exist_ok=True)
        name = f"{_h(key)}.jpg"
        im = Image.open(src).convert("RGB")
        im.thumbnail((1080, 1080))
        im.save(IMG / name, "JPEG", quality=80)
        idx["images"].append({"key": key, "tokens": sorted(_tok(key)), "file": name, "credit": credit or {}, "category": category,
                              "uses": 1, "last": time.strftime("%Y-%m-%d")})
        if len(idx["images"]) > MAX_IMAGES:  # sabse kam use + purani hatao
            idx["images"].sort(key=lambda e: (e.get("uses", 0), e.get("last", "")))
            for e in idx["images"][:len(idx["images"]) - MAX_IMAGES]:
                (IMG / e["file"]).unlink(missing_ok=True)
            idx["images"] = idx["images"][len(idx["images"]) - MAX_IMAGES:]
        _wr(IDX, idx)
    except Exception as ex:
        print("[library] add_image skip:", str(ex)[:100])


# ---------------- materials (README / article text etc.) ----------------
def mat_get(key):
    return _rd(MAT / f"{_h(key)}.json", None)


def mat_put(key, obj):
    _wr(MAT / f"{_h(key)}.json", obj)
    files = sorted(MAT.glob("*.json"), key=lambda p: p.stat().st_mtime)
    for p in files[:max(0, len(files) - MAX_MATERIALS)]:
        p.unlink(missing_ok=True)


# ---------------- cached API results (TTL) ----------------
def cached(key, ttl_s, fn):
    c = _rd(CACHE, {})
    e = c.get(key)
    if e and time.time() - e["ts"] < ttl_s:
        print(f"[library] cache hit: {key[:60]}")
        return e["v"]
    v = fn()
    c[key] = {"ts": time.time(), "v": v}
    if len(c) > MAX_CACHE:
        for k in sorted(c, key=lambda k: c[k]["ts"])[:len(c) - MAX_CACHE]:
            del c[k]
    _wr(CACHE, c)
    return v
