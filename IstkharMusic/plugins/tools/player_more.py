from pyrogram import filters
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup

from config import BANNED_USERS
from IstkharMusic import app
from IstkharMusic.misc import db
from IstkharMusic.plugins.tools.autoplay import _announce_autoplay, _is_admin_or_sudo
from IstkharMusic.plugins.tools.thumb import _announce_thumb
from IstkharMusic.utils.database import (
    autoplay_off,
    autoplay_on,
    get_lang,
    is_autoplay,
    is_thumb_enabled,
    thumb_off,
    thumb_on,
)
from IstkharMusic.utils.formatters import seconds_to_min
from IstkharMusic.utils.inline.play import stream_markup, stream_markup_timer, player_more_markup
from strings import get_string


@app.on_callback_query(filters.regex(r"^player_more (open|back|auto|thumb)\|-?\d+$") & ~BANNED_USERS)
async def player_more_callback(_, query: CallbackQuery):
    action, chat = query.data.split(None, 1)[1].split("|", 1)
    chat_id = int(chat)
    playing = db.get(chat_id)
    if not playing or not query.message:
        return await query.answer("Player is no longer active.", show_alert=True)
    item = playing[0]
    mystic = item.get("mystic")
    if not mystic or mystic.id != query.message.id or mystic.chat.id != query.message.chat.id:
        return await query.answer("This player is no longer active.", show_alert=True)
    if not await _is_admin_or_sudo(chat_id, query.from_user.id):
        return await query.answer("» ᴏɴʟʏ ɢʀᴏᴜᴘ ᴀᴅᴍɪɴs ᴄᴀɴ ᴜsᴇ ᴛʜɪs.", show_alert=True)

    notice = None
    if action == "back":
        item["more_open"] = False
        try:
            lang = get_string(await get_lang(chat_id))
        except Exception:
            lang = get_string("en")
        if item.get("seconds", 0):
            buttons = stream_markup_timer(
                lang, chat_id, seconds_to_min(item.get("played", 0)), item["dur"]
            )
        else:
            buttons = stream_markup(lang, chat_id)
    else:
        await is_autoplay(chat_id)
        await is_thumb_enabled(chat_id)
        if action == "auto":
            enabled = not await is_autoplay(chat_id)
            await (autoplay_on if enabled else autoplay_off)(chat_id)
            notice = ("auto", enabled)
        elif action == "thumb":
            enabled = not await is_thumb_enabled(chat_id)
            await (thumb_on if enabled else thumb_off)(chat_id)
            notice = ("thumb", enabled)
        item["more_open"] = True
        buttons = player_more_markup(chat_id)

    await query.answer()
    try:
        await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(buttons))
    except Exception:
        pass

    if notice:
        mode, enabled = notice
        if mode == "auto":
            await _announce_autoplay(chat_id, query.from_user, enabled)
        else:
            await _announce_thumb(chat_id, query.from_user, enabled)
