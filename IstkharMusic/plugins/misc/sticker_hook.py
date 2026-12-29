import random
from pyrogram import filters
from pyrogram.types import Message
from IstkharMusic import app
import config
from config import BANNED_USERS


# Search feedback is sent by the main play handler. Do not register a second handler.
async def send_search_sticker(_, message: Message):
    if len(message.command or []) < 2 and not message.reply_to_message:
        return
    sticker_id = getattr(config, "SEARCH_STICKER", "")
    if not sticker_id:
        pool = getattr(config, "STICKERS", [])
        if pool:
            sticker_id = random.choice(pool)
    if not sticker_id:
        return
    try:
        await message.reply_sticker(sticker_id)
    except Exception:
        pass
