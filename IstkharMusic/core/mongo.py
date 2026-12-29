from motor.motor_asyncio import AsyncIOMotorClient

from config import MONGO_DB_URI

from ..logging import LOGGER

LOGGER(__name__).info("Connecting to your Mongo Database...")
try:
    _mongo_async_ = AsyncIOMotorClient(MONGO_DB_URI)
    mongodb = _mongo_async_.Yukki
    LOGGER(__name__).info("Connected to your Mongo Database.")
except Exception as exc:
    detail = str(exc).lower()
    if "must begin with" in detail or "invalid uri" in detail or "invalid scheme" in detail:
        reason = "Invalid MongoDB URI format; Railway variable must contain only the connection URL"
    elif "dns" in detail or "nxdomain" in detail or "srv" in detail or "resolution" in detail:
        reason = "MongoDB SRV/DNS lookup failed"
    elif "authentication" in detail or "auth failed" in detail:
        reason = "MongoDB authentication failed"
    elif "timeout" in detail or "timed out" in detail or "server selection" in detail:
        reason = "MongoDB connectivity timeout"
    elif "escape" in detail or "rfc 3986" in detail:
        reason = "MongoDB username or password must be URL-encoded"
    else:
        reason = "Check MongoDB URI and client configuration"
    LOGGER(__name__).error("MongoDB startup failed (%s): %s", type(exc).__name__, reason)
    exit()
