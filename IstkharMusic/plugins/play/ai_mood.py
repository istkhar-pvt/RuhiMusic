import asyncio
import re
from py_yt import VideosSearch
from pyrogram import filters
from pyrogram.types import Message

from config import BANNED_USERS
from IstkharMusic import YouTube, app
from IstkharMusic.core.call import Istkhar
from IstkharMusic.misc import db
from IstkharMusic.utils.database import is_active_chat

# Trigger words that indicate the user wants music queued
_PLAY_VERBS = (
    "bajao",
    "baja",
    "lagao",
    "laga",
    "chalao",
    "chala",
    "play",
    "sunao",
    "suna",
    "playlist",
    "songs",
    "song",
    "gaana",
    "gane",
    "gaane",
    "music",
)

# Filler words stripped when extracting the clean mood/genre query
_FILLER_WORDS = {
    "bajao", "baja", "do", "de", "karo", "kar", "please", "pls", "plz",
    "lagao", "laga", "chalao", "chala", "play", "sunao", "suna", "bhai",
    "yaar", "bro", "baby", "jaan", "mujhe", "hume", "koi", "kuch", "ek",
    "ka", "ki", "ke", "wala", "wali", "wale", "typ", "type", "playlist",
    "100", "best", "badiya", "mast", "achha", "acha", "accha", "banao",
    "bna", "dalo", "dal", "la", "leke", "aa", "jaye", "jao", "nonstop",
}

_SEARCH_VARIANTS = [
    "{mood} songs",
    "{mood} hit songs",
    "{mood} latest songs",
    "{mood} best playlist",
    "{mood} trending music",
    "{mood} official audio",
]


def _to_seconds(dur: str) -> int:
    try:
        parts = [int(x) for x in str(dur).split(":")]
        return sum(v * (60 ** i) for i, v in enumerate(reversed(parts)))
    except Exception:
        return 0


def _bot_wake_tokens() -> set[str]:
    tokens = set()
    raw_name = (app.name or "").strip().lower()
    if raw_name:
        cleaned = re.sub(r"[^a-z0-9\s]", " ", raw_name)
        for part in cleaned.split():
            if len(part) >= 3 and part not in ("bot", "music", "the", "official"):
                tokens.add(part)
    uname = (app.username or "").strip().lower()
    if uname:
        tokens.add(f"@{uname}")
        base = re.sub(r"(music|bot|_)+", " ", uname).strip().split()
        for part in base:
            if len(part) >= 3:
                tokens.add(part)
    return tokens


def _extract_mood_from_text(text: str) -> str | None:
    low = text.lower().strip()
    if not low or low.startswith("/"):
        return None
    wake_tokens = _bot_wake_tokens()
    if not wake_tokens:
        return None

    matched_wake = None
    for tok in sorted(wake_tokens, key=len, reverse=True):
        if re.search(rf"(?<!\w){re.escape(tok)}(?!\w)", low):
            matched_wake = tok
            break
    if not matched_wake:
        return None

    # Require at least one music intent word so normal chat mentions don't hijack
    if not any(re.search(rf"\b{re.escape(v)}\b", low) for v in _PLAY_VERBS):
        return None

    stripped = re.sub(rf"(?<!\w){re.escape(matched_wake)}(?!\w)", " ", low)
    words = [
        w for w in re.sub(r"[^a-z0-9\s]", " ", stripped).split()
        if w not in _FILLER_WORDS and len(w) >= 2
    ]
    mood = " ".join(words).strip()
    return mood if mood else "trending hindi"


async def _fetch_up_to_100_tracks(mood: str, limit: int = 100) -> list[dict]:
    seen: set[str] = set()
    tracks: list[dict] = []

    for template in _SEARCH_VARIANTS:
        if len(tracks) >= limit:
            break
        q = template.format(mood=mood)
        try:
            search = VideosSearch(q, limit=25)
            res = await asyncio.wait_for(search.next(), timeout=3.5)
            results = res.get("result", []) if isinstance(res, dict) else []
        except Exception:
            continue

        for item in results:
            if len(tracks) >= limit:
                break
            vid = item.get("id")
            title = item.get("title")
            dur = item.get("duration")
            if not vid or not title or not dur or vid in seen:
                continue
            sec = _to_seconds(dur)
            if sec < 45 or sec > 900:
                continue
            seen.add(vid)
            tracks.append(
                {
                    "vidid": vid,
                    "title": title,
                    "dur": dur,
                    "seconds": sec,
                }
            )
    return tracks


async def _queue_mood_playlist(message: Message, mood: str):
    chat_id = message.chat.id
    by_user = message.from_user.mention if message.from_user else "ᴀɪ ᴅᴊ"
    user_id = message.from_user.id if message.from_user else 0

    status = await message.reply_text(
        f"<blockquote>🤖 <b>ᴀɪ ᴍᴏᴏᴅ ᴅᴊ</b>\n"
        f"🔎 <b>ᴍᴏᴏᴅ :</b> <code>{mood}</code>\n"
        "• 100 ᴛʀᴀᴄᴋs ᴛᴀᴋ ᴘʟᴀʏʟɪsᴛ ʙᴀɴᴀ ʀᴀʜᴀ ʜᴏᴏɴ...</blockquote>"
    )

    tracks = await _fetch_up_to_100_tracks(mood, limit=100)
    if not tracks:
        return await status.edit_text(
            f"<blockquote>❌ <code>{mood}</code> ᴋᴇ ʟɪʏᴇ sᴏɴɢs ɴᴀʜɪ ᴍɪʟᴇ. ᴅᴜsʀᴀ ᴍᴏᴏᴅ ᴛʀʏ ᴋᴀʀᴏ.</blockquote>"
        )

    queue = db.setdefault(chat_id, [])
    was_active = await is_active_chat(chat_id) and bool(queue)

    for tr in tracks:
        queue.append(
            {
                "title": tr["title"],
                "dur": tr["dur"],
                "streamtype": "audio",
                "by": by_user,
                "user_id": user_id,
                "chat_id": chat_id,
                "file": f"vid_{tr['vidid']}",
                "vidid": tr["vidid"],
                "seconds": tr["seconds"],
                "played": 0,
            }
        )

    if not was_active:
        first = tracks[0]
        try:
            file_path, _direct = await YouTube.download(
                first["vidid"], status, videoid=True, video=False
            )
            await Istkhar.join_call(chat_id, chat_id, file_path, video=False)
            queue[0]["file"] = file_path
        except Exception:
            pass

    await status.edit_text(
        "<blockquote>✨ <b>ᴀɪ ᴍᴏᴏᴅ ᴘʟᴀʏʟɪsᴛ ʀᴇᴀᴅʏ!</b>\n\n"
        f"◎ <b>ᴍᴏᴏᴅ :</b> <code>{mood}</code>\n"
        f"◎ <b>ǫᴜᴇᴜᴇᴅ :</b> <code>{len(tracks)}</code> sᴏɴɢs\n"
        f"◎ <b>ʙʏ :</b> {by_user}\n\n"
        "• /skip — ɴᴇxᴛ sᴏɴɢ • /stop — ᴄʟᴇᴀʀ ǫᴜᴇᴜᴇ</blockquote>"
    )


@app.on_message(filters.command(["aiplaylist", "mood", "dj"]) & filters.group & ~BANNED_USERS)
async def ai_playlist_cmd(_, message: Message):
    if len(message.command) < 2:
        bot_first = (app.name or "Bot").split()[0]
        return await message.reply_text(
            "<blockquote>🤖 <b>ᴀɪ ᴍᴏᴏᴅ ᴘʟᴀʏʟɪsᴛ</b>\n\n"
            f"• <b>ᴜsᴀɢᴇ 1 :</b> <code>/aiplaylist sad hindi</code>\n"
            f"• <b>ᴜsᴀɢᴇ 2 :</b> <code>{bot_first} party songs bajao</code>\n"
            "• <b>ᴜsᴀɢᴇ 3 :</b> <code>/mood lofi chill</code></blockquote>"
        )
    mood = message.text.split(None, 1)[1].strip()
    await _queue_mood_playlist(message, mood)


@app.on_message(filters.text & filters.group & ~BANNED_USERS, group=12)
async def ai_wake_word_listener(_, message: Message):
    if not message.text:
        return
    mood = _extract_mood_from_text(message.text)
    if not mood:
        return
    await _queue_mood_playlist(message, mood)
