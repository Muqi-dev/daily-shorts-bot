"""Posts final.mp4 to Facebook Page Reels, Instagram Reels and Telegram (for manual TikTok).
Every platform is optional: if its secrets are missing it is skipped.
One platform failing never stops the others."""
import os, re, time, requests

GV = os.environ.get("GRAPH_VERSION", "v24.0")
G = f"https://graph.facebook.com/{GV}"


def chk(r):
    if r.status_code >= 300:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:400]}")
    return r


def make_hashtags(tags):
    extra = ["#" + re.sub(r"[^A-Za-z0-9]", "", t.title()) for t in tags[:5]]
    base = ["#Shorts", "#Facts", "#DidYouKnow"]
    return " ".join(dict.fromkeys(base + [h for h in extra if len(h) > 2]))


def post_facebook(path, caption):
    page, tok = os.environ["META_PAGE_ID"], os.environ["META_PAGE_TOKEN"]
    r = chk(requests.post(f"{G}/{page}/video_reels", data={"upload_phase": "start", "access_token": tok}, timeout=60))
    j = r.json()
    vid, up = j["video_id"], j["upload_url"]
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        chk(requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, data=f, timeout=600))
    chk(requests.post(f"{G}/{page}/video_reels", timeout=120, data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": caption, "access_token": tok}))
    return vid


def post_instagram(path, caption):
    ig, tok = os.environ["IG_USER_ID"], os.environ["META_PAGE_TOKEN"]
    r = chk(requests.post(f"{G}/{ig}/media", timeout=60, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200],
        "share_to_feed": "true", "access_token": tok}))
    j = r.json()
    cid, up = j["id"], j["uri"]
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        chk(requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, data=f, timeout=600))
    for _ in range(40):
        s = requests.get(f"{G}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=30).json()
        code = s.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError("Instagram processing failed: " + str(s))
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timeout")
    r = chk(requests.post(f"{G}/{ig}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60))
    return r.json().get("id")


def send_telegram(path, caption):
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    with open(path, "rb") as f:
        r = chk(requests.post(f"https://api.telegram.org/bot{tok}/sendVideo", timeout=300,
                              data={"chat_id": chat, "caption": caption[:1000], "supports_streaming": "true"},
                              files={"video": f}))
    return r.json().get("ok")


def post_all(path, title, desc, tags):
    caption = f"{title}\n\n{desc}\n\n{make_hashtags(tags)}"
    jobs = (
        ("Facebook", post_facebook, ["META_PAGE_ID", "META_PAGE_TOKEN"]),
        ("Instagram", post_instagram, ["IG_USER_ID", "META_PAGE_TOKEN"]),
        ("Telegram", send_telegram, ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]),
    )
    for name, fn, needs in jobs:
        if not all(os.environ.get(k) for k in needs):
            print(f"{name}: skipped (secrets not set)")
            continue
        try:
            print(f"{name}: OK ->", fn(path, caption))
        except Exception as e:
            print(f"{name}: FAILED ->", e)
