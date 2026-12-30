import asyncio
from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, Message

import config
from IstkharMusic import YouTube, app
from IstkharMusic.core.call import Istkhar
from IstkharMusic.misc import db
from IstkharMusic.utils.autoplay import get_autoplay_track, log_autoplay_started
from IstkharMusic.utils.database import get_loop, is_autoplay, is_thumb_enabled
from IstkharMusic.utils.decorators import AdminRightsCheck
from IstkharMusic.utils.inline import close_markup, stream_markup
from IstkharMusic.utils.stream.autoclear import auto_clean, clear_queue_notice
from IstkharMusic.utils.inline.play import send_player_card
from IstkharMusic.utils.thumbnails import prepare_player_thumb
from config import BANNED_USERS

# The shared transition guard is used when available; otherwise serialize commands locally.
_manual_transitions = set()


@app.on_message(
    filters.command(["skip", "cskip", "next", "cnext"]) & filters.group & ~BANNED_USERS
)
@AdminRightsCheck
async def skip(cli, message: Message, _, chat_id):
    switching = getattr(Istkhar, 'transitioning_chats', _manual_transitions)
    if chat_id in switching:
        return
    switching.add(chat_id)
    try:
        await _skip_locked(message, _, chat_id)
    finally:
        switching.discard(chat_id)


async def _skip_locked(message, _, chat_id):
    loop = await get_loop(chat_id)
    if loop != 0:
        return await message.reply_text(_["admin_8"])
    check = db.get(chat_id)
    if not check:
        return await message.reply_text(_["queue_2"])

    current = check[0]
    count = 1
    if len(message.command) > 1:
        query = message.text.split(None, 1)[1].strip()
        if not query.isnumeric():
            return await message.reply_text(_["admin_9"])
        count = int(query)
        if len(check) < 2:
            return await message.reply_text(_["admin_10"])
        if not 1 <= count < len(check):
            return await message.reply_text(_["admin_11"].format(len(check) - 1))

    mystic = None

    async def status(text):
        nonlocal mystic
        if mystic is None:
            mystic = await message.reply_text(text)
        else:
            try:
                await mystic.edit_text(text)
            except Exception:
                pass
        return mystic

    async def clear_status():
        if mystic is not None:
            try:
                await mystic.delete()
            except Exception:
                pass

    def still_current():
        live = db.get(chat_id)
        return live is check and bool(live) and live[0] is current

    try:
        next_item = check[count] if len(check) > count else None
        if next_item is None and await is_autoplay(chat_id):
            last_title = current.get("title", "")
            last_vidid = current.get("vidid", "")
            if last_title and last_vidid not in ("telegram", "soundcloud"):
                await status("<blockquote>🔁 <b>ᴧυᴛσᴘʟᴧʏ sᴋɪᴘ | ғєᴛᴄʜɪηɢ ηєxᴛ sσηɢ...</b></blockquote>")
                next_track = await get_autoplay_track(chat_id, last_title, last_vidid)
                if not still_current():
                    return await clear_status()
                if len(check) > count:
                    next_item = check[count]
                elif next_track:
                    next_item = {
                        "title": next_track["title"],
                        "dur": next_track["dur"],
                        "streamtype": "audio",
                        "by": "ᴀᴜᴛᴏᴘʟᴀʏ",
                        "user_id": 0,
                        "chat_id": message.chat.id,
                        "file": f"vid_{next_track['vidid']}",
                        "vidid": next_track["vidid"],
                        "seconds": next_track["seconds"],
                        "played": 0,
                    }
        if not still_current():
            return await clear_status()
        if next_item is None:
            await clear_status()
            await Istkhar.stop_stream(chat_id)
            await auto_clean(current)
            return await message.reply_text(
                _["admin_6"].format(message.from_user.mention, message.chat.title),
                reply_markup=close_markup(_),
            )

        queued = next_item["file"]
        videoid = next_item["vidid"]
        title = next_item["title"].title()
        user = next_item["by"]
        streamtype = next_item["streamtype"]
        video = streamtype == "video"
        duration = next_item.get("old_dur") or next_item["dur"]
        source = queued
        prepare_player_thumb(chat_id, next_item)
        if "live_" in queued:
            n, source = await YouTube.video(videoid, True)
            if n == 0 or not source:
                raise ValueError("Live source unavailable")
        elif "vid_" in queued:
            await status(
                "<blockquote>🔁 <b>ᴧυᴛσᴘʟᴧʏ sᴋɪᴘ | ᴅσᴡηʟσᴧᴅɪηɢ...</b></blockquote>"
                if next_item.get("by") == "ᴀᴜᴛᴏᴘʟᴀʏ" else _["call_7"]
            )
            source, direct = await YouTube.download(
                videoid, mystic, videoid=True, video=video
            )
            if not source:
                raise ValueError("Next source unavailable")
        elif "index_" in queued:
            source = videoid

        if not still_current():
            return await clear_status()
        await Istkhar.skip_stream(chat_id, source, video=video)
        if not still_current():
            return await clear_status()

        # Commit the queue only after the existing playback engine accepts the source.
        removed = check[:count]
        del check[:count]
        if not check or check[0] is not next_item:
            check.insert(0, next_item)
        next_item["played"] = 0
        if next_item.get("old_dur"):
            next_item["dur"] = next_item["old_dur"]
            next_item["seconds"] = next_item["old_second"]
            next_item["speed_path"] = None
            next_item["speed"] = 1.0
        await clear_queue_notice(next_item)
        log_autoplay_started(chat_id, next_item)
        for item in removed:
            await auto_clean(item)
        asyncio.create_task(clear_status())
    except Exception as exc:
        print(f"Skip transition failed: {type(exc).__name__}")
        await status(_["call_6"])
        return

    # A Telegram UI failure after successful playback must not report stream failure.
    try:
        if "index_" in queued:
            run = await message.reply_photo(
                photo=config.STREAM_IMG_URL,
                caption=_["stream_2"].format(user),
                reply_markup=InlineKeyboardMarkup(stream_markup(_, chat_id)),
            )
            if db.get(chat_id) and db[chat_id][0] is next_item:
                next_item["mystic"] = run
                next_item["markup"] = "tg"
        elif videoid == "telegram":
            await send_custom_ui(message, config.TELEGRAM_AUDIO_URL, config.TELEGRAM_VIDEO_URL, streamtype, config.SUPPORT_GROUP, title, duration, user, _, chat_id)
        elif videoid == "soundcloud":
            await send_custom_ui(message, config.SOUNDCLOUD_IMG_URL, config.TELEGRAM_VIDEO_URL, streamtype, config.SUPPORT_GROUP, title, duration, user, _, chat_id)
        else:
            await send_now_playing(message, videoid, title, duration, user, _, chat_id, "stream")
    except Exception as exc:
        print(f"Skip player UI error: {type(exc).__name__}")

async def send_now_playing(message, videoid, title, duration, user, _, chat_id, markup_type):
    button = stream_markup(_, chat_id)
    caption = _["stream_1"].format(
        f"https://t.me/{app.username}?start=info_{videoid}",
        title[:23],
        duration,
        user,
    )
    try:
        run = await send_player_card(
            chat_id=chat_id,
            original_chat_id=message.chat.id,
            videoid=videoid,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(button),
        )
        if db.get(chat_id) and db[chat_id][0].get("vidid") == videoid:
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = markup_type
    except Exception as exc:
        # Playback already switched. A card delivery issue is not a stream failure.
        print(f"Skip player card error: {type(exc).__name__}")

async def send_custom_ui(message, audio_img, video_img, streamtype, link, title, duration, user, _, chat_id):
    button = stream_markup(_, chat_id)
    photo = audio_img if str(streamtype) == "audio" else video_img
    run = await message.reply_photo(
        photo=photo,
        caption=_["stream_1"].format(
            link, title[:23], duration, user
        ),
        reply_markup=InlineKeyboardMarkup(button),
    )
    db[chat_id][0]["mystic"] = run
    db[chat_id][0]["markup"] = "tg"
