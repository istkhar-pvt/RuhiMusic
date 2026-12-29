from typing import Union

from .extras import colored_button


def setting_markup(_):
    buttons = [
        [
            colored_button(text=_["ST_B_1"], callback_data="AU"),
            colored_button(text=_["ST_B_3"], callback_data="LG"),
        ],
        [
            colored_button(text=_["ST_B_2"], callback_data="PM"),
        ],
        [
            colored_button(text=_["ST_B_4"], callback_data="VM"),
        ],
        [
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    return buttons


def vote_mode_markup(_, current, mode: Union[bool, str] = None):
    buttons = [
        [
            colored_button(text="Vᴏᴛɪɴɢ ᴍᴏᴅᴇ ➜", callback_data="VOTEANSWER"),
            colored_button(
                text=_["ST_B_5"] if mode == True else _["ST_B_6"],
                callback_data="VOMODECHANGE",
            ),
        ],
        [
            colored_button(text="-2", callback_data="FERRARIUDTI M"),
            colored_button(
                text=f"ᴄᴜʀʀᴇɴᴛ : {current}",
                callback_data="ANSWERVOMODE",
            ),
            colored_button(text="+2", callback_data="FERRARIUDTI A"),
        ],
        [
            colored_button(
                text=_["BACK_BUTTON"],
                callback_data="settings_helper",
            ),
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    return buttons


def auth_users_markup(_, status: Union[bool, str] = None):
    buttons = [
        [
            colored_button(text=_["ST_B_7"], callback_data="AUTHANSWER"),
            colored_button(
                text=_["ST_B_8"] if status == True else _["ST_B_9"],
                callback_data="AUTH",
            ),
        ],
        [
            colored_button(text=_["ST_B_1"], callback_data="AUTHLIST"),
        ],
        [
            colored_button(
                text=_["BACK_BUTTON"],
                callback_data="settings_helper",
            ),
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    return buttons


def playmode_users_markup(
    _,
    Direct: Union[bool, str] = None,
    Group: Union[bool, str] = None,
    Playtype: Union[bool, str] = None,
):
    buttons = [
        [
            colored_button(text=_["ST_B_10"], callback_data="SEARCHANSWER"),
            colored_button(
                text=_["ST_B_11"] if Direct == True else _["ST_B_12"],
                callback_data="MODECHANGE",
            ),
        ],
        [
            colored_button(text=_["ST_B_13"], callback_data="AUTHANSWER"),
            colored_button(
                text=_["ST_B_8"] if Group == True else _["ST_B_9"],
                callback_data="CHANNELMODECHANGE",
            ),
        ],
        [
            colored_button(text=_["ST_B_14"], callback_data="PLAYTYPEANSWER"),
            colored_button(
                text=_["ST_B_8"] if Playtype == True else _["ST_B_9"],
                callback_data="PLAYTYPECHANGE",
            ),
        ],
        [
            colored_button(
                text=_["BACK_BUTTON"],
                callback_data="settings_helper",
            ),
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    return buttons
