from datetime import datetime

from pyrogram import filters
from pyrogram.types import Message

from IstkharMusic import app
from IstkharMusic.core.call import Istkhar
from IstkharMusic.utils import bot_sys_stats
from IstkharMusic.utils.decorators.language import language
from IstkharMusic.utils.inline import supp_markup
from config import BANNED_USERS, rotating_image


@app.on_message(filters.command(["ping", "alive"]) & ~BANNED_USERS)
@language
async def ping_com(client, message: Message, _):
    start = datetime.now()
    response = await message.reply_photo(
        photo=rotating_image("ping"),
        caption=_["ping_1"].format(app.mention),
    )
    pytgping = await Istkhar.ping()
    UP, CPU, RAM, DISK = await bot_sys_stats()
    resp = (datetime.now() - start).total_seconds() * 1000
    await response.edit_caption(
        _["ping_2"].format(resp, app.mention, UP, RAM, CPU, DISK, pytgping),
        reply_markup=supp_markup(_),
    )
