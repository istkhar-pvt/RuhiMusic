import random
from pyrogram.types import InlineKeyboardButton
from pyrogram.enums import ButtonStyle
import config
from IstkharMusic import app

SUPPORT_URL = "https://t.me/betabot_support"
UPDATES_URL = "https://t.me/betabot_hub"
CLONE_BOT_URL = "https://t.me/clone_MUSICrobot"

BUTTON_STYLES = (
    ButtonStyle.SUCCESS,
    ButtonStyle.PRIMARY,
    ButtonStyle.DANGER,
)


def rand_style():
    return random.choice(BUTTON_STYLES)


def start_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_1"],
                url=f"https://t.me/{app.username}?startgroup=true",
                style=rand_style(),
            ),
            InlineKeyboardButton(
                text="sυᴘᴘσʀᴛ ☏",
                url=SUPPORT_URL,
                style=rand_style(),
            ),
        ],
    ]
    return buttons


def private_panel(_, style=None):
    def _s():
        return style if style is not None else rand_style()

    buttons = [
        [
            InlineKeyboardButton(
                text="🎧 ɪηᴛєɢʀᴧᴛє ɪη ʏσυʀ ᴄʜᴧᴛ 🎧",
                url=f"https://t.me/{app.username}?startgroup=true",
                style=_s(),
            )
        ],
        [
            InlineKeyboardButton(
                text="ᴧʙσυᴛ ☞",
                callback_data="support_info_page",
                style=_s(),
            ),
            InlineKeyboardButton(
                text="ɪηғσ 🏛",
                callback_data="bot_info_popup",
                style=_s(),
            ),
        ],
        [
            InlineKeyboardButton(
                text="sσυʀᴄє",
                callback_data="source_info_page",
                style=_s(),
            ),
            InlineKeyboardButton(
                text="ᴄʟσηє",
                url=CLONE_BOT_URL,
                style=_s(),
            ),
        ],
        [
            InlineKeyboardButton(
                text="♫ ʜєʟᴘ & ᴄσϻϻᴧηᴅ ɢυɪᴅє ♫",
                callback_data="settings_back_helper",
                style=_s(),
            )
        ],
    ]
    return buttons
