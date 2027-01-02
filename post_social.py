"""Posts final.mp4 to Facebook Page Reels, Instagram Reels, TikTok (via Buffer) and Telegram.
Every platform is optional: if its secrets are missing it is skipped.
One platform failing never stops the others."""
import os, re, time, json, base64, datetime, requests

GV = os.environ.get("GRAPH_VERSION", "v24.0")
G = f"https://graph.facebook.com/{GV}"


def graph_error(r):
    """Formats a Graph API error with code/subcode so reports name the exact
    failure (e.g. code 190 = token expired/invalid) instead of just FAILED.
    Never includes token values."""
    try:
        e = r.json().get("error", {})
    except Exception:
        e = {}
    if e:
        parts = [f"Graph error code={e.get('code')}"]
        if e.get("error_subcode"):
            parts.append(f"subcode={e['error_subcode']}")
        if e.get("type"):
            parts.append(f"type={e['type']}")
        msg = e.get("message", "")
        if e.get("error_user_msg"):
            msg += " | " + e["error_user_msg"]
        parts.append(msg)
        if e.get("fbtrace_id"):
            parts.append(f"(fbtrace {e['fbtrace_id']})")
        return " ".join(str(x) for x in parts if x)
    return f"HTTP {r.status_code}: {r.text[:300]}"


def chk(r):
    if r.status_code >= 300:
        raise RuntimeError(graph_error(r))
    return r


def preflight_meta():
    """Logs whose token this is and whether the Page/IG ids are reachable,
    before uploading. IDs and names only, never token values. Non-fatal:
    posting is still attempted so a preflight hiccup cannot block a post."""
    tok = os.environ.get("META_PAGE_TOKEN")
    if not tok:
        print("Meta preflight: META_PAGE_TOKEN not set, Facebook/Instagram will be skipped")
        return
    page = os.environ.get("META_PAGE_ID", "")
    if page and not page.isdigit():
        print(f"Meta preflight WARNING: META_PAGE_ID={page!r} is not numeric; "
              "it should be the numeric Page ID, not a username/profile link")
    checks = [("token owner (/me)", f"{G}/me", {"fields": "id,name"})]
    if page:
        checks.append(("Facebook Page", f"{G}/{page}", {"fields": "id,name"}))
    ig = os.environ.get("IG_USER_ID")
    if ig:
        checks.append(("Instagram account", f"{G}/{ig}", {"fields": "id,username"}))
    for label, url, params in checks:
        try:
            r = requests.get(url, params=dict(params, access_token=tok), timeout=30)
            if r.status_code < 300:
                j = r.json()
                print(f"Meta preflight OK: {label} id={j.get('id')} name={j.get('name') or j.get('username')}")
            else:
                print(f"Meta preflight FAILED: {label}: {graph_error(r)}")
        except Exception as e:
            print(f"Meta preflight FAILED: {label}: {e}")


def make_hashtags(tags):
    extra = ["#" + re.sub(r"[^A-Za-z0-9]", "", t.title()) for t in tags[:5]]
    base = ["#Shorts", "#Facts", "#DidYouKnow"]
    return " ".join(dict.fromkeys(base + [h for h in extra if len(h) > 2]))


def post_facebook(path, caption, state=None):
    state = state if state is not None else {}
    page, tok = os.environ["META_PAGE_ID"], os.environ["META_PAGE_TOKEN"]
    r = chk(requests.post(f"{G}/{page}/video_reels", data={"upload_phase": "start", "access_token": tok}, timeout=60))
    j = r.json()
    vid, up = j["video_id"], j["upload_url"]
    state.update(video_id=vid, phase="uploading")
    print(f"Facebook: upload session started, video_id={vid}")
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        chk(requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, data=f, timeout=600))
    state["phase"] = "finish_sent"  # after this a retry could duplicate
    chk(requests.post(f"{G}/{page}/video_reels", timeout=120, data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": caption, "access_token": tok}))
    state["phase"] = "published"
    print(f"Facebook: published, video_id={vid}")
    return vid


def post_instagram(path, caption, state=None):
    state = state if state is not None else {}
    ig, tok = os.environ["IG_USER_ID"], os.environ["META_PAGE_TOKEN"]
    r = chk(requests.post(f"{G}/{ig}/media", timeout=60, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200],
        "share_to_feed": "true", "access_token": tok}))
    j = r.json()
    cid, up = j["id"], j["uri"]
    state.update(container_id=cid, phase="uploading")
    print(f"Instagram: upload container created, id={cid}")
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
    state["phase"] = "publish_sent"  # after this a retry could duplicate
    r = chk(requests.post(f"{G}/{ig}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60))
    state["phase"] = "published"
    return r.json().get("id")


TRANSIENT_HINTS = ("timeout", "timed out", "connection", "temporarily",
                   "processing failed", "request processing failed",
                   "rate limit", "too many", "http 5", "code=1 ",
                   "code=2 ", "unknown error", "service unavailable")


def is_transient(error):
    text = str(error).lower()
    return any(h in text for h in TRANSIENT_HINTS)


def post_with_retry(name, fn, path, caption, attempts=3):
    """Up to 2 retries on transient Meta failures (v4.9 audit: one
    Instagram failure used to lose the platform for that video).
    Duplicate guard: once the publish/finish call has been sent, a
    failure is ambiguous, so we never retry past that point."""
    last = None
    for attempt in range(1, attempts + 1):
        state = {}
        try:
            return fn(path, caption, state)
        except Exception as e:
            last = e
            if state.get("phase") in ("finish_sent", "publish_sent"):
                print(f"{name}: publish call sent but result unknown ({e}); "
                      "NOT retrying (duplicate guard) - check the account",
                      flush=True)
                raise
            if attempt < attempts and is_transient(e):
                wait = 20 * attempt
                print(f"{name}: transient failure ({e}); retry "
                      f"{attempt}/{attempts - 1} in {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise
    raise last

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
    """Turns a long API error into one readable line, keeping the Graph
    error code/subcode so the Telegram report names the exact failure."""
    s = str(e)
    if s.startswith("Graph error"):
        msg = s
    else:
        m = re.search(r'"message"\s*:\s*"([^"]+)"', s)
        msg = m.group(1) if m else s
    if "code=190" in s or '"code":190' in s:
        msg = "Meta token invalid/expired: make a new System User token and update the META_PAGE_TOKEN secret. " + msg
    elif "code=100" in s:
        msg = "Meta rejected a parameter: check META_PAGE_ID is the numeric Page ID and IG_USER_ID is correct. " + msg
    elif "code=200" in s or "code=10 " in s:
        msg = "Meta permission missing: the token needs pages_manage_posts / instagram_content_publish. " + msg
    return msg[:350]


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
    preflight_meta()
    caption = f"{title}\n\n{desc}\n\n{make_hashtags(tags)}"
    jobs = (
        ("Facebook", lambda p, c: post_with_retry("Facebook", post_facebook, p, c),
         ["META_PAGE_ID", "META_PAGE_TOKEN"]),
        ("Instagram", lambda p, c: post_with_retry("Instagram", post_instagram, p, c),
         ["IG_USER_ID", "META_PAGE_TOKEN"]),
        ("TikTok", post_tiktok_buffer, ["BUFFER_API_KEY"]),
        ("Telegram video", send_telegram, ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]),
    )
    for name, fn, needs in jobs:
        if not all(os.environ.get(k) for k in needs):
            print(f"{name}: skipped (secrets not set)")
            results[name] = ("SKIPPED", "secrets not set")
            continue
        try:
            posted_id = fn(path, caption)
            print(f"{name}: OK ->", posted_id)
            # Keep the post ID in results so the analytics record can join
            # views to this exact post later.
            results[name] = ("OK", f"queued in Buffer, id={posted_id}" if name == "TikTok"
                             else str(posted_id or ""))
        except Exception as e:
            print(f"{name}: FAILED ->", e)
            results[name] = ("FAILED", short_reason(e))
    send_report(title, results)
    return results
