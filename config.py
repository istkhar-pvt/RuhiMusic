import re
from os import getenv

from dotenv import load_dotenv
from pyrogram import filters

load_dotenv()

# Get this value from my.telegram.org/apps
API_ID = int(getenv("API_ID"))
API_HASH = getenv("API_HASH")

# Get your token from @BotFather on Telegram.
BOT_TOKEN = getenv("BOT_TOKEN")

# Get your mongo url from cloud.mongodb.com
MONGO_DB_URI = getenv("MONGO_DB_URI", None)

DURATION_LIMIT_MIN = int(getenv("DURATION_LIMIT", 18000))

# Chat id of a group for logging bot's activities
LOG_GROUP_ID = int(getenv("LOG_GROUP_ID") or getenv("LOGGER_ID") or -1002287700696)
LOGGER_ID = LOG_GROUP_ID

# Get this value from @MissRose_Bot on Telegram by /id
OWNER_ID = int(getenv("OWNER_ID", None))

## Fill these variables if you're deploying on heroku.
# Your heroku app name
HEROKU_APP_NAME = getenv("HEROKU_APP_NAME")
# Get it from http://dashboard.heroku.com/account
HEROKU_API_KEY = getenv("HEROKU_API_KEY")

# Vars For API End Pont.
YTPROXY_URL = getenv("YTPROXY_URL", 'https://tgapi.xbitcode.com') ## xBit Music Endpoint.
YT_API_KEY = getenv("YT_API_KEY" , None ) ## Your API key like: xbit_10000000xx0233 Get from  https://t.me/tgmusic_apibot

UPSTREAM_REPO = getenv(
    "UPSTREAM_REPO",
    "https://github.com/TEAM-ISTKHAR/v2",
)
UPSTREAM_BRANCH = getenv("UPSTREAM_BRANCH", "master")
GIT_TOKEN = getenv(
    "GIT_TOKEN", None
)  # Fill this variable if your upstream repository is private

SUPPORT_CHANNEL = getenv("SUPPORT_CHANNEL", "https://t.me/TuneBots")
SUPPORT_GROUP = getenv("SUPPORT_GROUP", "https://t.me/TuneBots")

# Set this to True if you want the assistant to automatically leave chats after an interval
AUTO_LEAVING_ASSISTANT = bool(getenv("AUTO_LEAVING_ASSISTANT", True))

# make your bots privacy from telegra.ph and put your url here 
PRIVACY_LINK = getenv("PRIVACY_LINK", "https://telegra.ph/Privacy-Policy-for-IstkharMusic-08-14")


# Get this credentials from https://developer.spotify.com/dashboard
SPOTIFY_CLIENT_ID = getenv("SPOTIFY_CLIENT_ID", None)
SPOTIFY_CLIENT_SECRET = getenv("SPOTIFY_CLIENT_SECRET", None)


# Maximum limit for fetching playlist's track from youtube, spotify, apple links.
PLAYLIST_FETCH_LIMIT = int(getenv("PLAYLIST_FETCH_LIMIT", 25))


# Telegram audio and video file size limit (in bytes)
TG_AUDIO_FILESIZE_LIMIT = int(getenv("TG_AUDIO_FILESIZE_LIMIT", 104857600))
TG_VIDEO_FILESIZE_LIMIT = int(getenv("TG_VIDEO_FILESIZE_LIMIT", 2145386496))
# Checkout https://www.gbmb.org/mb-to-bytes for converting mb to bytes


# Get your pyrogram v2 session from Replit
STRING1 = getenv("STRING_SESSION", None)
STRING2 = getenv("STRING_SESSION2", None)
STRING3 = getenv("STRING_SESSION3", None)
STRING4 = getenv("STRING_SESSION4", None)
STRING5 = getenv("STRING_SESSION5", None)


BANNED_USERS = filters.user()
adminlist = {}
lyrical = {}
votemode = {}
autoclean = []
confirmer = {}


import random as _rand

START_IMG_URL = getenv("START_IMG_URL", "https://files.catbox.moe/pozv5s.jpg")
HELP_IMG_URL = getenv("HELP_IMG_URL", "https://files.catbox.moe/dk92ep.jpg")
PING_IMG_URL = getenv("PING_IMG_URL", "https://files.catbox.moe/wktt8l.jpg")

_PLAYLIST_URLS = getenv(
    "PLAYLIST_IMG_URL",
    "https://files.catbox.moe/6r97s4.jpg https://files.catbox.moe/huqcbp.jpg https://files.catbox.moe/gbx3h3.jpg https://files.catbox.moe/6f5azl.jpg",
).split()
PLAYLIST_IMG_URL = _rand.choice(_PLAYLIST_URLS) if _PLAYLIST_URLS else "https://files.catbox.moe/6r97s4.jpg"
STATS_IMG_URL = getenv("STATS_IMG_URL", "https://files.catbox.moe/6r97s4.jpg")

# Shared Railway image pool: whitespace or comma-separated HTTPS URLs.
_CATBOX_IMAGES = tuple(dict.fromkeys(
    url for url in re.split(r"[\s,]+", getenv("CATBOX_IMAGES", getenv("_CATBOX_IMAGES", "")))
    if url.startswith("https://")
))
_IMAGE_BAGS = {}
_LAST_IMAGE = {}


def rotating_image(kind):
    """Cycle a shuffled pool per panel, without consecutive repeats."""
    fallback = {"start": START_IMG_URL, "ping": PING_IMG_URL, "stats": STATS_IMG_URL}[kind]
    if not _CATBOX_IMAGES:
        return fallback
    bag = _IMAGE_BAGS.setdefault(kind, [])
    if not bag:
        bag.extend(_CATBOX_IMAGES)
        _rand.shuffle(bag)
        if len(bag) > 1 and bag[-1] == _LAST_IMAGE.get(kind):
            bag[-1], bag[0] = bag[0], bag[-1]
    image = bag.pop()
    _LAST_IMAGE[kind] = image
    return image

TELEGRAM_AUDIO_URL = getenv("TELEGRAM_AUDIO_URL", "https://files.catbox.moe/6f5azl.jpg")
TELEGRAM_VIDEO_URL = getenv("TELEGRAM_VIDEO_URL", "https://files.catbox.moe/6r97s4.jpg")
STREAM_IMG_URL = getenv("STREAM_IMG_URL", "https://files.catbox.moe/6r97s4.jpg")
SOUNCLOUD_IMG_URL = getenv("SOUNCLOUD_IMG_URL", "https://i.ibb.co/S4sPf3q8/soundcloud.jpg")
YOUTUBE_IMG_URL = getenv("YOUTUBE_IMG_URL", "https://files.catbox.moe/6r97s4.jpg")
SPOTIFY_ARTIST_IMG_URL = getenv("SPOTIFY_ARTIST_IMG_URL", "https://i.ibb.co/XZfMS8Db/spotify.jpg")
SPOTIFY_ALBUM_IMG_URL = getenv("SPOTIFY_ALBUM_IMG_URL", "https://i.ibb.co/XZfMS8Db/spotify.jpg")
SPOTIFY_PLAYLIST_IMG_URL = getenv("SPOTIFY_PLAYLIST_IMG_URL", "https://i.ibb.co/XZfMS8Db/spotify.jpg")


def time_to_seconds(time):
    stringt = str(time)
    return sum(int(x) * 60**i for i, x in enumerate(reversed(stringt.split(":"))))


DURATION_LIMIT = int(time_to_seconds(f"{DURATION_LIMIT_MIN}:00"))


if SUPPORT_CHANNEL:
    if not re.match("(?:http|https)://", SUPPORT_CHANNEL):
        raise SystemExit(
            "[ERROR] - Your SUPPORT_CHANNEL url is wrong. Please ensure that it starts with https://"
        )

if SUPPORT_GROUP:
    if not re.match("(?:http|https)://", SUPPORT_GROUP):
        raise SystemExit(
            "[ERROR] - Your SUPPORT_GROUP url is wrong. Please ensure that it starts with https://"
        )
































# Optional Telegram sticker file_ids (leave blank to disable)
SEARCH_STICKER = getenv("SEARCH_STICKER", "")
WELCOME_STICKER = getenv("WELCOME_STICKER", "")


# Mini App & Bot Docs URLs (set your hosted URLs in .env / Railway / Heroku)
MINI_APP_URL = getenv("MINI_APP_URL", "")
BOT_DOCS_URL = getenv("BOT_DOCS_URL", "https://t.me/betabot_hub")

# Unique rotating stickers (random pick)
STICKERS = [
    "CAACAgUAAxkBAAExYsBrM_FVlj0lPATmW8ID7lCyjUHQQwACsA4AAhThUFbvKhYXZfiX5T0E",
    "CAACAgUAAxkBAAExYsJrM_FX9Dpa1i1k9yyRnyRFtiKusAAC8RQAAmedUFbm8DSABBQNGT0E",
    "CAACAgUAAxkBAAExYsRrM_FYMdtNZW8ccaIzZcQoxHrhHgAClREAAm1xWVY8qRxQ535lPD0E",
    "CAACAgUAAxkBAAExYsZrM_Fa6xVn30RP-jjA2OJgAoy2PAACEREAAsITUFbATHrVI9JTwD0E",
    "CAACAgUAAxkBAAExYshrM_FbgAZYDF0ILKRdna6J5nLcUwACcxAAAiAcUFaxLX5EWyOsUD0E",
    "CAACAgUAAxkBAAExYsprM_FcZt2Z05Q0B2WhS4UrdfecfAACsxIAAtPSWFY2gyb2dlxruj0E",
    "CAACAgUAAxkBAAExYsxrM_FerfqMOVqSPm0DubUM3j77RgAC4BUAAjCvUFYv7tdOKpXUUj0E",
    "CAACAgUAAxkBAAExYs5rM_FfBpJHaEAYbvVTDxPj-36qlwACmxYAArTtWFbPXttaDP7lPD0E",
    "CAACAgUAAxkBAAExYtBrM_FhuLP_u8sz5wjH3dWfClkrUgACahEAAj2JWFZ1vJPV4WvfuT0E",
    "CAACAgUAAxkBAAExYtJrM_FiCqbVV_80Ta8rG4oicQiz0QACIBIAAirXWFbync1V-o2HpD0E",
    "CAACAgUAAxkBAAExYtRrM_FjNH56HFE6SVK-b7-7dIB60AACVhAAAuzIWVbjfu1u1KpGLD0E",
    "CAACAgUAAxkBAAExYtZrM_FkKbOLS__gEDJ1zISo9E_04AACfRMAAlS4WFZQAAGIPL7Mo-Q9BA",
    "CAACAgUAAxkBAAExYtprM_FmYsy-a1XWmCHGLPMBsYkMFgACLRUAAufIWVbk9vCht34Pfj0E",
    "CAACAgUAAxkBAAExYtxrM_FmbdDHUDbZiMzOZkA4R7Me4QACcw8AAiAuWVaLoDuk3ENraz0E",
]
