"""Errors ko data/errors.json me (secrets scrub karke) save karta hai => weekly self-fix PR ke kaam aata hai."""
import json
import re
import time
import traceback

from .config import ROOT

P = ROOT / "data" / "errors.json"
FIXABLE = ("KeyError", "TypeError", "AttributeError", "ValueError", "IndexError", "NameError", "UnboundLocalError", "ZeroDivisionError")


def scrub(t):
    t = re.sub(r"(AIza[0-9A-Za-z_\-]{20,}|gsk_[0-9A-Za-z]{20,}|sk-[0-9A-Za-z_\-]{20,}|ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,})", "***", t)
    t = re.sub(r"(key|token|secret|password|authorization)=([^&\s\"']+)", r"\1=***", t, flags=re.I)
    return t


def record(cmd, exc):
    try:
        data = json.loads(P.read_text(encoding="utf-8")) if P.exists() else []
    except Exception:
        data = []
    tb = scrub(traceback.format_exc())[-3500:]
    last = tb.strip().splitlines()[-1] if tb.strip() else ""
    fixable = last.split(":")[0].strip() in FIXABLE and "pipeline/" in tb
    data.append({"ts": time.strftime("%Y-%m-%d %H:%M"), "cmd": cmd, "error": scrub(str(exc))[:300], "trace": tb,
                 "fixable": fixable, "status": "open"})
    P.parent.mkdir(parents=True, exist_ok=True)
    P.write_text(json.dumps(data[-15:], ensure_ascii=False, indent=1), encoding="utf-8")
