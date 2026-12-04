"""Self-learning: state, rewards, bandit (explore-first then UCB), daily slot plan."""
import datetime as dt
import json
import math
from pathlib import Path

from .config import ROOT

STATE_PATH = ROOT / "data" / "state.json"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def now_ist():
    return dt.datetime.now(IST)


def load_state():
    if STATE_PATH.exists():
        s = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    else:
        s = {}
    s.setdefault("posts", [])
    s.setdefault("plan", {})
    s.setdefault("series", {})
    s.setdefault("used", [])
    return s


def save_state(s):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


def reward(m, duration=None):
    base = (m.get("views", 0) + 10 * (m.get("saved", 0) + m.get("shares", 0))
            + 5 * m.get("comments", 0) + 2 * m.get("likes", 0))
    w = m.get("ig_reels_avg_watch_time")  # ms; lambi video me retention sabse zaroori
    if w and duration:
        base *= 0.5 + min(1.0, (w / 1000.0) / duration)
    return base


def pick_arm(state, dim, options, rng, min_tries=2, eps=0.2):
    stats = {o: [] for o in options}
    for p in state["posts"]:
        if p.get(dim) in stats:
            stats[p[dim]].append(p.get("reward"))
    counts = {o: len(v) for o, v in stats.items()}
    under = [o for o in options if counts[o] < min_tries]
    if under:  # pehle sab try karo
        m = min(counts[o] for o in under)
        return rng.choice([o for o in under if counts[o] == m])
    if rng.random() < eps:
        return rng.choice(options)
    known = {}
    for o, v in stats.items():
        vals = [x for x in v if x is not None]
        if vals:
            known[o] = sum(vals) / len(vals)
    if not known:
        return rng.choice(options)
    top = max(known.values()) or 1
    n_total = sum(len(v) for v in stats.values())

    def score(o):
        if o not in known:
            return 1.5
        return known[o] / top + 0.3 * math.sqrt(math.log(n_total + 1) / max(1, len(stats[o])))

    return max(options, key=score)


def nearest_slot(slots, now, tol_min=100):
    best, best_d = None, None
    for s in slots:
        h, m = map(int, s.split(":"))
        d = abs((now - now.replace(hour=h, minute=m, second=0, microsecond=0)).total_seconds()) / 60
        if best_d is None or d < best_d:
            best, best_d = s, d
    if tol_min is not None and best_d > tol_min:
        return None
    return best


def plan_today(state, cfg, rng, current_slot):
    today = now_ist().strftime("%Y-%m-%d")
    if today in state["plan"]:
        return state["plan"][today]
    pool = [s for s in cfg["slots_ist"] if s >= current_slot]
    chosen = []
    for _ in range(min(cfg["posts_per_day"], len(pool))):
        s = pick_arm(state, "slot", pool, rng)
        chosen.append(s)
        pool.remove(s)
    state["plan"] = {today: chosen}
    return chosen


def refresh_metrics(state, get_insights):
    now = dt.datetime.now(dt.timezone.utc)
    for p in state["posts"]:
        if not p.get("media_id") or p.get("final"):
            continue
        age_h = (now - dt.datetime.fromisoformat(p["posted_at"])).total_seconds() / 3600
        if age_h < 24:
            continue
        try:
            m = get_insights(p["media_id"])
        except Exception as ex:
            print(f"[metrics] {p['media_id']}: {ex}")
            continue
        if m:
            p["metrics"] = m
            p["reward"] = reward(m, p.get("duration_sec"))
        if age_h >= 72:
            p["final"] = True


INBOX_PATH = ROOT / "data" / "inbox.json"


def load_inbox():
    if INBOX_PATH.exists():
        d = json.loads(INBOX_PATH.read_text(encoding="utf-8"))
    else:
        d = {}
    d.setdefault("handled_comments", [])
    d.setdefault("handled_msgs", [])
    return d


def save_inbox(d):
    d["handled_comments"] = d["handled_comments"][-3000:]
    d["handled_msgs"] = d["handled_msgs"][-3000:]
    INBOX_PATH.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
