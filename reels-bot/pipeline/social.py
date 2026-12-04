import os
import time

import requests
import cloudinary
import cloudinary.uploader


def _base():
    return os.getenv("IG_GRAPH_BASE", "https://graph.facebook.com/v21.0").rstrip("/")


def _json(r):
    if not r.ok:
        raise RuntimeError(f"Instagram API error {r.status_code}: {r.text}")
    return r.json()


def upload_video(path):
    res = cloudinary.uploader.upload_large(str(path), resource_type="video", folder="reels",
                                           chunk_size=6_000_000)
    return res["secure_url"], res["public_id"]


def delete_video(public_id):
    try:
        cloudinary.uploader.destroy(public_id, resource_type="video")
    except Exception as ex:
        print(f"[cloudinary] delete skip: {ex}")


def publish_reel(video_url, caption):
    uid, tok, base = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"], _base()
    c = _json(requests.post(f"{base}/{uid}/media", timeout=60, data={
        "media_type": "REELS", "video_url": video_url, "caption": caption,
        "share_to_feed": "true", "access_token": tok}))["id"]
    for _ in range(40):
        s = _json(requests.get(f"{base}/{c}", timeout=30,
                               params={"fields": "status_code,status", "access_token": tok}))
        code = s.get("status_code")
        print("[ig] status:", code)
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing fail: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timeout")
    return _json(requests.post(f"{base}/{uid}/media_publish", timeout=60,
                               data={"creation_id": c, "access_token": tok}))["id"]


def get_insights(media_id):
    tok, base = os.environ["IG_ACCESS_TOKEN"], _base()
    out = {}
    for metric in ("views", "reach", "likes", "comments", "saved", "shares"):
        r = requests.get(f"{base}/{media_id}/insights", timeout=30,
                         params={"metric": metric, "access_token": tok})
        if r.ok:
            try:
                out[metric] = r.json()["data"][0]["values"][0]["value"]
            except Exception:
                pass
    if not out:
        r = requests.get(f"{base}/{media_id}", timeout=30, params={
            "fields": "like_count,comments_count", "access_token": tok})
        if r.ok:
            j = r.json()
            out = {"likes": j.get("like_count", 0), "comments": j.get("comments_count", 0)}
    return out
