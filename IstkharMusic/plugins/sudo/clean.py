import os
import shutil
from pathlib import Path
from pyrogram import filters
from pyrogram.enums import ButtonStyle
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from IstkharMusic import app
from IstkharMusic.misc import SUDOERS


def _dir_size_mb(path: str) -> float:
    p = Path(path)
    if not p.exists():
        return 0.0
    total = 0
    for f in p.rglob("*"):
        if f.is_file():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return round(total / (1024 * 1024), 2)


def _clean_dir(path: str) -> int:
    p = Path(path)
    if not p.exists():
        return 0
    removed = 0
    for entry in list(p.iterdir()):
        try:
            if entry.is_file() or entry.is_symlink():
                entry.unlink()
                removed += 1
            elif entry.is_dir():
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
        except OSError:
            pass
    return removed


def _clean_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("ᴅᴏᴡɴʟᴏᴀᴅs", callback_data="clean_cb downloads", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton("ᴄᴀᴄʜᴇ", callback_data="clean_cb cache", style=ButtonStyle.SUCCESS),
            ],
            [
                InlineKeyboardButton("ᴛᴇᴍᴘ", callback_data="clean_cb temp", style=ButtonStyle.SUCCESS),
                InlineKeyboardButton("ᴄʟσsє ⌫", callback_data="clean_cb close", style=ButtonStyle.SUCCESS),
            ],
        ]
    )


def _clean_text() -> str:
    dl = _dir_size_mb("downloads")
    ca = _dir_size_mb("cache")
    tmp = _dir_size_mb("temp")
    return (
        "<b><u>◎ sᴛᴏʀᴀɢᴇ ᴄʟᴇᴀɴᴇʀ :</u></b>\n\n"
        f"<blockquote>• <b>ᴅᴏᴡɴʟᴏᴀᴅs :</b> <code>{dl} MB</code>\n"
        f"• <b>ᴄᴀᴄʜᴇ :</b> <code>{ca} MB</code>\n"
        f"• <b>ᴛᴇᴍᴘ :</b> <code>{tmp} MB</code></blockquote>"
    )


@app.on_message(filters.command(["clean"]) & SUDOERS)
async def clean_cmd(_, message: Message):
    await message.reply_text(_clean_text(), reply_markup=_clean_markup())


@app.on_callback_query(filters.regex(r"^clean_cb ") & SUDOERS)
async def clean_cb(_, query: CallbackQuery):
    target = query.data.split(None, 1)[1].strip()
    if target == "close":
        try:
            await query.message.delete()
        except Exception:
            pass
        return await query.answer()

    if target in ("downloads", "cache", "temp"):
        count = _clean_dir(target)
        os.makedirs(target, exist_ok=True)
        await query.answer(f"» ᴄʟᴇᴀɴᴇᴅ {count} ɪᴛᴇᴍs ғʀᴏᴍ {target}.", show_alert=True)
        try:
            await query.edit_message_text(_clean_text(), reply_markup=_clean_markup())
        except Exception:
            pass
