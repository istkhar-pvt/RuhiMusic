from typing import Union
from pyrogram.enums import ButtonStyle
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from IstkharMusic import app

def help_pannel(_, START: Union[bool, int] = None):
    first = [
        InlineKeyboardButton(
            text=_["CLOSE_BUTTON"],
            callback_data="close",
            style=ButtonStyle.SUCCESS,
        )
    ]
    second = [
        InlineKeyboardButton(
            text=_["BACK_BUTTON"],
            callback_data="settingsback_helper",
            style=ButtonStyle.SUCCESS,
        ),
    ]
    mark = second if START else first
    upl = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(text=_["H_B_1"], callback_data="help_callback hb1", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_2"], callback_data="help_callback hb2", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_3"], callback_data="help_callback hb15", style=ButtonStyle.SUCCESS),
            ],
            [
                InlineKeyboardButton(text=_["H_B_4"], callback_data="help_callback hb11", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_5"], callback_data="help_callback hb18", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_6"], callback_data="help_callback hb4", style=ButtonStyle.SUCCESS),
            ],
            [
                InlineKeyboardButton(text="Λɪ ᴍσσᴅ", callback_data="help_callback hb22", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_8"], callback_data="help_callback hb21", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_9"], callback_data="help_callback hb10", style=ButtonStyle.SUCCESS),
            ],
            [
                InlineKeyboardButton(text=_["H_B_10"], callback_data="help_callback hb20", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_11"], callback_data="help_callback hb9", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton(text=_["H_B_12"], callback_data="help_callback hb17", style=ButtonStyle.SUCCESS),
            ],
            mark,
        ]
    )
    return upl


def help_back_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_["BACK_BUTTON"],
                    callback_data="settings_back_helper",
                    style=ButtonStyle.SUCCESS,
                ),
            ]
        ]
    )
    return upl


def private_help_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_4"],
                url=f"https://t.me/{app.username}?start=help",
                style=ButtonStyle.SUCCESS,
            ),
        ],
    ]
    return buttons
