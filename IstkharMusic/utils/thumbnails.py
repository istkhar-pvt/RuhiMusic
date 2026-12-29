import asyncio
import os
import re
import aiofiles
import aiohttp
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from yt_dlp import YoutubeDL
from config import YOUTUBE_IMG_URL

# Load bundled fonts cleanly with fallbacks
FONT_BOLD_PATH = "IstkharMusic/assets/font2.ttf"
FONT_REG_PATH = "IstkharMusic/assets/font.ttf"
FONT_ALT_PATH = "IstkharMusic/assets/font3.ttf"


def _load_font(path: str, size: int):
    for candidate in (path, FONT_REG_PATH, FONT_ALT_PATH):
        if os.path.isfile(candidate) and os.path.getsize(candidate) > 0:
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _shorten(text: str, max_chars: int = 22) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def _format_duration(seconds) -> str:
    try:
        sec = int(seconds)
        if sec <= 0:
            return "LIVE"
        hrs = sec // 3600
        mins = (sec % 3600) // 60
        rem = sec % 60
        if hrs > 0:
            return f"{hrs}:{mins:02d}:{rem:02d}"
        return f"{mins}:{rem:02d}"
    except Exception:
        return "0:00"


def _extract_info(url: str):
    ydl_opts = {"quiet": True, "no_warnings": True, "extract_flat": True}
    with YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(url, download=False)


def _rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([(0, 0), (size[0] - 1, size[1] - 1)], radius=radius, fill=255)
    return mask


def _draw_apple_music_card(raw_img: Image.Image, title: str, channel: str, duration: str) -> Image.Image:
    # Render at 2x resolution for crisp anti-aliased edges, icons, and text
    S = 2
    W, H = 1280 * S, 720 * S

    # 1. Moody Gaussian-blurred background from cover art
    bg = ImageOps.fit(raw_img.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=58 * S))
    bg = ImageEnhance.Color(bg).enhance(1.25)
    bg = ImageEnhance.Brightness(bg).enhance(0.56)
    canvas = bg.convert("RGBA")

    # Soft dark glass gradient overlay for high contrast readability
    overlay = Image.new("RGBA", (W, H), (12, 14, 22, 65))
    canvas = Image.alpha_composite(canvas, overlay)

    # Subtle bottom-right ambient glow
    vignette = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    vd.rectangle([(0, 0), (W, H)], outline=(255, 255, 255, 16), width=2 * S)
    canvas = Image.alpha_composite(canvas, vignette)

    # 2. Left rounded-square album cover with soft drop shadow
    art_size = 500 * S
    art_x, art_y = 104 * S, 110 * S
    radius = 44 * S

    # Drop shadow
    shadow = Image.new("RGBA", (art_size + 80 * S, art_size + 80 * S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        [(40 * S, 48 * S), (40 * S + art_size, 48 * S + art_size)],
        radius=radius,
        fill=(0, 0, 0, 120),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=26 * S))
    canvas.alpha_composite(shadow, (art_x - 40 * S, art_y - 36 * S))

    cover = ImageOps.fit(raw_img.convert("RGB"), (art_size, art_size), method=Image.Resampling.LANCZOS)
    cover = ImageEnhance.Contrast(cover).enhance(1.06)
    cover = ImageEnhance.Sharpness(cover).enhance(1.12)
    mask = _rounded_mask((art_size, art_size), radius)
    cover_rgba = cover.convert("RGBA")
    cover_rgba.putalpha(mask)
    canvas.alpha_composite(cover_rgba, (art_x, art_y))

    # Subtle glossy inner border around cover
    border_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_layer)
    bd.rounded_rectangle(
        [(art_x, art_y), (art_x + art_size, art_y + art_size)],
        radius=radius,
        outline=(255, 255, 255, 42),
        width=2 * S,
    )
    canvas = Image.alpha_composite(canvas, border_layer)

    # 3. Right Apple Music Player UI (separate transparent layer for proper alpha blending)
    ui_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ui_layer)
    px = 696 * S
    pw = 472 * S  # right edge ~1168

    font_title = _load_font(FONT_BOLD_PATH, 38 * S)
    font_sub = _load_font(FONT_REG_PATH, 24 * S)
    font_time = _load_font(FONT_REG_PATH, 19 * S)

    short_title = _shorten(title, 18)
    short_channel = _shorten(channel, 28)

    # Title & artist subtitle
    draw.text((px, 148 * S), short_title, font=font_title, fill=(255, 255, 255, 252))
    draw.text((px, 198 * S), short_channel, font=font_sub, fill=(235, 235, 245, 190))

    # Top-right circular glass buttons: Star & More (⋮)
    def _draw_circle_btn(cx, cy, r):
        draw.ellipse(
            [(cx - r, cy - r), (cx + r, cy + r)],
            fill=(255, 255, 255, 68),
            outline=(255, 255, 255, 36),
            width=1 * S,
        )

    btn_r = 21 * S
    star_cx, star_cy = px + pw - 62 * S, 174 * S
    more_cx, more_cy = px + pw - 10 * S, 174 * S
    _draw_circle_btn(star_cx, star_cy, btn_r)
    _draw_circle_btn(more_cx, more_cy, btn_r)

    # Vector star outline
    import math
    star_pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rr = 10 * S if i % 2 == 0 else 4.5 * S
        star_pts.append((star_cx + rr * math.cos(ang), star_cy + rr * math.sin(ang)))
    draw.polygon(star_pts, outline=(255, 255, 255, 235))
    draw.line(star_pts + [star_pts[0]], fill=(255, 255, 255, 240), width=2 * S)

    # 3 vertical dots inside More button
    for dy in (-7 * S, 0, 7 * S):
        draw.ellipse(
            [(more_cx - 2.3 * S, more_cy + dy - 2.3 * S), (more_cx + 2.3 * S, more_cy + dy + 2.3 * S)],
            fill=(255, 255, 255, 245),
        )

    # Progress bar
    bar_y = 264 * S
    bar_h = 9 * S
    draw.rounded_rectangle(
        [(px, bar_y), (px + pw, bar_y + bar_h)],
        radius=5 * S,
        fill=(255, 255, 255, 92),
    )
    fill_w = 24 * S
    draw.rounded_rectangle(
        [(px, bar_y), (px + fill_w, bar_y + bar_h)],
        radius=5 * S,
        fill=(255, 255, 255, 248),
    )
    # Timestamps
    draw.text((px, bar_y + 18 * S), "0:00", font=font_time, fill=(235, 235, 245, 165))
    dur_bbox = draw.textbbox((0, 0), duration, font=font_time)
    dur_w = dur_bbox[2] - dur_bbox[0]
    draw.text((px + pw - dur_w, bar_y + 18 * S), duration, font=font_time, fill=(235, 235, 245, 165))

    # Playback controls row: Prev (◄◄), Pause (❚❚), Next (►►)
    ctrl_cy = 396 * S
    mid_x = px + pw // 2

    # Pause (❚❚)
    p_w, p_h, p_gap = 18 * S, 64 * S, 18 * S
    draw.rounded_rectangle(
        [(mid_x - p_gap // 2 - p_w, ctrl_cy - p_h // 2), (mid_x - p_gap // 2, ctrl_cy + p_h // 2)],
        radius=5 * S,
        fill=(255, 255, 255, 250),
    )
    draw.rounded_rectangle(
        [(mid_x + p_gap // 2, ctrl_cy - p_h // 2), (mid_x + p_gap // 2 + p_w, ctrl_cy + p_h // 2)],
        radius=5 * S,
        fill=(255, 255, 255, 250),
    )

    # Prev (◄◄)
    prev_x = mid_x - 132 * S
    tri_w, tri_h = 34 * S, 22 * S
    draw.polygon(
        [(prev_x - tri_w, ctrl_cy), (prev_x, ctrl_cy - tri_h), (prev_x, ctrl_cy + tri_h)],
        fill=(255, 255, 255, 245),
    )
    draw.polygon(
        [(prev_x, ctrl_cy), (prev_x + tri_w, ctrl_cy - tri_h), (prev_x + tri_w, ctrl_cy + tri_h)],
        fill=(255, 255, 255, 245),
    )

    # Next (►►)
    next_x = mid_x + 132 * S
    draw.polygon(
        [(next_x - tri_w, ctrl_cy - tri_h), (next_x, ctrl_cy), (next_x - tri_w, ctrl_cy + tri_h)],
        fill=(255, 255, 255, 245),
    )
    draw.polygon(
        [(next_x, ctrl_cy - tri_h), (next_x + tri_w, ctrl_cy), (next_x, ctrl_cy + tri_h)],
        fill=(255, 255, 255, 245),
    )

    # Volume bar row
    vol_y = 508 * S
    # Low speaker icon (left)
    sx = px + 6 * S
    draw.rectangle([(sx, vol_y - 5 * S), (sx + 6 * S, vol_y + 5 * S)], fill=(255, 255, 255, 210))
    draw.polygon(
        [(sx + 6 * S, vol_y - 5 * S), (sx + 13 * S, vol_y - 11 * S), (sx + 13 * S, vol_y + 11 * S), (sx + 6 * S, vol_y + 5 * S)],
        fill=(255, 255, 255, 210),
    )

    # Volume track
    vx1 = px + 38 * S
    vx2 = px + pw - 44 * S
    v_h = 8 * S
    draw.rounded_rectangle([(vx1, vol_y - v_h // 2), (vx2, vol_y + v_h // 2)], radius=4 * S, fill=(255, 255, 255, 78))
    draw.rounded_rectangle([(vx1, vol_y - v_h // 2), (int(vx1 + (vx2 - vx1) * 0.78), vol_y + v_h // 2)], radius=4 * S, fill=(255, 255, 255, 250))

    # High speaker icon (right)
    hx = px + pw - 28 * S
    draw.rectangle([(hx, vol_y - 5 * S), (hx + 6 * S, vol_y + 5 * S)], fill=(255, 255, 255, 225))
    draw.polygon(
        [(hx + 6 * S, vol_y - 5 * S), (hx + 13 * S, vol_y - 11 * S), (hx + 13 * S, vol_y + 11 * S), (hx + 6 * S, vol_y + 5 * S)],
        fill=(255, 255, 255, 225),
    )
    draw.arc([(hx + 10 * S, vol_y - 8 * S), (hx + 20 * S, vol_y + 8 * S)], start=-55, end=55, fill=(255, 255, 255, 215), width=2 * S)
    draw.arc([(hx + 11 * S, vol_y - 13 * S), (hx + 26 * S, vol_y + 13 * S)], start=-55, end=55, fill=(255, 255, 255, 195), width=2 * S)

    # Bottom icons row: Lyrics bubble (left) & Queue list (right)
    bot_y = 582 * S
    # Quote/lyrics bubble
    lx = px + int(pw * 0.28)
    draw.rounded_rectangle(
        [(lx - 18 * S, bot_y - 14 * S), (lx + 18 * S, bot_y + 11 * S)],
        radius=7 * S,
        outline=(255, 255, 255, 220),
        width=3 * S,
    )
    draw.polygon(
        [(lx - 6 * S, bot_y + 11 * S), (lx + 2 * S, bot_y + 11 * S), (lx - 4 * S, bot_y + 19 * S)],
        fill=(255, 255, 255, 220),
    )
    draw.text((lx - 8 * S, bot_y - 14 * S), "”", font=_load_font(FONT_BOLD_PATH, 28 * S), fill=(255, 255, 255, 230))

    # Queue list icon
    qx = px + int(pw * 0.72)
    for dy in (-10 * S, 0, 10 * S):
        draw.ellipse([(qx - 20 * S, bot_y + dy - 3 * S), (qx - 14 * S, bot_y + dy + 3 * S)], fill=(255, 255, 255, 225))
        draw.rounded_rectangle([(qx - 8 * S, bot_y + dy - 2 * S), (qx + 19 * S, bot_y + dy + 2 * S)], radius=2 * S, fill=(255, 255, 255, 225))

    # Composite UI layer with proper transparency & downsample 2x -> 1280x720
    canvas = Image.alpha_composite(canvas, ui_layer)
    final = canvas.resize((1280, 720), Image.Resampling.LANCZOS).convert("RGB")
    return final


async def gen_thumb(videoid):
    try:
        os.makedirs("cache", exist_ok=True)
        final_file = f"cache/{videoid}.png"
        raw_thumb = f"cache/thumb_{videoid}.jpg"

        if os.path.isfile(final_file):
            return final_file

        url = f"https://www.youtube.com/watch?v={videoid}"
        try:
            info = await asyncio.to_thread(_extract_info, url)
            title = info.get("title") or "Playing Track"
            duration = _format_duration(info.get("duration", 0))
            channel = info.get("uploader") or "Unknown Artist"
            thumbs = info.get("thumbnails") or []
            thumb_candidates = [
                f"https://i.ytimg.com/vi/{videoid}/maxresdefault.jpg",
                f"https://i.ytimg.com/vi/{videoid}/sddefault.jpg",
                f"https://i.ytimg.com/vi/{videoid}/hqdefault.jpg",
            ]
            if thumbs:
                thumb_candidates.insert(1, thumbs[-1]["url"])
        except Exception:
            title = "Playing Track"
            duration = "0:00"
            channel = "Unknown Artist"
            thumb_candidates = [
                f"https://i.ytimg.com/vi/{videoid}/maxresdefault.jpg",
                f"https://i.ytimg.com/vi/{videoid}/sddefault.jpg",
                f"https://i.ytimg.com/vi/{videoid}/hqdefault.jpg",
            ]

        downloaded = False
        async with aiohttp.ClientSession() as session:
            for t_url in thumb_candidates:
                try:
                    async with session.get(t_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                        if resp.status == 200:
                            data = await resp.read()
                            # Skip YouTube tiny 120x90 grey placeholder images
                            if len(data) > 12000:
                                async with aiofiles.open(raw_thumb, mode="wb") as f:
                                    await f.write(data)
                                downloaded = True
                                break
                except Exception:
                    continue

        if not downloaded or not os.path.isfile(raw_thumb):
            return YOUTUBE_IMG_URL

        try:
            with Image.open(raw_thumb) as raw_img:
                card = _draw_apple_music_card(raw_img, title, channel, duration)
                card.save(final_file, format="PNG", optimize=True)
            try:
                os.remove(raw_thumb)
            except Exception:
                pass
            return final_file
        except Exception as edit_err:
            print(f"Thumbnail render error: {edit_err}")
            return raw_thumb

    except Exception as e:
        print(f"CRITICAL thumbnail error: {e}")
        return YOUTUBE_IMG_URL
