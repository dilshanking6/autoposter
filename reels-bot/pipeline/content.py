import json
import re

from .config import ROOT

from .llm import ask_json
from .sources import (github_material, hn_material, devto_material, wiki_material)
from .styles import CATS

SYSTEM = (
    "Tum ek top Indian educational Reels scriptwriter aur fact-checker ho. Tum sirf valid JSON dete ho. "
    "Jhooth, andaza ya bhramak daava kabhi nahi likhte."
)

TYPES = {"hook", "title", "bullets", "formula", "compare", "steps", "stat", "bars", "callout", "code", "repo", "phone", "timeline", "recap"}
DEVA = re.compile(r"[\u0900-\u097F]")


# ---------- topic + material ----------
def gather(cat, state, rng):
    c = CATS[cat]
    used = set(state.get("used", []))
    recent = [p["topic"] for p in state["posts"][-40:] if p.get("category") == cat]
    src = c["src"]
    m = None
    ex = extra_sources()
    if src == "github":
        qs = list(c["gh_queries"])
        if cat == "github_repo":
            qs += [f"topic:{t} stars:>60" for t in ex.get("gh_topics", [])[:30]]
        m = github_material(qs, used, rng)
    elif src in ("hn_show", "hn_ai"):
        m = hn_material(src, used, rng)
    elif src == "devto":
        m = devto_material(list(c["tags"]) + ex.get("devto_tags", [])[:30], used, rng)
    elif src == "wiki":
        d = take_backlog_topic(cat, recent) or ask_json(SYSTEM, f"""Category: {c['desc']}
Aisa ek topic chuno jiska English Wikipedia page ho (exact title). In topics repeat mat karna: {', '.join(recent) or 'koi nahi'}.
JSON: {{"topic": "short Hinglish topic", "wiki_title": "Exact Wikipedia Title"}}""", max_tokens=300)
        m = wiki_material(d["wiki_title"])
        if m:
            m["topic_hint"] = d["topic"]
    else:  # none (exam)
        d = take_backlog_topic(cat, recent) or ask_json(SYSTEM, f"""Category: {c['desc']}
Ek specific, exam-relevant topic chuno (class + subject + chapter + concept). Repeat mat karna: {', '.join(recent) or 'koi nahi'}.
JSON: {{"topic": "Class ? Subject - Concept"}}""", max_tokens=300)
        m = {"url": "", "title": d["topic"], "text": "", "facts": "", "topic_hint": d["topic"]}
    if not m:
        raise RuntimeError(f"{cat}: material nahi mila (source down ya sab repeat). Baad me phir try hoga.")
    return m



# ---------- self-learning data (bot khud update karta hai: data/*.json) ----------
def _jload(name, default):
    try:
        return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
    except Exception:
        return default


def playbook_block():
    pb = _jload("playbook.json", {})
    rules, avoid = pb.get("rules", [])[:10], pb.get("avoid", [])[:6]
    if not rules and not avoid:
        return ""
    t = "PLAYBOOK (mere pichle reels ke asli data se seekha, isko follow karo):\n"
    t += "".join(f"- DO: {r}\n" for r in rules) + "".join(f"- AVOID: {a}\n" for a in avoid)
    return t


def extra_sources():
    return _jload("sources.json", {"devto_tags": [], "gh_topics": []})


def take_backlog_topic(cat, recent):
    """data/topics.json se ek taiyar topic (LLM call bachta hai). Used topic backlog se hat jata hai."""
    tp = _jload("topics.json", {})
    items = tp.get(cat, [])
    for i, it in enumerate(items):
        if it.get("topic") and it["topic"] not in recent:
            items.pop(i)
            tp[cat] = items
            (ROOT / "data" / "topics.json").write_text(json.dumps(tp, ensure_ascii=False, indent=1), encoding="utf-8")
            return it
    return None


def ideate(cat, part, material, tone, recent):
    """5 alag angles sochkar sabse zyada curiosity wala chuno (boring video se bachne ke liye)."""
    src = (material.get("text") or "")[:2500] or material.get("topic_hint", "")
    try:
        r = ask_json(SYSTEM, f"""Category: {CATS[cat]['desc']}. Tone: {tone}.
Topic/material:
\"\"\"{src}\"\"\"
Is topic par 5 ALAG video angles sochho jo scroll rokein. Har angle me: "hook" (pehli line, max 12 shabd), "angle" (kahani ka rasta, 1 line), "twist" (beech ka surprise, 1 line), "curiosity" (1-10, kitna majboor kare dekhne ko).
Repeat mat karo: {', '.join(recent[-15:]) or 'koi nahi'}
JSON: {{"angles":[{{"hook":"","angle":"","twist":"","curiosity":8}}]}}""", max_tokens=1500)
        angles = sorted([a for a in r.get("angles", []) if a.get("hook")], key=lambda a: -float(a.get("curiosity", 0)))
        return angles[0] if angles else None
    except Exception as ex:
        print("[ideate] skip:", str(ex)[:150])
        return None


# ---------- validation / cleaning ----------
def _latex(s):
    # JSON me "\frac" -> formfeed jaisi galtiyan thik karo
    return (s.replace("\x0c", "\\f").replace("\x08", "\\b").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")
            .replace("\x07", "\\a").replace("\x0b", "\\v"))


def _s(x, n=120):
    return " ".join(str(x or "").split())[:n]


def _clean_data(t, d, scene):
    d = d if isinstance(d, dict) else {}
    if t in ("hook", "title"):
        return {"big": _s(d.get("big") or scene.get("title"), 90), "sub": _s(d.get("sub"), 90)}
    if t == "bullets":
        it = [{"icon": _s(i.get("icon") or "✨", 4), "head": _s(i.get("head"), 50), "sub": _s(i.get("sub"), 70)}
              for i in d.get("items", []) if isinstance(i, dict) and i.get("head")][:4]
        return {"items": it} if len(it) >= 2 else None
    if t == "formula":
        fs = [{"label": _s(f.get("label"), 34), "latex": _latex(str(f.get("latex", ""))), "note": _s(f.get("note"), 60), "tone": f.get("tone", "blue")}
              for f in d.get("formulas", []) if isinstance(f, dict) and f.get("latex")][:2]
        return {"formulas": fs} if fs else None
    if t == "compare":
        def side(x):
            x = x if isinstance(x, dict) else {}
            pts = [_s(p, 60) for p in x.get("points", []) if p][:3]
            return {"head": _s(x.get("head"), 28), "points": pts} if x.get("head") and pts else None
        l, r = side(d.get("left")), side(d.get("right"))
        return {"left": l, "right": r} if l and r else None
    if t == "steps":
        it = [_s(i, 60) for i in d.get("items", []) if i][:5]
        return {"items": it} if len(it) >= 3 else None
    if t == "stat":
        return {"value": _s(d.get("value"), 14), "label": _s(d.get("label"), 50), "sub": _s(d.get("sub"), 70)} if d.get("value") else None
    if t == "bars":
        it = []
        for i in d.get("items", []):
            try:
                it.append({"label": _s(i["label"], 22), "value": float(i["value"])})
            except Exception:
                pass
        return {"items": it[:5], "unit": _s(d.get("unit"), 4)} if len(it) >= 2 else None
    if t == "callout":
        k = d.get("kind", "tip")
        return {"kind": k if k in ("trap", "tip", "remember") else "tip", "text": _s(d.get("text") or scene.get("title"), 110)}
    if t == "code":
        ln = [str(x)[:44] for x in d.get("lines", []) if str(x).strip()][:8]
        return {"lang": _s(d.get("lang") or "terminal", 12), "lines": ln} if len(ln) >= 2 else None
    if t == "repo":
        return {}  # real data baad me inject hota hai
    if t == "phone":
        ms = [{"label": _s(m.get("label"), 14), "value": _s(m.get("value"), 8), "pct": float(m.get("pct", 60))}
              for m in d.get("metrics", []) if isinstance(m, dict)][:4]
        rows = [{"title": _s(r.get("title"), 22), "sub": _s(r.get("sub"), 26), "tag": _s(r.get("tag"), 8)}
                for r in d.get("rows", []) if isinstance(r, dict) and r.get("title")][:4]
        return {"screen_title": _s(d.get("screen_title") or scene.get("title"), 22), "metrics": ms, "rows": rows} if ms or rows else None
    if t == "timeline":
        it = [{"year": _s(i.get("year"), 12), "text": _s(i.get("text"), 70)} for i in d.get("items", []) if isinstance(i, dict) and i.get("text")][:5]
        return {"items": it} if len(it) >= 3 else None
    if t == "recap":
        it = [_s(i, 60) for i in d.get("items", []) if i][:5]
        return {"items": it} if len(it) >= 3 else None
    return None


def normalize(d, cat, material):
    scenes = d.get("scenes")
    n = len(scenes) if isinstance(scenes, list) else 0
    assert 12 <= n <= 22, f"abhi {n} scenes aaye; 14 se 18 scenes chahiye (har scene me 1-3 lines)"
    out, words, last_chapter = [], 0, "Intro"
    for i, s in enumerate(scenes):
        assert isinstance(s, dict), "scene dict nahi"
        t = s.get("type") if s.get("type") in TYPES else "title"
        if i == 0:
            t = "hook"
        if t == "repo" and not material.get("repo"):
            t = "title"
        data = _clean_data(t, s.get("data"), s)
        if data is None:
            t, data = "title", _clean_data("title", {}, s)
        lines = []
        for l in s.get("lines", [])[:3]:
            sp, cp = _s(l.get("speech"), 160), _s(l.get("caption"), 160)
            if sp and cp and DEVA.search(sp):
                lines.append({"speech": sp, "caption": cp})
                words += len(sp.split())
        assert lines, f"scene {i}: lines nahi"
        ch = _s(s.get("chapter"), 12) or last_chapter
        last_chapter = ch
        stk = [str(x).strip()[:4] for x in (s.get("stickers") or []) if isinstance(x, str) and x.strip()
               and not any(c.isalnum() for c in x)][:4]
        chips = [_s(x, 26) for x in (s.get("chips") or []) if x][:3]
        out.append({"type": t, "chapter": ch, "title": _s(s.get("title"), 60), "lines": lines, "data": data,
                    "emotion": _s(s.get("emotion"), 70), "image_query": _s(s.get("image_query"), 80),
                    "stickers": stk, "chips": chips})
    assert 190 <= words <= 400, f"abhi {words} Hindi shabd aaye; total 250-320 shabd chahiye"
    assert sum(1 for s in out if s["type"] == "recap") >= 1, "recap scene chahiye"
    assert len({s["chapter"] for s in out}) <= 6, "chapters 6 se zyada"
    r = d.get("resource") or {}
    secs = [{"heading": _s(x.get("heading"), 60), "points": [_s(p, 260) for p in x.get("points", []) if p][:10]}
            for x in r.get("sections", []) if isinstance(x, dict) and x.get("points")][:8]
    assert len(secs) >= 2, "resource sections chahiye"
    d["scenes"], d["resource"] = out, {"title": _s(r.get("title") or d.get("topic"), 90), "sections": secs}
    d["topic"] = _s(d.get("topic"), 80)
    assert d["topic"] and d.get("caption"), "topic/caption missing"
    if material.get("repo"):
        for s in out:
            if s["type"] == "repo":
                s["data"] = dict(material["repo"])
    d["hashtags"] = [("#" + h.lstrip("#")).replace(" ", "") for h in (d.get("hashtags") or [])][:10]


PROMPT = """
Category: {desc}
Series: "{series}" — ye PART {part} hai. Tone: {tone}.

{material_block}

Tum ek viral Indian storyteller ho. 90-130 second ki Hindi voice wali video ka script JSON me do.
{angle_block}
{playbook_block}
RETENTION RULES: pehle 3 second me hook + ek "open loop" (adhoori baat jo aage khulegi). Har 10-12 second me ek pattern-interrupt (naya sawal, surprise fact, "lekin ruko...", twist). End tak payoff do (jo wada kiya wo pura karo). Bhashan nahi, dost se baat-cheet jaisa tone, chhote vaakya, repetition nahi.
STYLE: hook -> kahani/problem -> twist ("wow" moment) -> kaise kaam karta hai (simple example/analogy) -> asar/seekh -> recap.
Boring technical minutiae (chhote units, strain/version naam, ginti ke numbers) MAT daalo. Insaani kahani, "kyun", surprise aur simple examples daalo.

Rules:
- "scenes": 14 se 18 scenes. Har scene me 1-3 "lines". Har line 5-12 shabd. Total Hindi speech 250-320 shabd.
- Har line me "speech" = Devanagari me (English shabd bhi Devanagari me, jaise 'एआई', 'रेपो'), aur "caption" = wahi baat Roman Hinglish me (chhota, casual).
- Scene 1 type "hook": line 1 = shocking HOOK sawal/daava, line 2 = series intro (jaise "{series}, part {part} — aaj hum ... seekhenge/dekhenge").
- Phir 3 se 5 chapters me baat samjhao. "chapter" = chhota Roman label (max 10 akshar), same chapter ke scenes ek ke baad ek. Total chapters 3 se 6.
- Aakhri scene type "recap" (3-5 points). CTA tum mat likho, wo automatic judega.
- SCREEN PAR DIKHNE WALA TEXT (title, items, labels) = chhota Hinglish/simple English, har item max 4-5 shabd. Lambe English sentences nahi.
- Har scene me ye extra fields do:
  "emotion": awaaz ki bhavna English me (jaise "excited and fast", "serious, dramatic", "curious and suspenseful", "warm and reassuring", "shocked, surprised"),
  "image_query": English me 2-5 shabd, ek real photo-able cheez (insaan/jagah/cheez/ghatna) jo is scene ke topic se match kare (jaise "Alexander Fleming", "petri dish mold", "World War 2 hospital", "programmer laptop code", "server room"). Kam se kam 10 scenes me do; formula/steps me "" chalega.
  "stickers": 2-3 relevant emoji (jaise ["🦠","💊","🏥"]),
  "chips": 1-3 chhote punchy labels (max 3 shabd), jaise ["1928!", "Accident se khoj", "Nobel Prize"].
- Scene "type" aur uska "data" (sirf ye types):
  hook/title: {{"big":"bada text","sub":""}}
  bullets: {{"items":[{{"icon":"emoji","head":"..","sub":".."}}]}} (2-4)
  formula: {{"formulas":[{{"label":"NAAM","latex":"LaTeX (backslash double: \\frac)","note":"..","tone":"blue|red|green|purple"}}]}} (1-2, sirf maths/science me)
  compare: {{"left":{{"head":"..","points":[".."]}},"right":{{"head":"..","points":[".."]}}}}
  steps: {{"items":["step1","step2","step3"]}} (3-5)
  stat: {{"value":"758","label":"..","sub":".."}} (sirf pakka sach number)
  bars: {{"items":[{{"label":"..","value":12}}],"unit":"%"}} (sirf pakke numbers)
  callout: {{"kind":"trap|tip|remember","text":".."}}
  code: {{"lang":"bash","lines":["$ command","# comment"]}} (max 8 lines, har line 40 akshar se kam; sirf tech/dev topics me)
  repo: {{}} (sirf GitHub repo topic me, ek baar)
  phone: {{"screen_title":"..","metrics":[{{"label":"..","value":"..","pct":70}}],"rows":[{{"title":"..","sub":"..","tag":".."}}]}} (app showcase me)
  timeline: {{"items":[{{"year":"1879","text":".."}}]}} (3-5)
  recap: {{"items":["..",".."]}}
- Har scene ka "title" chhota Roman text.
- "resource": PDF/notes ka content: {{"title":"..","sections":[{{"heading":"..","points":["poora, kaam ka point"]}}]}} — 4-6 sections, detail me (formulas text me, solved examples, steps, links/commands jo material me hain).
- "topic" (short Hinglish), "caption" (Instagram caption, 2 line, curiosity), "hashtags" (8-10).
{feedback}
Sirf JSON:
{{"topic":"","caption":"","hashtags":[],"scenes":[{{"chapter":"","type":"hook","title":"","emotion":"","image_query":"","stickers":[],"chips":[],"lines":[{{"speech":"","caption":""}}],"data":{{}}}}],"resource":{{}}}}
"""


def make_script(cat, part, material, tone, recent=None):
    c = CATS[cat]
    if material.get("text"):
        mb = (f"MATERIAL (real source: {material['title']}). SIRF isi material se facts lo; jo isme nahi hai wo mat banao, "
              f"numbers exactly yahi se lo:\n\"\"\"\n{material['text']}\n\"\"\"")
    else:
        mb = f"Topic: {material.get('topic_hint')}. Sirf pakke, NCERT/widely-known facts aur sahi formulas likho."
    ang = ideate(cat, part, material, tone, recent or [])
    angle_block = (f"CHUNA HUA ANGLE (isi par video banao): hook = \"{ang['hook']}\"; rasta = {ang.get('angle','')}; twist = {ang.get('twist','')}"
                   if ang else "")
    pbk = playbook_block()
    feedback = ""
    for attempt in range(3):
        prompt = PROMPT.format(desc=c["desc"], series=c["series"], part=part, tone=tone, material_block=mb, feedback=feedback,
                               angle_block=angle_block, playbook_block=pbk)
        d = ask_json(SYSTEM, prompt, validate=lambda x: normalize(x, cat, material), max_tokens=9000)
        ok, issues, score, improve = fact_check(d, material)
        print(f"[critic] facts_ok={ok} retention={score}/10")
        if ok and (score >= 7 or attempt >= 1):
            d["retention_score"] = score
            return d
        fb = []
        if not ok:
            fb.append("FACT/FORMULA GALTIYAAN (zaroor sahi karo):\n- " + "\n- ".join(issues))
        if score < 7 and improve:
            fb.append("VIDEO BORING LAG RAHI THI, inhe sudharo:\n- " + "\n- ".join(improve))
        feedback = "\nPICHLI BAAR KA FEEDBACK:\n" + "\n".join(fb)
    raise RuntimeError("Fact-check 3 baar fail hua, isliye aaj post nahi kiya (galat info se behtar hai skip).")


def fact_check(d, material):
    compact = {"topic": d["topic"], "scenes": [{"type": s["type"], "lines": [l["caption"] for l in s["lines"]], "data": s["data"]} for s in d["scenes"]],
               "resource": d["resource"]}
    src = f"\nSOURCE MATERIAL:\n{material['text'][:4500]}" if material.get("text") else ""
    r = ask_json(SYSTEM, f"""Tum strict fact-checker AUR retention-editor ho. Neeche educational video script hai.
1) Check: formulas, numbers, dates, claims sahi hain? {'Source material se match karo; source me jo nahi hai wo unsupported maano.' if src else 'Apne pakke knowledge se check karo.'} Sirf factual/formula/number errors batao.
2) Retention: kya ye boring/lecture jaisa hai? Hook, twist, flow, pattern-interrupt ko 1-10 score do (7+ = achha).
JSON: {{"ok": true/false, "issues": ["scene/line + kya galat + sahi kya"], "retention_score": 7, "improve": ["boring hissa + kaise sudhare"]}}
SCRIPT: {json.dumps(compact, ensure_ascii=False)[:9000]}{src}""", max_tokens=1500)
    try:
        score = float(r.get("retention_score", 7))
    except Exception:
        score = 7.0
    return bool(r.get("ok")), [str(i)[:300] for i in r.get("issues", [])][:6], score, [str(i)[:300] for i in r.get("improve", [])][:5]


# ---------- CTA ----------
CTA_TEXT = {
    "PDF": ("अगर आपको इस पूरे टॉपिक का पीडीएफ चाहिए, तो कमेंट में पीडीएफ लिखिए. लिंक सीधा आपके डीएम में आ जाएगा.",
            "Agar is poore topic ka PDF chahiye, to comment me PDF likho. Link seedha DM me aa jayega."),
    "LINK": ("अगर आपको इसका लिंक और पूरा वर्कफ़्लो चाहिए, तो कमेंट में लिंक लिखिए. सब कुछ सीधा डीएम में मिल जाएगा.",
             "Agar iska link aur poora workflow chahiye, to comment me LINK likho. Sab kuch seedha DM me milega."),
}


def cta_scene(cat, part):
    c = CATS[cat]
    sp, cp = CTA_TEXT[c["keyword"]]
    sp2 = "इस सीरीज़ का अगला पार्ट मिस मत करना, फॉलो कर लीजिए."
    cp2 = f"Is series ka next part miss mat karna, follow kar lo."
    return {"type": "cta", "chapter": "", "title": "Get it", "lines": [{"speech": sp, "caption": cp}, {"speech": sp2, "caption": cp2}],
            "data": {"keyword": c["keyword"], "what": c["cta"]},
            "emotion": "warm, friendly and inviting", "image_query": "", "stickers": ["📩", "👇", "🔔"], "chips": ["Follow karo!"]}
