import asyncio
import random

from pyrogram.enums import ButtonStyle
from pyrogram.errors import FloodWait, MessageNotModified
from pyrogram.types import InlineKeyboardMarkup, Message

from IstkharMusic.utils.inline.start import private_panel

_STYLES = (ButtonStyle.SUCCESS, ButtonStyle.PRIMARY, ButtonStyle.DANGER)


async def cycle_start_markup(msg: Message, _, cycles: int = 12):
    """Rotate /start button colors every 5 seconds for up to 60s safely."""
    for _i in range(cycles):
        await asyncio.sleep(5)
        try:
            await msg.edit_reply_markup(
                reply_markup=InlineKeyboardMarkup(private_panel(_, style=random.choice(_STYLES)))
            )
        except FloodWait as fw:
            await asyncio.sleep(fw.value + 1)
        except MessageNotModified:
            continue
        except Exception:
            break
