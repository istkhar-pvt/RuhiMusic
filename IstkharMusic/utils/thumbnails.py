import asyncio
import io
import random
import re

import aiohttp
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from config import YOUTUBE_IMG_URL

FONT_BOLD_PATH = "IstkharMusic/assets/font2.ttf"
FONT_REG_PATH = "IstkharMusic/assets/font.ttf"

PALETTES = (
    ((244, 64, 166), (67, 210, 255)),
    ((247, 171, 76), (100, 207, 224)),
    ((143, 111, 255), (64, 240, 190)),
    ((255, 103, 91), (255, 204, 104)),
    ((42, 202, 255), (120, 116, 250)),
    ((113, 231, 161), (246, 199, 83)),
)


def _font(size, bold=False):
    paths = (FONT_BOLD_PATH if bold else FONT_REG_PATH,
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _fit_lines(draw, text, font, width, max_lines=4):
    text = re.sub(r"\s+", " ", str(text or "Playing Track")).strip()
    lines, line = [], ""
    for word in text.split():
        candidate = (line + " " + word).strip()
        if line and draw.textlength(candidate, font=font) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
        while draw.textlength(line, font=font) > width and len(line) > 1:
            cut = max(1, len(line) - 1)
            while cut > 1 and draw.textlength(line[:cut], font=font) > width:
                cut -= 1
            lines.append(line[:cut])
            line = line[cut:]
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] += "…"
        while draw.textlength(lines[-1], font=font) > width and len(lines[-1]) > 1:
            lines[-1] = lines[-1][:-2].rstrip() + "…"
    return lines


def _duration_text(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, (int, float)):
        sec = max(0, int(value))
        return f"{sec // 60:02d}:{sec % 60:02d}"
    return str(value)


def _seconds(value):
    try:
        return sum(int(x) * 60 ** i for i, x in enumerate(str(value).split(":")[::-1]))
    except (ValueError, TypeError):
        return 0


def _draw_neon_card(raw_img, title, duration, channel=None, views=None, elapsed=0, palette=None):
    w, h = 1280, 720
    a, b = palette or random.choice(PALETTES)
    canvas = Image.new("RGB", (w, h), (12, 15, 27))
    if raw_img is not None:
        bg = ImageOps.fit(raw_img.convert("RGB"), (w, h)).filter(ImageFilter.GaussianBlur(46))
        canvas = Image.blend(canvas, bg, 0.19)
    glow = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((720, 0, 1400, 650), fill=(*a, 105))
    gd.ellipse((-280, 400, 610, 1000), fill=(*b, 75))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(95)))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((24, 24, 1256, 696), radius=32, outline=(*b, 165), width=2)
    d.rounded_rectangle((59, 60, 260, 103), radius=20, fill=(22, 27, 43), outline=a, width=2)
    d.ellipse((75, 75, 88, 88), fill=a)
    d.text((101, 81), "NOW PLAYING", font=_font(20, True), fill=(245, 245, 255), anchor="lm")

    # Distinct staggered sound-wave motif.
    heights = (12, 21, 34, 24, 43, 30, 17, 27, 39, 20, 11)
    for i, height in enumerate(heights):
        x = 520 + 12 * i
        d.rounded_rectangle((x, 82-height//2, x+6, 82+height//2), radius=3, fill=a if i % 2 else b)

    font = _font(45, True)
    title_lines = _fit_lines(d, title, font, 640, 4)
    y = 142
    for line in title_lines:
        d.text((62, y), line, font=font, fill=(250, 250, 255))
        y += 59
    y += 14
    d.rounded_rectangle((63, y, 221, y+6), radius=3, fill=a)
    y += 25

    if channel:
        ctext = _fit_lines(d, str(channel), _font(26), 590, 1)[0]
        d.text((63, y), ctext, font=_font(26), fill=(*b, 255))
        y += 41

    duration = _duration_text(duration)
    labels = [("DURATION", duration)]
    if views:
        labels.append(("VIEWS", str(views)))
    x = 62
    for label, value in labels:
        value = _fit_lines(d, value, _font(24, True), 235, 1)[0]
        boxw = max(154, int(d.textlength(value, font=_font(24, True)))+32)
        d.rounded_rectangle((x, y, x+boxw, y+69), radius=15, fill=(22, 27, 43), outline=(*b, 165), width=1)
        d.text((x+15, y+10), label, font=_font(14), fill=(*b, 255))
        d.text((x+15, y+30), value, font=_font(24, True), fill=(250, 250, 255))
        x += boxw + 13

    # Square album art with offset backing and angular accent.
    size = 455
    x, y = 750, 99
    d.rounded_rectangle((x+19, y-15, x+size+19, y+size-15), radius=35, fill=(*a, 85))
    d.rounded_rectangle((x-7, y-7, x+size+7, y+size+7), radius=34, fill=(*b, 230))
    if raw_img is not None:
        art = ImageOps.fit(raw_img.convert("RGB"), (size, size), method=Image.Resampling.LANCZOS)
    else:
        art = Image.new("RGB", (size, size), (21, 25, 46))
        ad = ImageDraw.Draw(art)
        for i in range(12):
            radius = 38 + i * 19
            ad.ellipse((size//2-radius, size//2-radius, size//2+radius, size//2+radius), outline=a if i%2 else b, width=2)
        ad.ellipse((size//2-48, size//2-48, size//2+48, size//2+48), fill=(18, 22, 39), outline=b, width=3)
        ad.polygon([(215, 205), (215, 250), (252, 227)], fill=(248, 248, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size-1, size-1), radius=27, fill=255)
    canvas.paste(art, (x, y), mask)

    d = ImageDraw.Draw(canvas)
    # Clean, full-width progress footer; deliberately no author watermark.
    d.rounded_rectangle((61, 593, 1219, 661), radius=23, fill=(17, 21, 35), outline=(*a, 200), width=2)
    d.ellipse((79, 605, 123, 649), fill=a)
    d.polygon([(95, 616), (95, 638), (112, 627)], fill=(255,255,255))
    elapsed = max(0, int(elapsed or 0))
    total = _seconds(duration)
    d.text((144, 627), _duration_text(elapsed), font=_font(23, True), fill=(250,250,255), anchor="lm")
    d.rounded_rectangle((243, 622, 1055, 632), radius=5, fill=(68, 76, 94))
    pos = 243 + int(812 * min(elapsed / total, 1)) if total else 243
    if pos > 243:
        d.rounded_rectangle((243, 622, pos, 632), radius=5, fill=b)
    d.ellipse((pos-9, 618, pos+9, 636), fill=(250,250,255), outline=a, width=3)
    d.text((1197, 627), duration, font=_font(23, True), fill=(250,250,255), anchor="rm")
    return canvas.convert("RGB")


async def gen_thumb(videoid, title=None, duration=None, channel=None, views=None, elapsed=0):
    # The playback queue already contains title/duration. Do not extract video media
    # or make an extra yt-dlp metadata request merely to render a card.
    cover = None
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", str(videoid or "")):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                for variant in ("maxresdefault", "hqdefault"):
                    try:
                        async with session.get(f"https://i.ytimg.com/vi/{videoid}/{variant}.jpg") as response:
                            if response.status != 200:
                                continue
                            data = bytearray()
                            async for chunk in response.content.iter_chunked(65536):
                                data.extend(chunk)
                                if len(data) > 2_000_000:
                                    break
                            if len(data) < 1000 or len(data) > 2_000_000:
                                continue
                            with Image.open(io.BytesIO(data)) as image:
                                if image.width < 200:
                                    continue
                                cover = image.convert("RGB")
                            break
                    except Exception:
                        continue
        except Exception:
            pass
    try:
        card = await asyncio.to_thread(_draw_neon_card, cover, title, duration, channel, views, elapsed)
        buffer = io.BytesIO()
        card.save(buffer, format="JPEG", quality=91)
        buffer.name = "now-playing.jpg"
        buffer.seek(0)
        return buffer
    except Exception as exc:
        print(f"Thumbnail render failed: {type(exc).__name__}")
        return YOUTUBE_IMG_URL



# Prepare artwork while the song is still queued or loading, not after it starts.
_PREFETCH_SLOTS = asyncio.Semaphore(2)


async def _prepare_thumbnail(item):
    try:
        async with _PREFETCH_SLOTS:
            photo = await gen_thumb(
                item.get("vidid"), title=item.get("title"),
                duration=item.get("dur"), channel=item.get("channel"),
                views=item.get("views"), elapsed=0,
            )
            return photo.getvalue() if isinstance(photo, io.BytesIO) else photo
    except Exception:
        return None


def prepare_player_thumb(chat_id, item):
    from IstkharMusic.utils.database import thumb_cache

    if not thumb_cache.get(chat_id, True) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("vidid") or "")):
        return None
    task = item.get("_thumb_task")
    if task is None or task.cancelled():
        task = asyncio.create_task(_prepare_thumbnail(item))
        item["_thumb_task"] = task
    return task


def cancel_player_thumb(item):
    if isinstance(item, dict):
        task = item.pop("_thumb_task", None)
        if task is not None and not task.done():
            task.cancel()


def _local_thumbnail(item):
    card = _draw_neon_card(None, item.get("title"), item.get("dur"),
                           item.get("channel"), item.get("views"), item.get("played", 0))
    buf = io.BytesIO()
    card.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _photo_buffer(data):
    if not isinstance(data, bytes):
        return data
    buffer = io.BytesIO(data)
    buffer.name = "now-playing.jpg"
    return buffer


async def fast_player_thumb(chat_id, item):
    task = prepare_player_thumb(chat_id, item)
    if task is not None:
        try:
            # Do not let a slow cover request hold the playback panel.
            data = await asyncio.wait_for(asyncio.shield(task), timeout=0.4)
            if isinstance(data, bytes):
                return _photo_buffer(data)
        except (asyncio.TimeoutError, Exception):
            pass
    try:
        # Same card style, but render immediately without a network image.
        return _photo_buffer(await asyncio.wait_for(asyncio.to_thread(_local_thumbnail, item), 0.8))
    except Exception:
        return None
