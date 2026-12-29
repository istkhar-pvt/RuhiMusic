from typing import Union
from pyrogram.types import InlineKeyboardMarkup
from .extras import colored_button
from IstkharMusic import app

def help_pannel(_, START: Union[bool, int] = None):
    first = [
        colored_button(
            text=_["CLOSE_BUTTON"],
            callback_data="close",
        )
    ]
    second = [
        colored_button(
            text=_["BACK_BUTTON"],
            callback_data="settingsback_helper",
        ),
    ]
    mark = second if START else first
    upl = InlineKeyboardMarkup(
        [
            [
                colored_button(text=_["H_B_1"], callback_data="help_callback hb1"),
                colored_button(text=_["H_B_2"], callback_data="help_callback hb2"),
                colored_button(text=_["H_B_3"], callback_data="help_callback hb15"),
            ],
            [
                colored_button(text=_["H_B_4"], callback_data="help_callback hb11"),
                colored_button(text=_["H_B_5"], callback_data="help_callback hb18"),
                colored_button(text=_["H_B_6"], callback_data="help_callback hb4"),
            ],
            [
                colored_button(text="Λɪ ᴍσσᴅ", callback_data="help_callback hb22"),
                colored_button(text=_["H_B_8"], callback_data="help_callback hb21"),
                colored_button(text=_["H_B_9"], callback_data="help_callback hb10"),
            ],
            [
                colored_button(text=_["H_B_10"], callback_data="help_callback hb20"),
                colored_button(text=_["H_B_11"], callback_data="help_callback hb9"),
                colored_button(text=_["H_B_12"], callback_data="help_callback hb17"),
            ],
            mark,
        ]
    )
    return upl


def help_back_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                colored_button(
                    text=_["BACK_BUTTON"],
                    callback_data="settings_back_helper",
                ),
            ]
        ]
    )
    return upl


def private_help_panel(_):
    buttons = [
        [
            colored_button(
                text=_["S_B_4"],
                url=f"https://t.me/{app.username}?start=help",
            ),
        ],
    ]
    return buttons
