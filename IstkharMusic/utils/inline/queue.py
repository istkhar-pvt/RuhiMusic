from typing import Union

from pyrogram.types import InlineKeyboardMarkup
from .extras import colored_button
from config import OWNER_ID

def queue_markup(
    _,
    DURATION,
    CPLAY,
    videoid,
    played: Union[bool, int] = None,
    dur: Union[bool, int] = None,
):
    not_dur = [
        [
            colored_button(
                text=_["QU_B_1"],
                callback_data=f"GetQueued {CPLAY}|{videoid}",
            ),
            colored_button(
                text=_["CLOSE_BUTTON"],
                callback_data="close",
            ),
        ]
    ]
    dur = [
        [
            colored_button(
                text=_["QU_B_2"].format(played, dur),
                callback_data="GetTimer",
            )
        ],
        [
            colored_button(
                text=_["QU_B_1"],
                callback_data=f"GetQueued {CPLAY}|{videoid}",
            ),
            colored_button(
                text=_["CLOSE_BUTTON"],
                callback_data="close",
            ),
        ],
    ]
    info_row = [colored_button(text="🏛 ʙσᴛ-ɪηғσ", callback_data="bot_info_popup")]
    upl = InlineKeyboardMarkup((not_dur if DURATION == "Unknown" else dur) + [info_row])
    return upl


def queue_back_markup(_, CPLAY):
    upl = InlineKeyboardMarkup(
        [
            [
                colored_button(
                    text=_["BACK_BUTTON"],
                    callback_data=f"queue_back_timer {CPLAY}",
                ),
                colored_button(
                    text=_["CLOSE_BUTTON"],
                    callback_data="close",
                ),
            ]
        ]
    )
    return upl


def aq_markup(_, chat_id):
    return [
        [colored_button(text="⌘ ᴅєᴠєʟσᴘєʀ", url=f"tg://user?id={OWNER_ID}")],
        [
            colored_button(text="🏛 ʙσᴛ-ɪηғσ", callback_data="bot_info_popup"),
            colored_button(text="sᴋɪᴘ ‣‣I", callback_data=f"queue_action skip|{chat_id}"),
        ],
        [colored_button(text=_["CLOSE_BUTTON"], callback_data="close")],
    ]
