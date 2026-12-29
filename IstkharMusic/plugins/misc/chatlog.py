import random

from pyrogram import filters
from pyrogram.enums import ButtonStyle
from pyrogram.errors import ChatAdminRequired, RPCError
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import LOGGER_ID as LOG_GROUP_ID
from IstkharMusic import app

photo = [
    "https://n.uguu.se/COCvZVmH.jpg",
    "https://n.uguu.se/sUnCjERi.jpg",
    "https://h.uguu.se/UFespaut.jpg",
    "https://n.uguu.se/JQCcgtmE.jpg",
    "https://d.uguu.se/SDjTEpEk.jpg",
    "https://n.uguu.se/FzOLVSlF.jpg",
    "https://n.uguu.se/QnLMTcYx.jpg",
    "https://d.uguu.se/aOQGWHbN.jpg",
]


@app.on_message(filters.new_chat_members, group=2)
async def join_watcher(_, message: Message):
    try:
        me = await app.get_me()
        if not any(member.id == me.id for member in message.new_chat_members):
            return

        chat = message.chat
        try:
            count = await app.get_chat_members_count(chat.id)
        except RPCError:
            count = "Unknown"

        link = None
        try:
            link = await app.export_chat_invite_link(chat.id)
        except (ChatAdminRequired, RPCError):
            link = None

        username = f"@{chat.username}" if chat.username else "Private Group"
        added_by = message.from_user.mention if message.from_user else "Unknown User"

        if link:
            chat_link = f'<a href="{link}">ᴄʟɪᴄᴋ</a>'
            btn_url = link
        elif chat.username:
            public_link = f"https://t.me/{chat.username}"
            chat_link = f'<a href="{public_link}">ᴄʟɪᴄᴋ</a>'
            btn_url = public_link
        else:
            chat_link = "Not Available"
            btn_url = None

        msg = (
            "#𝗕𝗢𝗧_𝗔𝗗𝗗𝗘𝗗_𝗡𝗘𝗪_𝗚𝗥𝗢𝗨𝗣\n\n"
            "⦿───────────────────⦿\n\n"
            f"◎ ᴄʜᴀᴛ ɴᴀᴍᴇ ▸ {chat.title or 'Unknown'}\n"
            f"◎ ᴄʜᴀᴛ ɪᴅ ▸ <code>{chat.id}</code>\n"
            f"◎ ᴄʜᴀᴛ ᴜsᴇʀɴᴀᴍᴇ ▸ {username}\n"
            f"◎ ᴄʜᴀᴛ ʟɪɴᴋ ▸ {chat_link}\n"
            f"◎ ɢʀᴏᴜᴘ ᴍᴇᴍʙᴇʀs ▸ {count}\n"
            f"◎ ᴀᴅᴅᴇᴅ ʙʏ ▸ {added_by}\n"
            "⦿───────────────────⦿"
        )

        buttons = (
            [[InlineKeyboardButton("#𝗚𝗥𝗢𝗨𝗣 #𝗟𝗜𝗡𝗞", url=btn_url, style=ButtonStyle.SUCCESS)]]
            if btn_url
            else None
        )

        await app.send_photo(
            LOG_GROUP_ID,
            photo=random.choice(photo),
            caption=msg,
            reply_markup=InlineKeyboardMarkup(buttons) if buttons else None,
        )
    except Exception as e:
        print(f"chatlog join_watcher error: {e}")


@app.on_message(filters.left_chat_member, group=2)
async def on_left_chat_member(_, message: Message):
    try:
        me = await app.get_me()
        if not message.left_chat_member or message.left_chat_member.id != me.id:
            return

        remove_by = message.from_user.mention if message.from_user else "𝐔ɴᴋɴᴏᴡɴ 𝐔sᴇʀ"
        title = message.chat.title or "Unknown"
        username = f"@{message.chat.username}" if message.chat.username else "𝐏ʀɪᴠᴀᴛᴇ 𝐂ʜᴀᴛ"
        chat_id = message.chat.id

        left = (
            "✫ <b><u>#𝗟𝗘𝗙𝗧_𝗚𝗥𝗢𝗨𝗣</u></b> ✫\n\n"
            f"ᴄʜᴀᴛ ᴛɪᴛʟᴇ : {title}\n\n"
            f"ᴄʜᴀᴛ ɪᴅ : <code>{chat_id}</code>\n\n"
            f"ᴄʜᴀᴛ : {username}\n\n"
            f"ʀᴇᴍᴏᴠᴇᴅ ʙʏ : {remove_by}\n\n"
            f"ʙᴏᴛ : @{me.username or 'Unknown'}"
        )

        await app.send_photo(
            LOG_GROUP_ID,
            photo=random.choice(photo),
            caption=left,
        )
    except Exception as e:
        print(f"chatlog left handler error: {e}")
