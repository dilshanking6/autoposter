"""Offline smoke test (network/API nahi chahiye). Auto-fix patch isi se verify hota hai. Chalane ke liye: python tests/smoke_test.py"""
import io
import json
import os
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
try:
    import edge_tts  # noqa
except ImportError:
    sys.modules["edge_tts"] = types.ModuleType("edge_tts")

import numpy as np
from PIL import Image

from pipeline import audio, content, library, media, run, tts_gemini as T, brain

TMP = pathlib.Path(tempfile.mkdtemp())
library.LIB = TMP / "lib"
library.IMG, library.MAT = library.LIB / "img", library.LIB / "materials"
library.IDX, library.CACHE = library.LIB / "index.json", library.LIB / "cache.json"
brain.STATE_PATH = TMP / "state.json"
run.write_index = lambda posts: None


def jpg():
    b = io.BytesIO()
    Image.new("RGB", (1300, 900), (90, 40, 160)).save(b, "JPEG")
    return b.getvalue()


class R:
    def __init__(self, j=None, content=b""):
        self._j, self.content, self.ok, self.status_code, self.text = j, content, True, 200, ""

    def json(self):
        return self._j

    def raise_for_status(self):
        pass


def fget(url, **kw):
    if "commons.wikimedia" in url:
        return R({"query": {"pages": {"1": {"index": 1, "title": "File:Alexander Fleming.jpg", "imageinfo": [
            {"mime": "image/jpeg", "thumburl": "http://x/a.jpg", "descriptionurl": "d", "extmetadata": {}}]}}}})
    return R(content=jpg())


media.requests.get = fget

# 1) normalize
L = lambda: {"speech": "यह एक परीक्षण वाक्य है जो बोला जाएगा आज", "caption": "Ye ek test line hai jo bola jayega aaj"}


def sc(t, ch, data, n=2, **kw):
    return {"chapter": ch, "type": t, "title": t, "lines": [L() for _ in range(n)], "data": data, **kw}


script = {"topic": "Penicillin", "caption": "cap", "hashtags": ["a"],
          "resource": {"title": "N", "sections": [{"heading": "A", "points": ["x"]}, {"heading": "B", "points": ["y"]}]},
          "scenes": [sc("hook", "Intro", {"big": "Hook?"}, emotion="shocked", image_query="Alexander Fleming", stickers=["🦠", "x"], chips=["1928!"])]
          + [sc("title", "Ch%d" % (i // 4), {}, emotion="calm", image_query="Alexander Fleming") for i in range(11)]
          + [sc("recap", "Recap", {"items": ["a", "b", "c"]})]}
d = json.loads(json.dumps(script))
content.normalize(d, "invention", {})
assert d["scenes"][0]["stickers"] == ["🦠"] and d["scenes"][0]["chips"] == ["1928!"]
print("normalize ok")

# 2) full dry make with fake Gemini TTS
def fake_call(model, voice, parts):
    out = [np.zeros(int(0.3 * T.SR_IN), np.float32)]
    for p in parts:
        for seg in re.split(r"(<short pause>|<long pause>)", p["text"]):
            if seg == "<short pause>":
                out.append(np.zeros(int(0.35 * T.SR_IN), np.float32))
            elif seg == "<long pause>":
                out.append(np.zeros(int(0.8 * T.SR_IN), np.float32))
            elif seg.strip():
                t = np.arange(int(0.05 * len(seg) * T.SR_IN)) / T.SR_IN
                out.append((0.3 * np.sin(2 * np.pi * 170 * t) * (0.7 + 0.3 * np.sin(2 * np.pi * 4 * t))).astype(np.float32))
    return np.concatenate(out + [np.zeros(int(0.4 * T.SR_IN), np.float32)])


T._call, T._models, T.pick_voices, T.time.sleep = fake_call, (lambda: ["m"]), (lambda tone, cfg: ["v"]), (lambda s: None)
os.environ.update({"GEMINI_API_KEY": "k", "DRY_RUN": "true"})
run.gather = lambda cat, state, rng: {"url": "https://example.com/x", "title": "x", "text": "", "topic_hint": "t"}
run.make_script = lambda cat, part, material, tone, recent=None: json.loads(json.dumps(d))
rendered = {}
run.render = lambda props, a, out: rendered.update(props=props)
run.pick_arm = lambda state, dim, opts, rng, **k: opts[0]
run.cmd_make()
pr = rendered["props"]
sc_ = pr["scenes"]
assert sc_[-1]["type"] == "cta" and all(s["stickers"] for s in sc_)
assert all(sc_[i]["end"] <= sc_[i + 1]["start"] + 0.01 for i in range(len(sc_) - 1))
assert pr["transition"] in ("slide", "zoom", "fade", "scroll")
print("props ok:", len(sc_), "scenes,", pr["durationSec"], "s")

# 3) strict voice: Gemini fail => error (voice badalni nahi chahiye)
T._call = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("quota"))
try:
    run.cmd_make()
    raise SystemExit("strict_voice should have raised")
except RuntimeError as e:
    assert "strict_voice" in str(e)
print("strict voice ok")

# 4) library reuse
dest = TMP / "x.jpg"
media.fetch_for_query("Alexander Fleming", dest)
n = []
media.requests.get = lambda url, **kw: (n.append(url), fget(url, **kw))[1]
media.fetch_for_query("alexander fleming", TMP / "y.jpg")
assert not n, "library reuse nahi hua"
print("library ok")
print("SMOKE OK")
