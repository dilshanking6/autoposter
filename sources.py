"""Real data/material (taaki video me jhooth na jaye): GitHub, Hacker News, dev.to, Wikipedia."""
import datetime as dt
import random
import re
from html.parser import HTMLParser
from urllib.parse import quote

import requests

UA = {"User-Agent": "Mozilla/5.0 (reels-bot)"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg", "nav", "footer", "header"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "nav", "footer", "header") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.out.append(data.strip())


def html_to_text(html, limit=5500):
    p = _Text()
    try:
        p.feed(html)
    except Exception:
        pass
    return re.sub(r"\s+", " ", " ".join(p.out))[:limit]


def _get(url, **kw):
    r = requests.get(url, headers={**UA, **kw.pop("headers", {})}, timeout=25, **kw)
    r.raise_for_status()
    return r


def _gh_headers():
    import os
    h = {"Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return h


def github_material(queries, used, rng):
    since = (dt.datetime.utcnow() - dt.timedelta(days=45)).strftime("%Y-%m-%d")
    q = rng.choice(queries) + f" created:>{since}"
    items = _get("https://api.github.com/search/repositories", params={"q": q, "sort": "stars", "order": "desc", "per_page": 25},
                 headers=_gh_headers()).json().get("items", [])
    rng.shuffle(items)
    for it in items:
        url = it["html_url"]
        if url in used:
            continue
        try:
            readme = _get(f"https://api.github.com/repos/{it['full_name']}/readme",
                          headers={**_gh_headers(), "Accept": "application/vnd.github.raw+json"}).text
        except Exception:
            continue
        readme = re.sub(r"!\[[^\]]*\]\([^)]*\)|<img[^>]*>|\[!\[.*?\]\(.*?\)\]\(.*?\)", "", readme)
        readme = re.sub(r"\s+", " ", readme)[:5500]
        if len(readme) < 400:
            continue
        repo = {"name": it["name"], "owner": it["owner"]["login"], "stars": it["stargazers_count"], "forks": it["forks_count"],
                "lang": it.get("language") or "", "desc": (it.get("description") or "")[:140], "topics": it.get("topics", [])[:5]}
        return {"url": url, "title": it["full_name"], "text": readme, "repo": repo,
                "facts": f"Repo {it['full_name']}, stars {repo['stars']}, language {repo['lang']}, description: {repo['desc']}"}
    return None


def hn_material(mode, used, rng):
    now = int(dt.datetime.utcnow().timestamp())
    if mode == "hn_show":
        params = {"tags": "show_hn", "numericFilters": f"created_at_i>{now - 7 * 86400},points>40", "hitsPerPage": 30}
    else:
        q = rng.choice(["AI", "LLM", "model released", "agent"])
        params = {"tags": "story", "query": q, "numericFilters": f"created_at_i>{now - 4 * 86400},points>100", "hitsPerPage": 30}
    hits = _get("https://hn.algolia.com/api/v1/search", params=params).json().get("hits", [])
    rng.shuffle(hits)
    for h in hits:
        url = h.get("url")
        if not url or url in used or "youtube.com" in url or "twitter.com" in url or "x.com/" in url:
            continue
        try:
            html = _get(url).text
            text = html_to_text(html)
        except Exception:
            continue
        if len(text) < 600:
            continue
        from .media import og_image
        img = og_image(html)
        if img and img.startswith("/"):
            img = "/".join(url.split("/")[:3]) + img
        return {"url": url, "title": h.get("title", ""), "text": text, "og_image": img,
                "facts": f"HN title: {h.get('title','')} (points {h.get('points')})"}
    return None


def devto_material(tags, used, rng):
    tag = rng.choice(tags)
    arts = _get("https://dev.to/api/articles", params={"tag": tag, "top": 7, "per_page": 30}).json()
    rng.shuffle(arts)
    for a in arts:
        if a["url"] in used:
            continue
        try:
            body = _get(f"https://dev.to/api/articles/{a['id']}").json().get("body_markdown", "")
        except Exception:
            continue
        body = re.sub(r"\s+", " ", body)[:5500]
        if len(body) < 600:
            continue
        return {"url": a["url"], "title": a["title"], "text": body, "og_image": a.get("cover_image") or a.get("social_image"),
                "facts": f"Article: {a['title']} (dev.to, tag {tag})"}
    return None


def wiki_material(title):
    try:
        s = _get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}").json()
        j = _get("https://en.wikipedia.org/w/api.php", params={
            "action": "query", "prop": "extracts", "explaintext": 1, "exsectionformat": "plain", "redirects": 1,
            "titles": title, "format": "json"}).json()
        page = next(iter(j["query"]["pages"].values()))
        text = re.sub(r"\s+", " ", page.get("extract", ""))[:6000]
        if len(text) < 500:
            return None
        return {"url": s.get("content_urls", {}).get("desktop", {}).get("page", ""), "title": s.get("title", title),
                "text": text, "facts": f"Wikipedia: {s.get('title', title)}"}
    except Exception as ex:
        print("[wiki] fail:", ex)
        return None
