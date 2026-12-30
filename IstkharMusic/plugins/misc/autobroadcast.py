import asyncio
import os
import time
from datetime import datetime, timedelta, timezone

from pyrogram import filters
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import LOGGER_ID, OWNER_ID
from IstkharMusic import LOGGER, app
from IstkharMusic.utils.database import get_served_chats, get_served_users, usersdb

BROADCAST_IMG = "IstkharMusic/assets/broadcast_img.jpg"
IST = timezone(timedelta(hours=5, minutes=30))
SCHEDULE_HOURS = (7, 13)  # 7:00 AM & 1:00 PM IST daily
_BROADCAST_LOCK = asyncio.Lock()
_LAST_BROADCAST = None
_PROMO_COOLDOWN = 15 * 60


def _build_broadcast_content():
    bot_name = app.name or "Music Bot"
    bot_user = app.username or ""
    caption = (
        f"◎ <b>ᴛʜɪs ɪs 「{bot_name}」</b> 🎧\n\n"
        "➻ <b>ᴀ ғᴀsᴛ &amp; ᴘᴏᴡᴇʀғᴜʟ ᴛᴇʟᴇɢʀᴀᴍ\n"
        "ᴍᴜsɪᴄ ᴘʟᴀʏᴇʀ ʙᴏᴛ ᴡɪᴛʜ sᴏᴍᴇ\n"
        "ᴀᴡᴇsᴏᴍᴇ ғᴇᴀᴛᴜʀᴇs.</b>\n\n"
        "<b>sᴜᴘᴘᴏʀᴛᴇᴅ ᴘʟᴀᴛғᴏʀᴍs :</b> ʏᴏᴜᴛᴜʙᴇ,\n"
        "sᴘᴏᴛɪғʏ, ʀᴇssᴏ, ᴀᴘᴘʟᴇ ᴍᴜsɪᴄ ᴀɴᴅ\n"
        "sᴏᴜɴᴅᴄʟᴏᴜᴅ."
    )
    if bot_user:
        caption += f"\n\n🤖 @{bot_user}"
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="Λᴅᴅ мє ʙΛʙγ",
                    url=f"https://t.me/{bot_user}?startgroup=true",
                )
            ]
        ]
    )
    return caption, markup


def _recipient_ids(rows, key, private=False):
    result = set()
    for row in rows:
        try:
            recipient = int(row[key])
        except (ValueError, TypeError, KeyError):
            continue
        if private and recipient > 0 and not row.get("promo_opt_out"):
            result.add(recipient)
        elif not private and recipient < 0:
            result.add(recipient)
    return result


async def _deliver_promos(ids, caption, markup, has_img):
    sent = failed = 0
    for chat_id in sorted(ids):
        for attempt in range(2):
            try:
                if has_img:
                    await app.send_photo(chat_id, photo=BROADCAST_IMG, caption=caption, reply_markup=markup)
                else:
                    await app.send_message(chat_id, text=caption, reply_markup=markup)
                sent += 1
                break
            except FloodWait as fw:
                await asyncio.sleep(fw.value + 1)
                if attempt:
                    failed += 1
            except Exception:
                failed += 1
                break
        await asyncio.sleep(0.5)
    return sent, failed


async def _send_broadcast_once():
    # Only existing groups and users who have started the bot in private.
    chats = _recipient_ids(await get_served_chats(), "chat_id")
    users = _recipient_ids(await get_served_users(), "user_id", private=True)
    caption, markup = _build_broadcast_content()
    user_markup = InlineKeyboardMarkup(markup.inline_keyboard + [[
        InlineKeyboardButton("sᴛσᴘ ᴘʀσϻσ", callback_data="selfpromo_unsubscribe"),
    ]])
    has_img = os.path.isfile(BROADCAST_IMG)
    chat_sent, chat_failed = await _deliver_promos(chats, caption, markup, has_img)
    user_sent, user_failed = await _deliver_promos(users, caption, user_markup, has_img)
    try:
        now_ist = datetime.now(IST).strftime("%Y-%m-%d %I:%M %p IST")
        await app.send_message(
            LOGGER_ID,
            "📢 <b>#𝗔𝗨𝗧𝗢_𝗕𝗥𝗢𝗔𝗗𝗖𝗔𝗦𝗧_𝗟𝗢𝗚</b>\n\n"
            f"<blockquote>◎ <b>ʙσᴛ :</b> {app.name} (@{app.username})\n"
            f"◎ <b>ɢʀσυᴘs :</b> {chat_sent} sent / {chat_failed} failed\n"
            f"◎ <b>υsєʀs :</b> {user_sent} sent / {user_failed} failed\n"
            f"🕒 <b>ᴛɪϻє :</b> <code>{now_ist}</code></blockquote>",
        )
    except Exception:
        pass
    return chat_sent, chat_failed, user_sent, user_failed


@app.on_callback_query(filters.regex(r"^selfpromo_unsubscribe$"))
async def selfpromo_unsubscribe(_, query):
    if not query.message or not query.from_user or query.message.chat.id != query.from_user.id:
        return await query.answer("Private chat only.", show_alert=True)
    await usersdb.update_one({"user_id": query.from_user.id}, {"$set": {"promo_opt_out": True}}, upsert=True)
    await query.answer("Promotion messages disabled. Use /startpromo to enable them again.", show_alert=True)
    try:
        await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(
            query.message.reply_markup.inline_keyboard[:-1]
        ))
    except Exception:
        pass


@app.on_message(filters.command("startpromo") & filters.private)
async def selfpromo_subscribe(_, message):
    if message.from_user:
        await usersdb.update_one({"user_id": message.from_user.id}, {"$unset": {"promo_opt_out": ""}}, upsert=True)
        await message.reply_text("✅ ᴘʀσϻσ ϻєssᴧɢєs єηᴧʙʟєᴅ.")


async def send_scheduled_broadcast():
    global _LAST_BROADCAST
    if _BROADCAST_LOCK.locked():
        return None
    async with _BROADCAST_LOCK:
        now = time.monotonic()
        if _LAST_BROADCAST is not None and now - _LAST_BROADCAST < _PROMO_COOLDOWN:
            return None
        _LAST_BROADCAST = now
        try:
            return await _send_broadcast_once()
        finally:
            _LAST_BROADCAST = time.monotonic()


@app.on_message(filters.command("selfpromo") & filters.user(OWNER_ID) & ~filters.forwarded)
async def selfpromo_command(client, message):
    if not message.from_user or message.from_user.id != OWNER_ID:
        return
    if _BROADCAST_LOCK.locked():
        return await message.reply_text("<blockquote>❖ ʙʀσᴧᴅᴄᴧsᴛ ɪs ᴧʟʀєᴧᴅʏ ʀυηηɪηɢ.</blockquote>")
    if _LAST_BROADCAST is not None and time.monotonic() - _LAST_BROADCAST < _PROMO_COOLDOWN:
        return await message.reply_text("<blockquote>❖ ᴘʟєᴧsє ᴡᴧɪᴛ 15 ϻɪηυᴛєs ʙєᴄᴧυsє ᴧ ᴘʀσϻσ ᴊυsᴛ ʀᴧη.</blockquote>")
    status = await message.reply_text("<blockquote>📢 <b>sєʟғ ᴘʀσϻσ sᴛᴧʀᴛєᴅ...</b></blockquote>")
    try:
        result = await send_scheduled_broadcast()
        if result is None:
            return await status.edit_text("<blockquote>❖ ʙʀσᴧᴅᴄᴧsᴛ ɪs ʙυsʏ σʀ ση ᴄσσʟᴅσᴡη.</blockquote>")
        chat_sent, chat_failed, user_sent, user_failed = result
        await status.edit_text(
            "<blockquote>✅ <b>sєʟғ ᴘʀσϻσ ᴄσϻᴘʟєᴛєᴅ</b>\n"
            f"◎ ɢʀσυᴘs : <code>{chat_sent}</code> sent / <code>{chat_failed}</code> failed\n"
            f"◎ υsєʀs : <code>{user_sent}</code> sent / <code>{user_failed}</code> failed</blockquote>"
        )
    except Exception as exc:
        LOGGER(__name__).warning(f"Self-promo error: {exc}")
        await status.edit_text("<blockquote>❖ ʙʀσᴧᴅᴄᴧsᴛ ғᴧɪʟєᴅ. ᴄʜєᴄᴋ ʟσɢs.</blockquote>")


async def auto_broadcast_loop():
    LOGGER(__name__).info("Auto-Broadcast Scheduler Started (07:00 AM & 01:00 PM IST)...")
    last_sent_key = None
    while True:
        now = datetime.now(IST)
        key = (now.date(), now.hour)
        if now.hour in SCHEDULE_HOURS and now.minute == 0 and last_sent_key != key:
            last_sent_key = key
            try:
                await send_scheduled_broadcast()
            except Exception as e:
                LOGGER(__name__).warning(f"Auto-broadcast error: {e}")
        await asyncio.sleep(30)
