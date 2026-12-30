import math
from .extras import colored_button
from IstkharMusic.utils.formatters import seconds_to_min, time_to_seconds


def track_markup(_, videoid, user_id, channel, fplay):
    buttons = [
        [
            colored_button(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            colored_button(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
        [
            colored_button(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
            ),
        ],
    ]
    return buttons


async def send_player_card(chat_id, original_chat_id, videoid, caption, reply_markup, reply_to_message_id=None):
    from IstkharMusic import app
    from IstkharMusic.misc import db
    from IstkharMusic.utils.database import is_thumb_enabled
    from IstkharMusic.utils.thumbnails import gen_thumb
    from pyrogram.errors import FloodWait

    if await is_thumb_enabled(chat_id):
        queue = db.get(chat_id) or []
        item = queue[0] if queue and queue[0].get("vidid") == videoid else {}
        try:
            photo = await gen_thumb(
                videoid,
                title=item.get("title"),
                duration=item.get("dur"),
                channel=item.get("channel"),
                views=item.get("views"),
                elapsed=item.get("played", 0),
            )
            return await app.send_photo(
                chat_id=original_chat_id,
                photo=photo,
                caption=caption,
                reply_markup=reply_markup,
                reply_to_message_id=reply_to_message_id,
            )
        except FloodWait:
            raise
        except Exception as exc:
            print(f"Player thumbnail delivery failed: {type(exc).__name__}")
    return await app.send_message(
        chat_id=original_chat_id,
        text=caption,
        reply_markup=reply_markup,
        reply_to_message_id=reply_to_message_id,
        disable_web_page_preview=True,
    )


def player_more_markup(chat_id, progress=None):
    from IstkharMusic.misc import db
    from IstkharMusic.utils.database import autoplay_cache, thumb_cache

    auto = "✓" if autoplay_cache.get(chat_id, False) else "×"
    thumb = "✓" if thumb_cache.get(chat_id, True) else "×"
    item = (db.get(chat_id) or [{}])[0]
    mute_label = "🔊" if item.get("muted") else "🔇"
    buttons = [
        [
            colored_button(text=mute_label, callback_data=f"player_more mute|{chat_id}"),
            colored_button(text="🔁", callback_data=f"player_more loop|{chat_id}"),
            colored_button(text="⇄", callback_data=f"player_more shuffle|{chat_id}"),
            colored_button(text="‣‣I", callback_data=f"player_more skip|{chat_id}"),
            colored_button(text="☷", callback_data=f"player_more queue|{chat_id}"),
        ],
        [
            colored_button(text=f"♫ ᴧυᴛσᴘʟᴧʏ {auto}", callback_data=f"player_more auto|{chat_id}"),
            colored_button(text=f"▣ ᴛʜυϻʙηᴧɪʟ {thumb}", callback_data=f"player_more thumb|{chat_id}"),
        ],
        [colored_button(text="ʙᴧᴄᴋ ⟳", callback_data=f"player_more back|{chat_id}")],
    ]
    if progress:
        buttons.insert(0, progress)
    return buttons


def _player_colors(buttons, chat_id):
    return buttons


def _player_more_open(chat_id):
    from IstkharMusic.misc import db

    playing = db.get(chat_id)
    return bool(playing and playing[0].get("more_open"))


def stream_markup_timer(_, chat_id, played, dur):
    played_sec = time_to_seconds(played)
    duration_sec = time_to_seconds(dur)

    if duration_sec == 0:
        percentage = 0
        rem_text = "00:00"
    else:
        percentage = (played_sec / duration_sec) * 100
        remaining = max(0, duration_sec - played_sec)
        rem_text = seconds_to_min(remaining)

    umm = math.floor(percentage)

    bar_states = [
        "|♡—————————|",
        "|—♡————————|",
        "|——♡———————|",
        "|———♡——————|",
        "|————♡—————|",
        "|—————♡————|",
        "|——————♡———|",
        "|———————♡——|",
        "|————————♡—|",
        "|—————————♡|",
    ]
    bar = bar_states[min(max(umm // 10, 0), len(bar_states) - 1)]

    buttons = [
        [
            colored_button(
                text=f"{played} {bar} - {rem_text}",
                callback_data="GetTimer",
            ),
        ],
        [
            colored_button(text="▷", callback_data=f"ADMIN Resume|{chat_id}"),
            colored_button(text="II", callback_data=f"ADMIN Pause|{chat_id}"),
            colored_button(text="↻", callback_data=f"ADMIN Replay|{chat_id}"),
            colored_button(text="‣‣I", callback_data=f"ADMIN Skip|{chat_id}"),
            colored_button(text="□", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
        [
            colored_button(text="-20ˢ", callback_data=f"ADMIN SeekBack|{chat_id}"),
            colored_button(text="ϻσʀє", callback_data=f"player_more open|{chat_id}"),
            colored_button(text="20ˢ+", callback_data=f"ADMIN SeekForward|{chat_id}"),
        ],
        [
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    if _player_more_open(chat_id):
        return player_more_markup(chat_id, buttons[0])
    return _player_colors(buttons, chat_id)


def stream_markup(_, chat_id):
    if _player_more_open(chat_id):
        return player_more_markup(chat_id)

    buttons = [
        [
            colored_button(text="▷", callback_data=f"ADMIN Resume|{chat_id}"),
            colored_button(text="II", callback_data=f"ADMIN Pause|{chat_id}"),
            colored_button(text="↻", callback_data=f"ADMIN Replay|{chat_id}"),
            colored_button(text="‣‣I", callback_data=f"ADMIN Skip|{chat_id}"),
            colored_button(text="□", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
        [
            colored_button(text="-20ˢ", callback_data=f"ADMIN SeekBack|{chat_id}"),
            colored_button(text="ϻσʀє", callback_data=f"player_more open|{chat_id}"),
            colored_button(text="20ˢ+", callback_data=f"ADMIN SeekForward|{chat_id}"),
        ],
        [
            colored_button(text=_["CLOSE_BUTTON"], callback_data="close"),
        ],
    ]
    return _player_colors(buttons, chat_id)


def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    buttons = [
        [
            colored_button(
                text=_["P_B_1"],
                callback_data=f"AyushPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
            ),
            colored_button(
                text=_["P_B_2"],
                callback_data=f"AyushPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
            ),
        ],
        [
            colored_button(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
            ),
        ],
    ]
    return buttons


def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    buttons = [
        [
            colored_button(
                text=_["P_B_3"],
                callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
            ),
        ],
        [
            colored_button(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
            ),
        ],
    ]
    return buttons


def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = f"{query[:20]}"
    buttons = [
        [
            colored_button(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            colored_button(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
        [
            colored_button(
                text="◁",
                callback_data=f"slider B|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
            colored_button(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {query}|{user_id}",
            ),
            colored_button(
                text="▷",
                callback_data=f"slider F|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
        ],
    ]
    return buttons

