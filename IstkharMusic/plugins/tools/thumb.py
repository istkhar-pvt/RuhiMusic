from pyrogram import filters
from pyrogram.enums import ButtonStyle, ChatMemberStatus
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from IstkharMusic import app
from IstkharMusic.misc import SUDOERS
from IstkharMusic.utils.database import is_thumb_enabled, thumb_off, thumb_on
from config import BANNED_USERS


async def _is_admin_or_sudo(chat_id: int, user_id: int) -> bool:
    if user_id in SUDOERS:
        return True
    try:
        member = await app.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)
    except Exception:
        return False


def _thumb_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="єηᴧʙʟє",
                    callback_data="thumb_cb enable",
                    style=ButtonStyle.SUCCESS,
                ),
                InlineKeyboardButton(
                    text="ᴅɪsᴧʙʟє",
                    callback_data="thumb_cb disable",
                    style=ButtonStyle.SUCCESS,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="ᴄʟσsє ⌫",
                    callback_data="thumb_cb close",
                    style=ButtonStyle.SUCCESS,
                ),
            ],
        ]
    )


def _thumb_text(enabled: bool) -> str:
    state = "єηᴧʙʟєᴅ ✅" if enabled else "ᴅɪsᴧʙʟєᴅ ❌"
    return (
        "🖼 <b>ᴛʜυϻʙηᴧɪʟ ϻᴧηᴧɢєϻєηᴛ</b>\n\n"
        f"<b>ᴄυʀʀєηᴛ sᴛᴧᴛυs:</b> {state}\n\n"
        "<b>ᴄʟɪᴄᴋ ση ᴛʜє ʙυᴛᴛσηs ʙєʟσᴡ ᴛσ\n"
        "ᴄσηᴛʀσʟ ᴛʜυϻʙηᴧɪʟ.</b>"
    )


async def _announce_thumb(chat_id: int, user, enabled: bool):
    badge = "✅ <b>ᴛʜυϻʙηᴧɪʟ єηᴧʙʟєᴅ</b>" if enabled else "❌ <b>ᴛʜυϻʙηᴧɪʟ ᴅɪsᴧʙʟєᴅ</b>"
    msg = (
        f"<blockquote>{badge}\n"
        f"👤 <b>ʙʏ :</b> {user.mention} (<code>{user.id}</code>)</blockquote>"
    )
    try:
        await app.send_message(chat_id, msg)
    except Exception:
        pass


@app.on_message(filters.command(["thumb", "thumbnail"]) & filters.group & ~BANNED_USERS)
async def thumb_cmd(_, message: Message):
    enabled = await is_thumb_enabled(message.chat.id)
    await message.reply_text(
        _thumb_text(enabled),
        reply_markup=_thumb_markup(),
    )


@app.on_callback_query(filters.regex(r"^thumb_cb ") & ~BANNED_USERS)
async def thumb_callback(_, query: CallbackQuery):
    raw_action = query.data.split(None, 1)[1].strip()
    user = query.from_user
    chat_id = query.message.chat.id

    if "|" in raw_action:
        action, target_cid = raw_action.split("|", 1)
        try:
            chat_id = int(target_cid)
        except Exception:
            pass
    else:
        action = raw_action

    if action == "close":
        try:
            await query.message.delete()
        except Exception:
            pass
        return await query.answer()

    if not await _is_admin_or_sudo(chat_id, user.id):
        return await query.answer("» σηʟʏ ɢʀσυᴘ ᴧᴅϻɪηs ᴄᴧη ᴄʜᴧηɢє ᴛʜɪs.", show_alert=True)

    if action == "toggle":
        current = await is_thumb_enabled(chat_id)
        if current:
            await thumb_off(chat_id)
            enabled = False
            await query.answer("» ᴛʜυϻʙηᴧɪʟ ᴅɪsᴧʙʟєᴅ ❌", show_alert=True)
        else:
            await thumb_on(chat_id)
            enabled = True
            await query.answer("» ᴛʜυϻʙηᴧɪʟ єηᴧʙʟєᴅ ✅", show_alert=True)
        await _announce_thumb(chat_id, user, enabled)
        return

    if action == "enable":
        await thumb_on(chat_id)
        enabled = True
        await query.answer("» ᴛʜυϻʙηᴧɪʟ єηᴧʙʟєᴅ ✅")
        await _announce_thumb(chat_id, user, True)
    elif action == "disable":
        await thumb_off(chat_id)
        enabled = False
        await query.answer("» ᴛʜυϻʙηᴧɪʟ ᴅɪsᴧʙʟєᴅ ❌")
        await _announce_thumb(chat_id, user, False)
    else:
        return await query.answer()

    try:
        await query.edit_message_text(
            _thumb_text(enabled),
            reply_markup=_thumb_markup(),
        )
    except Exception:
        pass
