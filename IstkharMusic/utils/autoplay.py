"""Classy-inspired artist, mood and language ranking; metadata-only recommendations."""
import asyncio
import random
import re
import time
from difflib import SequenceMatcher
from typing import Optional
import unicodedata

from py_yt import VideosSearch

# =========================================================
# CONFIG
# =========================================================
_HISTORY_LIMIT = 300         # remembered video ids per chat (no repeats)
_TITLE_HISTORY_LIMIT = 150   # remembered normalized titles per chat
_ANCHOR_LIMIT = 4            # how many human-picked songs shape the vibe
_POOL_TTL = 20 * 60          # seconds a cached pool stays fresh
_POOL_SIZE = 12
_MIN_SECONDS = 60
_MAX_SECONDS = 12 * 60       # single songs only, no jukeboxes
_TOP_PICK = 3                # choose among the best N candidates

AUTOPLAY_MARK = "ᴀᴜᴛᴏᴘʟᴀʏ"   # appears in queue item "by" for autoplay tracks

# =========================================================
# VIBE KNOWLEDGE
# =========================================================
_NOISE_WORDS = {
    "official", "video", "videos", "song", "songs", "audio", "lyrical", "lyrics",
    "lyric", "full", "hd", "4k", "1080p", "new", "latest", "music", "version",
    "out", "now", "hit", "hits", "feat", "ft", "featuring", "the", "an",
    "of", "in", "on", "and", "with", "from", "by", "to", "for", "is", "se",
    "ka", "ki", "ke", "ko", "hai", "ho", "main", "mein", "tum", "mera",
    "meri", "mere", "yeh", "jo", "hi", "bhi", "movie",
    "film", "soundtrack", "original", "studio", "visualizer", "visualiser",
    "teaser", "promo", "prod", "produced", "records", "record", "label",
    "presents", "present", "series", "tseries", "vevo", "topic", "youtube",
    "channel", "bass", "boosted", "remix", "slowed", "reverb", "lofi",
}

# language -> (title keyword regex, unicode script regex)
_LANGS = {
    "punjabi": (r"\b(punjabi|panjabi|sidhu|moose ?wala|diljit|ap dhillon|karan aujla|"
                r"amrit maan|babbu maan|gurdas|jass manak|sharry mann|ammy virk|"
                r"shubh|gippy|b praak|kaka|harnoor|jazzy b|hardy sandhu)\b", r"[\u0A00-\u0A7F]"),
    "haryanvi": (r"\b(haryanvi|masoom sharma|renuka panwar|sapna choudhary|raju punjabi|"
                 r"ajay hooda|pranjal dahiya|diler kharkiya)\b", None),
    "bhojpuri": (r"\b(bhojpuri|pawan singh|khesari|neelkamal|dinesh lal|nirahua|"
                 r"shilpi raj|samar singh|arvind akela)\b", None),
    "rajasthani": (r"\b(rajasthani|marwadi|ghoomar|gori nagori)\b", None),
    "tamil": (r"\b(tamil|anirudh|yuvan)\b", r"[\u0B80-\u0BFF]"),
    "telugu": (r"\b(telugu|devi sri prasad|dsp|thaman|pushpa)\b", r"[\u0C00-\u0C7F]"),
    "malayalam": (r"\b(malayalam|mollywood)\b", r"[\u0D00-\u0D7F]"),
    "kannada": (r"\b(kannada|sandalwood)\b", r"[\u0C80-\u0CFF]"),
    "bengali": (r"\b(bengali|bangla)\b", r"[\u0980-\u09FF]"),
    "marathi": (r"\b(marathi|ajay atul)\b", None),
    "gujarati": (r"\b(gujarati|garba)\b", r"[\u0A80-\u0AFF]"),
    "arabic": (r"\b(arabic|khaleeji|nasheed|nashid)\b", r"[\u0600-\u06FF]"),
    "korean": (r"\b(k-?pop|korean|bts|blackpink|stray kids)\b", r"[\uAC00-\uD7AF]"),
    "english": (r"\b(english|taylor swift|ed sheeran|the weeknd|billie eilish|dua lipa|"
                r"justin bieber|imagine dragons|coldplay|post malone|eminem|drake|"
                r"bruno mars|ariana grande|maroon 5|adele|selena gomez)\b", None),
    "hindi": (r"\b(hindi|bollywood|arijit|atif aslam|jubin|shreya ghoshal|sonu nigam|"
              r"neha kakkar|badshah|honey singh|darshan raval|armaan malik|"
              r"kumar sanu|udit narayan|alka yagnik|kishore kumar|lata|rafi|mohit chauhan|"
              r"vishal mishra|tulsi kumar|palak muchhal|guru randhawa|"
              r"raftaar|divine|emiway)\b", r"[\u0900-\u097F]"),
}

# Languages that sit close together (a Hindi song after a Punjabi one is fine,
# an English song is not).
_RELATED = [
    {"hindi", "punjabi", "haryanvi", "bhojpuri", "rajasthani", "marathi", "gujarati"},
    {"tamil", "telugu", "malayalam", "kannada"},
]

# mood / style tags -> regex
_TAGS = {
    "lofi": r"\b(lo-?fi|chill|study|relax(ing)?|calm)\b",
    "slowed": r"\b(slowed|reverb|sped ?up)\b",
    "remix": r"\b(remix|dj|club mix|edm|dance mix|bounce)\b",
    "phonk": r"\b(phonk|drift)\b",
    "sad": r"\b(sad|dard|bewafa|bewafai|breakup|judai|judaai|tanha|alvida|rula|rona|"
           r"heartbreak|broken|cry|tears|dukh|yaad|tadap|toota)\b",
    "romantic": r"\b(love|ishq|pyar|pyaar|mohabbat|romantic|dil|ishqa|dilbar|saajan|"
                r"sanam|jaan|kiss)\b",
    "party": r"\b(party|dance|nagin|club|nacho|dhol|bhangra|garba|dandiya|"
             r"wedding|shaadi|baraat|mashup)\b",
    "devotional": r"\b(bhajan|aarti|bhakti|mantra|chalisa|shiv|shiva|mahadev|bholenath|"
                  r"krishna|kanha|hanuman|ganesh|durga|mata|sai baba|kirtan|"
                  r"shabad|gurbani|naat|qawwali)\b",
    "rap": r"\b(rap|hip ?hop|drill|trap|rapper|diss|cypher|freestyle)\b",
    "retro": r"\b(retro|90s|80s|70s|old|classic|golden|purane|evergreen|vintage|"
             r"kishore|rafi|lata|asha|mukesh|rd burman)\b",
    "ghazal": r"\b(ghazal|jagjit|ghulam ali|mehdi hassan|nusrat|sufi|sufiana)\b",
    "instrumental": r"\b(instrumental|flute|piano|bgm|violin|guitar|saxophone)\b",
    "acoustic": r"\b(acoustic|unplugged|stripped|coke studio|sessions?)\b",
    "attitude": r"\b(attitude|gangster|gangsta|badmash|swag|legend|jatt|jatti|yaari|"
                r"thar|bullet)\b",
}

# energy: + high, - low
_ENERGY = {
    "party": 1, "remix": 1, "phonk": 1, "rap": 1, "attitude": 1,
    "lofi": -1, "slowed": -1, "sad": -1, "acoustic": -1, "ghazal": -1,
    "romantic": -0.3, "retro": -0.3, "instrumental": -0.3,
}

# Tags that mean "completely different kind of song" when they don't match.
_STRICT_TAGS = {"devotional", "ghazal", "instrumental", "rap"}

# Non-songs / low quality / wrong format: never autoplay these.
_BAD_TITLE = re.compile(
    r"\b(cover|karaoke|tutorial|how to|reaction|reacts?|review|interview|trailer|"
    r"teaser|making of|behind the scenes|full album|jukebox|nonstop|non-stop|"
    r"live stream|livestream|24/7|podcast|ringtone|whatsapp status|status video|"
    r"shorts|comedy|roast|dialogue|episode|vlog|news|speech|audiobook|"
    r"lecture|asmr|8d audio|10 hours|1 hour|hour loop|compilation)\b",
    re.I,
)

_LABELS = (
    "t-series", "tseries", "t series", "saregama", "zee music", "sony music",
    "tips official", "tips music", "speed records", "lahari", "times music",
    "eros now", "yrf", "vevo", "- topic",
)


# =========================================================
# TEXT HELPERS
# =========================================================
def _norm(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[\(\[\{].*?[\)\]\}]", " ", text)  # drop (...) [...]
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _tokens(text: str) -> set:
    return {
        w for w in _norm(text).split()
        if len(w) > 2 and w not in _NOISE_WORDS and not w.isdigit()
    }


def _meta_parts(title: str) -> list:
    title = unicodedata.normalize("NFKC", title or "")
    return [p.strip() for p in re.split(r"\s*[|•]\s*|\s+[Il]\s+", title) if p.strip()]


def _clean_title(part: str) -> str:
    aliases = {"ishk": "ishq", "isq": "ishq", "ishqu": "ishq", "pyaar": "pyar"}
    extra = {"status", "edit", "extended", "reupload", "reuploaded", "fresh",
             "sped", "up", "slow", "whatsapp", "cover", "karaoke", "yt"}
    return " ".join(aliases.get(w, w) for w in _norm(part).split()
                    if w not in _NOISE_WORDS and w not in extra and not w.isdigit())


def _credit_name(part: str) -> bool:
    part = _norm(part)
    return bool(part and any(
        re.fullmatch(rx, part, re.I) and part != lang
        for lang, (rx, _) in _LANGS.items()
    ))


def _title_and_artist(title: str, channel: str = "") -> tuple:
    parts = _meta_parts(title)
    first = parts[0] if parts else ""
    pair = re.split(r"\s+[-–—:]\s+", first, maxsplit=1)
    if len(pair) == 1:
        return first, ""
    left, right = pair
    channel_key = _norm(re.sub(r"\s*-\s*topic$", "", channel or "", flags=re.I))
    lkey, rkey = _norm(left), _norm(right)
    # Channel and known artist credits disambiguate both Artist - Song and Song - Artist.
    if channel_key and lkey == channel_key or _credit_name(left):
        return right, left
    if channel_key and rkey == channel_key or _credit_name(right):
        return left, right
    # Main title convention: short artist prefix followed by a longer song name.
    if len(lkey.split()) == 1 and len(rkey.split()) >= 2 and len(parts) > 1:
        return right, left
    if len(rkey.split()) == 1 and len(lkey.split()) >= 2:
        return left, right
    if len(lkey.split()) <= 2 and len(rkey.split()) >= 3 and len(parts) > 1:
        return right, left
    return left, ""


def song_key(title: str, channel: str = "") -> str:
    """Ignore the artist prefix and credits/album suffix when identifying a track."""
    track, _ = _title_and_artist(title, channel)
    return _clean_title(track)


def _head_keys(title: str) -> set:
    parts = _meta_parts(title)
    if not parts:
        return set()
    return {k for part in re.split(r"\\s+[-–—:]\\s+", parts[0], maxsplit=1)
            if (k := _clean_title(part))}


def _secondary_keys(title: str) -> set:
    # A title in a pipe-separated album/credit suffix is not a recommendation seed.
    return {key for part in _meta_parts(title)[1:]
            if (key := _clean_title(part)) and len(key.split()) >= 2}


def parse_duration(value) -> int:
    """'3:45' / '1:02:03' / 225 / None -> seconds (0 if unknown/live)."""
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    try:
        nums = [int(p) for p in str(value).strip().split(":")]
    except ValueError:
        return 0
    sec = 0
    for n in nums:
        sec = sec * 60 + n
    return sec


def format_duration(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# =========================================================
# VIBE PROFILE
# =========================================================
def analyze(title: str, channel: str = "") -> dict:
    """Extract language / tags / energy / keywords from a title (+ channel)."""
    raw = title or ""
    text = f"{raw} {channel or ''}".lower()

    lang_scores = {}
    for lang, (kw, script) in _LANGS.items():
        score = 0
        if kw and re.search(kw, text, re.I):
            score += 2
        if script and re.search(script, raw):
            score += 3
        if score:
            lang_scores[lang] = score
    lang = max(lang_scores, key=lang_scores.get) if lang_scores else None

    tags = {tag for tag, rx in _TAGS.items() if re.search(rx, text, re.I)}
    energy = sum(_ENERGY.get(t, 0) for t in tags)

    tokens = _tokens(raw)
    ch = (channel or "").strip().lower()
    if ch and not any(label in ch for label in _LABELS):
        tokens |= _tokens(channel)

    return {"lang": lang, "tags": tags, "energy": energy, "tokens": tokens}


def _blend(profiles: list) -> dict:
    """Combine several profiles (recent human picks, oldest -> newest)."""
    if not profiles:
        return {"lang": None, "langs": {}, "tags": set(), "energy": 0.0,
                "tokens": {}, "total_w": 0.0}

    langs, tag_w, tok_w = {}, {}, {}
    energy, total_w = 0.0, 0.0
    for i, p in enumerate(profiles):
        w = 1.0 + 1.5 * i  # newest request matters most
        total_w += w
        if p["lang"]:
            langs[p["lang"]] = langs.get(p["lang"], 0) + w
        for t in p["tags"]:
            tag_w[t] = tag_w.get(t, 0) + w
        for t in p["tokens"]:
            tok_w[t] = tok_w.get(t, 0) + w
        energy += p["energy"] * w

    return {
        "lang": max(langs, key=langs.get) if langs else None,
        "langs": langs,
        "tags": {t for t, w in tag_w.items() if w >= total_w * 0.4},
        "energy": energy / total_w,
        "tokens": tok_w,
        "total_w": total_w,
    }


# =========================================================
# PER-CHAT STATE (in-memory)
# =========================================================
_played_ids: dict = {}     # chat_id -> [vidid]
_played_titles: dict = {}  # chat_id -> [song_key]
_anchors: dict = {}        # chat_id -> [{vidid,title,seconds,profile}] human picks
_last_auto: dict = {}      # chat_id -> last autoplayed song_key
_pool: dict = {}           # chat_id -> {"ts": float, "items": [...]}
_anchor_rr: dict = {}      # chat_id -> round-robin counter
_last_yt: dict = {}         # chat_id -> {vidid,title} last real YouTube track (seed fallback)
_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def remember_played(chat_id: int, vidid: str):
    if not vidid:
        return
    hist = _played_ids.setdefault(chat_id, [])
    if vidid in hist:
        hist.remove(vidid)
    hist.append(vidid)
    if len(hist) > _HISTORY_LIMIT:
        del hist[: len(hist) - _HISTORY_LIMIT]


def clear_history(chat_id: int):
    _played_ids.pop(chat_id, None)
    _played_titles.pop(chat_id, None)
    _pool.pop(chat_id, None)


def reset_chat(chat_id: int):
    """Forget everything (use when a chat's session fully ends)."""
    for store in (_played_ids, _played_titles, _anchors, _last_auto, _pool, _anchor_rr, _last_yt, _selected_ids, _last_seed, _fail_counts):
        store.pop(chat_id, None)


def note_played(chat_id: int, title: str, vidid: str = None, by: str = "",
                channel: str = "", seconds: int = 0):
    """Feed every played track here so the chat's vibe is learned."""
    if not title:
        return
    remember_played(chat_id, vidid)
    if vidid and _YT_ID.match(str(vidid)):
        _last_yt[chat_id] = {"vidid": vidid, "title": title}
    key = song_key(title, channel)
    if key:
        titles = _played_titles.setdefault(chat_id, [])
        if key in titles:
            titles.remove(key)
        titles.append(key)
        if len(titles) > _TITLE_HISTORY_LIMIT:
            del titles[: len(titles) - _TITLE_HISTORY_LIMIT]

    if AUTOPLAY_MARK in (by or "") or "autoplay" in (by or "").casefold():
        _last_auto[chat_id] = key
        return
    # A human asked for this -> it shapes the vibe.
    anchors = _anchors.setdefault(chat_id, [])
    anchors[:] = [a for a in anchors if a["vidid"] != vidid or not vidid]
    anchors.append({"vidid": vidid, "title": title, "seconds": seconds,
                    "channel": channel, "profile": analyze(title, channel)})
    if len(anchors) > _ANCHOR_LIMIT:
        del anchors[: len(anchors) - _ANCHOR_LIMIT]
    _pool.pop(chat_id, None)  # new taste -> rebuild candidate pool


# =========================================================
# SCORING
# =========================================================
def _is_dup(key: str, known: list) -> bool:
    """Reject same title, extended title, transliteration and re-uploads."""
    if not key:
        return False
    words = set(key.split())
    for k in known:
        if not k:
            continue
        if key == k:
            return True
        # One-word anchors like Ishq must not spawn endless Ishq-title variants.
        if len(k.split()) == 1 and len(k) >= 4 and k in words:
            return True
        if len(key.split()) == 1 and len(key) >= 4 and key in set(k.split()):
            return True
        if len(key) > 6 and len(k) > 6 and SequenceMatcher(None, key, k).ratio() >= 0.82:
            return True
        if len(k.split()) >= 2 and re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", key):
            return True
        if len(key.split()) >= 2 and re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", k):
            return True
        other = set(k.split())
        small, large = (words, other) if len(words) <= len(other) else (other, words)
        if len(small) >= 3 and small <= large:
            return True
    return False


def _lang_relation(cand_lang: str, vibe: dict) -> float:
    """+ for same / requested language, small - for related, big - for foreign."""
    if cand_lang == vibe["lang"]:
        return 4.0
    if cand_lang in (vibe.get("langs") or {}):
        return 2.0
    for group in _RELATED:
        if cand_lang in group and vibe["lang"] in group:
            return -1.0
    return -6.0


def score_candidate(cand: dict, vibe: dict, chat_id: int = 0,
                    anchor_seconds: int = 0) -> Optional[float]:
    """Vibe score, or None when the candidate must be rejected (STRICT)."""
    title = cand.get("title") or ""
    sec = cand.get("duration_sec", 0)

    if _BAD_TITLE.search(title) or re.search(r"\b(playlist|song collection|all songs|best of|top\s*\d+|non\s*stop|jukebox|hits collection|songs mix|mashup)\b", title, re.I):
        return None
    if not sec or sec < _MIN_SECONDS:  # live streams / shorts / unknown
        return None
    max_sec = max(_MAX_SECONDS, anchor_seconds + 120) if anchor_seconds > _MAX_SECONDS else _MAX_SECONDS
    if sec > max_sec:
        return None

    p = analyze(title, cand.get("channel", ""))
    vt, ct = vibe.get("tags", set()), p["tags"]

    # ---- hard rules: never jump to another language or another "version" ----
    if vibe.get("lang") and p["lang"] and p["lang"] != vibe["lang"] \
            and p["lang"] not in (vibe.get("langs") or {}):
        return None                      # Hindi chat -> no Bhojpuri / English / Punjabi jump
    for t in ("phonk", "slowed", "remix", "lofi"):
        if t in ct and t not in vt:
            return None                  # normal song chat -> no phonk / slowed / remix
    if vibe.get("total_w"):
        for t in _STRICT_TAGS:
            if t in ct and t not in vt:
                return None              # no bhajan / ghazal / rap out of nowhere

    score = 0.0
    if vibe.get("lang") and p["lang"] == vibe["lang"]:
        score += 4.0
    elif vibe.get("lang"):
        score += 0.5                     # language not detectable from title

    score += 1.6 * len(vt & ct)
    for t in ("remix", "slowed", "lofi", "phonk"):
        if t in vt and t not in ct:
            score -= 1.0

    score -= 0.9 * abs(p["energy"] - vibe.get("energy", 0.0))

    tok_w = vibe.get("tokens") or {}
    total_w = vibe.get("total_w") or 1.0
    overlap = sum(tok_w[t] / total_w for t in p["tokens"] if t in tok_w)
    score += min(overlap, 2.0) * 1.8

    if anchor_seconds:
        ratio = sec / anchor_seconds
        if ratio > 2.2 or ratio < 0.4:
            score -= 1.0

    last = _last_auto.get(chat_id)
    if last and SequenceMatcher(None, song_key(title), last).ratio() > 0.6:
        score -= 1.5

    if re.search(r"\b(official|video song|lyrical|audio)\b", title, re.I):
        score += 0.4

    # YouTube Mix order of the latest request = YouTube's own "similar songs"
    pos = cand.get("mix_pos")
    if pos is not None:
        score += max(0.0, 3.0 - 0.2 * pos)

    return score


def rank_candidates(cands: list, chat_id: int) -> list:
    """Filter + score + dedupe a raw candidate list. Best first."""
    anchors = _anchors.get(chat_id, [])
    vibe = _blend([a["profile"] for a in anchors])
    anchor_secs = (anchors[-1].get("seconds") or 0) if anchors else 0

    played_ids = set(_played_ids.get(chat_id, []))
    known_keys = list(_played_titles.get(chat_id, []))
    # Reject album/credit titles that occurred in the anchor metadata, not just reuploads.
    secondary_keys = set().union(*(_secondary_keys(a["title"]) for a in anchors)) if anchors else set()

    seen_ids, seen_keys, scored = set(), [], []
    for c in cands:
        vid = c.get("vidid")
        if not vid or vid in seen_ids or vid in played_ids:
            continue
        key = song_key(c.get("title", ""), c.get("channel", ""))
        if not key or key in secondary_keys or _is_dup(key, known_keys) or _is_dup(key, seen_keys):
            continue
        if any(_is_dup(alias, known_keys) for alias in _head_keys(c.get("title", "")) if alias != key):
            continue
        s = score_candidate(c, vibe, chat_id, anchor_secs)
        if s is None:
            continue
        seen_ids.add(vid)
        seen_keys.append(key)
        scored.append((s, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [dict(c, score=round(s, 2)) for s, c in scored]


def weighted_pick(items: list) -> Optional[dict]:
    """Pick among songs that are almost as good as the best one."""
    if not items:
        return None
    best = items[0]["score"]
    top = [it for it in items[:3] if it["score"] >= best - 1.0] or items[:1]
    return random.choice(top)



# Use the existing search provider for metadata only. Playback is unchanged.
MAX_AUTOPLAY_FAILS = 10
_fail_counts = {}
_selected_ids = {}
_last_seed = {}
_chat_locks = {}

def reset_autoplay_fail(chat_id: int):
    _fail_counts[chat_id] = 0

def record_autoplay_fail(chat_id: int) -> int:
    _fail_counts[chat_id] = _fail_counts.get(chat_id, 0) + 1
    return _fail_counts[chat_id]

def _time_to_seconds(duration: str) -> int:
    return parse_duration(duration)

# Credits usually follow the track name in metadata, e.g. "Track | Artist | Film".
_CREDIT_NOISE = re.compile(r"\b(official|video|lyrics?|lyrical|audio|full|music|song|songs|version|"
                          r"remix|lofi|slowed|reverb|movie|film|trailer|teaser|love|romantic|"
                          r"sad|hits?|jukebox|records?|presents|visuali[sz]er|hd|4k)\b", re.I)

def _artist_names(title, channel=""):
    track, prefix = _title_and_artist(title, channel)
    credits = [prefix] if prefix else []
    # Prefer recognized names and actual artist channels; don't treat album/film
    # names in arbitrary pipe-separated credits as artists.
    for lang, (rx, _) in _LANGS.items():
        for hit in re.findall(rx, title or "", re.I):
            if hit.lower() != lang and not hit.lower().endswith(("music", "wood")):
                credits.append(hit)
    if channel and " - topic" in channel.lower():
        credits.insert(0, re.sub(r"\s*-\s*topic$", "", channel, flags=re.I).strip())
    result = []
    song = _clean_title(track)
    secondary = _secondary_keys(title)
    for credit in credits:
        norm = _norm(credit)
        if norm and _clean_title(credit) != song and not (
            _clean_title(credit) in secondary and not _credit_name(credit)
        ) and norm not in {_norm(x) for x in result}:
            result.append(credit)
    return result[:4]


def _artist_affinity(candidate, anchor):
    target = _norm(f"{candidate.get('title', '')} {candidate.get('channel', '')}")
    return sum(3.5 for a in anchor if re.search(r"(?<!\w)" + re.escape(_norm(a)) + r"(?!\w)", target))

async def _search(query, limit=15):
    try:
        search = VideosSearch(query, limit=limit)
        response = await asyncio.wait_for(search.next(), timeout=5)
        result = response.get("result", []) if isinstance(response, dict) else []
        tracks = []
        for item in result:
            vid, title = item.get("id"), item.get("title")
            dur = parse_duration(item.get("duration"))
            if not vid or not title or not dur:
                continue
            channel = item.get("channel") or ""
            channel = channel.get("name", "") if isinstance(channel, dict) else str(channel)
            tracks.append({"vidid": vid, "title": title, "channel": channel,
                           "duration_sec": dur, "duration_min": format_duration(dur),
                           "link": item.get("link") or f"https://www.youtube.com/watch?v={vid}"})
        return tracks
    except asyncio.CancelledError:
        raise
    except Exception:
        return []

def _mix_metadata_sync(video_id):
    """Read flat related-track metadata only, never media files."""
    if not _YT_ID.fullmatch(str(video_id or "")):
        return []
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True,
            "skip_download": True, "playlistend": 25, "socket_timeout": 4,
            "retries": 0, "extractor_retries": 0}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}&list=RD{video_id}", download=False)
    result = []
    for position, row in enumerate((info or {}).get("entries") or []):
        if not isinstance(row, dict):
            continue
        vid, title = row.get("id"), row.get("title")
        seconds = parse_duration(row.get("duration"))
        if not vid or not title or not seconds:
            continue
        result.append({"vidid": vid, "title": title,
                       "channel": row.get("channel") or row.get("uploader") or "",
                       "duration_sec": seconds, "duration_min": format_duration(seconds),
                       "link": f"https://www.youtube.com/watch?v={vid}", "mix_pos": position})
    return result


async def _mix_metadata(video_id):
    if not _YT_ID.fullmatch(str(video_id or "")):
        return []
    try:
        return await asyncio.wait_for(asyncio.to_thread(_mix_metadata_sync, video_id), timeout=10)
    except asyncio.CancelledError:
        raise
    except Exception:
        return []


def _queries(chat_id, seed_title):
    anchors = _anchors.get(chat_id, [])
    anchor = anchors[-1]["title"] if anchors else seed_title
    vibe = _blend([a["profile"] for a in anchors])
    lang = vibe.get("lang") or ""
    tags = vibe.get("tags", set())
    mood = next((x for x in ("sad", "romantic", "party", "devotional", "lofi", "slowed", "remix", "rap", "retro", "ghazal", "acoustic") if x in tags), "")
    artists = _artist_names(anchor, anchors[-1].get("channel", "") if anchors else "")
    qs = []
    for artist in artists[:3]:
        qs.append(" ".join(filter(None, [artist, lang, mood, "songs"])))
    # Do not search the exact seed title; it mostly returns reuploads.
    if artists and (lang or mood):
        qs.append(" ".join(filter(None, [artists[0], lang, mood, "music"])))
    if lang or mood:
        qs.append(" ".join(filter(None, [lang, mood, "songs"])))
    # No random trending / remix / language fallback.
    return list(dict.fromkeys(qs))

def _rank_for_chat(candidates, chat_id):
    anchors = _anchors.get(chat_id, [])
    artists = _artist_names(anchors[-1]["title"], anchors[-1].get("channel", "")) if anchors else []
    ranked = rank_candidates(candidates, chat_id)
    for c in ranked:
        c["score"] += _artist_affinity(c, artists)
    return sorted(ranked, key=lambda c: c["score"], reverse=True)

async def get_autoplay_track(chat_id, last_title, last_vidid, max_retries=MAX_AUTOPLAY_FAILS):
    """Classy-style anchored recommendations; retains RuhiMusic's result schema."""
    if not last_title:
        return None
    lock = _chat_locks.setdefault(chat_id, asyncio.Lock())
    async with lock:
        selected = _selected_ids.setdefault(chat_id, [])
        seed = (last_vidid, song_key(last_title))
        if _last_seed.get(chat_id) != seed:
            is_auto = last_vidid in selected
            note_played(chat_id, last_title, last_vidid, by=AUTOPLAY_MARK if is_auto else "")
            _last_seed[chat_id] = seed
        if not _anchors.get(chat_id):
            note_played(chat_id, last_title, last_vidid)
        state = _pool.get(chat_id, {})
        fresh = time.time() - state.get("ts", 0) < _POOL_TTL
        candidates = _rank_for_chat(state.get("items", []), chat_id) if fresh else []
        if not candidates:
            anchors = _anchors.get(chat_id, [])
            anchor_id = anchors[-1].get("vidid") if anchors else None
            ids = list(dict.fromkeys(v for v in (last_vidid, anchor_id) if v and _YT_ID.fullmatch(str(v))))
            queries = _queries(chat_id, last_title)[:max(1, min(int(max_retries), 8))]
            raw = []
            # Classy-style related metadata plus artist/mood search in parallel.
            batches = await asyncio.gather(*[_mix_metadata(v) for v in ids], *[_search(q) for q in queries[:3]])
            for batch in batches:
                raw.extend(batch)
            candidates = _rank_for_chat(raw, chat_id)
            if len(candidates) < 5 and len(queries) > 3:
                for batch in await asyncio.gather(*[_search(q) for q in queries[3:]]):
                    raw.extend(batch)
                candidates = _rank_for_chat(raw, chat_id)
            candidates = candidates[:_POOL_SIZE]
        if not candidates:
            record_autoplay_fail(chat_id)
            return None
        pick = weighted_pick(candidates)
        selected.append(pick["vidid"])
        del selected[:-_HISTORY_LIMIT]
        remember_played(chat_id, pick["vidid"])
        key = song_key(pick["title"], pick.get("channel", ""))
        titles = _played_titles.setdefault(chat_id, [])
        titles.append(key)
        del titles[:-_TITLE_HISTORY_LIMIT]
        _last_auto[chat_id] = key
        _pool[chat_id] = {"ts": time.time(), "items": [c for c in candidates if c["vidid"] != pick["vidid"]]}
        reset_autoplay_fail(chat_id)
        return dict(pick, dur=pick["duration_min"], seconds=pick["duration_sec"])



def log_autoplay_started(chat_id, item):
    """Schedule a single logger notice after the call accepted an autoplay track."""
    if item.get("by") != AUTOPLAY_MARK or item.get("_autoplay_logged"):
        return
    item["_autoplay_logged"] = True
    asyncio.create_task(_send_autoplay_log(chat_id, dict(item)))


async def _send_autoplay_log(chat_id, item):
    from html import escape
    from config import LOGGER_ID
    from IstkharMusic import app

    if not LOGGER_ID:
        return
    origin = item.get("chat_id") or chat_id
    try:
        group = await app.get_chat(origin)
        name = group.title or str(origin)
    except Exception:
        name = str(origin)
    title = escape(str(item.get("title") or "Unknown")[:250])
    duration = escape(str(item.get("dur") or "Unknown"))
    chat_title = escape(str(name)[:150])
    text = (
        "#𝗔𝗨𝗧𝗢𝗣𝗟𝗔𝗬_𝗟𝗢𝗚\n\n"
        "<blockquote><b>♫ ᴧυᴛσᴘʟᴧʏ ᴛʀᴧᴄᴋ sᴛᴧʀᴛєᴅ</b></blockquote>\n"
        "<blockquote>"
        f"🎵 <b>ᴛɪᴛʟє :</b> {title}\n"
        f"⌛ <b>ᴅυʀᴧᴛɪση :</b> {duration}\n"
        f"◎ <b>ᴄʜᴧᴛ :</b> {chat_title}\n"
        f"◎ <b>ᴄʜᴧᴛ ɪᴅ :</b> <code>{origin}</code>\n"
        "👤 <b>ʙʏ :</b> ᴀᴜᴛᴏᴘʟᴀʏ"
        "</blockquote>"
    )
    try:
        await app.send_message(LOGGER_ID, text, disable_web_page_preview=True)
    except Exception:
        # A logger error/FloodWait must not interrupt the voice-chat stream.
        pass
