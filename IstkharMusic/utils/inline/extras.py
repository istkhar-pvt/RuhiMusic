import random

from pyrogram.enums import ButtonStyle
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import SUPPORT_GROUP


def colored_button(*args, **kwargs):
    kwargs.setdefault('style', random.choice((ButtonStyle.PRIMARY, ButtonStyle.SUCCESS, ButtonStyle.DANGER)))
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
