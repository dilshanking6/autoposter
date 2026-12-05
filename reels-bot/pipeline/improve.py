"""Bot ka self-improvement (weekly):
  learn   -> Instagram data se seekhkar data/playbook.json likhta hai (agli scripts me inject hota hai)
  topics  -> data/topics.json me naye topic ideas jodta hai (backlog badhta hai)
  sources -> naye dev.to tags / GitHub topics dhundhta hai (test karke) -> data/sources.json
  fix     -> pichli error ka patch banata hai, safety-gate chalata hai, phir PULL REQUEST kholta hai (khud merge nahi karta)
"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

from .brain import load_state
from .config import ROOT
from .llm import ask_json
from .styles import CATS

DATA = ROOT / "data"
URL = re.compile(r"https?://\S+")


def _load(name, default):
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except Exception:
        return default


def _save(name, obj):
    DATA.mkdir(exist_ok=True)
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def _clean_list(xs, n, maxlen=200):
    out = []
    for x in xs or []:
        x = " ".join(str(x).split())
        if x and not URL.search(x) and len(x) <= maxlen:
            out.append(x)
    return out[:n]


# ---------------------------------------------------------------- learn
def learn():
    posts = [p for p in load_state()["posts"] if p.get("reward") is not None]
    if len(posts) < 6:
        print(f"[learn] abhi data kam hai ({len(posts)} measured posts), skip")
        return
    rows = [{"category": p["category"], "style": p["style"], "tone": p.get("tone"), "slot": p.get("slot"), "topic": p["topic"],
             "duration_sec": p.get("duration_sec"), "reward": round(p["reward"]), "metrics": p.get("metrics", {})} for p in posts[-40:]]
    r = ask_json(
        "Tum ek Instagram Reels growth analyst ho. Sirf valid JSON.",
        f"""Ye mere channel ke reels ka asli performance data hai (reward jitna zyada utna achha; metrics me views/likes/saved/shares/watch time).
Isse pattern nikalo: kaunsa category/style/topic-type/length/tone zyada chala, kya fail hua. Fir agli scripts aur editing ke liye
chhote, amal karne layak niyam likho (Hinglish me, har niyam max 150 akshar, koi link nahi).
JSON: {{"rules":["max 10 DO niyam"],"avoid":["max 6 AVOID niyam"],"insight":"2 line summary"}}
DATA: {json.dumps(rows, ensure_ascii=False)}""", max_tokens=1500)
    pb = {"updated": time.strftime("%Y-%m-%d"), "n_posts": len(posts), "rules": _clean_list(r.get("rules"), 10, 150),
          "avoid": _clean_list(r.get("avoid"), 6, 150), "insight": " ".join(str(r.get("insight", "")).split())[:300]}
    _save("playbook.json", pb)
    print("[learn] playbook updated:", len(pb["rules"]), "rules")


# ---------------------------------------------------------------- topics
def _wiki_ok(title):
    try:
        r = requests.get("https://en.wikipedia.org/api/rest_v1/page/summary/" + requests.utils.quote(title), timeout=15,
                         headers={"User-Agent": "reels-bot/3.0"})
        return r.ok and r.json().get("type") == "standard"
    except Exception:
        return False


def topics():
    tp = _load("topics.json", {})
    recent = [p["topic"] for p in load_state()["posts"][-60:]]
    for cat, c in CATS.items():
        if c["src"] not in ("wiki", "none"):
            continue
        have = tp.get(cat, [])
        if len(have) >= 30:
            continue
        wiki = c["src"] == "wiki"
        fmt = '[{"topic":"short Hinglish topic","wiki_title":"Exact English Wikipedia title"}]' if wiki else '[{"topic":"Class ? Subject - Concept"}]'
        r = ask_json("Tum Indian educational Reels topic researcher ho. Sirf valid JSON.",
                     f"""Category: {c['desc']}
15 naye, kahani/curiosity wale topic ideas do. Inhe repeat mat karo: {', '.join(recent[-25:] + [h['topic'] for h in have][-25:]) or 'koi nahi'}
JSON: {{"ideas": {fmt}}}""", max_tokens=2500)
        added = 0
        for it in r.get("ideas", []):
            t = " ".join(str(it.get("topic", "")).split())[:90]
            if not t or any(h["topic"] == t for h in have):
                continue
            entry = {"topic": t}
            if wiki:
                wt = " ".join(str(it.get("wiki_title", "")).split())[:90]
                if not wt or not _wiki_ok(wt):
                    continue
                entry["wiki_title"] = wt
            have.append(entry)
            added += 1
        tp[cat] = have[:60]
        print(f"[topics] {cat}: +{added} (total {len(tp[cat])})")
    _save("topics.json", tp)


# ---------------------------------------------------------------- sources
def _gh_headers():
    h = {"Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return h


def sources():
    cur = _load("sources.json", {"devto_tags": [], "gh_topics": []})
    r = ask_json("Tum developer-content researcher ho. Sirf valid JSON.",
                 f"""Web development, AI agents, developer tools aur open-source ke liye 10 devto tags (lowercase, ek shabd) aur 10 GitHub topics (lowercase, hyphen allowed) do jinpe achha trending content milta hai.
Pehle se hain (repeat mat karo): {cur['devto_tags'] + cur['gh_topics']}
JSON: {{"devto_tags":[".."],"gh_topics":[".."]}}""", max_tokens=800)
    for t in _clean_list(r.get("devto_tags"), 10, 30):
        t = t.lower()
        if t in cur["devto_tags"] or not re.fullmatch(r"[a-z0-9]{2,25}", t):
            continue
        try:
            n = len(requests.get("https://dev.to/api/articles", params={"tag": t, "top": 7, "per_page": 5}, timeout=20).json())
            if n >= 3:
                cur["devto_tags"].append(t)
        except Exception:
            pass
    for t in _clean_list(r.get("gh_topics"), 10, 40):
        t = t.lower()
        if t in cur["gh_topics"] or not re.fullmatch(r"[a-z0-9\-]{2,40}", t):
            continue
        try:
            tot = requests.get("https://api.github.com/search/repositories", params={"q": f"topic:{t}", "per_page": 1},
                               headers=_gh_headers(), timeout=20).json().get("total_count", 0)
            if tot >= 30:
                cur["gh_topics"].append(t)
            time.sleep(2)
        except Exception:
            pass
    cur["devto_tags"], cur["gh_topics"] = cur["devto_tags"][:40], cur["gh_topics"][:40]
    _save("sources.json", cur)
    print("[sources]", len(cur["devto_tags"]), "devto tags,", len(cur["gh_topics"]), "gh topics")


# ---------------------------------------------------------------- fix (PR only)
PROTECTED = {"pipeline/improve.py", "pipeline/health.py", "pipeline/config.py", "pipeline/__init__.py"}
RISKY = ["os.system", "eval(", "exec(", "__import__", "subprocess.Popen", "base64", "curl ", "wget ", "rmtree(\"/", "open('/etc"]


def _domains(t):
    return set(re.findall(r"https?://([A-Za-z0-9.\-]+)", t))


def _gate(path, new, old):
    """Patch ko lagu karne se pehle safety checks. (ok, reason)"""
    try:
        compile(new, path, "exec")
    except SyntaxError as ex:
        return False, f"syntax error: {ex}"
    ch = sum(1 for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="") if l[:1] in "+-" and l[:3] not in ("+++", "---"))
    if ch > 160:
        return False, f"patch bahut bada ({ch} lines)"
    for tok in RISKY:
        if tok in new and tok not in old:
            return False, f"naya risky token: {tok}"
    if _domains(new) - _domains(old):
        return False, f"naye domains: {_domains(new) - _domains(old)}"
    tmp = Path(tempfile.mkdtemp())
    try:
        for d in ("pipeline", "tests", "data", "config.json"):
            src = ROOT / d
            if src.is_dir():
                shutil.copytree(src, tmp / d, ignore=shutil.ignore_patterns("__pycache__"))
            elif src.exists():
                shutil.copy(src, tmp / d)
        (tmp / "assets" / "library" / "img").mkdir(parents=True)
        (tmp / "docs" / "resources").mkdir(parents=True)
        (tmp / "remotion" / "public" / "img").mkdir(parents=True)
        (tmp / path).write_text(new, encoding="utf-8")
        for f in (tmp / "pipeline").glob("*.py"):
            r = subprocess.run([sys.executable, "-m", "py_compile", str(f)], capture_output=True, text=True)
            if r.returncode:
                return False, f"py_compile fail {f.name}: {r.stderr[-200:]}"
        r = subprocess.run([sys.executable, "tests/smoke_test.py"], cwd=tmp, capture_output=True, text=True, timeout=600)
        if r.returncode:
            return False, "smoke_test fail: " + (r.stdout + r.stderr)[-400:]
        return True, "ok"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def fix():
    errs = _load("errors.json", [])
    cand = [e for e in errs if e.get("fixable") and e.get("status") == "open"]
    if not cand:
        print("[fix] koi fixable open error nahi")
        return
    e = cand[-1]
    files = [f for f in re.findall(r'File "[^"]*?(pipeline/[\w/]+\.py)"', e["trace"]) if f not in PROTECTED]
    if not files:
        e["status"], e["note"] = "skipped", "protected/unknown file"
        _save("errors.json", errs)
        return
    path = files[-1]
    old = (ROOT / path).read_text(encoding="utf-8")
    r = ask_json(
        "Tum ek careful Python maintainer ho. Sirf valid JSON. Minimal fix likho, naya feature ya naya network call nahi.",
        f"""Is traceback ki wajah se mera bot fail hua. File {path} me MINIMAL bug-fix karo (chhote badlav, existing behavior mat todo, naye imports/URLs mat jodo).
JSON: {{"explanation":"2 line Hinglish","new_content":"{path} ki POORI nayi file content"}}
TRACEBACK:
{e['trace']}
FILE {path}:
{old}""", validate=lambda d: compile(d["new_content"], path, "exec"), max_tokens=9000)
    new = r["new_content"]
    ok, why = _gate(path, new, old)
    print(f"[fix] gate: {ok} {why[:200]}")
    if not ok:
        e["status"], e["note"] = "autofix_failed", why[:300]
        _save("errors.json", errs)
        return
    branch = "autofix/" + time.strftime("%Y%m%d-%H%M")
    sh = lambda *a, check=True: subprocess.run(a, cwd=ROOT, check=check, capture_output=True, text=True)
    sh("git", "config", "user.name", "reel-bot")
    sh("git", "config", "user.email", "reel-bot@users.noreply.github.com")
    sh("git", "checkout", "-b", branch)
    (ROOT / path).write_text(new, encoding="utf-8")
    sh("git", "add", path)
    sh("git", "commit", "-m", f"autofix: {path} ({e['error'][:60]})")
    sh("git", "push", "origin", branch)
    body = (f"**Auto-fix proposal (khud merge nahi hoga, aap review karke merge karo).**\n\n{r.get('explanation', '')}\n\n"
            f"Error: `{e['error'][:200]}`\n\nSafety gate: py_compile + tests/smoke_test.py pass, no new domains/risky calls.")
    try:
        pr = sh("gh", "pr", "create", "--base", "main", "--head", branch, "--title", f"autofix: {path}", "--body", body, check=False)
        print("[fix] PR:", (pr.stdout or pr.stderr).strip()[:300])
    except FileNotFoundError:
        print("[fix] gh CLI nahi mila; branch push ho gayi:", branch)
    sh("git", "checkout", "-", check=False)
    e["status"], e["note"] = "pr_opened", branch
    _save("errors.json", errs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["learn", "topics", "sources", "fix", "all"])
    a = ap.parse_args()
    steps = {"learn": [learn], "topics": [topics], "sources": [sources], "fix": [fix], "all": [learn, topics, sources]}[a.cmd]
    for f in steps:
        try:
            f()
        except Exception as ex:  # ek step fail ho to baaki chalein
            print(f"[improve] {f.__name__} fail:", str(ex)[:300])


if __name__ == "__main__":
    main()
