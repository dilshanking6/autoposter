"""Topic ke hisaab se real photos: GitHub card / article og:image / Wikimedia Commons / (optional) Pexels."""
import io
import os
import re
from pathlib import Path

import requests
from PIL import Image

from . import library

UA = {"User-Agent": "reels-bot/3.0 (educational reels; github actions)"}
BAD = re.compile(r"logo|icon|flag|signature|coat of arms|\bmap\b|diagram|chart|stamp|screenshot|book cover|poster|\.pdf|svg|banner|wordmark")


def _save(data, dest, min_w=600, min_h=380):
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGB")
    if im.width < min_w or im.height < min_h:
        raise ValueError("image chhoti hai")
    im.thumbnail((1400, 1400))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=84)


def from_url(url, dest):
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    _save(r.content, dest)
    return {"source": url.split("/")[2], "title": url[:80], "artist": "", "license": "", "url": url}


def og_image(html_or_url):
    """Page HTML se og:image nikalo."""
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html_or_url or "", re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', html_or_url or "", re.I)
    return m.group(1) if m else None


def commons(query, dest):
    words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", query)]
    r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
        "action": "query", "generator": "search", "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 12,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1280, "format": "json"})
    pages = (r.json().get("query") or {}).get("pages", {}).values()
    for p in sorted(pages, key=lambda p: p.get("index", 99)):
        ii = (p.get("imageinfo") or [{}])[0]
        title = p.get("title", "")
        if ii.get("mime") not in ("image/jpeg", "image/png") or BAD.search(title.lower()):
            continue
        if words and not any(w in title.lower() for w in words):
            continue
        try:
            data = requests.get(ii.get("thumburl") or ii["url"], headers=UA, timeout=30).content
            _save(data, dest)
        except Exception:
            continue
        meta = ii.get("extmetadata", {})
        artist = re.sub(r"<[^>]+>", "", (meta.get("Artist", {}) or {}).get("value", "") or "")[:80]
        lic = (meta.get("LicenseShortName", {}) or {}).get("value", "")
        return {"source": "Wikimedia Commons", "title": title, "artist": artist, "license": lic, "url": ii.get("descriptionurl", "")}
    return None


def pexels(query, dest):
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        return None
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key}, timeout=25,
                     params={"query": query, "orientation": "portrait", "per_page": 5})
    for ph in r.json().get("photos", []):
        try:
            data = requests.get(ph["src"].get("large2x") or ph["src"]["large"], headers=UA, timeout=30).content
            _save(data, dest)
            return {"source": "Pexels", "title": ph.get("alt", "")[:60], "artist": ph.get("photographer", ""), "license": "Pexels License", "url": ph.get("url", "")}
        except Exception:
            continue
    return None


def fetch_for_query(query, dest, category=None):
    hit = library.find_image(query, dest)
    if hit is not None:
        return hit or {"source": "library"}
    short = " ".join(query.split()[:2])
    for fn, q in ((commons, query), (pexels, query), (commons, short), (pexels, short)):
        if fn is pexels and not os.getenv("PEXELS_API_KEY"):
            continue
        try:
            c = fn(q, dest)
            if c:
                library.add_image(query, dest, c, category)
                return c
        except Exception as ex:
            print(f"[media] {fn.__name__}('{q}') fail: {str(ex)[:100]}")
    return None


def attach_images(scenes, material, folder: Path, category=None):
    """Har scene ke liye image dhundo; scene['image']='img/sN.jpg' set karta hai. Credits list return."""
    import shutil
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)
    credits, n = [], 0
    for i, s in enumerate(scenes):
        dest = folder / f"s{i}.jpg"
        got = None
        try:
            url = None
            if s["type"] == "repo" and material.get("repo"):
                r = material["repo"]
                url = f"https://opengraph.githubassets.com/1/{r['owner']}/{r['name']}"
            elif i == 0 and material.get("og_image"):
                url = material["og_image"]
            if url:
                got = library.find_image("url:" + url, dest)
                if got is None:
                    got = from_url(url, dest)
                    library.add_image("url:" + url, dest, got, category)
        except Exception as ex:
            print("[media] og/card fail:", str(ex)[:100])
        if not got and s.get("image_query") and n < 14:
            got = fetch_for_query(s["image_query"], dest, category)
        if got:
            s["image"] = f"img/s{i}.jpg"
            n += 1
            if got.get("source") in ("Wikimedia Commons", "Pexels"):
                credits.append(got)
        else:
            s["image"] = None
    print(f"[media] {n}/{len(scenes)} scenes me image mili")
    return credits
