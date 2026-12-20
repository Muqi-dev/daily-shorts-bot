"""Faceless Shorts bot (v4) — Vyntra / daily-shorts-bot.
Topic -> simple-English script -> voice -> stock footage -> big subtitles -> background music
-> upload to YouTube -> post to Facebook / Instagram / TikTok / Telegram -> status report on Telegram.

v3 changes (2026-12-20, from Facebook retention feedback + the failed morning run):
1. Topic picker can no longer die with "no topic found": Gemini only suggests search
   phrases, real titles come from Wikipedia search, every try is logged, and a random
   long-article fallback guarantees a topic.
2. Music is level-matched to the voice (MUSIC_GAP_DB below the voice, default 12 dB)
   instead of a fixed quiet volume; with an empty music/ folder a real chord pad
   (Am-F-C-G + soft bells + reverb) is generated instead of a beep-like sine tone.
3. Hook/retention: the first visual changes within ~1.4s, other scenes cut at least
   every ~3s, every shot zooms in (16% on the first), footage must be busy/moving
   (never an empty room/desk/green screen), scene 1 text is 4-7 words starting with
   "You", scene 2 is the twist, and voice + text start on frame 1.

v4 changes (2026-12-20, handler improvements):
4. Stronger hook: scene 1 must feel personal with threat/curiosity ("Your brain
   is lying to you right now"), validated in code with one Gemini rewrite retry.
5. Pace: voice +8% by default, tighter scene pads, script length calibrated to
   land a typical render at 28-34 seconds.
6. Word-by-word karaoke captions (spoken word yellow, rest white) synced from
   Edge-TTS word boundaries, with proportional timing and whole-line fallbacks.
7. Loop ending: last line is a question that connects back to the hook.
8. Analytics record per video (topic, niche, hook, duration, per-platform IDs)
   stored inside history.json, the only file the workflow commits.
9. Monetization safety: paraphrase-only script prompt, YouTube synthetic-media
   disclosure, AI disclosure line in the description.

Change the SETTINGS block below to change niche, voice or music level."""
import os, json, re, math, random, subprocess, asyncio, textwrap, pathlib, time, glob, shutil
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
RATE = os.environ.get("VOICE_RATE", "+8%")
PRIVACY = os.environ.get("PRIVACY", "private")
UPLOAD = os.environ.get("UPLOAD", "true").lower() == "true"
# Music sits this many dB below the measured voice level. Smaller = louder music
# (9 = clearly audible, 16 = very soft). Default 12.
try:
    MUSIC_GAP_DB = float(os.environ.get("MUSIC_GAP_DB", "12"))
except ValueError:
    MUSIC_GAP_DB = 12.0
# =========================================================

UA = {"User-Agent": "faceless-shorts-bot/3.0"}
W = pathlib.Path("work")
W.mkdir(exist_ok=True)
HIST = pathlib.Path("history.json")
USED_FOOTAGE_IDS = set()  # never reuse the same stock clip twice in one video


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


# ============================ TOPIC PICKER ============================
BAD_TITLE_PREFIXES = ("list of", "index of", "outline of", "glossary of",
                      "timeline of", "lists of", "category:", "wikipedia:", "help:", "portal:")


def _norm(title):
    return re.sub(r"\s+", " ", str(title).strip().lower())


def bad_title_reason(title, is_disambiguation=False):
    """Returns a reject reason for unusable article titles, else None."""
    t = _norm(title)
    if not t:
        return "empty title"
    if is_disambiguation or t.endswith("(disambiguation)"):
        return "disambiguation page"
    if t.endswith(("(surname)", "(given name)")):
        return "name page, not a topic"
    for p in BAD_TITLE_PREFIXES:
        if t.startswith(p):
            return f"bad title prefix '{p}'"
    if re.fullmatch(r"[\d\s\-–—]+", t):
        return "date/number-only title"
    return None


def _wiki_query(params):
    params = dict(params, action="query", format="json", formatversion=2)
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=30, params=params)
    r.raise_for_status()
    return r.json()


def _pages_to_candidates(pages):
    out = []
    for p in pages or []:
        if "missing" in p:
            continue
        out.append({
            "title": p.get("title", ""),
            "text": (p.get("extract") or "")[:6000],
            "disambiguation": "disambiguation" in (p.get("pageprops") or {}),
            "index": p.get("index", 999),
        })
    return sorted(out, key=lambda c: c["index"])


def wiki_search(phrase, limit=8):
    """Real Wikipedia articles matching a search phrase, best match first."""
    data = _wiki_query({
        "generator": "search", "gsrsearch": phrase, "gsrnamespace": 0, "gsrlimit": limit,
        "prop": "pageprops", "redirects": 1,
    })
    return _pages_to_candidates((data.get("query") or {}).get("pages"))


def wiki_random(limit=10):
    """Random real Wikipedia articles (topic fallback so a run never dies on topic)."""
    data = _wiki_query({
        "generator": "random", "grnnamespace": 0, "grnlimit": limit,
        "prop": "pageprops", "redirects": 1,
    })
    return _pages_to_candidates((data.get("query") or {}).get("pages"))


def wiki_extract(title):
    """Full plain-text extract for one article. Returns (resolved_title, text)."""
    data = _wiki_query({"prop": "extracts", "explaintext": 1, "redirects": 1, "titles": title})
    pages = (data.get("query") or {}).get("pages") or []
    if not pages or "missing" in pages[0]:
        return title, ""
    return pages[0].get("title", title), (pages[0].get("extract") or "")[:6000]


def _judge(candidate, history_norm, phrase):
    """Logs one topic try. Title checks first (no API call wasted on bad titles),
    then the extract is fetched and its length judged. On accept, candidate
    carries the resolved title and text. Returns True/False."""
    title = candidate["title"]
    reason = bad_title_reason(title, candidate.get("disambiguation"))
    if reason is None and _norm(title) in history_norm:
        reason = "already in history"
    if reason is not None:
        print(f"topic try: phrase={phrase!r} title={title!r} chars=0 reject: {reason}", flush=True)
        return False
    if not candidate.get("text"):
        try:
            resolved, text = wiki_extract(title)
        except Exception as e:
            print(f"topic try: phrase={phrase!r} title={title!r} chars=0 reject: extract failed: {e}", flush=True)
            return False
        candidate["title"], candidate["text"] = resolved, text
        if _norm(resolved) in history_norm:
            print(f"topic try: phrase={phrase!r} title={resolved!r} chars={len(text)} "
                  f"reject: already in history (redirect)", flush=True)
            return False
    chars = len(candidate["text"])
    if chars <= 600:
        print(f"topic try: phrase={phrase!r} title={candidate['title']!r} chars={chars} "
              f"reject: article too short", flush=True)
        return False
    print(f"topic try: phrase={phrase!r} title={candidate['title']!r} chars={chars} ACCEPT", flush=True)
    return True


def pick_topic(history):
    """Gemini suggests search phrases only; Wikipedia search supplies real titles.
    Up to 6 rounds, then a random-article fallback. Essentially never raises."""
    history_norm = {_norm(t) for t in history}
    used = ", ".join(history[-80:]) or "none"
    for attempt in range(6):
        niche = random.choice(NICHES)
        try:
            d = gemini(f'Niche: {niche}. Suggest 4 short search phrases (2-5 words each) for '
                       f'fascinating, specific topics regular people find relatable or curious. '
                       f'These are search phrases, NOT exact article titles. '
                       f'Do not repeat any of these topics: {used}. '
                       f'Return JSON: {{"phrases": ["phrase one", "phrase two", "phrase three", "phrase four"]}}')
            phrases = d.get("phrases") if isinstance(d, dict) else None
            if not isinstance(phrases, list) or not phrases:
                print(f"topic try: attempt={attempt + 1} Gemini returned no phrases: {str(d)[:160]}", flush=True)
                continue
        except Exception as e:
            print(f"topic try: attempt={attempt + 1} Gemini failed ({e}); will use fallback if needed", flush=True)
            continue
        for phrase in phrases[:4]:
            phrase = str(phrase).strip()
            if not phrase:
                continue
            try:
                candidates = wiki_search(phrase)
            except Exception as e:
                print(f"topic try: phrase={phrase!r} Wikipedia search failed: {e}", flush=True)
                continue
            if not candidates:
                print(f"topic try: phrase={phrase!r} title=None chars=0 reject: no search results", flush=True)
            for cand in candidates:
                if _judge(cand, history_norm, phrase):
                    return cand["title"], cand["text"]
    # Final fallback: random long articles. A posted video beats a failed run.
    print("topic try: all phrase rounds failed, using random-article fallback", flush=True)
    best = None
    for round_no in range(6):
        try:
            candidates = wiki_random(10)
        except Exception as e:
            print(f"topic try: phrase='(random fallback)' Wikipedia random failed: {e}", flush=True)
            time.sleep(5)
            continue
        for cand in candidates:
            if _judge(cand, history_norm, "(random fallback)"):
                if len(cand["text"]) > 1500:
                    return cand["title"], cand["text"]
                if best is None or len(cand["text"]) > len(best["text"]):
                    best = cand
        if best is not None and round_no >= 1:
            break
    if best is not None:
        print(f"topic try: fallback accepted shorter article {best['title']!r} chars={len(best['text'])}", flush=True)
        return best["title"], best["text"]
    raise RuntimeError("no topic found even after random fallback (Wikipedia unreachable?)")


# ============================ SCRIPT ============================
BANNED_KEYWORD_WORDS = ("empty", "desk", "green screen", "greenscreen", "blank", "office room",
                        "empty room", "wall", "background", "abstract", "still life", "no people")
BUSY_FALLBACK_KEYWORDS = ["hand scrolling phone", "crowd walking city", "city traffic night",
                          "people talking cafe", "train station crowd", "busy street people"]


def sanitize_keyword(keyword, scene_index=0):
    """Footage must be busy and moving. Empty/static subjects kill retention."""
    kw = re.sub(r"\s+", " ", str(keyword or "").strip().lower())
    if not kw or any(b in kw for b in BANNED_KEYWORD_WORDS):
        replacement = BUSY_FALLBACK_KEYWORDS[scene_index % len(BUSY_FALLBACK_KEYWORDS)]
        print(f"keyword fix: scene {scene_index} {keyword!r} -> {replacement!r} (busy/moving required)", flush=True)
        return replacement
    return kw


HOOK_TENSION_WORDS = ("lying", "lie", "hiding", "watching", "trick", "brain", "phone",
                      "bots", "never", "always", "secret", "wrong", "fake", "control",
                      "stealing", "listening", "following", "danger", "warning", "stop",
                      "can't", "cannot", "nobody", "everyone", "trapped", "fooled",
                      "hacked", "spying", "dead", "killing", "disappearing", "forgot")
GENERIC_ENDINGS = ("what do you think", "tell me in the comments", "comment below",
                   "let me know", "what are your thoughts")


def validate_hook(text):
    """Returns a reject reason for a weak scene-1 hook, else None. A strong hook
    is personal (You/Your), 4-7 words, and carries threat or curiosity."""
    words = re.findall(r"[A-Za-z']+", str(text or ""))
    if not words:
        return "empty hook"
    if words[0].lower() not in ("you", "your"):
        return "does not start with You/Your"
    if not (4 <= len(words) <= 7):
        return f"{len(words)} words, need 4-7"
    low = " " + " ".join(w.lower() for w in words) + " "
    if not any(f" {w} " in low or f" {w}" in low for w in HOOK_TENSION_WORDS) and "?" not in str(text):
        return "no threat/curiosity word (too general)"
    return None


def validate_loop_ending(scenes):
    """Last scene must be a question that connects back to the hook, so the
    video loops instead of dead-ending. Returns a reject reason or None."""
    if not scenes:
        return "no scenes"
    last = scenes[-1]["text"].strip()
    if not last.endswith("?"):
        return "last scene is not a question"
    if any(g in last.lower() for g in GENERIC_ENDINGS):
        return "generic ending, does not loop back to the hook"
    hook_words = {w.lower() for w in re.findall(r"[A-Za-z']+", scenes[0]["text"])
                  if len(w) > 3 and w.lower() not in ("your", "this", "that", "with")}
    last_words = {w.lower() for w in re.findall(r"[A-Za-z']+", last)}
    if hook_words and not (hook_words & last_words) and "you" not in last_words:
        return "ending question does not connect to the hook"
    return None


def script_word_count(scenes):
    return sum(len(re.findall(r"[A-Za-z0-9']+", sc["text"])) for sc in scenes)


def _script_once(title, source, feedback=""):
    s = gemini(f"""You write narration for YouTube Shorts and Reels that everyday people in the US enjoy.
RULES:
- Use ONLY facts found in SOURCE. Never add dates, numbers or claims that are not in SOURCE.
- PARAPHRASE everything in your own simple words. Never copy sentences or phrases from SOURCE.
- Write like you talk to a friend. Easy English (6th grade level). Short sentences, 12 words max.
- Light slang is fine (weird, wild, crazy, kinda, here's the thing) but keep it clean and easy for people who learned English as a second language.
- No hard words. If you must use a science word, explain it in plain words right away.
- Scene 1 (4 to 7 words ONLY): MUST start with "You" or "Your" and feel like a warning
  or a secret about the viewer, like "Your brain is lying to you", "You talk to bots
  every day", "Your phone is watching you". It must carry threat or curiosity, never a
  general fact. Never lines like "What if the internet is fake?" Voice starts frame 1.
- Scene 2 (max 7 words): the twist, like "And you can't tell." Together scenes 1-2 give
  a clear payoff promise inside the first 5 seconds.
- Middle scenes: the story or facts, one simple idea per scene, fastest payoff first.
- Last scene: ONE short question that LOOPS back to scene 1, reusing its key words,
  like hook "Your brain is lying to you" -> ending "So is your brain lying to you too?"
  Never generic endings like "What do you think?" No outro, no goodbye.
- 75 to 95 words total, 6 to 8 scenes. This is strict: count the words.
- Title: max 60 chars, simple words, personal or curiosity-driven for a US audience,
  names the topic in words people would search. No hashtags in the title.
{feedback}Topic: {title}.
Each scene has "text" (1-2 short spoken sentences) and "keyword" (a 3-4 word English
stock-footage search for BUSY, MOVING action, like "hand scrolling phone",
"crowd walking city", "waves crashing rocks"). NEVER an empty room, clean desk,
green screen, blank wall or still background. Scene 1 gets the strongest, most
eye-catching moving visual of the whole video. No people's names in keywords.
Return JSON: {{"title": "", "description": "2 easy sentences", "tags": ["5-8 tags"], "scenes": [{{"text": "", "keyword": ""}}]}}
SOURCE:
{source}""")
    if not isinstance(s, dict):
        raise RuntimeError("Gemini returned a non-object script")
    scenes = [sc for sc in s.get("scenes", []) if isinstance(sc, dict) and str(sc.get("text", "")).strip()][:8]
    if not scenes:
        raise RuntimeError("Gemini returned no scenes")
    for i, sc in enumerate(scenes):
        sc["text"] = str(sc["text"]).strip()
        sc["keyword"] = sanitize_keyword(sc.get("keyword"), i)
    s["scenes"] = scenes
    s["title"] = (str(s.get("title") or title).strip()[:60]) or title
    s["description"] = str(s.get("description") or f"A quick look at {title}.").strip()
    tags = s.get("tags")
    s["tags"] = [str(t) for t in tags if str(t).strip()][:8] if isinstance(tags, list) and tags else ["facts", "did you know", title]
    return s


def write_script(title, source):
    """One script attempt, plus one rewrite retry if the hook is weak, the
    ending does not loop, or the length is off target. Never blocks the post:
    after the retry the best attempt is used and the problem logged."""
    s = _script_once(title, source)
    problems = []
    hook_reason = validate_hook(s["scenes"][0]["text"])
    if hook_reason:
        problems.append(f"scene 1 hook {s['scenes'][0]['text']!r} rejected: {hook_reason}")
    loop_reason = validate_loop_ending(s["scenes"])
    if loop_reason:
        problems.append(f"ending rejected: {loop_reason}")
    words = script_word_count(s["scenes"])
    if not (65 <= words <= 105):
        problems.append(f"script is {words} words, need 75-95")
    if problems:
        print("script retry: " + "; ".join(problems), flush=True)
        try:
            feedback = ("FIX THESE PROBLEMS from your last attempt: " + "; ".join(problems) +
                        ". Rewrite the whole script fixing them.\n")
            s2 = _script_once(title, source, feedback)
            if validate_hook(s2["scenes"][0]["text"]) is None or hook_reason is not None:
                s = s2
        except Exception as e:
            print(f"script retry failed ({e}); keeping first attempt", flush=True)
    hook_reason = validate_hook(s["scenes"][0]["text"])
    if hook_reason:
        print(f"hook warning: {s['scenes'][0]['text']!r} ({hook_reason}); posting anyway", flush=True)
    if validate_loop_ending(s["scenes"]):
        # Guarantee a looping question ending without a dead-end card.
        s["scenes"][-1] = {"text": "Did you feel that too? Tell me below.",
                           "keyword": s["scenes"][-1]["keyword"]}
        print("ending fix: replaced non-looping ending with a loop question", flush=True)
    print(f"Script: {script_word_count(s['scenes'])} words, {len(s['scenes'])} scenes, "
          f"hook={s['scenes'][0]['text']!r}", flush=True)
    return s


NICHE_KEYWORDS = {
    "psychology": ("brain", "mind", "delusion", "memory", "dream", "psychology",
                   "procrastination", "pareidolia", "phantom", "syndrome", "illusion"),
    "mystery": ("mystery", "unsolved", "disappeared", "strange", "signal", "manuscript",
                "incident", "bloop", "ghost", "curse", "lost"),
    "space": ("space", "planet", "star", "ocean of", "voyager", "pillars", "galaxy",
              "moon", "mars", "universe", "astronaut", "rogue planet"),
    "tech": ("internet", "bots", "ai", "computer", "phone", "artificial", "robot",
             "switch", "technology", "online"),
    "history": ("history", "ancient", "war", "king", "century", "empire", "dead man's"),
}


def classify_niche(topic, title=""):
    text = f"{topic} {title}".lower()
    best, best_hits = "mystery", 0
    for niche, words in NICHE_KEYWORDS.items():
        hits = sum(1 for w in words if w in text)
        if hits > best_hits:
            best, best_hits = niche, hits
    return best


def tts(text, path):
    """Synthesises speech and returns word timings [(word, start_s, end_s), ...]
    from Edge-TTS word boundaries when available, else []. Captions fall back
    to proportional timing when this returns []."""
    import edge_tts

    async def run():
        boundaries = []
        try:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
        except TypeError:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE)
        with open(path, "wb") as f:
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    f.write(chunk["data"])
                elif chunk.get("type") == "WordBoundary":
                    start = chunk.get("offset", 0) / 1e7
                    end = start + chunk.get("duration", 0) / 1e7
                    boundaries.append((str(chunk.get("text", "")), start, end))
        return boundaries

    for i in range(3):
        try:
            boundaries = asyncio.run(run())
            if os.path.getsize(path) > 1000:
                return boundaries
        except Exception as e:
            print("edge-tts failed:", e)
            time.sleep(5)
    print("falling back to gTTS")
    from gtts import gTTS
    gTTS(text, lang="en").save(path)
    return []


def word_timings(text, boundaries, duration):
    """[(word, start, end)] covering the scene. Uses real TTS boundaries when
    they match the words, else spreads words proportionally to their length."""
    words = text.split()
    if not words:
        return []
    if boundaries and len(boundaries) >= max(1, len(words) - 2):
        out = []
        for i, w in enumerate(words):
            if i < len(boundaries):
                _, start, end = boundaries[i]
            else:
                start = out[-1][2] if out else 0.0
                end = start + 0.25
            out.append((w, max(0.0, start), max(end, start + 0.05)))
        return out
    weights = [len(re.sub(r"[^A-Za-z0-9']", "", w)) + 2 for w in words]
    total = sum(weights) or 1
    out, t = [], 0.0
    for w, weight in zip(words, weights):
        span = duration * weight / total
        out.append((w, t, t + span))
        t += span
    return out


def build_ass(text, boundaries, scene_duration):
    """ASS karaoke captions: spoken word yellow, rest white, bold, black
    outline, centred. Returns the ASS file content."""
    timings = word_timings(text.upper(), boundaries, max(scene_duration - 0.15, 0.5))
    lines, current, current_len = [], [], 0
    for word, start, end in timings:
        if current and current_len + len(word) + 1 > 16:
            lines.append(current)
            current, current_len = [], 0
        current.append((word, start, end))
        current_len += len(word) + 1
    if current:
        lines.append(current)
    body_lines = []
    for line in lines:
        parts = []
        for word, start, end in line:
            cs = max(5, int(round((end - start) * 100)))
            safe = word.replace("{", "(").replace("}", ")").replace("\\", "/")
            parts.append(f"{{\\k{cs}}}{safe}")
        body_lines.append(" ".join(parts))
    end_cs = int(scene_duration * 100)
    end_ts = f"0:{end_cs // 6000:02d}:{(end_cs // 100) % 60:02d}.{end_cs % 100:02d}"
    return (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        # Primary (sung) = yellow, Secondary (unsung) = white, outline black.
        "Style: Cap,Montserrat ExtraBold,54,&H0000E6FF,&H00FFFFFF,&H00000000,&H64000000,"
        "-1,0,0,0,100,100,0,0,1,5,2,5,40,40,0,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        f"Dialogue: 0,0:00:00.00,{end_ts},Cap,,0,0,0,,{{\\fad(0,60)}}" + "\\N".join(body_lines) + "\n"
    )


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


# ============================ FOOTAGE / RENDER ============================
def plan_shots(duration, first_scene=False):
    """Shot lengths for a scene: first scene changes within ~1.4s, others at
    least every ~3s, so the frame never sits still like a thumbnail."""
    limit = 1.4 if first_scene else 3.0
    n = max(1, math.ceil(duration / limit))
    each = duration / n
    return [each] * n


def pexels(keyword, out):
    """Downloads one busy portrait clip. Tries the keyword, then busy fallbacks.
    Never reuses a clip already used in this video. Raises only if all fail."""
    queries = [keyword] + [q for q in BUSY_FALLBACK_KEYWORDS if q != keyword]
    last_err = None
    for q in queries:
        try:
            r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": PEXELS_KEY}, timeout=30,
                             params={"query": q, "orientation": "portrait", "per_page": 15})
            vids = r.json().get("videos", []) if r.status_code == 200 else []
            if r.status_code != 200:
                last_err = f"Pexels HTTP {r.status_code} for {q!r}"
                print("footage warning:", last_err, flush=True)
        except Exception as e:
            last_err = f"Pexels search failed for {q!r}: {e}"
            print("footage warning:", last_err, flush=True)
            continue
        fresh = [v for v in vids if v.get("id") not in USED_FOOTAGE_IDS]
        for v in random.sample(fresh, len(fresh)) if fresh else []:
            files = [f for f in v.get("video_files", [])
                     if f.get("width") and 540 <= f["width"] <= 1440 and f.get("file_type") == "video/mp4"]
            files.sort(key=lambda f: abs(f["width"] - 720))
            if not files:
                continue
            try:
                resp = requests.get(files[0]["link"], timeout=180)
                resp.raise_for_status()
                if len(resp.content) < 50000:
                    continue
                pathlib.Path(out).write_bytes(resp.content)
                USED_FOOTAGE_IDS.add(v.get("id"))
                if q != keyword:
                    print(f"footage fallback: {keyword!r} -> {q!r}", flush=True)
                return out
            except Exception as e:
                last_err = f"download failed for {q!r}: {e}"
                print("footage warning:", last_err, flush=True)
                continue
    raise RuntimeError(f"no footage for {keyword!r} ({last_err})")


def render_shot(clip, out, seconds, zoom_total):
    """One shot: fill 720x1280 and zoom in smoothly for the whole shot."""
    frames = max(1, round(seconds * 30))
    try:
        clip_dur = dur(str(clip))
    except Exception:
        clip_dur = seconds
    start = random.uniform(0, max(0.0, clip_dur - seconds)) if clip_dur > seconds + 0.5 else 0.0
    vf = ("scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,fps=30,"
          f"zoompan=z='1+{zoom_total:.4f}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d=1:s=720x1280:fps=30,setsar=1")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}",
                    "-stream_loop", "-1", "-i", str(clip), "-t", f"{seconds:.2f}",
                    "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                    "-pix_fmt", "yuv420p", "-r", "30", str(out)], check=True)


def render_gradient_shot(out, seconds):
    """Last-resort moving visual if every footage download fails (never blocks the post)."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"gradients=size=720x1280:rate=30:duration={seconds:.2f}"
                          ":c0=0x0B1D3A:c1=0x3A0B2E:c2=0x0B3A2A:c3=0x2E2A0B:speed=0.02",
                    "-t", f"{seconds:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "26", "-pix_fmt", "yuv420p", "-r", "30", str(out)], check=True)


def render_scene(i, scene):
    voice, out = W / f"v{i}.mp3", W / f"s{i}.mp4"
    boundaries = tts(scene["text"], str(voice))
    voice_dur = dur(str(voice))
    d = voice_dur + 0.15  # tight pad: no dead air between scenes
    shots = plan_shots(d, first_scene=(i == 0))
    zoom = 0.16 if i == 0 else 0.08
    print(f"Scene {i}: {len(shots)} shot(s) x {shots[0]:.2f}s, zoom {zoom:.0%}, "
          f"keyword={scene['keyword']!r}, text={scene['text']!r}", flush=True)
    shot_files = []
    for j, shot_seconds in enumerate(shots):
        clip, shot = W / f"c{i}_{j}.mp4", W / f"shot{i}_{j}.mp4"
        try:
            pexels(scene["keyword"], str(clip))
            render_shot(clip, shot, shot_seconds, zoom if j == 0 else 0.08)
        except Exception as e:
            print(f"footage warning: scene {i} shot {j} failed ({e}); using moving gradient", flush=True)
            render_gradient_shot(shot, shot_seconds)
        shot_files.append(shot)
    visual = W / f"vis{i}.mp4"
    if len(shot_files) == 1:
        shutil.copyfile(shot_files[0], visual)
    else:
        lst = W / f"shots{i}.txt"
        lst.write_text("".join(f"file '{p.name}'\n" for p in shot_files))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-c", "copy", str(visual)], check=True)
    # Word-by-word karaoke captions via ASS; whole-line drawtext fallback if
    # libass is unavailable, so captions can never block the post.
    # Voice and text start on frame 1: no intro hold, no audio delay.
    ass_file = W / f"cap{i}.ass"
    ass_file.write_text(build_ass(scene["text"], boundaries, d))
    fonts_dir = str(pathlib.Path(FONT).parent)
    vf_ass = f"fps=30,setsar=1,ass={ass_file}:fontsdir={fonts_dir}"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(visual),
           "-i", str(voice), "-t", f"{d:.2f}", "-vf", vf_ass, "-af", "apad",
           "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "44100", "-ac", "2", str(out)]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=300)
    except Exception as e:
        print(f"caption warning: ASS karaoke failed for scene {i} ({e}); "
              "falling back to whole-line captions", flush=True)
        lines = textwrap.wrap(scene["text"].upper(), 16)
        fs = min(52, int(560 / (0.82 * max(len(l) for l in lines))))
        lh = int(fs * 1.3)
        y0 = int(1280 * 0.5 - len(lines) * lh / 2)
        vf = "fps=30,setsar=1"
        for j, line in enumerate(lines):
            lf = W / f"cap{i}_{j}.txt"
            lf.write_text(line)
            vf += (f",drawtext=fontfile={FONT}:textfile={lf}:expansion=none:fontcolor=0xFFE600:fontsize={fs}:"
                   f"borderw=5:bordercolor=black:shadowcolor=black@0.6:shadowx=3:shadowy=3:"
                   f"x=(w-text_w)/2:y={y0 + j * lh}")
        cmd[cmd.index(vf_ass)] = vf
        subprocess.run(cmd, check=True)
    return out.name


# ============================ MUSIC ============================
def mean_volume_db(path):
    """Mean loudness in dB via ffmpeg volumedetect, or None if unmeasurable/silent."""
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path),
                            "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=120)
        m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", p.stderr)
        if m:
            v = float(m.group(1))
            return v if v > -80 else None
    except Exception as e:
        print(f"music warning: could not measure {path}: {e}", flush=True)
    return None


def music_gain_db(voice_db, music_db, gap_db=MUSIC_GAP_DB):
    """Gain that puts music `gap_db` below the voice, clamped to sane limits."""
    gain = (voice_db - gap_db) - music_db
    return max(-30.0, min(24.0, gain))


def make_ambient(seconds, out):
    """Generates a soft chord pad (Am-F-C-G) with gentle bell notes and reverb.
    Used when music/ has no real tracks. No copyright issues, no beep-like sine."""
    try:
        import numpy as np
    except ImportError:
        return _make_ambient_ffmpeg(seconds, out)
    sr = 44100
    total = int(seconds * sr)
    # Am - F - C - G, frequencies in Hz (root position, warm register)
    chords = [[110.00, 164.81, 261.63],   # Am: A2 E3 C4
              [87.31, 174.61, 261.63],    # F:  F2 F3 C4
              [130.81, 196.00, 261.63],   # C:  C3 G3 C4
              [98.00, 196.00, 293.66]]    # G:  G2 G3 D4
    chord_len = 4.0
    fade = 1.2  # crossfade between chords
    mix = np.zeros((total, 2), dtype=np.float64)
    t_cache = {}
    pos, idx = 0.0, 0
    while pos < seconds:
        seg_len = min(chord_len + fade, seconds - pos)
        n = int(seg_len * sr)
        if n not in t_cache:
            t_cache[n] = np.arange(n) / sr
        t = t_cache[n]
        env = np.ones(n)
        a = min(int(fade * sr), n // 2)
        if a > 0:
            env[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
            env[-a:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(a) / a)
        sig = np.zeros(n)
        for f in chords[idx % len(chords)]:
            # Fundamental + soft harmonics + slow breathing tremolo: a pad, not a beep.
            sig += (np.sin(2 * np.pi * f * t)
                    + 0.35 * np.sin(2 * np.pi * 2 * f * t)
                    + 0.12 * np.sin(2 * np.pi * 3 * f * t)) / 1.47
            sig += 0.25 * np.sin(2 * np.pi * (f / 2) * t)  # sub root warmth
        sig *= env * (0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t))
        start = int(pos * sr)
        end = min(total, start + n)
        # Slight stereo width: right channel a few ms behind, a touch quieter.
        mix[start:end, 0] += sig[:end - start]
        lag = int(0.012 * sr)
        if end - start > lag:
            mix[start + lag:end, 1] += 0.92 * sig[:end - start - lag]
        pos += chord_len
        idx += 1
    # Sparse soft bell notes (A minor pentatonic), decaying like a music box.
    bells = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00]
    rng = random.Random(20261220)
    tpos = rng.uniform(0.5, 1.5)
    while tpos < seconds - 1:
        f = rng.choice(bells)
        n = int(2.5 * sr)
        t = np.arange(n) / sr
        bell = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2.76 * f * t)) \
            * np.exp(-3.0 * t) * 0.16
        start = int(tpos * sr)
        end = min(total, start + n)
        pan = rng.uniform(0.35, 0.65)
        mix[start:end, 0] += bell[:end - start] * (1 - pan)
        mix[start:end, 1] += bell[:end - start] * pan
        tpos += rng.uniform(2.0, 4.0)
    # Gentle FFT lowpass so nothing is harsh, then a simple generated reverb.
    for ch in range(2):
        x = mix[:, ch]
        spec = np.fft.rfft(x)
        freqs = np.fft.rfftfreq(len(x), 1 / sr)
        spec *= 1.0 / (1.0 + (freqs / 1400.0) ** 2)
        mix[:, ch] = np.fft.irfft(spec, len(x))
    ir_len = int(1.8 * sr)
    ir_t = np.arange(ir_len) / sr
    wet = np.zeros_like(mix)
    for ch in range(2):
        noise = np.random.default_rng(1000 + ch).standard_normal(ir_len)
        ir = noise * np.exp(-3.5 * ir_t)
        ir /= (np.sqrt(np.sum(ir ** 2)) + 1e-9)
        conv = np.fft.irfft(np.fft.rfft(mix[:, ch], total + ir_len) *
                             np.fft.rfft(ir, total + ir_len), total + ir_len)
        wet[:, ch] = conv[:total]
    mix = mix + 0.35 * wet
    # Overall fade in/out and peak-normalise to -3 dBFS.
    fade_n = min(int(1.5 * sr), total // 4)
    if fade_n > 0:
        ramp = np.linspace(0, 1, fade_n)
        mix[:fade_n] *= ramp[:, None]
        mix[-fade_n:] *= ramp[::-1][:, None]
    peak = np.max(np.abs(mix)) or 1.0
    mix *= 0.708 / peak
    import wave
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
    with wave.open(out, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out


def _make_ambient_ffmpeg(seconds, out):
    """Emergency pad if numpy is unavailable: layered chord tones + echo reverb."""
    s = f"{seconds:.1f}"
    fc = ("[0][1][2][3]amix=inputs=4:normalize=0,tremolo=f=0.12:d=0.4,lowpass=f=900,"
          "aecho=0.8:0.7:180|320:0.25|0.18,volume=1.6")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", f"sine=frequency=110:duration={s}",
                    "-f", "lavfi", "-i", f"sine=frequency=164.81:duration={s}",
                    "-f", "lavfi", "-i", f"sine=frequency=261.63:duration={s}",
                    "-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.03:duration={s}",
                    "-filter_complex", fc, "-c:a", "libmp3lame", out], check=True)
    return out


def add_music(video, out):
    """Mixes music under the voice at a measured level (MUSIC_GAP_DB below voice).
    Uses a random track from music/ if present, else the generated chord pad.
    Non-fatal: on any failure the voice-only video is used and the error logged."""
    try:
        tracks = [p for ext in ("mp3", "wav", "m4a", "ogg") for p in glob.glob(f"music/*.{ext}")]
        d = dur(video)
        track = random.choice(tracks) if tracks else make_ambient(d + 3, str(W / "ambient.wav"))
        voice_db = mean_volume_db(video)
        music_db = mean_volume_db(track)
        if voice_db is not None and music_db is not None:
            gain = music_gain_db(voice_db, music_db)
            print(f"Music: {os.path.basename(track)} (gain {gain:+.1f} dB, voice mean {voice_db:.1f} dB, "
                  f"music mean {music_db:.1f} dB, gap {MUSIC_GAP_DB:g} dB)", flush=True)
        else:
            gain = 0.0
            print(f"Music: {os.path.basename(track)} (gain +0.0 dB, levels unmeasurable: "
                  f"voice={voice_db}, music={music_db})", flush=True)
        fc = (f"[1:a]volume={gain:.2f}dB,afade=t=in:st=0:d=1.5,"
              f"afade=t=out:st={max(d - 2, 0):.2f}:d=2[m];"
              "[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
              "alimiter=limit=0.95[a]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video,
                        "-stream_loop", "-1", "-i", track,
                        "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-t", f"{d:.2f}", out], check=True)
        return out
    except Exception as e:
        print(f"Music FAILED ({e}); posting voice-only video", flush=True)
        return video


def upload(path, title, desc, tags):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds)
    body = {"snippet": {"title": f"{title} #Shorts"[:100],
                        "description": f"{desc}\n\nMade with AI voice and stock footage.\n\n{make_hashtags(tags)}",
                        "tags": tags, "categoryId": "27"},
            # Synthetic-media disclosure: AI voice + generated music.
            "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True, chunksize=-1))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]


def load_history():
    """history.json is the only file the workflow commits, so analytics records
    live inside it: {"topics": [...], "results": [...]}. Old format (a plain
    list of topic strings) is read transparently."""
    try:
        data = json.loads(HIST.read_text()) if HIST.exists() else []
    except Exception as e:
        print(f"history warning: could not read history.json ({e}); starting fresh", flush=True)
        return [], []
    if isinstance(data, list):
        return [str(t) for t in data], []
    if isinstance(data, dict):
        topics = [str(t) for t in data.get("topics", [])]
        results = [r for r in data.get("results", []) if isinstance(r, dict)]
        return topics, results
    print("history warning: unexpected history.json format; starting fresh", flush=True)
    return [], []


def save_history(topics, results):
    HIST.write_text(json.dumps({"topics": topics[-300:], "results": results[-300:]}, indent=1))


def main():
    history, past_results = load_history()
    topic, source = pick_topic(history)
    print("Topic:", topic)
    s = write_script(topic, source)
    print("Title:", s["title"])
    names = [render_scene(i, sc) for i, sc in enumerate(s["scenes"])]
    (W / "list.txt").write_text("".join(f"file '{n}'\n" for n in names))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(W / "list.txt"),
                    "-c", "copy", "-movflags", "+faststart", "raw.mp4"], check=True)
    if add_music("raw.mp4", "final.mp4") == "raw.mp4":
        os.replace("raw.mp4", "final.mp4")
    video_dur = dur("final.mp4")
    print("Video ready, length", video_dur)

    yt_error = None
    results = {}
    if UPLOAD:
        try:
            vid = upload("final.mp4", s["title"], s["description"], s["tags"])
            results["YouTube"] = ("OK", "https://youtube.com/shorts/" + vid)
            print("YouTube video id:", vid)
        except Exception as e:
            yt_error = e
            results["YouTube"] = ("FAILED", short_reason(e))
            print("YouTube FAILED:", e)
        post_all("final.mp4", s["title"], s["description"], s["tags"], results)
    # Analytics record: one row per video so views can later be joined to
    # topic/niche/hook and winning niches biased. No view numbers are stored
    # here (they are collected externally); IDs/status only.
    import datetime
    pkt = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))
    record = {
        "ts_pkt": pkt.strftime("%Y-%m-%d %H:%M"),
        "topic": topic,
        "niche": classify_niche(topic, s["title"]),
        "title": s["title"],
        "hook": s["scenes"][0]["text"],
        "duration_s": round(video_dur, 1),
        "upload": UPLOAD,
        "platforms": {name: {"status": st, "detail": detail}
                      for name, (st, detail) in results.items()},
    }
    print("Analytics record:", json.dumps(record), flush=True)
    history.append(topic)
    save_history(history, past_results + [record])
    if yt_error:
        raise yt_error


if __name__ == "__main__":
    main()
