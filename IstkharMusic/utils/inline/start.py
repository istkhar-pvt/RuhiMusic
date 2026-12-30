from pyrogram.types import InlineKeyboardButton
import config
from IstkharMusic import app

SUPPORT_URL = "https://t.me/betabot_support"
UPDATES_URL = "https://t.me/betabot_hub"
CLONE_BOT_URL = "https://t.me/clone_MUSICrobot"

def start_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_1"],
                url=f"https://t.me/{app.username}?startgroup=true",
            ),
            InlineKeyboardButton(
                text=_["S_B_9"],
                url=SUPPORT_URL,
            ),
        ],
    ]
    return buttons


def private_panel(_, style=None):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_3"],
                url=f"https://t.me/{app.username}?startgroup=true",
            )
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_5"],
                callback_data="support_info_page",
            ),
            InlineKeyboardButton(
                text=_["S_B_2"],
                callback_data="bot_info_popup",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_7"],
                callback_data="source_info_page",
            ),
            InlineKeyboardButton(
                text="˹ ᴄʟσηє ˼",
                url=CLONE_BOT_URL,
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_4"],
                callback_data="settings_back_helper",
            )
        ],
    ]
    return buttons
