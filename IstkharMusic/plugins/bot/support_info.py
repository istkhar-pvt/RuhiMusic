import os
from pyrogram import filters
from pyrogram.enums import ButtonStyle
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaVideo

import config
from IstkharMusic import app
from config import BANNED_USERS

SUPPORT_URL = "https://t.me/betabot_support"
UPDATES_URL = "https://t.me/betabot_hub"
SOURCE_VIDEO_PATH = os.path.join("IstkharMusic", "assets", "source_video.mp4")


@app.on_callback_query(filters.regex("^support_info_page$") & ~BANNED_USERS)
async def support_info_cb(_, query: CallbackQuery):
    text = (
        f"<blockquote>💮 <u><b>{app.mention} sυᴘᴘσʀᴛ ɪηғσ :-</b></u>\n\n"
        "• <b>24/7 ᴏɴʟɪɴᴇ sᴜᴘᴘᴏʀᴛ ᴀᴠᴀɪʟᴀʙʟᴇ.</b>\n"
        "• <b>ᴘᴜʀᴇ ᴀᴜᴅɪᴏ ǫᴜᴀʟɪᴛʏ • ᴢᴇʀᴏ ʟᴀɢ.</b>\n"
        "• <b>ʙᴜɢ-ғʀᴇᴇ &amp; ʜɪɢʜʟʏ ᴏᴘᴛɪᴍɪᴢᴇᴅ.</b></blockquote>\n\n"
        "<blockquote expandable>🎋 <u><b>ᴛᴇᴄʜ sᴛᴀᴄᴋ :-</b></u>\n\n"
        "■ <b>ʟᴀɴɢᴜᴀɢᴇ</b> ➥ <code>ᴘʏᴛʜᴏɴ</code>\n"
        "■ <b>ᴅᴀᴛᴀʙᴀsᴇ</b> ➥ <code>ᴍᴏɴɢᴏ-ᴅʙ</code>\n"
        "■ <b>ʟɪʙʀᴀʀʏ</b> ➥ <code>ᴘʏʀᴏɢʀᴀᴍ</code>\n"
        "■ <b>sᴛʀᴇᴀᴍᴇʀ</b> ➥ <code>ᴘʏ-ᴛɢᴄᴀʟʟs 3.x</code>\n\n"
        "🌐 <u><b>ᴏғғɪᴄɪᴀʟ ʟɪɴᴋs :-</b></u>\n\n"
        f"💐 <b>sᴜᴘᴘᴏʀᴛ</b> ➥ <a href='{SUPPORT_URL}'>ᴊᴏɪɴ ɴᴏᴡ</a>\n"
        f"📢 <b>ᴜᴘᴅᴀᴛᴇs</b> ➥ <a href='{UPDATES_URL}'>ᴊᴏɪɴ ɴᴏᴡ</a>\n\n"
        "■ <b>sᴜᴘᴘᴏʀᴛs ɢʀᴏᴜᴘs &amp; ᴄʜᴀɴɴᴇʟs</b>\n"
        "■ <b>ᴀᴜᴛᴏᴘʟᴀʏ &amp; ʜᴅ ᴛʜᴜᴍʙɴᴀɪʟ sᴜᴘᴘᴏʀᴛᴇᴅ</b>\n"
        "■ <b>sᴇᴄᴜʀᴇ sᴏᴜʀᴄᴇ • ɴᴏ ᴅᴀᴛᴀ sʜᴀʀᴇ</b></blockquote>"
    )
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="σωηєʀ 👑",
                    user_id=config.OWNER_ID,
                    style=ButtonStyle.SUCCESS,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="sυᴘᴘσʀᴛ ☏",
                    url=SUPPORT_URL,
                    style=ButtonStyle.SUCCESS,
                ),
                InlineKeyboardButton(
                    text="υᴘᴅΛᴛєs ⧉",
                    url=UPDATES_URL,
                    style=ButtonStyle.SUCCESS,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="ʙΛᴄᴋ ⟳",
                    callback_data="settingsback_helper",
                    style=ButtonStyle.SUCCESS,
                ),
            ],
        ]
    )
    try:
        await query.edit_message_text(text, reply_markup=markup, disable_web_page_preview=True)
    except Exception:
        try:
            await query.edit_message_caption(caption=text, reply_markup=markup)
        except Exception:
            await query.message.reply_text(text, reply_markup=markup, disable_web_page_preview=True)
    await query.answer()


@app.on_callback_query(filters.regex("^source_info_page$") & ~BANNED_USERS)
async def source_info_cb(_, query: CallbackQuery):
    repo_url = "https://github.com/TEAM-ISTKHAR"
    text = (
        "<blockquote>📁 <b>ʙᴏᴛ sᴏᴜʀᴄᴇ ᴄᴏᴅᴇ :</b>\n\n"
        "<b>ʜᴇʀᴇ ɪs ᴛʜᴇ ᴏғғɪᴄɪᴀʟ sᴏᴜʀᴄᴇ ᴄᴏᴅᴇ ᴏғ ᴛʜɪs\n"
        "ʙᴏᴛ.\n"
        "ʏᴏᴜ ᴄᴀɴ ғᴏʀᴋ ᴛʜɪs ʀᴇᴘᴏ ᴀɴᴅ ᴍᴀᴋᴇ ʏᴏᴜʀ\n"
        "ᴏᴡɴ ʙᴏᴛ.</b>\n\n"
        f'🔗 <b>ɢɪᴛʜᴜʙ:</b> <a href="{repo_url}">ᴄʟɪᴄᴋ ʜᴇʀᴇ</a></blockquote>'
    )
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="σωηєʀ 👑",
                    user_id=config.OWNER_ID,
                    style=ButtonStyle.SUCCESS,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="ʙΛᴄᴋ ⟳",
                    callback_data="back_to_start",
                    style=ButtonStyle.SUCCESS,
                ),
            ],
        ]
    )
    if os.path.exists(SOURCE_VIDEO_PATH):
        try:
            await query.message.edit_media(
                media=InputMediaVideo(
                    media=SOURCE_VIDEO_PATH,
                    caption=text,
                    supports_streaming=True,
                ),
                reply_markup=markup,
            )
            await query.answer()
            return
        except Exception:
            pass
    try:
        if query.message.photo or query.message.video:
            await query.edit_message_caption(caption=text, reply_markup=markup)
        else:
            await query.edit_message_text(
                text, reply_markup=markup, disable_web_page_preview=True
            )
    except Exception:
        await query.answer("Unable to open source panel. Please try again.", show_alert=True)
        return
    await query.answer()
