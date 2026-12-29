import asyncio
import random
from py_yt import VideosSearch

# Unlimited per-chat played track history (never repeats during session)
_recent_history: dict[int, set[str]] = {}
# Consecutive failure counter per chat (stops only after 10 failures)
_fail_counts: dict[int, int] = {}

MAX_AUTOPLAY_FAILS = 10

_FALLBACK_QUERIES = [
    "{title} song",
    "{title} official audio",
    "{title} lofi",
    "{title} remix",
    "latest hindi songs",
    "trending bollywood songs",
    "punjabi hit songs",
    "indian romantic songs",
    "popular music playlist",
    "viral songs india",
]


def _time_to_seconds(duration: str) -> int:
    try:
        parts = [int(x) for x in str(duration).split(":")]
        return sum(val * (60 ** idx) for idx, val in enumerate(reversed(parts)))
    except Exception:
        return 0


def reset_autoplay_fail(chat_id: int):
    _fail_counts[chat_id] = 0


def record_autoplay_fail(chat_id: int) -> int:
    _fail_counts[chat_id] = _fail_counts.get(chat_id, 0) + 1
    return _fail_counts[chat_id]


async def get_autoplay_track(
    chat_id: int,
    last_title: str,
    last_vidid: str,
    max_retries: int = MAX_AUTOPLAY_FAILS,
):
    """Keep searching across queries up to max_retries (10) failures before giving up."""
    history = _recent_history.setdefault(chat_id, set())
    if last_vidid:
        history.add(last_vidid)

    base = (last_title or "hindi").strip()
    queries = [q.format(title=base) for q in _FALLBACK_QUERIES]
    attempts = 0

    while attempts < max_retries:
        query = queries[attempts % len(queries)]
        attempts += 1
        try:
            search = VideosSearch(query, limit=12)
            res = await asyncio.wait_for(search.next(), timeout=2.5)
            results = res.get("result", []) if isinstance(res, dict) else []
        except Exception:
            continue

        candidates = []
        for item in results:
            vid = item.get("id")
            dur = item.get("duration")
            title = item.get("title")
            if not vid or not title or not dur:
                continue
            sec = _time_to_seconds(dur)
            if sec < 45 or sec > 900:
                continue
            if vid == last_vidid or vid in history:
                continue
            candidates.append(
                {
                    "vidid": vid,
                    "title": title,
                    "dur": dur,
                    "seconds": sec,
                    "link": item.get("link") or f"https://www.youtube.com/watch?v={vid}",
                }
            )

        if candidates:
            pick = random.choice(candidates[:8])
            history.add(pick["vidid"])
            reset_autoplay_fail(chat_id)
            return pick

    return None
