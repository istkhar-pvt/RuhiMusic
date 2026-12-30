import asyncio
import html
import logging
import random

from pyrogram import filters
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup

from config import BANNED_USERS
from IstkharMusic import app
from IstkharMusic.core.call import Istkhar
from IstkharMusic.misc import db
from IstkharMusic.plugins.tools.autoplay import _announce_autoplay, _is_admin_or_sudo
from IstkharMusic.plugins.tools.thumb import _announce_thumb
from IstkharMusic.utils.database import (
    autoplay_off, autoplay_on, get_lang, get_loop, group_assistant,
    is_autoplay, is_thumb_enabled, set_loop, thumb_off, thumb_on,
)
from IstkharMusic.utils.formatters import seconds_to_min
from IstkharMusic.utils.inline.extras import expire_notice
from IstkharMusic.utils.inline.play import stream_markup, stream_markup_timer
from strings import get_string

log = logging.getLogger(__name__)
_control_locks = {}


async def _notice(chat, text):
    try:
        expire_notice(await app.send_message(chat, text))
    except Exception:
        log.warning("Could not send temporary player notice")


class _CallbackMessage:
    """Use the same skip transition as /skip, with the actual button user."""
    def __init__(self, query):
        self.chat = query.message.chat
        self.from_user = query.from_user
        self.id = query.message.id
        self.command = ["skip"]
        self.text = "/skip"

    async def reply_text(self, text, **kwargs):
        return expire_notice(await app.send_message(self.chat.id, text, **kwargs))

    async def reply_photo(self, photo, **kwargs):
        return await app.send_photo(self.chat.id, photo, **kwargs)


async def skip_from_button(query, chat_id, lang):
    from IstkharMusic.plugins.admins.skip import _skip_locked, _manual_transitions

    switching = getattr(Istkhar, "transitioning_chats", _manual_transitions)
    if chat_id in switching:
        return await query.answer("ᴀɴᴏᴛʜᴇʀ ᴛʀᴀᴄᴋ ɪs ʟᴏᴀᴅɪɴɢ.", show_alert=True)
    switching.add(chat_id)
    try:
        await query.answer()
        await _skip_locked(_CallbackMessage(query), lang, chat_id)
    finally:
        switching.discard(chat_id)


async def _language(chat_id):
    try:
        return get_string(await get_lang(chat_id))
    except Exception:
        return get_string("en")


@app.on_callback_query(filters.regex(r"^player_more (open|back|auto|thumb|mute|loop|shuffle|skip|queue)\|-?\d+$") & ~BANNED_USERS)
async def player_more_callback(_, query: CallbackQuery):
    action, chat = query.data.split(None, 1)[1].split("|", 1)
    chat_id = int(chat)
    playing = db.get(chat_id)
    if not playing or not query.message:
        return await query.answer("ᴘʟᴀʏᴇʀ ɪs ɴᴏ ʟᴏɴɢᴇʀ ᴀᴄᴛɪᴠᴇ.", show_alert=True)
    item = playing[0]
    mystic = item.get("mystic")
    if not mystic or mystic.id != query.message.id or mystic.chat.id != query.message.chat.id:
        return await query.answer("ᴛʜɪs ᴘʟᴀʏᴇʀ ɪs ɴᴏ ʟᴏɴɢᴇʀ ᴀᴄᴛɪᴠᴇ.", show_alert=True)
    if not await _is_admin_or_sudo(chat_id, query.from_user.id):
        return await query.answer("ᴏɴʟʏ ɢʀᴏᴜᴘ ᴀᴅᴍɪɴs ᴄᴀɴ ᴜsᴇ ᴛʜɪs.", show_alert=True)
    lang = await _language(chat_id)
    if action == "skip":
        return await skip_from_button(query, chat_id, lang)

    lock = _control_locks.setdefault(chat_id, asyncio.Lock())
    async with lock:
        if not db.get(chat_id) or db[chat_id][0] is not item:
            return await query.answer("ᴛʀᴀᴄᴋ ʜᴀs ᴄʜᴀɴɢᴇᴅ.", show_alert=True)
        notice = None
        alert = None
        announce = None
        try:
            if action == "back":
                item["more_open"] = False
            else:
                await is_autoplay(chat_id)
                await is_thumb_enabled(chat_id)
                if action == "auto":
                    enabled = not await is_autoplay(chat_id)
                    await (autoplay_on if enabled else autoplay_off)(chat_id)
                    announce = ("auto", enabled)
                elif action == "thumb":
                    enabled = not await is_thumb_enabled(chat_id)
                    await (thumb_on if enabled else thumb_off)(chat_id)
                    announce = ("thumb", enabled)
                elif action == "mute":
                    assistant = await group_assistant(Istkhar, chat_id)
                    muted = not item.get("muted", False)
                    await (assistant.mute if muted else assistant.unmute)(chat_id)
                    item["muted"] = muted
                    alert = "🔇 ᴀssɪsᴛᴀɴᴛ ᴍᴜᴛᴇᴅ ɪɴ ᴠᴏɪᴄᴇ ᴄʜᴀᴛ." if muted else "🔊 ᴀssɪsᴛᴀɴᴛ ᴜɴᴍᴜᴛᴇᴅ ɪɴ ᴠᴏɪᴄᴇ ᴄʜᴀᴛ."
                elif action == "loop":
                    enabled = not bool(await get_loop(chat_id))
                    await set_loop(chat_id, 10 if enabled else 0)
                    notice = "🔁 <b>ʟᴏᴏᴘ ᴇɴᴀʙʟᴇᴅ (10 ʀᴇᴘᴇᴀᴛs).</b>" if enabled else "🔁 <b>ʟᴏᴏᴘ ᴅɪsᴀʙʟᴇᴅ.</b>"
                elif action == "shuffle":
                    if len(playing) < 3:
                        alert = "ɴᴏᴛ ᴇɴᴏᴜɢʜ ǫᴜᴇᴜᴇᴅ ᴛʀᴀᴄᴋs."
                    else:
                        rest = playing[1:]
                        random.shuffle(rest)
                        playing[1:] = rest
                        notice = "🔀 <b>ǫᴜᴇᴜᴇ sʜᴜғғʟᴇᴅ.</b>"
                elif action == "queue":
                    lines = [f"{i}. {html.escape(str(track.get('title', 'Unknown'))[:100])}" for i, track in enumerate(playing[1:16], 1)]
                    notice = "<b>♫ ᴜᴘ ɴᴇxᴛ</b>\n" + ("\n".join(lines) or "ɴᴏ ǫᴜᴇᴜᴇᴅ ᴛʀᴀᴄᴋs.")
                item["more_open"] = True
        except Exception as exc:
            log.warning("Player control %s failed: %s", action, type(exc).__name__)
            return await query.answer("ᴄᴏɴᴛʀᴏʟ ғᴀɪʟᴇᴅ. ᴛʀʏ ᴀɢᴀɪɴ.", show_alert=True)

        if alert:
            await query.answer(alert, show_alert=True)
        else:
            await query.answer()
        try:
            buttons = stream_markup_timer(lang, chat_id, seconds_to_min(item.get("played", 0)), item["dur"]) if item.get("seconds", 0) else stream_markup(lang, chat_id)
            await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(buttons))
        except Exception:
            pass
        if announce:
            mode, enabled = announce
            if mode == "auto":
                await _announce_autoplay(chat_id, query.from_user, enabled)
            else:
                await _announce_thumb(chat_id, query.from_user, enabled)
        elif notice:
            await _notice(query.message.chat.id, notice)


@app.on_callback_query(filters.regex(r"^queue_action (game|skip)\|-?\d+$") & ~BANNED_USERS)
async def queue_action_callback(_, query: CallbackQuery):
    action, chat = query.data.split(None, 1)[1].split("|", 1)
    chat_id = int(chat)
    if not query.message:
        return await query.answer()
    if action == "game":
        await query.answer()
        return await _notice(query.message.chat.id, f"🎲 <b>ᴅɪᴄᴇ ʀᴏʟʟ</b> — {random.randint(1, 6)}")
    if not await _is_admin_or_sudo(chat_id, query.from_user.id):
        return await query.answer("ᴏɴʟʏ ɢʀᴏᴜᴘ ᴀᴅᴍɪɴs ᴄᴀɴ sᴋɪᴘ.", show_alert=True)
    if not db.get(chat_id):
        return await query.answer("ǫᴜᴇᴜᴇ ɪs ᴇᴍᴘᴛʏ.", show_alert=True)
    await skip_from_button(query, chat_id, await _language(chat_id))
