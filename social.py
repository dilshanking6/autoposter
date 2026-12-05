"""Instagram API with Instagram Login (graph.instagram.com) + Cloudinary. Facebook Page ki zaroorat nahi."""
import os
import re
import time

import requests

_ME = None


def _base():
    return f"https://graph.instagram.com/{os.getenv('IG_API_VERSION', 'v25.0')}"


def _hdr():
    return {"Authorization": f"Bearer {os.environ['IG_ACCESS_TOKEN']}"}


def _chk(r):
    if not r.ok:
        raise RuntimeError(f"Instagram API {r.status_code}: {r.text[:500]}")
    return r.json()


def _get(path, **params):
    return _chk(requests.get(f"{_base()}/{path}", headers=_hdr(), params=params, timeout=40))


def _post(path, json=None, data=None):
    return _chk(requests.post(f"{_base()}/{path}", headers=_hdr(), json=json, data=data, timeout=60))


def me():
    global _ME
    if _ME is None:
        j = _get("me", fields="user_id,username")
        _ME = {"user_id": str(j.get("user_id") or j.get("id")), "username": j.get("username", "")}
    return _ME


def user_id():
    return os.getenv("IG_USER_ID") or me()["user_id"]


# ---------- Cloudinary ----------
def upload_video(path):
    import cloudinary.uploader
    res = cloudinary.uploader.upload_large(str(path), resource_type="video", folder="reels", chunk_size=6_000_000)
    return res["secure_url"], res["public_id"]


def delete_video(public_id):
    try:
        import cloudinary.uploader
        cloudinary.uploader.destroy(public_id, resource_type="video")
    except Exception as ex:
        print(f"[cloudinary] delete skip: {ex}")


# ---------- publish + insights ----------
def publish_reel(video_url, caption):
    uid = user_id()
    c = _post(f"{uid}/media", data={"media_type": "REELS", "video_url": video_url, "caption": caption, "share_to_feed": "true"})["id"]
    for _ in range(72):
        s = _get(c, fields="status_code,status")
        code = s.get("status_code")
        print("[ig] status:", code)
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing fail: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timeout")
    return _post(f"{uid}/media_publish", data={"creation_id": c})["id"]


def get_insights(media_id):
    out = {}
    for metric in ("views", "reach", "likes", "comments", "saved", "shares", "ig_reels_avg_watch_time"):
        try:
            j = _get(f"{media_id}/insights", metric=metric)
            out[metric] = j["data"][0]["values"][0]["value"]
        except Exception:
            pass
    if not out:
        try:
            j = _get(media_id, fields="like_count,comments_count")
            out = {"likes": j.get("like_count", 0), "comments": j.get("comments_count", 0)}
        except Exception:
            pass
    return out


# ---------- comments / DMs ----------
def get_comments(media_id):
    j = _get(f"{media_id}/comments", fields="id,text,username,timestamp", limit=50)
    return j.get("data", [])


def private_reply(comment_id, text):
    return _post(f"{user_id()}/messages", json={"recipient": {"comment_id": comment_id}, "message": {"text": text}})


def reply_comment(comment_id, text):
    return _post(f"{comment_id}/replies", data={"message": text})


def list_conversations(limit=15):
    return _get(f"{user_id()}/conversations", platform="instagram", fields="id,updated_time", limit=limit).get("data", [])


def conversation_messages(conv_id):
    j = _get(conv_id, fields="messages.limit(5){id,message,from,created_time}")
    return j.get("messages", {}).get("data", [])


def send_dm(igsid, text):
    return _post(f"{user_id()}/messages", json={"recipient": {"id": igsid}, "message": {"text": text}})


def refresh_token():
    r = requests.get("https://graph.instagram.com/refresh_access_token", timeout=30,
                     params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_ACCESS_TOKEN"]})
    return _chk(r)


def parse_ts(s):
    import datetime as dt
    return dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", s))
