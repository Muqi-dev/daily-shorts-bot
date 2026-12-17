"""Posts final.mp4 to Facebook Page Reels, Instagram Reels, TikTok (via Buffer) and Telegram.
Every platform is optional: if its secrets are missing it is skipped.
One platform failing never stops the others."""
import os, re, time, json, base64, datetime, requests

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


BUF_API = "https://api.buffer.com"
BUF_UP = "https://uploads.buffer.com"


def _b64(s):
    return base64.b64encode(s.encode()).decode()


def _gql(query):
    r = chk(requests.post(BUF_API, json={"query": query}, timeout=60, headers={
        "Authorization": "Bearer " + os.environ["BUFFER_API_KEY"], "Content-Type": "application/json"}))
    j = r.json()
    if j.get("errors"):
        raise RuntimeError("Buffer GraphQL error: " + json.dumps(j["errors"])[:400])
    return j["data"]


def post_tiktok_buffer(path, caption):
    """Posts the video to the TikTok channel connected in Buffer (Buffer publishes it for us)."""
    key = os.environ["BUFFER_API_KEY"]
    org = os.environ.get("BUFFER_ORG_ID")
    if not org:
        org = _gql("query { account { organizations { id } } }")["account"]["organizations"][0]["id"]
    channel = os.environ.get("BUFFER_CHANNEL_ID")
    if not channel:
        chans = _gql('query { channels(input: { organizationId: "%s" }) { id name service } }' % org)["channels"]
        match = [c for c in chans if str(c.get("service", "")).lower() == "tiktok"]
        if not match:
            raise RuntimeError("No TikTok channel in Buffer. Channels found: " + str([c.get("service") for c in chans]))
        if len(match) > 1:
            raise RuntimeError("Several TikTok channels in Buffer, so I will not guess. Set the BUFFER_CHANNEL_ID secret. Found: "
                               + ", ".join("%s (%s)" % (c.get("name"), c["id"]) for c in match))
        channel = match[0]["id"]

    size = os.path.getsize(path)
    meta = "filename %s,organizationId %s" % (_b64(os.path.basename(path)), _b64(org))
    with open(path, "rb") as f:
        r = chk(requests.post(BUF_UP + "/uploads", data=f, timeout=600, headers={
            "Authorization": "Bearer " + key, "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream",
            "Upload-Length": str(size), "Upload-Metadata": meta}))
    asset = r.json()
    asset_id = asset["id"]
    status = asset.get("status", "ready")
    delay = 5
    for _ in range(8):
        if status == "ready":
            break
        time.sleep(delay)
        d = _gql('query { assets(input: { organizationId: "%s", ids: ["%s"] }) { edges { node { id status } } } }' % (org, asset_id))
        edges = d["assets"]["edges"]
        status = edges[0]["node"]["status"] if edges else "missing"
        if status in ("failed", "missing"):
            raise RuntimeError("Buffer asset " + status)
        delay = min(delay * 2, 60)
    if status != "ready":
        raise RuntimeError("Buffer asset not ready: " + str(status))

    due = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=3)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    ai = "true" if os.environ.get("TIKTOK_AI_LABEL", "true").lower() == "true" else "false"
    text = caption.replace("#Shorts", "#fyp")[:2000]
    q = ('mutation { createPost(input: { text: %s, channelId: "%s", schedulingType: automatic, '
         'mode: customScheduled, dueAt: "%s", metadata: { tiktok: { isAiGenerated: %s } }, '
         'assets: [ { video: { id: "%s" } } ] }) '
         '{ ... on PostActionSuccess { post { id dueAt } } ... on MutationError { message } } }'
         % (json.dumps(text), channel, due, ai, asset_id))
    res = _gql(q)["createPost"]
    if "message" in res:
        raise RuntimeError("Buffer: " + res["message"])
    return res["post"]["id"]


def list_buffer_channels():
    """Prints every Buffer channel with its id, so you can copy the right TikTok channel id."""
    org = os.environ.get("BUFFER_ORG_ID") or _gql("query { account { organizations { id } } }")["account"]["organizations"][0]["id"]
    chans = _gql('query { channels(input: { organizationId: "%s" }) { id name displayName service } }' % org)["channels"]
    for c in chans:
        print("%s | name: %s | display: %s | id: %s" % (c.get("service"), c.get("name"), c.get("displayName"), c["id"]))


def short_reason(e):
    """Turns a long API error into one short readable line."""
    s = str(e)
    m = re.search(r'"message"\s*:\s*"([^"]+)"', s)
    msg = m.group(1) if m else s
    if '"code":190' in s or "OAuthException" in s:
        msg = "Meta token invalid/expired (code 190): make a new META_PAGE_TOKEN. " + msg
    return msg[:220]


def send_alert(text):
    """Sends a short text message to Telegram (needs the Telegram secrets)."""
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (tok and chat):
        return
    try:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                      data={"chat_id": chat, "text": text[:3500], "disable_web_page_preview": "true"}, timeout=30)
    except Exception:
        pass


def send_report(title, results):
    icon = {"OK": "\u2705", "FAILED": "\u274c", "SKIPPED": "\u23ed"}
    lines = [f"Shorts report: {title}", ""]
    for name, (status, detail) in results.items():
        lines.append(f"{icon.get(status, '')} {name}: {status}" + (f" - {detail}" if detail else ""))
    bad = [n for n, (s, _) in results.items() if s == "FAILED"]
    lines.append("")
    lines.append("Fix needed: " + ", ".join(bad) if bad else "All platforms OK.")
    send_alert("\n".join(lines))


def post_all(path, title, desc, tags, results=None):
    """Posts everywhere, fills `results` (name -> (status, detail)) and sends one status report to Telegram."""
    results = results if results is not None else {}
    caption = f"{title}\n\n{desc}\n\n{make_hashtags(tags)}"
    jobs = (
        ("Facebook", post_facebook, ["META_PAGE_ID", "META_PAGE_TOKEN"]),
        ("Instagram", post_instagram, ["IG_USER_ID", "META_PAGE_TOKEN"]),
        ("TikTok", post_tiktok_buffer, ["BUFFER_API_KEY"]),
        ("Telegram video", send_telegram, ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]),
    )
    for name, fn, needs in jobs:
        if not all(os.environ.get(k) for k in needs):
            print(f"{name}: skipped (secrets not set)")
            results[name] = ("SKIPPED", "secrets not set")
            continue
        try:
            print(f"{name}: OK ->", fn(path, caption))
            results[name] = ("OK", "queued in Buffer" if name == "TikTok" else "")
        except Exception as e:
            print(f"{name}: FAILED ->", e)
            results[name] = ("FAILED", short_reason(e))
    send_report(title, results)
    return results
