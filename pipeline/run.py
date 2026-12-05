import argparse
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
from pathlib import Path

from .audio import make_audio, word_timings
from .brain import (load_state, save_state, pick_arm, plan_today, nearest_slot, refresh_metrics, now_ist)
from .config import CFG, ROOT
from .content import gather, make_script, cta_scene
from .pdfgen import make_pdf
from .styles import CATS, FONT_KEYS, TRANSITIONS, EMOJI_POOL, EMOTION_DEFAULT, pick_theme
from .media import attach_images
from . import social


def set_output(k, v):
    print(f"[out] {k}={v}")
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a") as f:
            f.write(f"{k}={v}\n")


def git_push(paths, msg):
    if not os.getenv("GITHUB_ACTIONS"):
        return
    sh = lambda *a: subprocess.run(a, cwd=ROOT, check=False)
    sh("git", "config", "user.name", "reel-bot")
    sh("git", "config", "user.email", "reel-bot@users.noreply.github.com")
    sh("git", "add", *paths)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode != 0:
        sh("git", "commit", "-m", msg)
        sh("git", "pull", "--rebase")
        sh("git", "push")


# ---------------- decide ----------------
def cmd_decide():
    print("== reels-bot v4 (one voice + SFX/music + library + self-improve) ==")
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


# ---------------- render ----------------
def render(props, audio_path, out_path):
    rem = ROOT / "remotion"
    public_dir = rem / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(audio_path, public_dir / "audio.wav")
    # Remotion staticFile("logo.png") resolves from remotion/public, not repo root.
    logo_src = ROOT / "logo.png"
    if logo_src.exists():
        shutil.copy2(logo_src, public_dir / "logo.png")
    else:
        raise FileNotFoundError(f"Required channel logo is missing: {logo_src}")
    (rem / "props.json").write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    scale = CFG.get("render_scale", 0.6666666666666666)
    cmd = ["npx", "remotion", "render", "src/index.ts", "Reel", str(out_path), f"--props={rem / 'props.json'}",
           "--codec=h264", "--audio-codec=aac", "--audio-bitrate=192k", "--crf=21", "--pixel-format=yuv420p",
           f"--scale={scale}", "--concurrency=3", "--timeout=120000", "--enforce-audio-track"]
    subprocess.run(cmd, cwd=rem, check=True)
    if scale != 1:  # even/exact 720x1280 pakka karo
        dims = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                               "-of", "csv=p=0", str(out_path)], capture_output=True, text=True).stdout.strip()
        if dims != "720,1280":
            tmp = out_path.with_name("fixed.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out_path), "-vf", "scale=720:1280", "-c:v", "libx264",
                            "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "copy", str(tmp)], check=True)
            tmp.replace(out_path)


def pages_base():
    if os.getenv("PAGES_BASE"):
        return os.environ["PAGES_BASE"].rstrip("/")
    owner, name = os.getenv("GITHUB_REPOSITORY", "user/repo").split("/")
    return f"https://{owner.lower()}.github.io/{name}"


def write_index(posts):
    rows = []
    for p in reversed(posts):
        l = p.get("links", {})
        if l.get("pdf"):
            rows.append(f'<li><a href="{l["pdf"]}">{p.get("title") or p["topic"]}</a> <small>({p["date"]})</small></li>')
    html = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{CFG['channel_name']} resources</title><body style='font-family:sans-serif;max-width:700px;margin:30px auto;padding:0 16px'>"
            f"<h2>{CFG['channel_name']} — Resources</h2><ul>{''.join(rows)}</ul></body>")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(html, encoding="utf-8")


# ---------------- make ----------------
def cmd_make():
    rng = random.Random()
    state = load_state()
    dry = os.getenv("DRY_RUN", "").lower() == "true"
    now = now_ist()
    slot = os.getenv("SLOT") or nearest_slot(CFG["slots_ist"], now, None)

    cat = pick_arm(state, "category", list(CATS), rng)
    c = CATS[cat]
    style = pick_arm(state, "style", c["styles"], rng)
    tone = c["tone"]
    part = state["series"].get(cat, 0) + 1
    print(f"[plan] category={cat} style={style} part={part} slot={slot}")

    material = gather(cat, state, rng)
    recent = [p["topic"] for p in state["posts"][-30:]]
    script = make_script(cat, part, material, tone, recent)
    scenes_in = script["scenes"] + [cta_scene(cat, part)]

    # defaults: stickers / emotion
    for s in scenes_in:
        if not s.get("stickers"):
            s["stickers"] = rng.sample(EMOJI_POOL[cat], 2)
        s["emotion"] = s.get("emotion") or EMOTION_DEFAULT[tone]

    # topic ke hisaab se photos
    credits = attach_images(scenes_in, material, ROOT / "remotion" / "public" / "img", cat)

    lines, gaps, index, meta = [], [], [], []
    for si, s in enumerate(scenes_in):
        ids = []
        for li, l in enumerate(s["lines"]):
            ids.append(len(lines))
            lines.append(l["speech"])
            gaps.append(0.16 if li < len(s["lines"]) - 1 else 0.38)
            index.append((si, li))
        meta.append({"idx": ids, "lines": [l["speech"] for l in s["lines"]], "emotion": s["emotion"]})

    work = ROOT / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    def sfx_events(sp, tot):
        """Remotion ke same timing formulas: scene whoosh, sticker pop, chip click, hook boom, stat ding."""
        starts = [sp[m["idx"][0]][0] for m in meta]
        ev = []
        for si, sc in enumerate(scenes_in):
            st = 0.0 if si == 0 else starts[si]
            nxt = starts[si + 1] if si + 1 < len(starts) else tot
            d = nxt - st
            if si == 0:
                ev.append((0.25, "boom"))
            else:
                ev.append((max(0, st - 0.05), "whoosh"))
            for i, _ in enumerate(sc.get("stickers", [])[:4]):
                ev.append((st + min(0.35 + i * 0.85, d * 0.55), "pop"))
            for i, _ in enumerate(sc.get("chips", [])[:3]):
                ev.append((st + min(0.9 + i * 1.1, d * 0.7), "click"))
            if sc["type"] in ("stat", "bars", "recap"):
                ev.append((st + 0.45, "ding"))
        return ev

    mix, spans, total = make_audio(lines, gaps, tone, CFG, work, meta, sfx_events)

    scenes = [{"type": s["type"], "chapter": s["chapter"] or "Resource", "title": s["title"], "lines": [], "data": s["data"],
               "image": s.get("image"), "stickers": s["stickers"], "chips": s.get("chips", []),
               "start": 0, "end": 0} for s in scenes_in]
    for (si, li), (a, b) in zip(index, spans):
        cap = scenes_in[si]["lines"][li]["caption"]
        scenes[si]["lines"].append({"caption": cap, "start": round(a, 3), "end": round(b, 3), "words": word_timings(cap, a, b)})
    for s in scenes:
        s["start"], s["end"] = s["lines"][0]["start"], s["lines"][-1]["end"]
    chapters = []
    for s in scenes:
        if s["chapter"] not in chapters:
            chapters.append(s["chapter"])

    theme_name = style
    props = {"channelName": CFG["channel_name"], "series": {"name": c["series"], "part": part}, "style": style,
             "theme": pick_theme(style, rng), "fontKey": rng.choice(FONT_KEYS), "durationSec": round(total, 2), "scenes": scenes,
             "chapters": chapters, "seed": rng.randint(1, 10000), "transition": rng.choice(TRANSITIONS)}

    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    video = out / "reel.mp4"
    render(props, mix, video)
    print(f"[render] done: {video} ({total:.0f}s)")

    primary = material.get("url") or ""
    slug = f"{cat}-p{part}-{now.strftime('%Y%m%d')}-{rng.randint(100, 999)}"
    pdf_local = (out / "resource.pdf") if dry else (ROOT / "docs" / "resources" / f"{slug}.pdf")
    pdf_local.parent.mkdir(parents=True, exist_ok=True)
    make_pdf(pdf_local, script["resource"], c["series"], part, CFG["channel_name"], primary or None, credits)
    if dry:
        print("[dry-run] post nahi kiya. Video + PDF artifact me milenge.")
        return

    pdf_url = f"{pages_base()}/resources/{slug}.pdf"
    record = {
        "date": now.strftime("%Y-%m-%d"), "slot": slot, "category": cat, "style": style, "tone": tone, "font": props["fontKey"],
        "topic": script["topic"], "title": script["resource"]["title"], "series_part": part, "keyword": c["keyword"],
        "links": {"pdf": pdf_url, "primary": primary}, "duration_sec": round(total, 1), "media_id": None,
        "posted_at": dt.datetime.now(dt.timezone.utc).isoformat(), "metrics": {}, "reward": None, "final": False}
    write_index(state["posts"] + [record])
    git_push(["docs"], f"resource: {slug} [skip ci]")  # DM se pehle PDF live ho jaye

    credit_line = "\n📸 Images: Wikimedia Commons / Pexels (credits PDF me)" if credits else ""
    caption = (script["caption"].strip() + f"\n\n👉 Comment '{c['keyword']}' — {c['link_label']} seedha DM me!{credit_line}\n\n"
               + " ".join(script["hashtags"] + CFG.get("extra_hashtags", [])))[:2200]
    url, pid = social.upload_video(video)
    record["media_id"] = social.publish_reel(url, caption)
    social.delete_video(pid)

    state = load_state()
    state["posts"].append(record)
    state["series"][cat] = part
    state["used"] = (state.get("used", []) + [primary or script["topic"]])[-400:]
    save_state(state)
    print("[done] Posted:", record["media_id"])


def cmd_inbox():
    from .inbox import run_inbox
    run_inbox()


def cmd_refresh():
    r = social.refresh_token()
    Path("token.txt").write_text(r["access_token"])
    print(f"[token] refreshed, valid ~{r.get('expires_in', 0) // 86400} days")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["decide", "make", "inbox", "refresh-token"])
    a = ap.parse_args()
    try:
        {"decide": cmd_decide, "make": cmd_make, "inbox": cmd_inbox, "refresh-token": cmd_refresh}[a.cmd]()
    except Exception as ex:
        from .health import record
        record(a.cmd, ex)
        raise


if __name__ == "__main__":
    main()