import asyncio
import os
import shutil
from datetime import datetime
from pathlib import Path

from config import LOGGER_ID
from IstkharMusic import LOGGER, app

CLEAN_INTERVAL_SECONDS = 2 * 60 * 60  # Every 2 hours (7200s)
TARGET_DIRS = ("downloads", "cache", "temp")


def _clean_directory(dir_name: str) -> tuple[int, float]:
    p = Path(dir_name)
    if not p.exists():
        return 0, 0.0
    removed = 0
    freed_bytes = 0
    for entry in list(p.iterdir()):
        try:
            if entry.is_file() or entry.is_symlink():
                try:
                    freed_bytes += entry.stat().st_size
                except OSError:
                    pass
                entry.unlink()
                removed += 1
            elif entry.is_dir():
                for sub in entry.rglob("*"):
                    if sub.is_file():
                        try:
                            freed_bytes += sub.stat().st_size
                        except OSError:
                            pass
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
        except OSError:
            continue
    os.makedirs(dir_name, exist_ok=True)
    return removed, round(freed_bytes / (1024 * 1024), 2)


async def run_cleanup_once() -> tuple[int, float, dict[str, tuple[int, float]]]:
    stats = {}
    total_files = 0
    total_mb = 0.0
    for d in TARGET_DIRS:
        count, mb = _clean_directory(d)
        stats[d] = (count, mb)
        total_files += count
        total_mb += mb
    return total_files, round(total_mb, 2), stats


async def auto_clean_loop():
    LOGGER(__name__).info("2-Hour Auto-Clean Scheduler Started...")
    while True:
        await asyncio.sleep(CLEAN_INTERVAL_SECONDS)
        try:
            total_files, total_mb, stats = await run_cleanup_once()
            dl_c, dl_mb = stats["downloads"]
            ca_c, ca_mb = stats["cache"]
            tp_c, tp_mb = stats["temp"]
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_msg = (
                "🧹 <b>#𝗔𝗨𝗧𝗢_𝗖𝗟𝗘𝗔𝗡_𝗟𝗢𝗚</b>\n\n"
                "<blockquote>"
                f"◎ <b>ᴅᴏᴡɴʟᴏᴀᴅs :</b> <code>{dl_c}</code> files • <code>{dl_mb} MB</code>\n"
                f"◎ <b>ᴄᴀᴄʜᴇ (ᴛʜᴜᴍʙs) :</b> <code>{ca_c}</code> files • <code>{ca_mb} MB</code>\n"
                f"◎ <b>ᴛᴇᴍᴘ :</b> <code>{tp_c}</code> files • <code>{tp_mb} MB</code>\n\n"
                f"✨ <b>ᴛᴏᴛᴀʟ ᴄʟᴇᴀɴᴇᴅ :</b> <code>{total_files}</code> files (<code>{total_mb} MB</code>)\n"
                f"⏱ <b>ɪɴᴛᴇʀᴠᴀʟ :</b> Every 2 hours\n"
                f"🕒 <b>ᴛɪᴍᴇ :</b> <code>{now_str}</code>"
                "</blockquote>"
            )
            await app.send_message(LOGGER_ID, log_msg)
        except Exception as e:
            LOGGER(__name__).warning(f"Auto-clean log error: {e}")
