from pyrogram import filters
from pyrogram.enums import ButtonStyle, ChatMemberStatus
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from IstkharMusic import app
from IstkharMusic.misc import SUDOERS
from IstkharMusic.utils.database import autoplay_off, autoplay_on, is_autoplay
from config import BANNED_USERS, LOGGER_ID


async def _is_admin_or_sudo(chat_id: int, user_id: int) -> bool:
    if user_id in SUDOERS:
        return True
    try:
        member = await app.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)
    except Exception:
        return False


def _autoplay_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="єηᴧʙʟє",
                    callback_data="autoplay_cb enable",
                    style=ButtonStyle.SUCCESS,
                ),
                InlineKeyboardButton(
                    text="ᴅɪsᴧʙʟє",
                    callback_data="autoplay_cb disable",
                    style=ButtonStyle.SUCCESS,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="ᴄʟσsє ⌫",
                    callback_data="autoplay_cb close",
                    style=ButtonStyle.SUCCESS,
                ),
            ],
        ]
    )


def _autoplay_text(enabled: bool) -> str:
    state = "єηᴧʙʟєᴅ ✅" if enabled else "ᴅɪsᴧʙʟєᴅ ❌"
    return (
        "💮 <b>ᴧυᴛσᴘʟᴧʏ ϻᴧηᴧɢєϻєηᴛ</b>\n\n"
        f"<b>ᴄυʀʀєηᴛ sᴛᴧᴛυs:</b> {state}\n\n"
        "<b>ᴄʟɪᴄᴋ ση ᴛʜє ʙυᴛᴛσηs ʙєʟσᴡ ᴛσ\n"
        "ᴄσηᴛʀσʟ ᴧυᴛσᴘʟᴧʏ.</b>"
    )


async def _announce_autoplay(chat_id: int, user, enabled: bool):
    badge = "✅ <b>ᴧυᴛσᴘʟᴧʏ єηᴧʙʟєᴅ</b>" if enabled else "❌ <b>ᴧυᴛσᴘʟᴧʏ ᴅɪsᴧʙʟєᴅ</b>"
    detail = (
        "ηєxᴛ ʀєʟᴧᴛєᴅ sσηɢ ᴧυᴛσϻᴧᴛɪᴄᴧʟʟʏ ᴘʟᴧʏ ʜσɢᴧ."
        if enabled
        else "ᴧυᴛσᴘʟᴧʏ ᴧʙ ʙᴧηᴅ ᴋᴧʀ ᴅɪʏᴧ ɢᴧʏᴧ ʜᴧɪ."
    )
    msg = (
        f"<blockquote>{badge}\n"
        f"👤 <b>ʙʏ :</b> {user.mention} (<code>{user.id}</code>)\n"
        f"💡 {detail}</blockquote>"
    )
    try:
        await app.send_message(chat_id, msg)
    except Exception:
        pass

    # Autoplay Logger -> LOGGER_ID
    try:
        chat = await app.get_chat(chat_id)
        chat_title = chat.title or "Unknown Group"
    except Exception:
        chat_title = "Unknown Group"
    status_tag = "єηᴧʙʟєᴅ ✅" if enabled else "ᴅɪsᴧʙʟєᴅ ❌"
    log_text = (
        "#𝗔𝗨𝗧𝗢𝗣𝗟𝗔𝗬_𝗟𝗢𝗚\n\n"
        f"◎ <b>ᴄʜᴧᴛ :</b> {chat_title}\n"
        f"◎ <b>ᴄʜᴧᴛ ɪᴅ :</b> <code>{chat_id}</code>\n"
        f"◎ <b>sᴛᴧᴛυs :</b> {status_tag}\n"
        f"◎ <b>ʙʏ :</b> {user.mention} (<code>{user.id}</code>)"
    )
    try:
        await app.send_message(LOGGER_ID, log_text)
    except Exception:
        pass

@app.on_message(filters.command(["autoplay"]) & filters.group & ~BANNED_USERS)
async def autoplay_cmd(_, message: Message):
    enabled = await is_autoplay(message.chat.id)
    await message.reply_text(
        _autoplay_text(enabled),
        reply_markup=_autoplay_markup(),
    )


@app.on_callback_query(filters.regex(r"^autoplay_cb ") & ~BANNED_USERS)
async def autoplay_callback(_, query: CallbackQuery):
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
        current = await is_autoplay(chat_id)
        if current:
            await autoplay_off(chat_id)
            enabled = False
            await query.answer("» ᴧυᴛσᴘʟᴧʏ ᴅɪsᴧʙʟєᴅ ❌", show_alert=True)
        else:
            await autoplay_on(chat_id)
            enabled = True
            await query.answer("» ᴧυᴛσᴘʟᴧʏ єηᴧʙʟєᴅ ✅", show_alert=True)
        await _announce_autoplay(chat_id, user, enabled)
        return

    if action == "enable":
        await autoplay_on(chat_id)
        enabled = True
        await query.answer("» ᴧυᴛσᴘʟᴧʏ єηᴧʙʟєᴅ ✅")
        await _announce_autoplay(chat_id, user, True)
    elif action == "disable":
        await autoplay_off(chat_id)
        enabled = False
        await query.answer("» ᴧυᴛσᴘʟᴧʏ ᴅɪsᴧʙʟєᴅ ❌")
        await _announce_autoplay(chat_id, user, False)
    else:
        return await query.answer()

    try:
        await query.edit_message_text(
            _autoplay_text(enabled),
            reply_markup=_autoplay_markup(),
        )
    except Exception:
        pass
