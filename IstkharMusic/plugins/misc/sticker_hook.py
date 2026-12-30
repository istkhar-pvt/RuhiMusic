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
        return self.status

    async def delete(self):
        if self.status is not None:
            await self.status.delete()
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
