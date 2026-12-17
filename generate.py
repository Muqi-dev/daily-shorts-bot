"""Faceless Shorts bot (v2).
Topic -> simple-English script -> voice -> stock footage -> big subtitles -> background music
-> upload to YouTube -> post to Facebook / Instagram / TikTok / Telegram -> status report on Telegram.
Change the SETTINGS block below to change niche, voice or music volume."""
import os, json, re, random, subprocess, asyncio, textwrap, pathlib, time, glob, shutil
import requests
from post_social import post_all, short_reason, make_hashtags

# ======================= SETTINGS =======================
NICHES = [
    "Mystery and unsolved history",
    "Science and space",
    "Psychology and the human mind",
    "Technology and artificial intelligence",
]
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
PEXELS_KEY = os.environ["PEXELS_API_KEY"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
VOICE = os.environ.get("VOICE", "en-US-GuyNeural")
RATE = os.environ.get("VOICE_RATE", "+0%")
PRIVACY = os.environ.get("PRIVACY", "private")
UPLOAD = os.environ.get("UPLOAD", "true").lower() == "true"
MUSIC_VOLUME = os.environ.get("MUSIC_VOLUME", "0.12")
# =========================================================

UA = {"User-Agent": "faceless-shorts-bot/2.0"}
W = pathlib.Path("work")
W.mkdir(exist_ok=True)
HIST = pathlib.Path("history.json")


def find_font():
    for q in ("Montserrat:style=ExtraBold", "Montserrat:bold"):
        try:
            p = subprocess.check_output(["fc-match", "-f", "%{file}", q]).decode().strip()
            if p and "ontserrat" in p and os.path.exists(p):
                return p
        except Exception:
            pass
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def safe_font(path):
    """Copies the font to a plain path (brackets or colons in a font file name break ffmpeg filters)."""
    dst = W / "font.ttf"
    shutil.copyfile(path, dst)
    return str(dst)


FONT = safe_font(os.environ.get("FONT") or find_font())


def gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    last = None
    for i in range(4):
        try:
            r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY}, timeout=90, json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8}})
            if r.status_code == 200:
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            last = f"{r.status_code} {r.text[:200]}"
        except Exception as e:
            last = str(e)
        time.sleep(20 * (i + 1))
    raise RuntimeError("Gemini failed: " + str(last))


def wiki(title):
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=30, params={
        "action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": title, "format": "json"})
    p = next(iter(r.json()["query"]["pages"].values()))
    return "" if "missing" in p else p.get("extract", "")[:6000]


def pick_topic(history):
    used = ", ".join(history[-80:]) or "none"
    for _ in range(4):
        niche = random.choice(NICHES)
        d = gemini(f'Niche: {niche}. Suggest ONE fascinating, specific topic that has its own English Wikipedia article. '
                   f'Pick something regular people find relatable or curious. '
                   f'Do not repeat any of these: {used}. Return JSON: {{"wiki_title": "exact Wikipedia article title"}}')
        title = d["wiki_title"]
        text = wiki(title)
        if len(text) > 600 and title not in history:
            return title, text
    raise RuntimeError("no topic found")


def write_script(title, source):
    s = gemini(f"""You write narration for YouTube Shorts and Reels that everyday people enjoy.
RULES:
- Use ONLY facts found in SOURCE. Never add dates, numbers or claims that are not in SOURCE.
- Write like you talk to a friend. Easy English (6th grade level). Short sentences, 12 words max.
- Light slang is fine (weird, wild, crazy, kinda, here's the thing) but keep it clean and easy for people who learned English as a second language.
- No hard words. If you must use a science word, explain it in plain words right away.
- Scene 1 (max 9 words): a relatable hook that makes people stop scrolling.
- Scene 2 (max 10 words): a simple payoff teaser inside the first 5 seconds, like "Here's what's really going on."
- Middle scenes: the story or facts, one simple idea per scene.
- Last scene: ONE short question that makes people comment, like "Has this ever happened to you?"
- About 40 seconds in total (100 to 115 words), 7 to 9 scenes.
Topic: {title}.
Each scene has "text" (1-2 short spoken sentences) and "keyword" (a concrete 2-3 word English stock-footage search term, no people's names).
Return JSON: {{"title": "max 60 chars, simple words, makes people curious, no hashtags", "description": "2 easy sentences", "tags": ["5-8 tags"], "scenes": [{{"text": "", "keyword": ""}}]}}
SOURCE:
{source}""")
    scenes = [sc for sc in s["scenes"] if sc.get("text", "").strip()][:9]
    if not scenes:
        raise RuntimeError("Gemini returned no scenes")
    if not scenes[-1]["text"].strip().endswith("?"):
        scenes.append({"text": "What do you think? Tell me in the comments.", "keyword": scenes[-1]["keyword"]})
    s["scenes"] = scenes
    return s


def tts(text, path):
    import edge_tts

    async def run():
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(path)

    for i in range(3):
        try:
            asyncio.run(run())
            if os.path.getsize(path) > 1000:
                return
        except Exception as e:
            print("edge-tts failed:", e)
            time.sleep(5)
    print("falling back to gTTS")
    from gtts import gTTS
    gTTS(text, lang="en").save(path)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


def pexels(keyword, out):
    for q in (keyword, "abstract background"):
        r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": PEXELS_KEY}, timeout=30,
                         params={"query": q, "orientation": "portrait", "per_page": 8})
        vids = r.json().get("videos", []) if r.status_code == 200 else []
        if vids:
            v = random.choice(vids[:5])
            files = [f for f in v["video_files"] if f.get("width") and f["width"] >= 540 and f.get("file_type") == "video/mp4"]
            files.sort(key=lambda f: abs(f["width"] - 720))
            f = (files or v["video_files"])[0]
            open(out, "wb").write(requests.get(f["link"], timeout=180).content)
            return
    raise RuntimeError("no footage for " + keyword)


def render_scene(i, scene):
    voice, clip, out = W / f"v{i}.mp3", W / f"c{i}.mp4", W / f"s{i}.mp4"
    tts(scene["text"], str(voice))
    d = dur(str(voice)) + 0.3
    pexels(scene["keyword"], str(clip))
    lines = textwrap.wrap(scene["text"].upper(), 16)
    fs = min(52, int(560 / (0.82 * max(len(l) for l in lines))))
    lh = int(fs * 1.3)
    y0 = int(1280 * 0.5 - len(lines) * lh / 2)
    vf = "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30,setsar=1"
    for j, line in enumerate(lines):
        lf = W / f"cap{i}_{j}.txt"
        lf.write_text(line)
        vf += (f",drawtext=fontfile={FONT}:textfile={lf}:expansion=none:fontcolor=0xFFE600:fontsize={fs}:"
               f"borderw=5:bordercolor=black:shadowcolor=black@0.6:shadowx=3:shadowy=3:"
               f"x=(w-text_w)/2:y={y0 + j * lh}")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(clip), "-i", str(voice),
                    "-t", f"{d:.2f}", "-vf", vf, "-af", "apad", "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", str(out)], check=True)
    return out.name


def make_ambient(seconds, out):
    """Makes a soft, calm background pad with ffmpeg (no copyright issues) when /music has no files."""
    s = f"{seconds:.1f}"
    fc = ("[0][1][2]amix=inputs=3:normalize=0,tremolo=f=0.15:d=0.5,lowpass=f=900[pad];"
          "[pad][3]amix=inputs=2:weights=1 0.5:normalize=0,volume=2.0")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", f"sine=frequency=110:duration={s}",
                    "-f", "lavfi", "-i", f"sine=frequency=164.81:duration={s}",
                    "-f", "lavfi", "-i", f"sine=frequency=220:duration={s}",
                    "-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.05:duration={s}",
                    "-filter_complex", fc, "-c:a", "libmp3lame", out], check=True)
    return out


def add_music(video, out):
    """Mixes a random royalty-free track from the /music folder quietly under the voice."""
    tracks = [p for ext in ("mp3", "wav", "m4a", "ogg") for p in glob.glob(f"music/*.{ext}")]
    d = dur(video)
    if tracks:
        track = random.choice(tracks)
    else:
        track = make_ambient(d + 3, str(W / "ambient.mp3"))
    fc = (f"[1:a]volume={MUSIC_VOLUME},afade=t=in:st=0:d=1.5,afade=t=out:st={max(d - 2, 0):.2f}:d=2[m];"
          "[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-stream_loop", "-1", "-i", track,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-t", f"{d:.2f}", out], check=True)
    print("Music:", os.path.basename(track))
    return out


def upload(path, title, desc, tags):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds)
    body = {"snippet": {"title": f"{title} #Shorts"[:100], "description": f"{desc}\n\n{make_hashtags(tags)}",
                        "tags": tags, "categoryId": "27"},
            "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True, chunksize=-1))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]


def main():
    history = json.loads(HIST.read_text()) if HIST.exists() else []
    topic, source = pick_topic(history)
    print("Topic:", topic)
    s = write_script(topic, source)
    names = [render_scene(i, sc) for i, sc in enumerate(s["scenes"])]
    (W / "list.txt").write_text("".join(f"file '{n}'\n" for n in names))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(W / "list.txt"),
                    "-c", "copy", "-movflags", "+faststart", "raw.mp4"], check=True)
    if add_music("raw.mp4", "final.mp4") == "raw.mp4":
        os.replace("raw.mp4", "final.mp4")
    print("Video ready, length", dur("final.mp4"))

    yt_error = None
    if UPLOAD:
        results = {}
        try:
            vid = upload("final.mp4", s["title"], s["description"], s["tags"])
            results["YouTube"] = ("OK", "https://youtube.com/shorts/" + vid)
            print("YouTube video id:", vid)
        except Exception as e:
            yt_error = e
            results["YouTube"] = ("FAILED", short_reason(e))
            print("YouTube FAILED:", e)
        post_all("final.mp4", s["title"], s["description"], s["tags"], results)
    history.append(topic)
    HIST.write_text(json.dumps(history[-300:], indent=1))
    if yt_error:
        raise yt_error


if __name__ == "__main__":
    main()
