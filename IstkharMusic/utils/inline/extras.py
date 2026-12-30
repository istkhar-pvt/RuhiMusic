from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import SUPPORT_GROUP


def colored_button(*args, **kwargs):
    kwargs.pop('style', None)
    return InlineKeyboardButton(*args, **kwargs)


def botplaylist_markup(_):
    buttons = [
        [
            colored_button(text=_["S_B_9"], url=SUPPORT_GROUP),
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    return buttons


def close_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                colored_button(
                    text=_["CLOSE_BUTTON"],
                    callback_data="close",
                ),
            ]
        ]
    )
    return upl


def supp_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                colored_button(
                    text=_["S_B_9"],
                    url=SUPPORT_GROUP,
                ),
            ]
        ]
    )
    return upl



# Keep transient control feedback out of the conversation history.
async def _delete_after(message, delay=20):
    import asyncio
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


def expire_notice(message, delay=20):
    import asyncio
    asyncio.create_task(_delete_after(message, delay))
    return message


async def temporary_reply(message, *args, **kwargs):
    return expire_notice(await message.reply_text(*args, **kwargs))
