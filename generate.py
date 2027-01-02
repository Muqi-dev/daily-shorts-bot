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
5. Pace: deep narrator voice (en-US-ChristopherNeural) at +3%, pitch -5Hz,
   tighter scene pads; typical render ~35 seconds. Falls back to GuyNeural
   if the main voice fails, so posting never blocks.
6. Word-by-word karaoke captions (spoken word yellow, rest white) synced from
   Edge-TTS word boundaries, with proportional timing and whole-line fallbacks.
7. Loop ending: last line is a question that connects back to the hook.
8. Analytics record per video (topic, niche, hook, duration, per-platform IDs)
   stored inside history.json, the only file the workflow commits.
9. Monetization safety: paraphrase-only script prompt, YouTube synthetic-media
   disclosure, AI disclosure line in the description.

v4.1 changes (2026-12-20, from test run #32 review):
10. Topic guard: entertainment works (musicals/films/shows/books/songs) and
    off-niche titles unrelated to the search phrase are rejected with logged
    reasons; the random fallback prefers niche-fitting articles and only
    accepts an off-niche one as a last resort so a run never dies.
11. Script length: up to 3 retries with explicit word-count feedback and
    expansion requests; the best attempt wins, short scripts are only
    accepted after all retries and logged.
12. Concrete footage: keywords must name a visible subject (person, animal,
    object, place with activity); abstract neon/bokeh/glow keywords are
    replaced with niche-relevant concrete fallbacks.
13. Hook guard: hooks referencing shows/media/entertainment are rejected
    unless the topic truly is that.
14. Attractive footage: close-ups/dramatic locations preferred, higher-res
    Pexels clips preferred, visible cinematic grade (saturation/contrast
    lift + S-curve + sharpening + vignette, env-tunable, ungraded fallback),
    captions in the lower-third safe area so faces stay visible.
15. Footage relevance (run #34, Phantom island got generic faces + a doctor):
    keywords must depict the topic/scene subject; generic face close-ups are
    only for person/mind/body topics, fallbacks are niche/topic-aware, and
    cross-niche subjects (doctor for a non-medical topic) are replaced.

v4.5 (2026-12-26, evidence-based): last 13 uploads clustered on phone/AI
    topics (4 phone + 3 deepfake in 6 posts) and repeated hook templates
    ("hiding a secret", "is tricking you"); recorded views: Audio deepfake
    101, Hallucination AI 35, Deepfake 22, Singing sand 20 in ~1h, and
    space/ocean/mystery historically beat AI. So: weighted niche rotation
    (mystery/space/ocean/psychology high, tech low, no niche repeat in last
    2), near-duplicate cluster guard vs last 6 topics, person-biography
    topics rejected, worn-out hook templates rejected, scene-1 subject must
    fill the frame (no wide/distant/tiny keywords).

v4.6 (2026-12-26, competitor style, Muqeet approved): identity/danger
    hooks ("If you...", "Your brain does X when...", "This could..."), no
    background/date/name openings; psychology names the effect + everyday
    example and runs 45-60s while space/ocean/mystery stay 25-35s; identity
    comment ending ("How accurate was this?") with loop; title <=55 chars
    with 1 emoji and 3-4 niche hashtags in caption; scene-1 close-up subject
    fills frame; identity topics (name/color/habit) in rotation ~2-3/week;
    conversational voice (Christopher pitch 0Hz, rate +3%; deep/slow was
    the gap); CAPS fear/number titles, phrase captions 2-4 words, comment
    question on screen at the end, description template with ~12 hashtags,
    psychology numbered-list variant, everyday-secret topics, niche grade.

v4.6.1 (2026-12-27, Muqeet approved): niche classification uses word
boundaries (Badain Jaran Desert no longer reads "ai" inside Badain and
becomes tech; nature topics classify ocean/nature), description hashtags
are niche-specific only, and scene 1 rejects wide/landscape/aerial-empty
keywords in favour of a close-up subject filling the frame.

v4.6.2 (2026-12-27, Muqeet approved, from actual-video competitor compare):
captions ~20% bigger with the spoken/key word enlarged ~130% in yellow,
voice faster and less deep (Christopher +18%, pitch +3Hz) with word
targets raised so lengths stay niche-appropriate, the full comment
question shown as an end-card for the last ~2s, and hook validation is
strict: a warning hook never posts (identity fallback replaces it).

v4.7 (2026-12-30, Muqeet: viewers show no interest): competitor viral
formats that stock+voice can really make - identity (name letter, birth
month/order, body sign), what-if-you body secrets, forbidden/dangerous
places, unsolved named mystery, countdown with #1 withheld. Curiosity
gate rejects boring/academic topics (personal stake, danger, identity or
impossible-sounding fact required); psychology-effect cluster cut.
Retention structure: 0-2s open loop answered only near the end, pattern
interrupt / new question every scene, strangest fact teased mid-video and
paid off before the ending twist + comment question + loop. Title is a
curiosity gap (answer never in the title); description opens with the hook.

v4.8 (2026-12-31, Muqeet: views still low, grow likes/subscribes): every
video ends with an identity comment question + spoken/on-screen
"Like + Subscribe for tomorrow's mystery" CTA (countdown videos get one
mid reminder before #1, no spam); niche series name + tomorrow tease in
the description so viewers return daily; real search phrases (scary
facts, psychology facts, forbidden places...) in description keyword
line and YouTube tags; duplicate footage keywords from sanitizer
fallbacks deduped (clock-gears x4 in the 2026-12-31 video); body topics
(Valsalva, epigenetic clock) classify everyday, not mystery.

v4.9 (2027-01-02, Muqeet: fix everything from the code audit): topic-
specific fallback hooks (generic ready-made hooks banned), curated 100+
topic bank (identity/forbidden/what-if/body/space/ocean) with Wikipedia
as fact source only, titles never cut mid-word + hashtag matches niche,
auto cover/thumbnail, generated SFX (bass hit/whoosh/riser), shots max
2s, scene-1 brightness check, views data loop feeding niche weights,
Facebook/Instagram retry with duplicate guard, mid-video CTA in every
format. Every new step is fail-safe: it can never block the post.

Change the SETTINGS block below to change niche, voice or music level."""
import os, json, re, math, random, subprocess, asyncio, textwrap, pathlib, time, glob, shutil
import requests
from post_social import post_all, short_reason, make_hashtags

# ======================= SETTINGS =======================
# Weighted by recorded performance: mystery/space/ocean/psychology win,
# tech/AI underperforms and was over-posted. (label, prompt niche, weight)
NICHE_WEIGHTS = [
    ("identity", "Identity formats: name first letter, birth month, birth order, favorite color, body sign, habits", 4),
    ("mystery", "Forbidden and dangerous places and unsolved named mysteries nobody can explain", 4),
    ("everyday", "What if you: body secrets, strange senses and everyday experiments on yourself", 3),
    ("space", "Impossible space facts that could kill or trap you", 2),
    ("ocean", "Deadliest ocean and strange nature places you must never enter", 2),
    ("psychology", "Psychology and the human mind", 1),
    ("tech", "Technology and artificial intelligence", 1),
]
NICHES = [n for _, n, _ in NICHE_WEIGHTS]


def niche_view_boost(recent_results=()):
    """Views data loop (v4.9): average stored views per niche; the best
    niche (with at least 3 measured videos) gets a weight boost so the
    system learns what viewers actually watch. No data = no boost."""
    totals, counts = {}, {}
    for r in (recent_results or []):
        if isinstance(r, dict) and r.get("upload") and isinstance(r.get("views"), (int, float)):
            n = str(r.get("niche", ""))
            totals[n] = totals.get(n, 0) + r["views"]
            counts[n] = counts.get(n, 0) + 1
    avgs = {n: totals[n] / counts[n] for n in totals if counts[n] >= 3}
    if not avgs:
        return {}
    best = max(avgs, key=avgs.get)
    return {best: 1.6} if avgs[best] > 0 else {}


def choose_niche(recent_results=()):
    """Weighted niche pick that never repeats the niche of the last 2
    uploaded videos (so one niche never runs more than twice in a row and
    the feed never looks like one topic on loop), boosted toward the
    niche whose stored views are actually winning."""
    recent = [str(r.get("niche", "")) for r in (recent_results or [])
              if isinstance(r, dict) and r.get("upload")][-2:]
    boost = niche_view_boost(recent_results)
    pool = [(label, n, w * boost.get(label, 1.0))
            for label, n, w in NICHE_WEIGHTS if label not in recent] \
        or [(label, n, w) for label, n, w in NICHE_WEIGHTS]
    return random.choices([n for _, n, _ in pool],
                          weights=[w for _, _, w in pool])[0]
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
PEXELS_KEY = os.environ["PEXELS_API_KEY"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Conversational American narrator (competitor winners are medium-fast
# and personal, not deep/slow documentary). Env overrides + fallbacks kept.
VOICE = os.environ.get("VOICE", "en-US-ChristopherNeural")
RATE = os.environ.get("VOICE_RATE", "+18%")
PITCH = os.environ.get("VOICE_PITCH", "+3Hz")
FALLBACK_VOICE = "en-US-GuyNeural"  # used only if the main voice fails
# Competitor captions: big white bold, thick black outline, bottom-centre,
# spoken/key word enlarged ~130% in yellow (actual-video compare v4.6.2).
CAPTION_FONT_SIZE = 65
CAPTION_HIGHLIGHT_FONT_SIZE = 85
PRIVACY = os.environ.get("PRIVACY", "private")
UPLOAD = os.environ.get("UPLOAD", "true").lower() == "true"
# Music sits this many dB below the measured voice level. Smaller = louder music
# (9 = clearly audible, 16 = very soft). Default 12.
try:
    MUSIC_GAP_DB = float(os.environ.get("MUSIC_GAP_DB", "12"))
except ValueError:
    MUSIC_GAP_DB = 12.0


def _env_float(name, default, lo, hi):
    try:
        return max(lo, min(hi, float(os.environ.get(name, default))))
    except (TypeError, ValueError):
        return default


# Clearly visible cinematic grade so stock footage looks attractive, not
# dull/dark (v4.1 defaults were too subtle to see). Env-tunable; set
# GRADE_SATURATION=1 GRADE_CONTRAST=1 GRADE_BRIGHTNESS=0 GRADE_VIGNETTE=0
# GRADE_CURVE=0 GRADE_UNSHARP=0 to disable. Render falls back to ungraded
# on any failure.
GRADE_SATURATION = _env_float("GRADE_SATURATION", 1.35, 0.5, 2.0)
GRADE_CONTRAST = _env_float("GRADE_CONTRAST", 1.12, 0.5, 1.5)
GRADE_BRIGHTNESS = _env_float("GRADE_BRIGHTNESS", 0.03, -0.2, 0.2)
GRADE_VIGNETTE = _env_float("GRADE_VIGNETTE", 0.35, 0.0, 1.2)  # vignette angle rad
GRADE_CURVE = _env_float("GRADE_CURVE", 1.0, 0.0, 1.0)  # 1 = mild S-curve on
GRADE_UNSHARP = _env_float("GRADE_UNSHARP", 0.6, 0.0, 2.0)  # luma sharpen amount
# =========================================================

UA = {"User-Agent": "faceless-shorts-bot/3.0"}
W = pathlib.Path("work")
W.mkdir(exist_ok=True)
HIST = pathlib.Path("history.json")
USED_FOOTAGE_IDS = set()  # clips used in THIS video
USED_FOOTAGE_ORDER = []    # same, in order (persisted to history.json)
PAST_FOOTAGE_IDS = set()   # clips used in the last ~30 videos (history.json)
PAST_SCENE1_IDS = set()    # opening clips of past videos: NEVER repeat
RECENT_KEYWORDS = []       # footage keywords of recent videos (banned reuse)
SCENE_DURATIONS = []       # rendered scene lengths, for SFX timing (v4.9)


def recent_footage_ids(results, limit=30):
    """Clip IDs used by the last `limit` uploaded videos, from history
    records. Before v4.6.3 used-clip tracking was in-memory only, so every
    run re-picked the same top Pexels results and openings repeated."""
    ids = set()
    for r in [r for r in (results or []) if isinstance(r, dict) and r.get("upload")][-limit:]:
        for cid in r.get("footage_ids", []) or []:
            if cid is not None:
                ids.add(cid)
    return ids


def recent_scene1_ids(results, limit=60):
    ids = set()
    for r in [r for r in (results or []) if isinstance(r, dict) and r.get("upload")][-limit:]:
        if r.get("scene1_footage_id") is not None:
            ids.add(r["scene1_footage_id"])
        elif r.get("footage_ids"):
            ids.add(r["footage_ids"][0])
    return ids


def recent_keywords(results, limit=10):
    kws = []
    for r in [r for r in (results or []) if isinstance(r, dict) and r.get("upload")][-limit:]:
        kws += [str(k) for k in (r.get("keywords") or [])]
    return kws


def _keyword_variants(keyword, topic=""):
    """Query variants so an exhausted result page never forces a repeat:
    exact, without closeup, topic-derived hint, then niche fallbacks."""
    kw = re.sub(r"\s+", " ", str(keyword or "").strip().lower())
    out = [kw]
    bare = re.sub(r"\bclose-?up\b", "", kw).strip()
    if bare and bare != kw:
        out.append(bare)
        out.append(bare + " closeup")
    return list(dict.fromkeys([q for q in out if q]))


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


# Entertainment works are off-brand for Vyntra no matter how fascinating the
# search phrase was (test #32 accepted the musical "Hadestown" for the phrase
# "why we forget things"). Detected from the title's parenthetical and from
# the article's opening definition.
ENTERTAINMENT_TITLE_TAGS = ("(musical)", "(film)", "(tv series)", "(television series)",
                            "(song)", "(album)", "(novel)", "(book)", "(play)",
                            "(video game)", "(band)", "(character)", "(opera)",
                            "(miniseries)", "(web series)", "(soundtrack)")
ENTERTAINMENT_OPENING = (
    "is a musical", "is an american musical", "is a film", "is an american film",
    "is a television series", "is an american television", "is a tv series",
    "is a novel", "is a book", "is a song", "is an album", "is a play",
    "is a video game", "is a fictional character", "is a fictional",
    "is an opera", "is a rock band", "is an american band", "is a band",
    "is a singer", "is an actor", "is an actress", "is a rapper",
    "is a miniseries", "is a web series", "is a soundtrack",
    "is a comedy film", "is a drama film", "is a horror film",
    "is a documentary film", "is an animated film", "is a feature film",
)
# A topic fits Vyntra when the title/opening shows one of these niche signals
# (psychology/mind, mystery/unsolved, space, tech/AI, strange history/science).
NICHE_SIGNAL_WORDS = (
    "brain", "mind", "memory", "psycholog", "mental", "dream", "sleep",
    "illusion", "perception", "behavior", "behaviour", "habit", "forget",
    "conscious", "delusion", "syndrome", "phantom", "cognitive",
    "mystery", "unsolved", "disappear", "strange", "unexplained", "incident",
    "missing", "secret", "hidden", "curse", "ghost", "signal", "manuscript",
    "phenomenon", "phenomena",
    "space", "planet", "star", "galaxy", "universe", "moon", "mars",
    "astronom", "cosmic", "telescope", "orbit", "asteroid", "comet",
    "ocean", "deep sea", "earthquake", "volcano", "animal", "creature",
    "internet", "artificial intelligence", "robot", "computer", "technology",
    "online", "algorithm", "digital", "software",
    "ancient", "century", "empire", "archaeolog", "history", "historical",
    "experiment", "science", "scientific", "physics", "quantum", "energy",
    "disease", "virus", "human body", "evolution", "fossil",
)
PHRASE_STOPWORDS = {"why", "what", "how", "when", "where", "who", "the", "and",
                    "for", "with", "that", "this", "from", "into", "your",
                    "you", "are", "was", "were", "does", "did", "can", "things",
                    "thing", "people", "really", "actually"}


CURIOSITY_SIGNALS = (
    ("identity", ("your name", "birth month", "birth order", "first letter",
                  "favorite color", "favourite colour", "personality", "habit",
                  "introvert", "extrovert", "left-handed", "eye color")),
    ("personal", ("your body", "your brain", "human body", "you sleep",
                  "dream", "memory", "senses", "heartbeat", "blood", "faces",
                  "perception", "illusion", "phenomenon")),
    ("danger", ("forbidden", "not allowed", "deadly", "dangerous", "kill",
                "death", "trap", "poison", "venom", "restricted", "illegal to",
                "never enter", "no visitors", "off-limits")),
    ("impossible", ("unsolved", "unexplained", "no one knows", "nobody knows",
                    "never been", "impossible", "mystery", "disappeared",
                    "vanished", "unknown", "strange", "secret", "hidden")),
)
BORING_ACADEMIC_WORDS = ("taxonomy", "classification of", "journal of",
                         "introduction to", "history of the", "theory of",
                         "in philosophy", "linguistics", "etymology",
                         "bibliography", "proceedings")


def curiosity_score(title, text=""):
    """Competitor gate: a topic needs personal stake, danger, identity or
    an impossible-sounding fact, else viewers feel no interest (v4.7)."""
    hay = _norm(title) + " " + _norm((text or "")[:1500])
    score = sum(2 for _, words in CURIOSITY_SIGNALS
                if any(w in hay for w in words))
    if re.search(r"\b\d[\d,]*\b", hay):
        score += 1  # a hard number/statistic makes it concrete
    if any(w in hay for w in BORING_ACADEMIC_WORDS):
        score -= 3
    return score


def topic_guard_reason(title, text, phrase=""):
    """Returns a reject reason when an article is entertainment or off-niche /
    unrelated to the search phrase, else None. Checked on title + opening."""
    t = _norm(title)
    for tag in ENTERTAINMENT_TITLE_TAGS:
        if t.endswith(tag):
            return f"entertainment work {tag}"
    opening = _norm((text or "")[:900])
    # Person biographies slipped through (Michelle Drouin, 2026-12-26):
    # a researcher/professor page is not a fascinating phenomenon.
    if re.search(r"\bis an? (?:american |british |canadian )?"
                 r"(?:psychologist|professor|researcher|scientist|author|"
                 r"academic|physician|engineer|inventor|philosopher)\b", opening) \
            or re.search(r"\bborn (?:on )?(?:\d|in \d{4})", opening[:400]):
        return "person biography, not a phenomenon"
    for marker in ENTERTAINMENT_OPENING:
        if marker in opening:
            return f"entertainment work ('{marker}')"
    if curiosity_score(title, text) < 2:
        return "low curiosity: no personal stake, danger, identity or impossible fact"
    haystack = t + " " + _norm((text or "")[:1500])
    if any(w in haystack for w in NICHE_SIGNAL_WORDS):
        return None
    # No niche signal: still accept when the title clearly matches the phrase.
    phrase_words = {w for w in re.findall(r"[a-z']+", _norm(phrase))
                    if len(w) > 3 and w not in PHRASE_STOPWORDS}
    title_words = set(re.findall(r"[a-z']+", t))
    if phrase_words and (phrase_words & title_words):
        return None
    return "off-niche / unrelated to search phrase"


# Near-duplicate clusters: exact-title history checks missed Phantom
# vibration -> Vibrating alert and Audio deepfake -> Deepfake repeats.
TOPIC_CLUSTERS = (
    ("phone", "mobile phone", "smartphone", "cell phone", "cellphone"),
    ("deepfake", "voice cloning", "fake people", "face swap"),
    ("vibration", "vibrating", "phantom vibration", "buzzing"),
    ("chatbot", "artificial intelligence", "ai bots", "language model"),
    ("black hole",), ("rogue wave", "monster wave"), ("singing sand",),
)


def cluster_repeat_reason(title, recent_topics=()):
    """Reject a topic from the same cluster as any of the last 6 topics."""
    t = _norm(title)
    for cluster in TOPIC_CLUSTERS:
        if any(c in t for c in cluster):
            for recent in list(recent_topics or [])[-6:]:
                if any(c in _norm(recent) for c in cluster):
                    return f"near-duplicate cluster {cluster[0]!r} (recent: {recent!r})"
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


def _judge(candidate, history_norm, phrase, pool=None, recent_topics=()):
    """Logs one topic try. Title checks first (no API call wasted on bad titles),
    then the extract is fetched and its length and niche fit judged. On accept,
    candidate carries the resolved title and text. A long article rejected only
    by the topic guard is appended to pool (last-resort fallback). True/False."""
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
    guard = cluster_repeat_reason(candidate["title"], recent_topics) \
        or topic_guard_reason(candidate["title"], candidate["text"], phrase)
    if guard is not None:
        print(f"topic try: phrase={phrase!r} title={candidate['title']!r} chars={chars} "
              f"reject: {guard}", flush=True)
        if pool is not None and not guard.startswith(("entertainment", "person biography")):
            pool.append(candidate)
        return False
    print(f"topic try: phrase={phrase!r} title={candidate['title']!r} chars={chars} ACCEPT", flush=True)
    return True


# Curated topic bank (v4.9 audit fix): topics chosen for demand/curiosity
# FIRST, Wikipedia only supplies the facts. Before this, Gemini phrases +
# Wikipedia search produced cold topics ("Microphone") and psychology
# clusters. (niche label, Wikipedia search phrase)
TOPIC_BANK = [
    # identity: viewer checks themselves
    ("identity", "birth order personality"), ("identity", "favorite color personality"),
    ("identity", "chronotype morning person night owl"), ("identity", "left-handedness facts"),
    ("identity", "introversion extroversion"), ("identity", "sleep position health"),
    ("identity", "eye color genetics"), ("identity", "blood type personality"),
    ("identity", "birth month season of birth"), ("identity", "only child personality"),
    ("identity", "twin telepathy"), ("identity", "dominant hand brain"),
    ("identity", "face symmetry attractiveness"), ("identity", "voice pitch attraction"),
    ("identity", "name letter effect"), ("identity", "birthday effect"),
    ("identity", "embarrassment blushing"), ("identity", "laughter contagious"),
    # mystery: forbidden / unsolved
    ("mystery", "Snake Island Brazil forbidden"), ("mystery", "North Sentinel Island"),
    ("mystery", "Dyatlov Pass incident"), ("mystery", "Voynich manuscript"),
    ("mystery", "Wow signal"), ("mystery", "Bloop sound ocean"),
    ("mystery", "Tamam Shud case"), ("mystery", "Green children of Woolpit"),
    ("mystery", "Phantom island"), ("mystery", "Mary Celeste ship"),
    ("mystery", "Chernobyl exclusion zone"), ("mystery", "Surtsey island forbidden"),
    ("mystery", "Poveglia island plague"), ("mystery", "Hashima Island abandoned"),
    ("mystery", "Door to Hell Turkmenistan"), ("mystery", "Bermuda Triangle disappearances"),
    ("mystery", "Lost colony Roanoke"), ("mystery", "Antikythera mechanism"),
    ("mystery", "Baghdad Battery"), ("mystery", "Shroud of Turin"),
    ("mystery", "Crystal skull"), ("mystery", "Siberian craters explosion"),
    # everyday: what-if-you body secrets
    ("everyday", "goosebumps why humans"), ("everyday", "hiccup causes"),
    ("everyday", "yawn contagious brain"), ("everyday", "ear popping pressure"),
    ("everyday", "phantom vibration syndrome"), ("everyday", "exploding head syndrome"),
    ("everyday", "sleep paralysis demon"), ("everyday", "deja vu brain"),
    ("everyday", "jamais vu"), ("everyday", "brain freeze ice cream"),
    ("everyday", "muscle memory brain"), ("everyday", "human echolocation blind"),
    ("everyday", "tetrachromacy color vision"), ("everyday", "super taster tongue"),
    ("everyday", "synesthesia senses"), ("everyday", "aphantasia mind eye"),
    ("everyday", "prosopagnosia face blindness"), ("everyday", "foreign accent syndrome"),
    ("everyday", "alien hand syndrome"), ("everyday", "cotard delusion"),
    # space
    ("space", "rogue planet wandering"), ("space", "Pillars of Creation"),
    ("space", "Voyager Golden Record"), ("space", "time dilation astronaut"),
    ("space", "black hole spaghettification"), ("space", "neutron star density"),
    ("space", "dark matter universe"), ("space", "Great Attractor galaxy"),
    ("space", "Bootes void empty"), ("space", "magnetar star magnetic"),
    ("space", "diamond planet"), ("space", "hot Jupiter planet"),
    ("space", "space silence sound"), ("space", "cosmic microwave background"),
    ("space", "rogue black hole"),
    # ocean / nature
    ("ocean", "singing sand dunes"), ("ocean", "rogue wave ocean"),
    ("ocean", "brine pool deep sea"), ("ocean", "Mariana Trench creatures"),
    ("ocean", "bioluminescence ocean glow"), ("ocean", "immortal jellyfish"),
    ("ocean", "mantis shrimp punch"), ("ocean", "axolotl regeneration"),
    ("ocean", "tardigrade survival space"), ("ocean", "Badain Jaran Desert lakes"),
    ("ocean", "Socotra island alien trees"), ("ocean", "blood falls Antarctica"),
    ("ocean", "sailing stones death valley"), ("ocean", "catatumbo lightning Venezuela"),
    ("ocean", "pink lake Australia"), ("ocean", "underwater waterfall Mauritius"),
    # psychology
    ("psychology", "Zeigarnik effect memory"), ("psychology", "spotlight effect"),
    ("psychology", "halo effect"), ("psychology", "Barnum effect personality"),
    ("psychology", "pareidolia faces"), ("psychology", "cocktail party effect"),
    ("psychology", "phantom limb pain"), ("psychology", "Capgras delusion"),
    ("psychology", "nocebo effect"), ("psychology", "placebo effect brain"),
    ("psychology", "false memory implant"), ("psychology", "bystander effect"),
    ("psychology", "Dunning Kruger effect"), ("psychology", "choice overload jam"),
]
PICKED_BANK_NICHE = ""


def bank_candidates(recent_results=(), history=()):
    """Bank entries for today's niche first (rotation + views boost via
    choose_niche), shuffled, skipping anything already in history."""
    niche_text = choose_niche(recent_results)
    label = next((l for l, n, _ in NICHE_WEIGHTS if n == niche_text), "")
    hist = " ".join(str(h).lower() for h in (history or [])[-120:])
    entries = [(l, phrase) for l, phrase in TOPIC_BANK
               if " ".join(phrase.lower().split()[:2]) not in hist]
    first = [e for e in entries if e[0] == label]
    rest = [e for e in entries if e[0] != label]
    random.shuffle(first)
    random.shuffle(rest)
    return first + rest


def pick_topic(history, recent_results=()):
    """Gemini suggests search phrases only; Wikipedia search supplies real titles.
    Up to 6 rounds, then a random-article fallback. Essentially never raises."""
    history_norm = {_norm(t) for t in history}
    # Cluster guard sees recent titles/hooks too: topic names alone missed
    # phone repeats ("Vibrating alert" -> "Why Your Phone Buzzes...").
    recent_labels = list(history[-6:]) + [
        f"{r.get('topic','')} {r.get('title','')} {r.get('hook','')}"
        for r in (recent_results or []) if isinstance(r, dict) and r.get("upload")][-6:]
    used = ", ".join(history[-80:]) or "none"
    # v4.9: curated bank first - demand-chosen topics, Wikipedia = facts.
    # Fail-safe: any bank failure falls through to the Gemini flow below.
    global PICKED_BANK_NICHE
    try:
        for label, phrase in bank_candidates(recent_results, history)[:3]:
            try:
                candidates = wiki_search(phrase)
            except Exception as e:
                print(f"topic try: bank phrase={phrase!r} search failed: {e}", flush=True)
                continue
            for cand in candidates:
                if _judge(cand, history_norm, phrase, recent_topics=recent_labels):
                    PICKED_BANK_NICHE = label
                    print(f"topic try: bank niche={label} phrase={phrase!r} "
                          f"title={cand['title']!r} ACCEPT", flush=True)
                    return cand["title"], cand["text"]
    except Exception as e:
        print(f"topic try: bank failed ({e}); Gemini flow", flush=True)
    for attempt in range(6):
        niche = choose_niche(recent_results)
        try:
            d = gemini(f'Niche: {niche}. Suggest 4 short search phrases (2-5 words each) for '
                       f'fascinating, specific topics regular people find relatable or curious. '
                       f'Only real phenomena, events, science, the mind, space, technology or '
                       f'strange history. NEVER entertainment: no shows, films, musicals, books, '
                       f'NEVER a person biography or a named researcher. '
                       f'AVOID phone, deepfake and chatbot topics unless the niche is technology. '
                       + ('Identity format: phrases a viewer checks against THEMSELVES - '
                          'name first letter, birth month, birth order, favorite color, '
                          'body sign, sleep position, habits. '
                          if 'identity' in niche.lower() else '')
                       + ('Forbidden format: places people are never allowed to enter, '
                          'deadliest places, unsolved named mysteries. '
                          if 'forbidden' in niche.lower() else '')
                       + ('What-if-you format: body secrets and strange things that '
                          'happen to YOUR body, senses, sleep or memory, with a statistic. '
                          if 'what if you' in niche.lower() else '')
                       + 'CURIOSITY GATE: every phrase must promise personal stake, '
                         'danger, identity or an impossible-sounding fact. Boring or '
                         'academic topics are rejected. '
                       + 'Prefer a COUNTDOWN-able or identity-checkable angle when the '
                         'niche allows it (viewer waits for their own case / number one). '
                       + 'Prefer ONE named mystery/effect a viewer can remember. '
                       + 'songs, albums, bands, fictional characters or celebrities. '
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
                if _judge(cand, history_norm, phrase, recent_topics=recent_labels):
                    return cand["title"], cand["text"]
    # Final fallback: random long articles, niche guard still applied. A
    # posted video beats a failed run, so an off-niche (never entertainment)
    # article is accepted only after every niche-fitting option failed.
    print("topic try: all phrase rounds failed, using random-article fallback", flush=True)
    best = None
    pool = []
    for round_no in range(6):
        try:
            candidates = wiki_random(10)
        except Exception as e:
            print(f"topic try: phrase='(random fallback)' Wikipedia random failed: {e}", flush=True)
            time.sleep(5)
            continue
        for cand in candidates:
            if _judge(cand, history_norm, "(random fallback)", pool=pool, recent_topics=recent_labels):
                if len(cand["text"]) > 1500:
                    return cand["title"], cand["text"]
                if best is None or len(cand["text"]) > len(best["text"]):
                    best = cand
        if best is not None and round_no >= 1:
            break
    if best is not None:
        print(f"topic try: fallback accepted shorter article {best['title']!r} chars={len(best['text'])}", flush=True)
        return best["title"], best["text"]
    if pool:
        cand = max(pool, key=lambda c: len(c["text"]))
        print(f"topic try: fallback last resort, off-niche article {cand['title']!r} "
              f"chars={len(cand['text'])} (no niche-fitting topic found)", flush=True)
        return cand["title"], cand["text"]
    raise RuntimeError("no topic found even after random fallback (Wikipedia unreachable?)")


# ============================ SCRIPT ============================
BANNED_KEYWORD_WORDS = ("wide shot", "wide", "panoramic", "horizon", "empty sky",
                        "vast", "distant", "tiny figure", "far away",
                        "empty", "desk", "green screen", "greenscreen", "blank", "office room",
                        "empty room", "wall", "background", "abstract", "still life", "no people",
                        # Abstract-only visuals: pretty lights with no subject
                        # (test #32 scene 0 was neon bokeh, nothing to look at).
                        "neon", "bokeh", "glowing", "glow", "particles", "light streak",
                        "light streaks", "blurred", "blur", "gradient", "sparkles",
                        "lens flare", "defocused", "out of focus", "colorful lights",
                        "stage lights", "city lights", "string lights", "fairy lights")
# Scene 1 only: wide establishing shots lose the scroll-stop (2026-12-27
# Badain Jaran opened on a wide dune/sky frame). Later scenes may use them.
SCENE1_WIDE_WORDS = ("landscape", "aerial", "drone", "scenic", "vista",
                     "panorama", "skyline", "bird's eye", "birds eye",
                     "overhead view", "establishing shot", "long shot",
                     "full shot", "wide angle", "wide-angle")
# A keyword must name a concrete visible subject: a person doing something,
# an animal, an object, or a place with activity in it.
CONCRETE_SUBJECT_WORDS = (
    "person", "man", "woman", "people", "crowd", "hand", "hands", "face",
    "eyes", "child", "children", "doctor", "scientist", "astronaut", "worker",
    "workers", "student", "students", "audience", "passengers", "driver",
    "animal", "dog", "cat", "bird", "fish", "whale", "shark", "horse",
    "phone", "smartphone", "computer", "robot", "train", "car", "cars", "traffic", "bus",
    "plane", "ship", "boat", "rocket", "telescope", "microscope", "machine", "clock",
    "city", "town", "street", "station", "cafe", "market", "hospital", "school",
    "laboratory", "lab", "library", "museum", "ocean", "waves", "river",
    "mountain", "forest", "desert", "island", "planet", "moon", "earth",
    "brain", "heart", "skeleton", "skull", "book", "books", "letter",
    "microphone", "headphones", "speaker", "money", "clock", "hourglass",
    "cemetery", "graveyard", "bed", "pillow",
    "letters", "map", "door", "stairs", "bridge", "tunnel", "cave", "ruins",
    "castle", "village", "farm", "factory", "airport", "harbor", "beach",
    "flames", "fire", "wood", "snow", "stars", "head", "mirror",
    "dune", "dunes", "sand", "lake", "volcano", "waterfall", "glacier",
    "canyon", "cliff", "reef", "coral", "camel",
)
BUSY_FALLBACK_KEYWORDS = ["ocean waves crashing rocks", "golden hour city crowd",
                          "hands holding old map", "people walking old town",
                          "train station crowd", "sunset busy street people"]
NICHE_FALLBACK_KEYWORDS = {
    "psychology": ["closeup woman eyes", "person looking mirror", "closeup man face thinking",
                   "woman smiling sunlight cafe", "child playing colorful toys",
                   "hands holding head"],
    "identity": ["closeup woman eyes", "person looking mirror closeup",
                 "closeup man face thinking", "hands writing name paper",
                 "woman smiling sunlight cafe", "person choosing colorful clothes"],
    "mystery": ["hands holding old map", "island ocean waves crashing",
                "explorer ship ocean storm", "person exploring ancient ruins",
                "man exploring cave torch", "dramatic waves crashing rocks"],
    "space": ["astronaut space station", "telescope starry night sky", "rocket launching sky",
              "earth from space", "scientist looking telescope", "moon surface astronaut"],
    "tech": ["closeup hands scrolling phone", "person typing computer", "robot hand laboratory",
             "person speaking microphone closeup", "headphones listening closeup",
             "scientist working computer"],
    "ocean": ["closeup ocean waves crashing rocks", "person walking sand dune closeup",
              "closeup sand dune texture wind", "waterfall cliff closeup water",
              "person standing mountain cliff", "closeup lake water reflection"],
    "everyday": ["closeup hand holding key door", "person listening headphones closeup",
                 "closeup train wheels track", "hands opening old door",
                 "woman surprised mirror closeup", "closeup clock gears"],
    "history": ["hands holding old map", "people walking old town",
                "castle ruins golden hour", "museum visitors exhibits",
                "explorer ship ocean", "person exploring ancient ruins"],
}
# Generic person close-ups only fit person/mind/body topics. Run #34
# (Phantom island) opened with generic faces and a doctor fallback.
GENERIC_PERSON_WORDS = ("face", "eyes", "eye", "woman", "man", "person", "people",
                        "girl", "boy", "child", "closeup", "portrait", "looking",
                        "smiling", "thinking", "camera")
MEDICAL_WORDS = ("doctor", "patient", "hospital", "surgeon", "nurse", "clinic")
PERSON_TOPIC_WORDS = ("brain", "mind", "body", "face", "eyes", "memory", "dream",
                      "sleep", "fear", "psychology", "delusion", "syndrome",
                      "pareidolia", "phantom limb", "human", "person", "people",
                      "combustion", "procrastination", "illusion", "voices")
def _word_match(word, text):
    """Whole-word (or phrase) match, optional plural. Substring matching
    misread Badain as "ai" -> tech (2026-12-27), and would read war in
    warning, star in start, king in thinking, sea in search."""
    return re.search(rf"\b{re.escape(str(word).strip().lower())}(?:s|es)?\b",
                     str(text).lower()) is not None


# Topic word -> footage that actually shows that subject.
TOPIC_FOOTAGE_HINTS = (
    # Audio/voice/AI first: run 2026-12-21 "Audio deepfake" fell through to
    # the mystery map fallback because no hint matched and niche defaulted
    # to mystery.
    (("deepfake", "voice cloning", "voice clone", "audio", "speech synthesis"),
     "person speaking microphone closeup"),
    (("voice", "speech", "sound", "listening", "hearing voices"),
     "headphones listening closeup"),
    (("language", "words", "talking", "conversation"), "people talking cafe closeup"),
    (("dream", "sleep", "nightmare", "insomnia"), "woman sleeping bed night"),
    (("death", "ghost", "haunted", "graveyard", "cemetery"), "foggy cemetery graveyard"),
    (("time", "clock", "hourglass", "century"), "clock gears closeup"),
    (("money", "rich", "bank", "gold", "treasure"), "hands counting money closeup"),
    (("disease", "illness", "virus", "infection", "body"), "doctor examining patient"),
    (("island",), "island ocean waves crashing"),
    (("map", "manuscript", "voynich", "letter", "book"), "hands holding old map"),
    (("ship", "boat"), "explorer ship ocean storm"),
    (("ocean", "sea", "bloop", "underwater"), "closeup ocean waves crashing rocks"),
    (("mountain", "pass", "dyatlov", "snow"), "snowy mountain hikers storm"),
    (("ruins", "ancient", "castle", "temple", "pyramid"), "person exploring ancient ruins"),
    (("cave", "tunnel"), "man exploring cave torch"),
    (("planet", "star", "galaxy", "voyager", "space", "moon", "mars"), "earth from space stars"),
    (("signal", "radio", "telescope"), "telescope starry night sky"),
    (("brain", "mind", "memory", "dream", "delusion", "pareidolia"), "closeup woman eyes"),
    (("robot", "artificial", "ai", "bots"), "robot hand laboratory"),
    (("internet", "phone", "computer", "online"), "closeup hands scrolling phone"),
    (("city", "town", "village", "street"), "golden hour city crowd"),
    (("forest", "woods", "tree"), "person walking foggy forest"),
    (("desert", "dune", "sand"), "person walking sand dune closeup"),
    (("lake", "waterfall", "glacier", "volcano", "canyon"), "closeup lake water reflection"),
    (("fire", "combustion", "burning"), "flames burning wood closeup"),
)


def _topic_derived_keyword(topic, scene_index=0):
    text = str(topic or "").lower()
    for words, kw in TOPIC_FOOTAGE_HINTS:
        if any(_word_match(w, text) for w in words):
            return kw
    fallbacks = NICHE_FALLBACK_KEYWORDS.get(classify_niche(topic), BUSY_FALLBACK_KEYWORDS) \
        if topic else BUSY_FALLBACK_KEYWORDS
    return fallbacks[scene_index % len(fallbacks)]


def _is_person_topic(topic, scene_text=""):
    # Audio/voice-tech topics need microphone/headphones footage, not a
    # generic face, even though scene text mentions voices.
    if any(_word_match(w, topic) for w in
           ("deepfake", "audio", "voice cloning", "speech synthesis")):
        return False
    text = f"{topic} {scene_text}".lower()
    if classify_niche(topic) in ("psychology", "identity"):
        return True
    return any(_word_match(w, text) for w in PERSON_TOPIC_WORDS)


def sanitize_keyword(keyword, scene_index=0, topic="", scene_text=""):
    """Footage must show a concrete, busy, moving subject AND match the
    topic/scene. Empty rooms and abstract light effects kill retention
    (Facebook feedback + test #32); generic faces/doctors on a non-person
    topic kill relevance (run #34 Phantom island)."""
    kw = re.sub(r"\s+", " ", str(keyword or "").strip().lower())
    reason = None
    if not kw:
        reason = "empty keyword"
    elif any(b in kw for b in BANNED_KEYWORD_WORDS):
        reason = "banned/abstract keyword"
    elif scene_index == 0 and any(_word_match(w, kw) for w in SCENE1_WIDE_WORDS):
        reason = "scene-1 wide/landscape keyword, subject must fill frame"
    elif not any(re.search(rf"\b{re.escape(w)}\b", kw) for w in CONCRETE_SUBJECT_WORDS):
        reason = "no concrete subject"
    elif topic and any(re.search(rf"\b{w}\b", kw) for w in MEDICAL_WORDS) \
            and not any(w in f"{topic} {scene_text}".lower()
                        for w in MEDICAL_WORDS + ("medical", "disease", "illness", "syndrome")):
        reason = "cross-niche medical keyword for non-medical topic"
    elif topic and any(re.search(rf"\b{w}\b", kw)
                       for w in ("map", "island", "manuscript", "globe")) \
            and classify_niche(topic) not in ("mystery", "history") \
            and not any(w in f"{topic} {scene_text}".lower()
                        for w in ("map", "island", "manuscript", "globe", "ocean")):
        # e.g. map/globe footage on an audio-deepfake topic (2026-12-21)
        reason = "map/island keyword does not match topic"
    elif topic and not _is_person_topic(topic, scene_text):
        kw_words = set(re.findall(r"[a-z']+", kw))
        non_person_subjects = [w for w in CONCRETE_SUBJECT_WORDS
                               if w not in GENERIC_PERSON_WORDS
                               and w not in ("hand", "hands")]
        generic_person = bool(kw_words & set(GENERIC_PERSON_WORDS)) and not any(
            re.search(rf"\b{re.escape(w)}\b", kw) for w in non_person_subjects)
        topic_words = {w for w in re.findall(r"[a-z']+", str(topic).lower()) if len(w) > 3}
        relevant = bool(kw_words & topic_words)
        if generic_person and not relevant:
            reason = "generic face/person keyword does not match topic"
    if reason is not None:
        replacement = _topic_derived_keyword(topic, scene_index) if topic \
            else BUSY_FALLBACK_KEYWORDS[scene_index % len(BUSY_FALLBACK_KEYWORDS)]
        # Rotate within niche list for banned/abstract so scenes differ,
        # unless a topic hint gives a clearly matching subject.
        if reason in ("banned/abstract keyword", "empty keyword", "no concrete subject") and topic:
            hint = _topic_derived_keyword(topic, scene_index)
            niche_list = NICHE_FALLBACK_KEYWORDS.get(classify_niche(topic), BUSY_FALLBACK_KEYWORDS)
            # Scene 1 always gets the topic-matched hint (a desert opener
            # must not rotate into ocean waves); later scenes rotate.
            replacement = hint if scene_index == 0 or hint not in niche_list \
                else niche_list[scene_index % len(niche_list)]
        if scene_index == 0 and "closeup" not in replacement \
                and "close-up" not in replacement:
            replacement = "closeup " + replacement
        print(f"keyword fix: scene {scene_index} {keyword!r} -> {replacement!r} ({reason})", flush=True)
        return replacement
    if scene_index == 0 and "closeup" not in kw and "close-up" not in kw:
        kw = "closeup " + kw  # scene-1 subject must fill the frame
    return kw


HOOK_TENSION_WORDS = ("lying", "lie", "hiding", "watching", "trick", "brain", "phone",
                      "bots", "never", "always", "secret", "wrong", "fake", "control",
                      "stealing", "listening", "following", "danger", "warning", "stop",
                      "can't", "cannot", "nobody", "everyone", "trapped", "fooled",
                      "hacked", "spying", "dead", "killing", "disappearing", "forgot", "hurt",
                      "scary", "terrifying", "shocking", "destroy", "survive", "alone")
GENERIC_ENDINGS = ("what do you think", "tell me in the comments", "comment below",
                   "let me know", "what are your thoughts")


HOOK_ENTERTAINMENT_WORDS = ("show", "movie", "film", "song", "album", "celebrity",
                            "actor", "actress", "singer", "episode", "season",
                            "musical", "novel", "tv")


IDENTITY_HOOK_WORDS = ("name", "color", "colour", "habit", "habits", "brain",
                       "mind", "always", "never", "every", "favorite", "favourite")


def validate_hook(text, topic="", recent_hooks=()):
    """Competitor hook formula: identity/danger first sentence - "If you...",
    "Your brain does X when...", "This could..." - 4-8 words, personal,
    threat/curiosity/identity. Background/date/name openings are rejected."""
    words = re.findall(r"[A-Za-z']+", str(text or ""))
    if not words:
        return "empty hook"
    if re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", str(text)):
        return "date opening, start with the viewer instead"
    first = words[0].lower()
    second = words[1].lower() if len(words) > 1 else ""
    if not (first in ("you", "your", "imagine")
            or (first == "if" and second in ("you", "your"))
            or (first == "this" and second in ("could", "tiny", "one", "is"))):
        return "not identity/danger opening (If you / Your brain / This could)"
    if not (4 <= len(words) <= 8):
        return f"{len(words)} words, need 4-8"
    lowered = {w.lower() for w in words}
    topic_words = {w.lower() for w in re.findall(r"[A-Za-z']+", str(topic or ""))}
    media = lowered & set(HOOK_ENTERTAINMENT_WORDS)
    if media and not (media & topic_words):
        return f"entertainment hook ({sorted(media)[0]!r}), off-brand for this topic"
    low = " " + " ".join(w.lower() for w in words) + " "
    if re.search(r"hiding an? (?:\w+ )?secret", low) or " is tricking " in low:
        return "worn-out hook template (hiding a secret / is tricking); say the concrete danger"
    norm_hook = _norm(text).strip(".")
    if norm_hook in {_norm(h).strip(".") for h in (recent_hooks or [])}:
        return "hook already used in a recent video"
    if not any(f" {w} " in low or f" {w}" in low
               for w in HOOK_TENSION_WORDS + IDENTITY_HOOK_WORDS) and "?" not in str(text):
        return "no threat/curiosity/identity word (too general)"
    return None


def validate_loop_ending(scenes):
    """Last scene must be a question that connects back to the hook, so the
    video loops instead of dead-ending. Returns a reject reason or None."""
    if not scenes:
        return "no scenes"
    last = scenes[-1]["text"].strip()
    if "?" not in last:
        return "last scene is not a question"
    identity_ask = any(p in last.lower() for p in
                       ("how accurate was this", "comment your",
                        "which fact surprised you", "which one surprised you",
                        "does this sound like you", "which one are you",
                        "is this you"))
    if any(g in last.lower() for g in GENERIC_ENDINGS) and not identity_ask:
        return "generic ending, does not loop back to the hook"
    hook_words = {w.lower() for w in re.findall(r"[A-Za-z']+", scenes[0]["text"])
                  if len(w) > 3 and w.lower() not in ("your", "this", "that", "with")}
    last_words = {w.lower() for w in re.findall(r"[A-Za-z']+", last)}
    if hook_words and not (hook_words & last_words) and "you" not in last_words \
            and not identity_ask:
        return "ending question does not connect to the hook"
    return None


def script_word_count(scenes):
    return sum(len(re.findall(r"[A-Za-z0-9']+", sc["text"])) for sc in scenes)


def script_target(title):
    """(min_words, max_words, scene_range) by niche: psychology/identity
    story videos run 45-60s, space/ocean/mystery stay 25-35s."""
    # v4.6.2 voice is +18% (was +3%), so targets carry more words to keep
    # the same on-screen lengths at the faster competitor pace.
    if classify_niche(title) in ("psychology", "identity"):
        return 120, 155, "8 to 10"
    return 75, 95, "6 to 8"


NICHE_EMOJI = {"psychology": "\U0001F9E0", "identity": "\U0001F9E0",
               "space": "\U0001F680", "ocean": "\U0001F30A",
               "mystery": "\U0001F50D", "tech": "\U0001F916",
               "history": "\U0001F3FA"}


TITLE_FEAR_WORDS = ("scariest", "shocking", "terrifying", "deadliest", "dangerous",
                    "impossible", "never", "secret")
NICHE_HASHTAG = {"psychology": "#PsychologyFacts", "identity": "#PsychologyFacts",
                 "space": "#SpaceFacts", "ocean": "#OceanMystery",
                 "mystery": "#MysteryFacts", "tech": "#TechFacts",
                 "history": "#HistoryFacts", "everyday": "#DidYouKnow"}


LAND_NATURE_WORDS = ("desert", "dune", "lake", "mountain", "forest", "cave",
                     "volcano", "waterfall", "glacier", "canyon", "sand")
NICHE_DESCRIPTION_TAGS = {
    "psychology": ["#PsychologyFacts", "#Psychology", "#MindFacts",
                   "#BrainFacts", "#HumanBehavior", "#DarkPsychology"],
    "identity": ["#PsychologyFacts", "#Personality", "#PersonalityFacts",
                 "#MindFacts", "#HumanBehavior", "#KnowYourself"],
    "mystery": ["#MysteryFacts", "#Mystery", "#UnsolvedMystery",
                "#StrangeFacts", "#DarkHistory", "#Unexplained"],
    "space": ["#SpaceFacts", "#Space", "#Universe", "#Astronomy",
              "#Cosmos", "#NASA"],
    "ocean": ["#OceanMystery", "#OceanFacts", "#DeepSea", "#Ocean",
              "#SeaCreatures", "#NatureMystery"],
    "nature": ["#NatureFacts", "#Nature", "#EarthFacts", "#WildNature",
               "#PlanetEarth", "#NatureMystery"],
    "tech": ["#TechFacts", "#Technology", "#ArtificialIntelligence",
             "#FutureTech", "#TechNews", "#Innovation"],
    "history": ["#HistoryFacts", "#History", "#AncientHistory",
                "#HistoricalFacts", "#PastMysteries", "#HistoryLovers"],
    "everyday": ["#DidYouKnow", "#EverydayMystery", "#StrangeFacts",
                 "#HiddenFacts", "#MindBlown", "#CuriousFacts"],
}


def _is_land_nature(topic):
    return any(_word_match(w, topic) for w in LAND_NATURE_WORDS)


def _niche_hashtag(topic, niche):
    if niche == "ocean" and _is_land_nature(topic):
        return "#NatureFacts"
    return NICHE_HASHTAG.get(niche, "#Facts")


def normalize_title(title, topic=""):
    """Competitor title: <=55 chars, CAPS fear word when present (number /
    Why / Can You / This openers come from the prompt), 1 emoji, 1 niche
    hashtag in the title (upload adds #Shorts; max 3 total)."""
    t = re.sub(r"#\w+", "", str(title or topic)).strip(" -")
    t = re.sub(r"\s+", " ", t) or str(topic)
    for w in TITLE_FEAR_WORDS:
        t = re.sub(rf"\b{w}\b", w.upper(), t, flags=re.I)
    niche = classify_niche(topic, t)
    tag = _niche_hashtag(topic or t, niche)
    emoji = "" if any(ord(c) > 0x2500 for c in t) else " " + (
        "\U0001F3DC" if niche == "ocean" and _is_land_nature(topic or title)
        else NICHE_EMOJI.get(niche, chr(0x1F525)))
    suffix = f"{emoji} {tag}"
    budget = 55 - len(suffix)
    if len(t) > budget:  # drop whole words, never cut mid-word (v4.9)
        words = t.split()
        while words and len(" ".join(words)) > budget:
            words.pop()
        t = " ".join(words) or t[:budget].rsplit(" ", 1)[0]
    return (t.rstrip(" -") + suffix)[:55].strip()


SERIES_NAMES = {
    "identity": "Know Yourself", "psychology": "Dark Mind Facts",
    "mystery": "Forbidden & Unsolved", "everyday": "What If You",
    "space": "Scariest Space Facts", "ocean": "Deep Ocean Secrets",
    "nature": "Wild Earth Secrets", "tech": "Your Phone Is Watching",
    "history": "Dark History Files",
}
# Real phrases people type into Shorts/TikTok search, per niche (v4.8 SEO).
SEARCH_PHRASES = {
    "identity": ["personality test", "psychology facts", "what your birth month says"],
    "psychology": ["psychology facts", "dark psychology", "brain facts"],
    "mystery": ["scary facts", "forbidden places", "unsolved mysteries"],
    "everyday": ["body facts", "what if", "facts about your body"],
    "space": ["space facts", "scary space facts", "universe facts"],
    "ocean": ["ocean mystery", "deep sea facts", "scary ocean facts"],
    "nature": ["nature facts", "earth facts", "strange places on earth"],
    "tech": ["tech facts", "phone facts", "ai facts"],
    "history": ["dark history", "history facts", "unsolved history"],
}
END_CTA = "Like and subscribe for tomorrow's mystery."
END_CARD_CTA = "LIKE + SUBSCRIBE FOR TOMORROW'S MYSTERY"


def series_name(topic):
    niche = classify_niche(topic)
    if niche == "ocean" and _is_land_nature(topic):
        niche = "nature"
    return SERIES_NAMES.get(niche, "Daily Mystery")


def search_phrases(topic):
    niche = classify_niche(topic)
    if niche == "ocean" and _is_land_nature(topic):
        niche = "nature"
    return SEARCH_PHRASES.get(niche, ["scary facts", "shocking facts"])


def build_description(summary, topic, ending="", hook=""):
    """Competitor description: 1-line summary + comment question +
    subscribe line + ~12 hashtags + keyword comma-line + AI disclosure."""
    niche = classify_niche(topic)
    tag_key = "nature" if niche == "ocean" and _is_land_nature(topic) else niche
    tags = ["#Shorts", "#Facts", "#DidYouKnow", "#Viral", "#Trending",
            "#ShortsFeed"] + NICHE_DESCRIPTION_TAGS.get(
                tag_key, ["#StrangeFacts", "#MindBlown", "#CuriousFacts",
                          "#HiddenFacts", "#AmazingFacts", "#FactOfTheDay"])
    tags = list(dict.fromkeys(tags))[:12]
    question = ending.strip() if ending.strip().endswith("?") else \
        "Which fact surprised you most?"
    keywords = ", ".join(dict.fromkeys(
        [topic.lower()] + search_phrases(topic) +
        ["shocking facts", "facts you didn't know", "viral shorts"]))
    first = (str(hook or "").strip()
             or re.split(r"(?<=[.!?])\s+", str(summary or "").strip())[0]
             or f"A quick look at {topic}.")
    return (f"{first}\n\n{question} Comment below! \U0001F447\n"
            f"Like + Subscribe for tomorrow's mystery.\n"
            f"Series: {series_name(topic)} - a new episode every day. "
            f"Tomorrow: another one you will not believe.\n\n"
            f"{' '.join(tags)}\n{keywords}\n\n"
            "Made with AI voice and stock footage.")


KEYWORD_VARIANTS = ("slow motion", "dramatic light", "golden hour",
                    "night scene", "close detail", "moving crowd",
                    "rainy street", "sunset glow")


def dedupe_keywords(scenes, topic=""):
    """Sanitizer fallbacks can hand several scenes the same keyword
    (clock gears x4, 2026-12-31); make every scene keyword unique so
    visuals never repeat inside one video."""
    seen = set()
    for i, sc in enumerate(scenes):
        kw = str(sc.get("keyword", "")).strip()
        if _norm(kw) in seen:
            for v in KEYWORD_VARIANTS:
                cand = f"{kw} {v}"
                if _norm(cand) not in seen:
                    kw = cand
                    break
            else:
                kw = f"{kw} scene {i + 1}"
            sc["keyword"] = kw
        seen.add(_norm(sc.get("keyword", "")))
    return scenes


def apply_cta(scenes):
    """Like/subscribe: spoken CTA after the identity question, plus ONE
    short mid reminder in EVERY format (v4.9; end-only CTA missed every
    viewer who left early). Still no spam: one mid + one end."""
    if not scenes:
        return scenes
    texts = " ".join(sc["text"].lower() for sc in scenes)
    if len(scenes) >= 5 and "subscribe" not in texts:
        mid = scenes[len(scenes) // 2]
        mid["text"] = mid["text"].rstrip() + (
            " Subscribe so you don't miss number one."
            if ("number one" in texts or "number 1" in texts)
            else " Subscribe, tomorrow gets stranger.")
    last = scenes[-1]
    if "subscribe" not in last["text"].lower():
        last["text"] = last["text"].rstrip() + " " + END_CTA
    return scenes


def _script_once(title, source, feedback="", recent_hooks=(), recent_titles=(), recent_keywords=()):
    lo, hi, scene_range = script_target(title)
    psych = classify_niche(title) in ("psychology", "identity")
    banned_hooks = "; ".join(list(recent_hooks)[-8:]) or "none"
    banned_titles = "; ".join(list(recent_titles)[-8:]) or "none"
    banned_kws = "; ".join(list(dict.fromkeys(recent_keywords))[-24:]) or "none"
    middle_words = "16 to 19" if psych else "13 to 16"
    list_variant = random.random() < (0.5 if psych else 0.35)
    s = gemini(f"""You write narration for YouTube Shorts and Reels that everyday people in the US enjoy.
RULES:
- Use ONLY facts found in SOURCE. Never add dates, numbers or claims that are not in SOURCE.
- PARAPHRASE everything in your own simple words. Never copy sentences or phrases from SOURCE.
- Write like you talk to a friend. Easy English (6th grade level). Short sentences, 12 words max.
- Light slang is fine (weird, wild, crazy, kinda, here's the thing) but keep it clean and easy for people who learned English as a second language.
- No hard words. If you must use a science word, explain it in plain words right away.
- Scene 1 (4 to 8 words ONLY): identity/danger opening about the VIEWER, like
  "If your name starts with K", "Your brain forgets names on purpose",
  "This tiny sound could hurt you", "Imagine you wake up in space".
  NEVER start with background, a date, a place or a person's name.
  NEVER the worn-out templates
  "hiding a secret" or "is tricking you" - name the concrete danger instead. It must carry threat or curiosity, never a
  general fact. Never lines like "What if the internet is fake?" Never mention
  shows, movies, songs, celebrities or entertainment. Voice starts frame 1.
- Scene 2 (max 7 words): the twist, like "And you can't tell." Together scenes 1-2 give
  a clear payoff promise inside the first 5 seconds.
{"- COUNTDOWN VARIANT: count DOWN (Number five... Number one), one fact per scene, and WITHHOLD number one until the scene before the ending; tease it early ('number one is the strangest')." if list_variant else "- Middle scenes: the story or facts, one simple idea per scene, fastest payoff first."}
- ONE named mystery or effect for the whole video, named early. Add ONE hard
  statistic from SOURCE when it has one. Re-hook midway ("But it gets worse").
- RETENTION STRUCTURE (competitor viral format, strict):
  * Scenes 1-2 = OPEN LOOP: promise a shocking answer, do NOT give it yet.
    The viewer must stay to the end to get it.
  * Every middle scene: pattern interrupt or a NEW question every 3-5
    seconds ("But wait...", "Here's the strange part...", "So why...?").
    No filler scene; every line opens the next question.
  * Tease the STRANGEST fact in the middle ("the last one is the weirdest")
    and pay it off in the scene right before the ending.
  * If the topic fits a countdown, count down and withhold number one
    until near the end. If it fits identity, make the viewer check
    themselves ("If your name starts with...", birth month, body sign).
  * Ending = twist first, then the comment question, looping to scene 1.
  Never repeat a fact, phrase or visual idea.
- Last scene: ONE identity comment question that also LOOPS back to scene 1,
  like "How accurate was this for you?" or "Which fact surprised you most?"
  This question stays ON SCREEN for the last seconds, so keep it short.
  reusing a hook key word when you can. Never generic "What do you think?"
  The question must make the viewer answer about THEMSELVES (comment your
  month/letter, how accurate was this for you, which one are you).
  No outro, no goodbye - the subscribe line is added after your script.
{'- PSYCHOLOGY RULE: name the effect clearly (its real name from SOURCE, like Zeigarnik Effect or spotlight effect) and give ONE everyday example a viewer lives daily (like forgetting why you walked into a room).' if psych else ''}
- {lo} to {hi} words total, {scene_range} scenes. This is strict: count the words.
  Scene 1 is 4-8 words and scene 2 max 7, so every middle scene MUST be
  {middle_words} words (two short sentences) or the total will be too short.
  The voice is fast, so do not write short middle scenes.
  A script under {lo} words will be rejected and sent back.
- Title: max 55 chars, CURIOSITY GAP - the title must make the viewer
  NEED the answer and must NEVER give the answer away (no "because...").
  Competitor pattern: CAPS danger word ("The SCARIEST Fact About SPACE"),
  a number with #1 withheld ("5 Forbidden Places, #1 Is Deadliest"), or
  identity ("Your Birth Month Reveals This"), plus ONE emoji.
- Description first sentence: repeat the hook promise, not a summary.
NO-REPEAT RULES (recent videos already used these - viewers saw them):
- Banned hooks, write a clearly different one: {banned_hooks}
- Banned titles, do not reuse their wording or pattern: {banned_titles}
- Banned footage keywords, every keyword must be new: {banned_kws}
- Every scene keyword must show a DIFFERENT subject or action than every
  other scene. No two scenes may look alike. Scene 1 keyword must name
  THIS topic's most strange, specific visible subject in close-up (the
  named thing itself, never a generic person walking/looking/thinking),
  so the opening frame could belong to no other video.
{feedback}Topic: {title}.
Each scene has "text" (1-2 short spoken sentences) and "keyword" (a 3-4 word English
stock-footage search naming a CONCRETE visible subject doing something, like
"hand scrolling phone", "crowd walking city", "waves crashing rocks",
"scientist looking microscope", "person walking foggy street"). The keyword
MUST depict this scene's actual subject from the topic: a phantom island
needs "island ocean waves crashing" or "hands holding old map", a brain topic
needs eyes/face/hands, a space topic needs telescope/planet/astronaut.
Generic face or eyes close-ups are ONLY for scenes about a person, mind or
body; never use them for places, objects, history, space or mystery topics.
Never use doctors/hospitals unless the scene is medical. The subject
must be a person, animal, object or place with activity. NEVER abstract
visuals: no neon lights, bokeh, glowing background, particles, blurred lights
or light streaks. NEVER an empty room, clean desk, green screen, blank wall
or still background. Make footage ATTRACTIVE and ON-TOPIC: dramatic or beautiful
locations, strong color and light, visible motion, close-ups of the actual
subject (map, island, ocean, brain, machine), like "closeup ocean waves
crashing rocks", "golden hour city crowd", "sunset ocean waves". Avoid dull, dark, muddy or generic stock. Scene 1
gets the strongest, most eye-catching moving visual of the whole video,
bright with a clear subject visible in the first frame, never near-black.
The subject must FILL the frame: close-up or medium shot, never a tiny
distant figure, wide empty landscape or mostly empty sky. Scene 1 keyword
must start with "closeup" and never use wide, landscape, aerial, drone or
scenic; for nature use texture/person scale, like "closeup sand dune
texture person".
No people's names in keywords.
Return JSON: {{"title": "", "description": "2 easy sentences", "tags": ["5-8 tags"], "scenes": [{{"text": "", "keyword": ""}}]}}
SOURCE:
{source}""")
    if not isinstance(s, dict):
        raise RuntimeError("Gemini returned a non-object script")
    scenes = [sc for sc in s.get("scenes", []) if isinstance(sc, dict) and str(sc.get("text", "")).strip()][:10]
    if not scenes:
        raise RuntimeError("Gemini returned no scenes")
    for i, sc in enumerate(scenes):
        sc["text"] = str(sc["text"]).strip()
        sc["keyword"] = sanitize_keyword(sc.get("keyword"), i, topic=title, scene_text=sc["text"])
        sc["topic"] = title
    dedupe_keywords(scenes, title)
    s["scenes"] = scenes
    s["_raw_title"] = str(s.get("title") or title)
    s["title"] = normalize_title(s.get("title") or title, topic=title)
    s["description"] = build_description(s.get("description"), title,
                                         s["scenes"][-1]["text"],
                                         hook=s["scenes"][0]["text"])
    tags = s.get("tags")
    # One niche tag -> caption carries 4 hashtags total (#Shorts #Facts
    # #DidYouKnow + niche), competitor style.
    s["tags"] = list(dict.fromkeys(
        [classify_niche(title)] + search_phrases(title) +
        [title.lower(), series_name(title).lower()]))[:10]
    return s


PATTERN_INTERRUPTS = ("but wait", "here's the strange part", "here is the strange part",
                      "but it gets worse", "it gets stranger", "here's the twist",
                      "here is the twist", "and that's not all", "that is not all",
                      "the weird part", "number one", "number 1")


def retention_problems(scenes):
    """v4.7 retention: open loop up front, a pattern interrupt / new
    question in the middle, payoff before the ending twist. Filler
    scripts (flat fact list) are sent back for rewrite."""
    problems = []
    if len(scenes) < 5:
        return problems
    texts = [str(sc.get("text", "")).lower() for sc in scenes]
    middle = " ".join(texts[2:-1])
    if not any(p in middle for p in PATTERN_INTERRUPTS) and "?" not in middle:
        problems.append("no pattern interrupt in the middle: add 'But wait' / "
                        "'Here's the strange part' or a new question every "
                        "3-5 seconds so viewers cannot leave")
    # Open loop: scene 1-2 must withhold the answer (promise, not payoff)
    opener = " ".join(texts[:2])
    if not any(w in opener for w in ("you", "your", "imagine", "never",
                                     "could", "wait", "secret", "nobody")):
        problems.append("opening gives no open loop: promise an answer that "
                        "only lands near the end")
    return problems


def title_gap_problem(title, topic=""):
    """Title must be a curiosity gap: CAPS danger/number/identity, and it
    must not give the answer away (no 'because' explanation in title)."""
    t = str(title or "")
    if "because" in t.lower():
        return "title explains the answer; keep the curiosity gap open"
    if not (re.search(r"\b\d+\b", t)
            or any(w.upper() in t for w in TITLE_FEAR_WORDS)
            or any(w in t.lower() for w in ("your", "you", "never", "why",
                                            "what if", "forbidden"))):
        return "title has no curiosity gap (number, CAPS danger word, or your/you/never/why)"
    return None


def _script_problems(s, title, recent_hooks=(), recent_titles=(), recent_keywords=()):
    problems = []
    hook_reason = validate_hook(s["scenes"][0]["text"], topic=title, recent_hooks=recent_hooks)
    if _norm(s["scenes"][0]["text"]).strip(".") in GENERIC_HOOKS:
        hook_reason = "generic ready-made hook; name THIS topic's subject"
    if hook_reason:
        problems.append(f"scene 1 hook {s['scenes'][0]['text']!r} rejected: {hook_reason}. "
                        "Rewrite scene 1 as 4-8 words ONLY, starting with If you, "
                        "Your brain, Imagine, or This could, naming a concrete danger")
    kws = [_norm(sc.get("keyword", "")) for sc in s["scenes"]]
    if len(kws) != len(set(kws)):
        problems.append("two scenes share the same footage keyword; every "
                        "scene needs a different subject/action keyword")
    recent_kw_norm = {_norm(k) for k in (recent_keywords or [])}
    repeated = [k for k in kws if k and k in recent_kw_norm]
    if repeated:
        problems.append(f"footage keyword {repeated[0]!r} was used in a recent "
                        "video; pick a new specific subject/action")
    if _norm(s.get("title", "")) in {_norm(t) for t in (recent_titles or [])}:
        problems.append("title repeats a recent video title; write a different one")
    loop_reason = validate_loop_ending(s["scenes"])
    if loop_reason:
        problems.append(f"ending rejected: {loop_reason}")
    last_low = s["scenes"][-1]["text"].lower()
    if not any(p in last_low for p in ("how accurate", "comment your",
               "which one are you", "which fact surprised you",
               "which one surprised you", "does this sound like you",
               "is this you", "what is your", "tell me your",
               "which month", "your letter", "sound like you")):
        problems.append("ending must be an IDENTITY comment question about "
                        "the viewer (how accurate was this for you / "
                        "comment your month / which one are you)")
    problems += retention_problems(s["scenes"])
    gap = title_gap_problem(s.get("title", ""), title)
    if gap:
        problems.append(gap)
    raw_core = re.sub(r"#\w+", "", str(s.get("_raw_title", ""))).strip()
    if len(raw_core) > 48:
        problems.append(f"title is {len(raw_core)} chars and would be cut; "
                        "write a complete title under 48 chars, never a "
                        "half-finished phrase")
    want_tag = _niche_hashtag(title, classify_niche(title, s.get("title", "")))
    if want_tag not in str(s.get("title", "")):
        problems.append(f"title hashtag must match the niche ({want_tag})")
    words = script_word_count(s["scenes"])
    lo, hi, _ = script_target(title)
    if words < lo - 5:
        problems.append(f"script is only {words} words, need {lo}-{hi}: add {lo - words} more "
                        f"words by expanding middle scenes or adding "
                        f"a scene before the ending question")
    elif words > hi + 10:
        problems.append(f"script is {words} words, need {lo}-{hi}: cut {words - hi} words")
    if classify_niche(title) in ("psychology", "identity"):
        text = " ".join(sc["text"] for sc in s["scenes"]).lower()
        topic_words = {w for w in __import__("re").findall(r"[a-z']+", title.lower())
                       if len(w) > 3 and w not in ("effect", "syndrome")}
        if "effect" not in text and not (topic_words & set(text.split())):
            problems.append("psychology script must NAME the effect")
        if not any(m in text for m in ("for example", "like when", "imagine",
                                        "every day", "you walk", "you forget")):
            problems.append("psychology script needs one everyday example")
    return problems


def _script_score(s, title, recent_hooks=()):
    """Lower is better: hook first, then length in range, then loop ending."""
    words = script_word_count(s["scenes"])
    lo, hi, _ = script_target(title)
    score = 0
    if validate_hook(s["scenes"][0]["text"], topic=title, recent_hooks=recent_hooks):
        score += 1000  # an identity hook always beats a warning hook
    if words < lo - 5:
        score += (lo - 5 - words) * 2
    elif words > hi + 10:
        score += words - hi - 10
    if validate_loop_ending(s["scenes"]):
        score += 10
    return score


# Generic ready-made hooks are BANNED (v4.9 audit: "If you hear this,
# stop" told the viewer nothing about the topic, so they swiped).
GENERIC_HOOKS = ("imagine this could hurt you", "your brain never saw this coming",
                 "if you hear this, stop", "this could destroy your sleep tonight")


def _topic_subject(topic):
    words = [w for w in re.findall(r"[A-Za-z']+", str(topic or ""))
             if w.lower() not in ("the", "a", "an", "of", "and", "effect",
                                  "syndrome", "phenomenon", "incident")]
    return " ".join(words[:2]).lower()


def fallback_hook(topic="", recent_hooks=()):
    """Topic-specific identity/danger hook when every Gemini attempt fails
    validation: it NAMES this topic's subject, never a generic line."""
    if isinstance(topic, (list, tuple)):  # old call shape fallback_hook(recent)
        recent_hooks, topic = topic, ""
    subject = _topic_subject(topic)
    if subject:
        cands = [f"This {subject} could hurt you",
                 f"Your brain never expected {subject}",
                 f"If you ignore {subject}, danger follows",
                 f"Imagine {subject} watching you tonight",
                 f"This {subject} is secretly dangerous"]
    else:
        cands = ["Your brain is hiding something scary",
                 "Imagine your mind lying tonight",
                 "This secret could hurt you",
                 "Your memory is secretly wrong"]
    for h in cands:
        if validate_hook(h, topic=topic, recent_hooks=recent_hooks) is None:
            return h
    return cands[0]


def write_script(title, source, recent_hooks=(), recent_titles=(), recent_keywords=()):
    """Script attempts with up to 3 retries (explicit word-count/expansion
    feedback). The best attempt wins; a short script is accepted only after
    all retries, logged clearly. Never blocks the post."""
    best = None
    feedback = ""
    for attempt in range(4):
        try:
            s = _script_once(title, source, feedback, recent_hooks, recent_titles, recent_keywords)
        except Exception as e:
            if best is None:
                raise
            print(f"script retry {attempt} failed ({e}); keeping best attempt so far", flush=True)
            break
        if best is None or _script_score(s, title, recent_hooks) < _script_score(best, title, recent_hooks):
            best = s
        problems = _script_problems(s, title, recent_hooks, recent_titles, recent_keywords)
        if not problems:
            best = s
            break
        if attempt < 3:
            print(f"script retry {attempt + 1}/3: " + "; ".join(problems), flush=True)
            feedback = ("FIX THESE PROBLEMS from your last attempt: " + "; ".join(problems) +
                        ". Rewrite the whole script fixing them. Count the words.\n")
        else:
            print("script warning: still imperfect after 3 retries: " +
                  "; ".join(problems) + "; using best attempt", flush=True)
    s = best
    words = script_word_count(s["scenes"])
    if words < script_target(title)[0] - 5:
        print(f"script warning: accepting short script ({words} words) after all "
              f"retries; video will be shorter than target", flush=True)
    hook_reason = validate_hook(s["scenes"][0]["text"], topic=title, recent_hooks=recent_hooks)
    if _norm(s["scenes"][0]["text"]).strip(".") in GENERIC_HOOKS:
        hook_reason = "generic ready-made hook"
    if hook_reason:
        fixed = fallback_hook(title, recent_hooks)
        print(f"hook fix: {s['scenes'][0]['text']!r} ({hook_reason}) "
              f"replaced with identity hook {fixed!r}", flush=True)
        s["scenes"][0]["text"] = fixed
    if validate_loop_ending(s["scenes"]):
        # Guarantee a looping question ending without a dead-end card.
        s["scenes"][-1] = {"text": "How accurate was this for you?",
                           "keyword": s["scenes"][-1]["keyword"]}
        print("ending fix: replaced non-looping ending with a loop question", flush=True)
    apply_cta(s["scenes"])
    print(f"Script: {script_word_count(s['scenes'])} words, {len(s['scenes'])} scenes, "
          f"hook={s['scenes'][0]['text']!r}", flush=True)
    return s

NICHE_KEYWORDS = {
    "identity": ("personality", "favorite color", "favourite colour", "birth order",
                 "your name", "habits", "introvert", "extrovert"),
    "psychology": ("brain", "mind", "delusion", "memory", "dream", "psychology",
                   "procrastination", "pareidolia", "phantom limb", "syndrome", "illusion",
                   "effect", "bias", "cognitive", "subconscious"),
    "mystery": ("mystery", "unsolved", "disappeared", "strange", "signal", "manuscript",
                "incident", "bloop", "ghost", "curse", "lost", "phantom", "island",
                "map", "ship"),
    # Ocean/nature: after mystery so "Phantom island" stays mystery on a tie,
    # but a plain desert/lake/volcano topic lands here, never tech.
    "ocean": ("ocean", "sea", "desert", "dune", "lake", "mountain", "forest",
              "cave", "volcano", "beach", "river", "waterfall", "glacier",
              "canyon", "reef", "coral", "nature", "animal", "creature",
              "earthquake", "singing sand", "sand", "island"),
    "space": ("space", "planet", "star", "ocean of", "voyager", "pillars", "galaxy",
              "moon", "mars", "universe", "astronaut", "rogue planet"),
    "tech": ("internet", "bots", "ai", "computer", "phone", "artificial", "robot",
             "switch", "technology", "online", "deepfake", "audio", "voice",
             "speech", "sound", "microphone", "headphones", "cloning"),
    "history": ("history", "ancient", "war", "king", "century", "empire", "dead man's"),
    # Body/everyday: Valsalva + epigenetic clock landed in mystery with
    # map/clock footage (2026-12-31); body topics are their own niche.
    "everyday": ("body", "ears", "ear", "nose", "breathing", "maneuver",
                 "heartbeat", "hiccup", "yawn", "sneeze", "goosebumps",
                 "dna", "aging", "genes", "blood pressure", "sleep",
                 "epigenetic", "telomere", "valsalva"),
}


def classify_niche(topic, title=""):
    text = f"{topic} {title}".lower()
    best, best_hits = "mystery", 0
    for niche, words in NICHE_KEYWORDS.items():
        hits = sum(1 for w in words if _word_match(w, text))
        if hits > best_hits:
            best, best_hits = niche, hits
    return best


def tts(text, path):
    """Synthesises speech and returns word timings [(word, start_s, end_s), ...]
    from Edge-TTS word boundaries when available, else []. Captions fall back
    to proportional timing when this returns []."""
    import edge_tts

    async def run(voice, rate, pitch):
        boundaries = []
        kwargs = {"rate": rate, "boundary": "WordBoundary"}
        if pitch:
            kwargs["pitch"] = pitch
        try:
            comm = edge_tts.Communicate(text, voice, **kwargs)
        except TypeError:
            kwargs.pop("pitch", None)  # older edge-tts without pitch support
            try:
                comm = edge_tts.Communicate(text, voice, **kwargs)
            except TypeError:
                kwargs.pop("boundary", None)
                comm = edge_tts.Communicate(text, voice, **kwargs)
        with open(path, "wb") as f:
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    f.write(chunk["data"])
                elif chunk.get("type") == "WordBoundary":
                    start = chunk.get("offset", 0) / 1e7
                    end = start + chunk.get("duration", 0) / 1e7
                    boundaries.append((str(chunk.get("text", "")), start, end))
        return boundaries

    attempts = [(VOICE, RATE, PITCH)] * 3
    if VOICE != FALLBACK_VOICE:
        attempts += [(FALLBACK_VOICE, "+18%", None)] * 2
    for voice, rate, pitch in attempts:
        try:
            boundaries = asyncio.run(run(voice, rate, pitch))
            if os.path.getsize(path) > 1000:
                print(f"voice: {voice} rate={rate} pitch={pitch or 'default'}")
                return boundaries
        except Exception as e:
            print(f"edge-tts failed ({voice}):", e)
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


def build_ass(text, boundaries, scene_duration, ending_question=""):
    """ASS phrase captions (competitor style): big white bold, thick black
    outline, bottom-centre, 2-4 words at a time; the spoken/key word is
    enlarged ~130% in yellow, words already spoken stay yellow, upcoming
    words stay white. One Dialogue event per word-step so the enlarged
    highlight moves with the voice. When ending_question is given (last
    scene), the full comment question also shows as an end-card for the
    last ~2 seconds."""
    timings = word_timings(text.upper(), boundaries, max(scene_duration - 0.15, 0.5))
    chunks, current = [], []
    for item in timings:
        current.append(item)
        if len(current) >= 3:
            chunks.append(current)
            current = []
    if current:
        if chunks and len(current) == 1:
            chunks[-1].extend(current)  # avoid a lone last word (max 4)
        else:
            chunks.append(current)

    def ts(sec):
        cs = max(0, int(round(sec * 100)))
        return f"0:{cs // 6000:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"

    def safe(word):
        return word.replace("{", "(").replace("}", ")").replace("\\", "/")

    events = []
    for idx, chunk in enumerate(chunks):
        chunk_start = 0.0 if idx == 0 else chunk[0][1]
        chunk_end = chunks[idx + 1][0][1] if idx + 1 < len(chunks) else scene_duration
        for step in range(len(chunk)):
            start = chunk_start if step == 0 else max(chunk[step][1], chunk_start)
            end = chunk[step + 1][1] if step + 1 < len(chunk) else chunk_end
            end = max(end, start + 0.05)
            parts = []
            for j, (word, _ws, _we) in enumerate(chunk):
                if j == step:
                    parts.append(
                        f"{{\\fs{CAPTION_HIGHLIGHT_FONT_SIZE}\\1c&H00E6FF&}}"
                        f"{safe(word)}{{\\r}}")
                elif j < step:
                    parts.append(f"{{\\1c&H00E6FF&}}{safe(word)}{{\\r}}")
                else:
                    parts.append(f"{{\\1c&HFFFFFF&}}{safe(word)}{{\\r}}")
            events.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,"
                          + " ".join(parts) + "\n")
    if ending_question and ending_question.strip().endswith("?"):
        q = ending_question.strip().upper()
        wrapped = "\\N".join(safe(l) for l in textwrap.wrap(q, 22))
        wrapped += "\\N{\\fs38\\1c&HFFFFFF&}" + END_CARD_CTA + "{\\r}"
        card_start = max(0.0, scene_duration - 2.0)
        events.append(
            f"Dialogue: 1,{ts(card_start)},{ts(scene_duration)},EndCard,,0,0,0,,"
            f"{{\\1c&H00E6FF&}}{wrapped}{{\\r}}\n")
    return (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        # White bold, thick black outline; spoken word enlarged yellow inline.
        # Alignment 2 + MarginV 260 = lower-third safe area, faces stay visible.
        f"Style: Cap,Montserrat ExtraBold,{CAPTION_FONT_SIZE},&H00FFFFFF,&H00FFFFFF,"
        "&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,40,40,260,1\n"
        # End-card: full comment question, middle of screen, boxed.
        "Style: EndCard,Montserrat ExtraBold,58,&H00FFFFFF,&H00FFFFFF,"
        "&H00000000,&H96000000,-1,0,0,0,100,100,0,0,3,4,0,5,50,50,0,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + "".join(events)
    )

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


# ============================ FOOTAGE / RENDER ============================
def plan_shots(duration, first_scene=False):
    """Shot lengths: first scene changes within ~1.4s, others at least
    every 2s, so the frame never sits still like a thumbnail."""
    limit = 1.4 if first_scene else 2.0  # competitor cut pace (v4.9)
    n = max(1, math.ceil(duration / limit))
    each = duration / n
    return [each] * n


def frame_brightness(path):
    """Mean luma (0-255) of the first frame via ffmpeg signalstats, or
    None when unmeasurable (then the clip is accepted, fail-safe)."""
    try:
        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(path), "-frames:v", "1",
             "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG",
             "-f", "null", "-"], capture_output=True, text=True, timeout=60)
        m = re.search(r"YAVG=([\d.]+)", p.stderr)
        return float(m.group(1)) if m else None
    except Exception:
        return None


def scene1_frame_ok(path):
    """Opening frame must not be near-black or washed white (v4.9)."""
    b = frame_brightness(path)
    return b is None or 35 <= b <= 225


def pexels(keyword, out, topic="", scene_index=None):
    """Downloads one busy portrait clip. Skips every clip used in this
    video AND in the last ~30 videos (PAST_FOOTAGE_IDS from history.json);
    the scene-1 opening clip additionally never repeats any past opening.
    Tries query variants and Pexels pages 1-3 before giving up, so a
    repeat is never the easy path. Raises only if all fail."""
    fallbacks = NICHE_FALLBACK_KEYWORDS.get(classify_niche(topic), BUSY_FALLBACK_KEYWORDS) \
        if topic else BUSY_FALLBACK_KEYWORDS
    hint = _topic_derived_keyword(topic) if topic else None
    ordered = ([hint] if hint else []) + fallbacks
    queries = _keyword_variants(keyword, topic) + \
        [q for q in dict.fromkeys(ordered) if q not in _keyword_variants(keyword, topic)]
    banned = USED_FOOTAGE_IDS | PAST_FOOTAGE_IDS
    if scene_index == 0:
        banned = banned | PAST_SCENE1_IDS
    last_err = None
    for q in queries:
        pages = [1, 2, 3]
        random.shuffle(pages)
        pages.sort(key=lambda pg: pg != 1)  # page 1 first, then shuffled 2/3
        for page in pages:
            try:
                r = requests.get("https://api.pexels.com/videos/search",
                                 headers={"Authorization": PEXELS_KEY}, timeout=30,
                                 params={"query": q, "orientation": "portrait",
                                         "per_page": 20, "page": page})
                vids = r.json().get("videos", []) if r.status_code == 200 else []
                if r.status_code != 200:
                    last_err = f"Pexels HTTP {r.status_code} for {q!r}"
                    print("footage warning:", last_err, flush=True)
                    break
            except Exception as e:
                last_err = f"Pexels search failed for {q!r}: {e}"
                print("footage warning:", last_err, flush=True)
                break
            fresh = [v for v in vids if v.get("id") not in banned]
            if vids and not fresh:
                print(f"footage: all {len(vids)} clips for {q!r} p{page} already "
                      "used in recent videos; trying next page/query", flush=True)
                continue
            # Prefer higher-res, but shuffle a wider top set so the same
            # few clips do not open every video.
            fresh.sort(key=lambda v: (v.get("width") or 0) * (v.get("height") or 0),
                       reverse=True)
            top = fresh[:10]
            random.shuffle(top)
            for v in top + fresh[10:]:
                files = [f for f in v.get("video_files", [])
                         if f.get("width") and 540 <= f["width"] <= 1440
                         and f.get("file_type") == "video/mp4"]
                files.sort(key=lambda f: abs(f["width"] - 720))
                if not files:
                    continue
                try:
                    resp = requests.get(files[0]["link"], timeout=180)
                    resp.raise_for_status()
                    if len(resp.content) < 50000:
                        continue
                    pathlib.Path(out).write_bytes(resp.content)
                    if scene_index == 0 and not scene1_frame_ok(out):
                        print(f"footage: scene-1 clip {v.get('id')} too dark/"
                              "washed out; trying next clip", flush=True)
                        continue
                    USED_FOOTAGE_IDS.add(v.get("id"))
                    USED_FOOTAGE_ORDER.append(v.get("id"))
                    if q != keyword:
                        print(f"footage fallback: {keyword!r} -> {q!r} "
                              f"(clip {v.get('id')})", flush=True)
                    return out
                except Exception as e:
                    last_err = f"download failed for {q!r}: {e}"
                    print("footage warning:", last_err, flush=True)
                    continue
    raise RuntimeError(f"no fresh footage for {keyword!r} ({last_err})")


def grade_filter(niche=""):
    """Cinematic grade: saturation/contrast/brightness lift, mild S-curve,
    light sharpening and vignette, plus a niche tint (ocean dark blue/teal,
    space black-orange warmth). Footage only, before captions. Returns ''
    when the grade is effectively disabled."""
    parts = []
    if (abs(GRADE_SATURATION - 1) > 0.001 or abs(GRADE_CONTRAST - 1) > 0.001
            or abs(GRADE_BRIGHTNESS) > 0.001):
        parts.append(f"eq=saturation={GRADE_SATURATION:.3f}:contrast={GRADE_CONTRAST:.3f}"
                     f":brightness={GRADE_BRIGHTNESS:.3f}")
    if GRADE_CURVE > 0.001:
        parts.append("curves=preset=medium_contrast")
    if GRADE_UNSHARP > 0.001:
        parts.append(f"unsharp=5:5:{GRADE_UNSHARP:.2f}:5:5:0.0")
    if GRADE_VIGNETTE > 0.001:
        parts.append(f"vignette=angle={GRADE_VIGNETTE:.3f}")
    if parts and niche == "ocean":
        parts.append("colorbalance=bs=0.12:bm=0.08:bh=0.05:rs=-0.04")
    elif parts and niche == "space":
        parts.append("colorbalance=rs=0.06:rm=0.03:bs=-0.05")
    return ",".join(parts)


def render_shot(clip, out, seconds, zoom_total, topic=""):
    """One shot: fill 720x1280, zoom in smoothly, light cinematic grade.
    Falls back to ungraded if the grade filter fails for any reason."""
    frames = max(1, round(seconds * 30))
    try:
        clip_dur = dur(str(clip))
    except Exception:
        clip_dur = seconds
    start = random.uniform(0, max(0.0, clip_dur - seconds)) if clip_dur > seconds + 0.5 else 0.0
    base_vf = ("scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,fps=30,"
               f"zoompan=z='1+{zoom_total:.4f}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
               f":d=1:s=720x1280:fps=30,setsar=1")
    grade = grade_filter(classify_niche(topic))
    attempts = [base_vf + ("," + grade if grade else "")]
    if grade:
        attempts.append(base_vf)
    last_err = None
    for vf in attempts:
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}",
                            "-stream_loop", "-1", "-i", str(clip), "-t", f"{seconds:.2f}",
                            "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                            "-pix_fmt", "yuv420p", "-r", "30", str(out)],
                           check=True, capture_output=True, text=True, timeout=300)
            return
        except Exception as e:
            last_err = e
            print(f"grade warning: render with vf={vf[-60:]!r} failed ({e}); retrying", flush=True)
    raise RuntimeError(f"render_shot failed graded and ungraded: {last_err}")


def render_gradient_shot(out, seconds):
    """Last-resort moving visual if every footage download fails (never blocks
    the post). Bright jewel tones, never near-black."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
           "-i", f"gradients=size=720x1280:rate=30:duration={seconds:.2f}"
                 ":c0=0x1D4E89:c1=0x7A1E5A:c2=0x14705A:c3=0x8A5A14:speed=0.02",
           "-t", f"{seconds:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "26", "-pix_fmt", "yuv420p", "-r", "30", str(out)]
    grade = grade_filter()
    if grade:
        graded = cmd[:]
        graded[graded.index("-t"):graded.index("-t")] = ["-vf", grade]
        try:
            subprocess.run(graded, check=True, capture_output=True, text=True, timeout=120)
            return
        except Exception as e:
            print(f"grade warning: gradient grade failed ({e}); ungraded fallback", flush=True)
    subprocess.run(cmd, check=True)


def render_scene(i, scene, ending_question=""):
    voice, out = W / f"v{i}.mp3", W / f"s{i}.mp4"
    boundaries = tts(scene["text"], str(voice))
    voice_dur = dur(str(voice))
    d = voice_dur + 0.15  # tight pad: no dead air between scenes
    SCENE_DURATIONS.append(d)
    shots = plan_shots(d, first_scene=(i == 0))
    zoom = 0.16 if i == 0 else 0.08
    print(f"Scene {i}: {len(shots)} shot(s) x {shots[0]:.2f}s, zoom {zoom:.0%}, "
          f"keyword={scene['keyword']!r}, text={scene['text']!r}", flush=True)
    shot_files = []
    for j, shot_seconds in enumerate(shots):
        clip, shot = W / f"c{i}_{j}.mp4", W / f"shot{i}_{j}.mp4"
        try:
            pexels(scene["keyword"], str(clip), topic=scene.get("topic", ""), scene_index=i)
            render_shot(clip, shot, shot_seconds, zoom if j == 0 else 0.08,
                        topic=scene.get("topic", ""))
        except Exception as e:
            print(f"footage warning: scene {i} shot {j} failed ({e})", flush=True)
            done = False
            if i == 0:  # gradient must never open a video if stock exists
                for kw in NICHE_FALLBACK_KEYWORDS.get(
                        classify_niche(scene.get("topic", "")), BUSY_FALLBACK_KEYWORDS):
                    try:
                        pexels(kw, str(clip), topic=scene.get("topic", ""), scene_index=0)
                        render_shot(clip, shot, shot_seconds, zoom,
                                    topic=scene.get("topic", ""))
                        done = True
                        break
                    except Exception:
                        continue
            if not done:
                print("footage warning: using moving gradient (last resort)", flush=True)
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
    ass_file.write_text(build_ass(scene["text"], boundaries, d, ending_question))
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
        fs = min(62, int(640 / (0.82 * max(len(l) for l in lines))))
        lh = int(fs * 1.3)
        y0 = int(1280 * 0.72 - len(lines) * lh / 2)  # lower-third safe area
        vf = "fps=30,setsar=1"
        for j, line in enumerate(lines):
            lf = W / f"cap{i}_{j}.txt"
            lf.write_text(line)
            vf += (f",drawtext=fontfile={FONT}:textfile={lf}:expansion=none:fontcolor=0xFFE600:fontsize={fs}:"
                   f"borderw=5:bordercolor=black:shadowcolor=black@0.6:shadowx=3:shadowy=3:"
                   f"x=(w-text_w)/2:y={y0 + j * lh}")
        if ending_question and ending_question.strip().endswith("?"):
            qlines = textwrap.wrap(ending_question.strip().upper(), 20) + [END_CARD_CTA]
            for j, line in enumerate(qlines):
                qf = W / f"end{i}_{j}.txt"
                qf.write_text(line)
                vf += (f",drawtext=fontfile={FONT}:textfile={qf}:expansion=none:"
                       f"fontcolor=0xFFE600:fontsize=54:borderw=6:bordercolor=black:"
                       f"box=1:boxcolor=black@0.6:boxborderw=18:"
                       f"x=(w-text_w)/2:y={500 + j * 72}:"
                       f"enable='between(t,{max(0.0, d - 2.0):.2f},{d:.2f})'")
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


def make_sfx(seconds, scene_starts, out):
    """Generated retention SFX (v4.9, free, no copyright): bass hit on the
    hook, a soft whoosh on every scene cut, a riser into the payoff.
    Quiet by design; returns None on any failure (music-only fallback)."""
    try:
        import numpy as np
        sr = 44100
        total = int(seconds * sr)
        mix = np.zeros(total)
        # Bass hit at 0s: pitch drop 130->42Hz, fast decay.
        n = int(0.55 * sr); t = np.arange(n) / sr
        freq = 42 + 88 * np.exp(-6 * t)
        phase = 2 * np.pi * np.cumsum(freq) / sr
        mix[:n] += 0.55 * np.sin(phase) * np.exp(-5 * t)
        rng = np.random.default_rng(7)
        for start in (scene_starts or [])[1:]:
            at = int(max(0.0, start - 0.12) * sr)
            n = int(0.28 * sr)
            if at + n > total:
                continue
            noise = rng.standard_normal(n)
            # crude band sweep: difference filter brightens as envelope rises
            noise = np.diff(np.concatenate([[0], noise]))
            env = np.sin(np.pi * np.arange(n) / n) ** 2
            mix[at:at + n] += 0.10 * noise * env
        # Riser into the last scene (payoff), 1.1s, very quiet.
        if scene_starts:
            start = max(0.0, scene_starts[-1] - 1.1)
            at, n = int(start * sr), int(1.1 * sr)
            if at + n <= total:
                t = np.arange(n) / sr
                sweep = np.sin(2 * np.pi * (300 + 700 * t / 1.1) * t)
                mix[at:at + n] += 0.05 * sweep * (t / 1.1)
        peak = np.max(np.abs(mix)) or 1.0
        mix = mix / peak * 0.7
        import wave
        stereo = np.repeat(mix[:, None], 2, axis=1)
        pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
        with wave.open(out, "wb") as wf:
            wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
        return out
    except Exception as e:
        print(f"sfx warning: generation failed ({e}); music only", flush=True)
        return None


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
        starts, acc = [], 0.0
        for sd in SCENE_DURATIONS:
            starts.append(acc); acc += sd
        sfx_path = make_sfx(d + 0.5, starts, str(W / "sfx.wav"))
        fc = (f"[1:a]volume={gain:.2f}dB,afade=t=in:st=0:d=1.5,"
              f"afade=t=out:st={max(d - 2, 0):.2f}:d=2[m];")
        inputs = ["-i", video, "-stream_loop", "-1", "-i", track]
        if sfx_path:
            inputs += ["-i", sfx_path]
            fc += ("[0:a][m][2:a]amix=inputs=3:duration=first:"
                   "dropout_transition=0:normalize=0,alimiter=limit=0.95[a]")
        else:
            fc += ("[0:a][m]amix=inputs=2:duration=first:"
                   "dropout_transition=0:normalize=0,alimiter=limit=0.95[a]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + inputs +
                       ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-t", f"{d:.2f}", out], check=True)
        return out
    except Exception as e:
        print(f"Music FAILED ({e}); posting voice-only video", flush=True)
        return video


def cover_words(title):
    """2-3 big cover words: the CAPS danger word plus subject words."""
    core = re.sub(r"#\w+", "", str(title or ""))
    core = re.sub(r"[^A-Za-z0-9' ]", " ", core)
    words = core.split()
    caps = [w for w in words if w.isupper() and len(w) > 2]
    rest = [w for w in words if w not in caps
            and w.lower() not in ("the", "a", "an", "of", "about", "fact", "facts")]
    picked = (caps[:1] + rest)[:3] or words[:3] or ["WATCH", "THIS"]
    return " ".join(w.upper() for w in picked)


def make_thumbnail(video, title, out="thumb.jpg"):
    """Auto cover (v4.9): brightest sampled frame + 2-3 huge words.
    Fail-safe: returns None on any error, posting never waits on it."""
    try:
        d = dur(video)
        best, best_b = None, -1
        for k, frac in enumerate((0.08, 0.25, 0.45, 0.65, 0.85)):
            frame = str(W / f"thumb_{k}.jpg")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                            "-ss", f"{d * frac:.2f}", "-i", video,
                            "-frames:v", "1", "-vf", "scale=720:1280",
                            "-q:v", "3", frame], check=True, timeout=120)
            b = frame_brightness(frame) or 0
            if 35 <= b <= 235 and b > best_b:
                best, best_b = frame, b
        if not best:
            return None
        words = cover_words(title).split()
        lines = [" ".join(words[:2]), " ".join(words[2:])] if len(words) > 2 else [" ".join(words)]
        vf = "eq=saturation=1.3:contrast=1.08"
        for j, line in enumerate([l for l in lines if l]):
            lf = W / f"thumb_word{j}.txt"
            lf.write_text(line)
            vf += (f",drawtext=fontfile={FONT}:textfile={lf}:expansion=none:"
                   f"fontcolor=0xFFE600:fontsize=110:borderw=10:bordercolor=black:"
                   f"x=(w-text_w)/2:y={150 + j * 140}")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", best,
                        "-vf", vf, "-frames:v", "1", "-q:v", "3", out],
                       check=True, timeout=120)
        print(f"Thumbnail: {out} words={cover_words(title)!r} brightness={best_b:.0f}", flush=True)
        return out
    except Exception as e:
        print(f"thumbnail warning: {e}; posting without cover", flush=True)
        return None


def upload(path, title, desc, tags, thumbnail=None):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds)
    body = {"snippet": {"title": f"{title} #Shorts"[:100],
                        "description": desc if "Made with AI" in desc else
                        f"{desc}\n\nMade with AI voice and stock footage.\n\n{make_hashtags(tags)}",
                        "tags": tags, "categoryId": "27"},
            # Synthetic-media disclosure: AI voice + generated music.
            "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True, chunksize=-1))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    if thumbnail:
        try:
            yt.thumbnails().set(videoId=vid,
                                media_body=MediaFileUpload(thumbnail,
                                                           mimetype="image/jpeg")).execute()
            print("Thumbnail set for", vid, flush=True)
        except Exception as e:
            print(f"thumbnail warning: set failed ({e}); video is live anyway", flush=True)
    return vid


def _yt_id_from_record(record):
    detail = str(((record.get("platforms") or {}).get("YouTube") or {}).get("detail", ""))
    m = re.search(r"(?:shorts/|watch\?v=|youtu\.be/)([A-Za-z0-9_-]{6,})", detail)
    return m.group(1) if m else None


def refresh_views(results, limit=20):
    """Views data loop (v4.9): pull real view counts for recent uploads
    into history records so niche weights learn. Official API with the
    existing upload credentials; any failure is logged and ignored -
    numbers are never fabricated."""
    try:
        targets = [(r, _yt_id_from_record(r)) for r in (results or [])
                   if isinstance(r, dict) and r.get("upload")]
        targets = [(r, vid) for r, vid in targets if vid][-limit:]
        if not targets:
            return 0
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                            token_uri="https://oauth2.googleapis.com/token",
                            client_id=os.environ["YT_CLIENT_ID"],
                            client_secret=os.environ["YT_CLIENT_SECRET"],
                            scopes=["https://www.googleapis.com/auth/youtube.upload"])
        yt = build("youtube", "v3", credentials=creds)
        resp = yt.videos().list(part="statistics",
                                id=",".join(v for _, v in targets)).execute()
        by_id = {item["id"]: int(item.get("statistics", {}).get("viewCount", 0))
                 for item in resp.get("items", [])}
        import datetime
        stamp = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=5))).strftime("%Y-%m-%d %H:%M")
        updated = 0
        for record, vid in targets:
            if vid in by_id:
                record["views"] = by_id[vid]
                record["views_checked_pkt"] = stamp
                updated += 1
        print(f"Views loop: updated {updated}/{len(targets)} videos; "
              f"niche boost={niche_view_boost(results)}", flush=True)
        return updated
    except Exception as e:
        print(f"views warning: refresh failed ({e}); continuing without", flush=True)
        return 0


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
    refresh_views(past_results)  # fail-safe; feeds niche weights
    topic, source = pick_topic(history, past_results)
    print("Topic:", topic)
    recent_hooks = [r.get("hook", "") for r in past_results if r.get("upload")][-8:]
    recent_titles = [r.get("title", "") for r in past_results if r.get("upload")][-8:]
    PAST_FOOTAGE_IDS.update(recent_footage_ids(past_results))
    PAST_SCENE1_IDS.update(recent_scene1_ids(past_results))
    RECENT_KEYWORDS.extend(recent_keywords(past_results))
    print(f"Footage guard: {len(PAST_FOOTAGE_IDS)} past clips and "
          f"{len(PAST_SCENE1_IDS)} past openings banned from reuse", flush=True)
    s = write_script(topic, source, recent_hooks=recent_hooks,
                     recent_titles=recent_titles,
                     recent_keywords=RECENT_KEYWORDS)
    print("Title:", s["title"])
    _last_q = s["scenes"][-1]["text"].split("?")[0] + "?"
    names = [render_scene(i, sc, _last_q if i == len(s["scenes"]) - 1 else "")
             for i, sc in enumerate(s["scenes"])]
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
            thumb = make_thumbnail("final.mp4", s["title"])
            vid = upload("final.mp4", s["title"], s["description"], s["tags"],
                         thumbnail=thumb)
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
        "niche": PICKED_BANK_NICHE or classify_niche(topic, s["title"]),
        "title": s["title"],
        "hook": s["scenes"][0]["text"],
        "duration_s": round(video_dur, 1),
        "footage_ids": list(USED_FOOTAGE_ORDER),
        "scene1_footage_id": USED_FOOTAGE_ORDER[0] if USED_FOOTAGE_ORDER else None,
        "keywords": [sc.get("keyword", "") for sc in s["scenes"]],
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
