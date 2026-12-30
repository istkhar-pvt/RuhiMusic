import os
import asyncio

from config import autoclean


async def _safe_delete(message):
    if message is not None:
        try:
            await message.delete()
        except Exception:
            pass


async def attach_queue_notice(item, message):
    if item.get('_queue_notice_finished'):
        await _safe_delete(message)
    else:
        item['queue_notice'] = message


async def clear_queue_notice(item):
    if isinstance(item, dict):
        item['_queue_notice_finished'] = True
        message = item.pop('queue_notice', None)
        if message is not None:
            asyncio.create_task(_safe_delete(message))


async def auto_clean(popped):
    await clear_queue_notice(popped)
    from IstkharMusic.utils.thumbnails import cancel_player_thumb
    cancel_player_thumb(popped)
    try:
        rem = popped["file"]
        autoclean.remove(rem)
        count = autoclean.count(rem)
        if count == 0:
            if "vid_" not in rem or "live_" not in rem or "index_" not in rem:
                try:
                    os.remove(rem)
                except:
                    pass
    except:
        pass
