import re
import xml.etree.ElementTree as ET

import requests

from .llm import ask_json
from .styles import NICHES

SYSTEM = (
    "Tum ek top Indian Instagram Reels scriptwriter ho. Tum sirf valid JSON dete ho. "
    "Script Hindi me, Devanagari lipi me likho (English shabd bhi Devanagari me, jaise 'एआई', 'सैलरी'), "
    "taaki Hindi AI voice sahi bole. Sirf sach aur widely-known facts likho, jhooth ya bhramak daava nahi."
)


def fetch_trends():
    try:
        r = requests.get("https://trends.google.com/trending/rss?geo=IN", timeout=15,
                         headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        root = ET.fromstring(r.content)
        return [i.findtext("title") for i in root.iter("item") if i.findtext("title")][:15]
    except Exception as ex:
        print(f"[trends] skip: {ex}")
        return []


def _validate(d):
    lines = d.get("lines")
    assert isinstance(lines, list) and 5 <= len(lines) <= 7, "lines 5-7 honi chahiye"
    total = 0
    for l in lines:
        assert isinstance(l.get("text"), str) and l["text"].strip(), "empty line"
        assert re.search(r"[\u0900-\u097F]", l["text"]), "Devanagari nahi hai"
        total += len(l["text"].split())
    assert 28 <= total <= 62, f"total words {total} range se bahar"
    assert isinstance(d.get("caption"), str) and d["caption"].strip(), "caption missing"
    assert d.get("topic"), "topic missing"


def make_script(niche, tone, recent_topics, trends):
    n = NICHES[niche]
    prompt = f"""
Niche: {n['desc']}
Tone: {tone}  (serious = gehra/suspense, energetic = tez/josh, storytelling = hook -> kahani -> twist)
Video length: 14-20 second. Total 38-50 shabd, 5 se 6 lines.

Aaj ke India trending topics (sirf inspiration, tabhi use karo jab niche se natural match ho, warna ignore):
{', '.join(trends) if trends else 'koi data nahi'}

In topics ko REPEAT mat karna: {', '.join(recent_topics[-25:]) if recent_topics else 'koi nahi'}

Structure:
- Line 1 = HOOK (max 9 shabd, scroll rokne wala, sawal ya shocking sach)
- Beech ki lines = ek-ek punchy fact/point (har line chhoti)
- Last line = CTA (jaise 'ऐसे और फैक्ट्स के लिए फॉलो करें') ya open-loop

Sirf is JSON format me jawab do:
{{
 "topic": "short topic name (Hinglish)",
 "lines": [
   {{"text": "Devanagari line", "emoji": "ek relevant emoji", "emphasis": ["line me maujood 1 ya 2 important shabd, exactly waise hi"],
     "stat": null}}
 ],
 "caption": "Instagram caption, 1-2 line Hindi/Hinglish, curiosity wali",
 "hashtags": ["#tag1", "#tag2", "... 8 se 10 tags"]
}}
"stat" sirf tab bharo jab line me koi pakka sach number ho: {{"value": "72%", "label": "chhota label"}}, warna null.
"""
    d = ask_json(SYSTEM, prompt, _validate)
    for l in d["lines"]:
        l["text"] = " ".join(l["text"].split())
        l["emoji"] = (l.get("emoji") or "✨")[:4]
        words = l["text"].split()
        l["emphasis"] = [w for w in (l.get("emphasis") or []) if any(w in x or x in w for x in words)][:2]
        st = l.get("stat")
        l["stat"] = st if isinstance(st, dict) and st.get("value") and st.get("label") else None
    d["hashtags"] = [("#" + h.lstrip("#")).replace(" ", "") for h in (d.get("hashtags") or [])][:10]
    return d
