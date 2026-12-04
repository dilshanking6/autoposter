import argparse
import datetime as dt
import json
import os
import random
import shutil
import subprocess
from pathlib import Path

from .audio import make_audio, word_timings
from .brain import (load_state, save_state, pick_arm, plan_today, nearest_slot,
                    refresh_metrics, now_ist)
from .config import CFG, ROOT
from .content import fetch_trends, make_script
from .styles import NICHES, TEMPLATES, TRANSITIONS, FONT_KEYS, THEMES, NICHE_THEMES
from . import social


def set_output(k, v):
    print(f"[out] {k}={v}")
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a") as f:
            f.write(f"{k}={v}\n")


def cmd_decide():
    rng = random.Random()
    state = load_state()
    if os.getenv("IG_ACCESS_TOKEN"):
        try:
            refresh_metrics(state, social.get_insights)
        except Exception as ex:
            print("[metrics] skip:", ex)
    force = os.getenv("FORCE", "").lower() == "true"
    now = now_ist()
    today = now.strftime("%Y-%m-%d")
    slot = nearest_slot(CFG["slots_ist"], now, None if force else 100)
    go = False
    posted_today = [p for p in state["posts"] if p["date"] == today]
    if force:
        go = True
    elif slot and len(posted_today) < CFG["posts_per_day"] and not any(p["slot"] == slot for p in posted_today):
        go = slot in plan_today(state, CFG, rng, slot)
    save_state(state)
    set_output("go", "true" if go else "false")
    set_output("slot", slot or "")


def render(props, audio_path, out_path):
    rem = ROOT / "remotion"
    shutil.copy(audio_path, rem / "public" / "audio.wav")
    pj = rem / "props.json"
    pj.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    cmd = ["npx", "remotion", "render", "src/index.ts", "Reel", str(out_path), f"--props={pj}",
           "--codec=h264", "--audio-codec=aac", "--audio-bitrate=192k", "--crf=20",
           "--pixel-format=yuv420p", "--concurrency=3", "--timeout=90000", "--enforce-audio-track"]
    subprocess.run(cmd, cwd=rem, check=True)


def cmd_make():
    rng = random.Random()
    state = load_state()
    dry = os.getenv("DRY_RUN", "").lower() == "true"
    now = now_ist()
    slot = os.getenv("SLOT") or nearest_slot(CFG["slots_ist"], now, None)

    niche = pick_arm(state, "niche", list(NICHES), rng)
    template = pick_arm(state, "template", TEMPLATES, rng)
    tone = NICHES[niche]["tone"]
    if rng.random() < 0.25:  # thodi variety
        tone = rng.choice(["serious", "energetic", "storytelling"])
    recent = [p["topic"] for p in state["posts"][-30:]]
    print(f"[plan] niche={niche} template={template} tone={tone} slot={slot}")

    script = make_script(niche, tone, recent, fetch_trends())
    lines = [l["text"] for l in script["lines"]]

    work = ROOT / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    mix, spans, total = make_audio(lines, tone, CFG, work)

    scenes = []
    for l, (s, e) in zip(script["lines"], spans):
        scenes.append({"text": l["text"], "start": round(s, 3), "end": round(e, 3),
                       "words": word_timings(l["text"], s, e), "emoji": l["emoji"],
                       "emphasis": l["emphasis"], "stat": l["stat"]})

    theme_name = rng.choice(NICHE_THEMES[niche])
    font = rng.choice(FONT_KEYS)
    transition = rng.choice(TRANSITIONS)
    props = {"channelName": CFG["channel_name"], "template": template, "theme": THEMES[theme_name],
             "fontKey": font, "durationSec": round(total, 2), "scenes": scenes,
             "seed": rng.randint(1, 10_000), "transition": transition}

    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    video = out / "reel.mp4"
    render(props, mix, video)
    print(f"[render] done: {video} ({total:.1f}s)")
    if dry:
        print("[dry-run] post nahi kiya. Video artifact me milega.")
        return

    caption = script["caption"].strip() + "\n\n" + " ".join(script["hashtags"] + CFG.get("extra_hashtags", []))
    url, pid = social.upload_video(video)
    media_id = social.publish_reel(url, caption)
    social.delete_video(pid)
    state = load_state()
    state["posts"].append({
        "date": now.strftime("%Y-%m-%d"), "slot": slot, "niche": niche, "template": template,
        "tone": tone, "theme": theme_name, "font": font, "topic": script["topic"],
        "media_id": media_id, "posted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "metrics": {}, "reward": None, "final": False})
    save_state(state)
    print("[done] Posted:", media_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["decide", "make"])
    a = ap.parse_args()
    {"decide": cmd_decide, "make": cmd_make}[a.cmd]()


if __name__ == "__main__":
    main()
