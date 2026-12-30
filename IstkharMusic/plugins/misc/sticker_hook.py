import random

import config


class SearchStatus:
    """Keep the search sticker as the sole initial feedback; text is lazy."""

    def __init__(self, message, sticker):
        self.message = message
        self.sticker = sticker
        self.status = None

    @property
    def id(self):
        return (self.status or self.sticker).id

    async def edit_text(self, text, **kwargs):
        # This Pyrogram fork does not support the old preview keyword.
        kwargs.pop("disable_web_page_preview", None)
        if self.status is None:
            self.status = await self.message.reply_text(text, **kwargs)
        else:
            await self.status.edit_text(text, **kwargs)
        # A text status replaces the sticker rather than leaving two messages.
        await self._delete_sticker()
        return self.status

    async def _delete_sticker(self):
        if self.sticker is not None:
            try:
                await self.sticker.delete()
            except Exception:
                return
            self.sticker = None

    async def delete(self):
        # Both are temporary; try each independently even if one was already deleted.
        await self._delete_sticker()
        if self.status is not None:
            try:
                await self.status.delete()
            except Exception:
                pass
            self.status = None


async def search_status(message, fallback_text):
    sticker_id = getattr(config, "SEARCH_STICKER", "")
    if not sticker_id:
        pool = getattr(config, "STICKERS", [])
        if pool:
            sticker_id = random.choice(pool)
    if sticker_id:
        try:
            sticker = await message.reply_sticker(sticker_id)
            return SearchStatus(message, sticker)
        except Exception:
            pass
    return await message.reply_text(fallback_text)
