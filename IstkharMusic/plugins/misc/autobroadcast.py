import asyncio
import os
import random
from datetime import datetime, timedelta, timezone

from pyrogram.enums import ButtonStyle
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import LOGGER_ID
from IstkharMusic import LOGGER, app
from IstkharMusic.utils.database import get_served_chats

BROADCAST_IMG = "IstkharMusic/assets/broadcast_img.jpg"
IST = timezone(timedelta(hours=5, minutes=30))
SCHEDULE_HOURS = (7, 13)  # 7:00 AM & 1:00 PM IST daily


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
    style = random.choice((ButtonStyle.DANGER, ButtonStyle.SUCCESS, ButtonStyle.PRIMARY))
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="Λᴅᴅ мє ʙΛʙγ",
                    url=f"https://t.me/{bot_user}?startgroup=true",
                    style=style,
                )
            ]
        ]
    )
    return caption, markup


async def send_scheduled_broadcast():
    chats = await get_served_chats()
    caption, markup = _build_broadcast_content()
    sent = 0
    failed = 0
    has_img = os.path.isfile(BROADCAST_IMG)

    for c in chats:
        chat_id = int(c["chat_id"])
        try:
            if has_img:
                await app.send_photo(chat_id, photo=BROADCAST_IMG, caption=caption, reply_markup=markup)
            else:
                await app.send_message(chat_id, text=caption, reply_markup=markup)
            sent += 1
            await asyncio.sleep(0.15)
        except FloodWait as fw:
            await asyncio.sleep(fw.value + 1)
        except Exception:
            failed += 1

    try:
        now_ist = datetime.now(IST).strftime("%Y-%m-%d %I:%M %p IST")
        await app.send_message(
            LOGGER_ID,
            "📢 <b>#𝗔𝗨𝗧𝗢_𝗕𝗥𝗢𝗔𝗗𝗖𝗔𝗦𝗧_𝗟𝗢𝗚</b>\n\n"
            f"<blockquote>◎ <b>ʙᴏᴛ :</b> {app.name} (@{app.username})\n"
            f"◎ <b>sᴇɴᴛ :</b> <code>{sent}</code> chats\n"
            f"◎ <b>ғᴀɪʟᴇᴅ :</b> <code>{failed}</code> chats\n"
            f"🕒 <b>ᴛɪᴍᴇ :</b> <code>{now_ist}</code></blockquote>",
        )
    except Exception:
        pass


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
