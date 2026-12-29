import random
from pyrogram import filters
from pyrogram.types import Message
from IstkharMusic import app
import config


@app.on_message(
    filters.command(["play", "vplay", "cplay", "cvplay", "playforce", "vplayforce"])
    & filters.group,
    group=5,
)
async def send_search_sticker(_, message: Message):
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
