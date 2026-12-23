# Don't Remove Credit @VJ_Botz
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging, asyncio, os, re, random, pytz, aiohttp, requests, string, json, http.client
from info import *
try:
    from imdb import Cinemagoer
except Exception:
    Cinemagoer = None
from pyrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from pyrogram import enums
from pyrogram.errors import *
from typing import Union
from Script import script
from datetime import datetime, date
from typing import List
from database.users_chats_db import db
from database.join_reqs import JoinReqs
try:
    from bs4 import BeautifulSoup
except Exception:
    BeautifulSoup = None
from shortzy import Shortzy

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
print("### VJ UTILS RUNTIME BUILD = AM_DEBUG_20260825_V1 ###", flush=True)
print(f"### UTILS.PY PATH = {os.path.abspath(__file__)} ###", flush=True)
join_db = JoinReqs
BTN_URL_REGEX = re.compile(r"(\[([^\[]+?)\]\((buttonurl|buttonalert):(?:/{0,2})(.+?)(:same)?\))")

imdb = None
if Cinemagoer is not None:
    for _cg_kwargs in (
        {"accessSystem": "https"},
        {"accessSystem": "http"},
        {},
        {"uri": "sqlite:///cinemagoer.db"},
        {"uri": "sqlite:////tmp/cinemagoer.db"},
    ):
        try:
            imdb = Cinemagoer(**_cg_kwargs)
            break
        except Exception:
            continue
TOKENS = {}
VERIFIED = {}
BANNED = {}
SECOND_SHORTENER = {}
SMART_OPEN = '“'
SMART_CLOSE = '”'
START_CHAR = ('\'', '"', SMART_OPEN)

# temp db for banned 
class temp(object):
    BANNED_USERS = []
    BANNED_CHATS = []
    ME = None
    BOT = None
    CURRENT = int(os.environ.get("SKIP", 2))
    CANCEL = False
    MELCOW = {}
    SERIES_WIZARD = {}
    MOVIE_WIZARD = {}
    SERIES_STATE = {}
    AUTO_SERIES = {}
    AUTO_SERIES_BATCH = {}
    AUTO_MOVIE = {}
    AUTO_MOVIE_BATCH = {}
    MOVIE_STATE = {}
    MOVIE_EDIT = {}
    WIZARD_SESSIONS = {}
    U_NAME = None
    B_NAME = None
    GETALL = {}
    SHORT = {}
    SETTINGS = {}
    IMDB_CAP = {}
    SERIES_PM_QUALITY_COOLDOWNS = {}
    AUTO_SEARCH_PICKS = {}
    UNLINKED_DB_CACHE = {}
    YINDEX_RUNNING = {}
    YINDEX_CANCEL = {}
    YINDEX_SESSIONS = {}
    EPISODE_TITLES_CACHE = {}
    NORMAL_FILTER_GROUPS = {}
    NORMAL_SEARCH_SESSIONS = {}
    ACTIVE_NORMAL_DELIVERIES = set()
    NORMAL_DELIVERY_SESSIONS = {}
    USER_ACTIVE_DELIVERY_SESSIONS = {}
    PENDING_ANNOUNCEMENTS = {}
    LAST_SEARCH_CONTEXT = {}
    DELIVERY_BOTS = {}
    DELIVERY_BOT_INFO = {}
    GDBOT = None
    GDBOT_ID = None
    MAIN_BOT = None
    BOT_STATUS = {}
    REMAP_STOP_BOTS = {}
    IS_REMAP_RUNNING = False
    CURRENT_REMAP_TASK = None
    IS_INDEXING = False
    INDEX_PAUSED = False
    CURRENT_INDEX_CHAT = None
    CURRENT_INDEX_TASK = None
    MYBOT_WAITING_TOKEN = {}
    DISTRIBUTION_CHANNEL = None
    SUPER_FILTER_ENABLED = True
    GROUP_EPHEMERAL_MODE = None
    GROUP_REPLY_GUARD = None
    EPHEMERAL_MESSAGES = {}
    EPHEMERAL_MSG_BY_ID = {}
    GLOBAL_SERIES_THUMBNAIL = None




def get_active_delivery_bot(bot_id: int = None):
    """Returns the requested delivery bot client, or the single active public delivery bot client."""
    if not hasattr(temp, "DELIVERY_BOTS") or not isinstance(temp.DELIVERY_BOTS, dict) or not temp.DELIVERY_BOTS:
        return None
    if bot_id and int(bot_id) in temp.DELIVERY_BOTS:
        return temp.DELIVERY_BOTS[int(bot_id)]
    active_id = get_active_public_bot_id()
    if active_id and active_id in temp.DELIVERY_BOTS:
        return temp.DELIVERY_BOTS[active_id]
    for client in temp.DELIVERY_BOTS.values():
        if client:
            return client
    return None


def get_all_delivery_bots() -> list:
    """Returns all active delivery bot clients."""
    if not hasattr(temp, "DELIVERY_BOTS") or not isinstance(temp.DELIVERY_BOTS, dict):
        return []
    return [c for c in temp.DELIVERY_BOTS.values() if c]


def get_delivery_bot_username() -> str:
    """Returns the username of the active delivery bot, or fallback to GDBOT username."""
    active_id = get_active_public_bot_id()
    if active_id and hasattr(temp, "DELIVERY_BOTS") and active_id in temp.DELIVERY_BOTS:
        bot = temp.DELIVERY_BOTS[active_id]
        if bot and getattr(bot, "me", None) and getattr(bot.me, "username", None):
            return str(bot.me.username).strip().lstrip("@")
    bot = get_active_delivery_bot()
    if bot and getattr(bot, "me", None) and getattr(bot.me, "username", None):
        return str(bot.me.username).strip().lstrip("@")
    if hasattr(temp, "DELIVERY_BOTS") and temp.DELIVERY_BOTS:
        for c in temp.DELIVERY_BOTS.values():
            if c and getattr(c, "me", None) and getattr(c.me, "username", None):
                return str(c.me.username).strip().lstrip("@")
    if hasattr(temp, "U_NAME") and temp.U_NAME:
        return str(temp.U_NAME).strip().lstrip("@")
    return os.environ.get("BOT_USERNAME", "Bot")


async def start_delivery_bot_client(bot_token: str, added_by: int = 0):
    """
    Starts a new delivery bot client using the provided token.
    Enforces maximum of 2 delivery bots.
    """
    from pyrogram import Client
    from info import API_ID, API_HASH
    from database.users_chats_db import db

    if not hasattr(temp, "DELIVERY_BOTS") or not isinstance(temp.DELIVERY_BOTS, dict):
        temp.DELIVERY_BOTS = {}

    if len(temp.DELIVERY_BOTS) >= 2:
        return False, "Maximum 2 delivery bots allowed. Please delete one first.", None

    token = bot_token.strip().strip('"').strip("'")
    if not re.match(r"^\d+:[A-Za-z0-9_-]+$", token):
        return False, "Invalid Bot Token format.", None

    session_name = f"delivery_{token.split(':')[0]}"
    try:
        client = Client(
            name=session_name,
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=token,
            plugins={"root": "plugins"},
            workers=20,
            sleep_threshold=5,
            in_memory=True
        )
        await client.start()
        me = await client.get_me()
        client.me = me

        if me.id in temp.DELIVERY_BOTS:
            return False, f"Bot @{me.username} is already active.", client

        await db.add_delivery_bot(
            bot_id=me.id,
            bot_token=token,
            username=me.username,
            first_name=me.first_name,
            added_by=added_by
        )

        temp.DELIVERY_BOTS[me.id] = client
        if not hasattr(temp, "DELIVERY_BOT_INFO"):
            temp.DELIVERY_BOT_INFO = {}
        temp.DELIVERY_BOT_INFO[me.id] = {
            "username": me.username,
            "name": me.first_name,
            "token": token
        }
        logger.info(f"[DELIVERY BOT] Started and registered @{me.username} ({me.id})")
        return True, f"@{me.username}", client
    except Exception as e:
        logger.error(f"[START DELIVERY BOT ERROR] {e}")
        return False, str(e), None


async def stop_delivery_bot_client(bot_id: int):
    """Stops an active delivery bot and removes it from database."""
    from database.users_chats_db import db
    bid = int(bot_id)
    client = temp.DELIVERY_BOTS.get(bid)
    username = "Bot"
    if client:
        if getattr(client, "me", None):
            username = getattr(client.me, "username", "Bot")
        try:
            await client.stop()
        except Exception:
            pass
        temp.DELIVERY_BOTS.pop(bid, None)
    if hasattr(temp, "DELIVERY_BOT_INFO"):
        temp.DELIVERY_BOT_INFO.pop(bid, None)
    try:
        await db.delete_delivery_bot(bid)
    except Exception as e:
        logger.error(f"[DELETE DELIVERY BOT DB ERROR] {e}")
    logger.info(f"[DELIVERY BOT] Stopped and removed @{username} ({bid})")
    return True, f"@{username}"


async def restart_all_delivery_bots():
    """Restarts all saved delivery bots from database on startup."""
    from database.users_chats_db import db
    from pyrogram import Client
    from info import API_ID, API_HASH

    if not hasattr(temp, "DELIVERY_BOTS") or not isinstance(temp.DELIVERY_BOTS, dict):
        temp.DELIVERY_BOTS = {}

    try:
        saved_bots = await db.get_all_delivery_bots()
    except Exception as e:
        logger.error(f"[GET DELIVERY BOTS ERROR] {e}")
        return

    saved_bots = saved_bots[:2]
    started = 0
    for b in saved_bots:
        token = b.get("bot_token")
        bid = b.get("bot_id")
        if not token:
            continue
        session_name = f"delivery_{token.split(':')[0]}"
        try:
            client = Client(
                name=session_name,
                api_id=API_ID,
                api_hash=API_HASH,
                bot_token=token,
                plugins={"root": "plugins"},
                workers=20,
                sleep_threshold=5,
                in_memory=True
            )
            await client.start()
            me = await client.get_me()
            client.me = me
            temp.DELIVERY_BOTS[me.id] = client
            if not hasattr(temp, "DELIVERY_BOT_INFO"):
                temp.DELIVERY_BOT_INFO = {}
            temp.DELIVERY_BOT_INFO[me.id] = {
                "username": me.username,
                "name": me.first_name,
                "token": token
            }
            started += 1
            logger.info(f"[DELIVERY BOT RESTORED] @{me.username} ({me.id})")
        except Exception as se:
            logger.error(f"[RESTORE DELIVERY BOT ERROR] bot_id={bid} err={se}")
    logger.info(f"[DELIVERY BOTS READY] {started} active delivery bot(s) loaded.")

def get_bot_username(client=None) -> str:
    """Returns the username of the active bot client (without @), falling back to temp.U_NAME."""
    if client and getattr(client, "me", None) and getattr(client.me, "username", None):
        return client.me.username.strip().lstrip("@")
    if hasattr(temp, "U_NAME") and temp.U_NAME:
        return str(temp.U_NAME).strip().lstrip("@")
    return os.environ.get("BOT_USERNAME", "Bot")


def _check_env_bot_off(bot_id: int) -> bool:
    """Checks if environment variables have explicitly forced this bot OFF."""
    try:
        if os.environ.get("BOT_OFF", "").strip().lower() in ("true", "1", "yes"):
            return True
        b1_id = getattr(temp, "ME", None) or getattr(temp, "ME1", None)
        b2_id = getattr(temp, "ME2", None) or getattr(temp, "CHILD_ME", None)
        if b1_id and int(bot_id) == int(b1_id) and os.environ.get("BOT1_OFF", "").strip().lower() in ("true", "1", "yes"):
            return True
        if b2_id and int(bot_id) == int(b2_id) and os.environ.get("BOT2_OFF", "").strip().lower() in ("true", "1", "yes"):
            return True
    except Exception:
        pass
    return False


def is_bot_active_in_memory(bot_id: int) -> bool:
    """Instant, zero-latency in-memory check for bot power state."""
    if not bot_id:
        return True
    if not hasattr(temp, "BOT_STATUS") or not isinstance(temp.BOT_STATUS, dict):
        return not _check_env_bot_off(bot_id)
    bid = int(bot_id)
    if bid in temp.BOT_STATUS:
        return bool(temp.BOT_STATUS[bid])
    if _check_env_bot_off(bid):
        return False
    return True


def get_active_public_bot_id():
    """
    Determines which single delivery bot is currently designated to serve the public.
    Rule:
    1. GDBOT is Admin-Only, never serves the public directly.
    2. Only ONE delivery bot can serve the public at any given time.
    3. If a primary delivery bot is selected (temp.PRIMARY_DELIVERY_BOT_ID) and ON, it serves the public.
    4. Otherwise, the first connected delivery bot that is ON serves the public.
    5. If the active delivery bot is turned OFF, the other standby delivery bot automatically serves the public.
    6. If all delivery bots are OFF, returns None (maintenance mode).
    """
    if not hasattr(temp, "DELIVERY_BOTS") or not isinstance(temp.DELIVERY_BOTS, dict) or not temp.DELIVERY_BOTS:
        return None

    primary_id = getattr(temp, "PRIMARY_DELIVERY_BOT_ID", None)
    if primary_id and int(primary_id) in temp.DELIVERY_BOTS:
        client = temp.DELIVERY_BOTS[int(primary_id)]
        if client and is_bot_active_in_memory(int(primary_id)):
            return int(primary_id)

    for bid, client in temp.DELIVERY_BOTS.items():
        if client and is_bot_active_in_memory(bid):
            return int(bid)

    return None


def is_gdbot_client(client) -> bool:
    """Accurately checks whether the provided Pyrogram client is GDBOT (main admin backend bot)."""
    if client is None:
        return False

    # 1. Direct object identity check against GDBOT instance
    gdbot_instance = getattr(temp, "GDBOT", None) or getattr(temp, "MAIN_BOT", None) or getattr(temp, "BOT", None)
    if gdbot_instance is not None and client == gdbot_instance:
        return True

    # 2. Check session/client name (every delivery bot session is named 'delivery_<token_id>')
    c_name = str(getattr(client, "name", "") or "")
    if c_name.startswith("delivery_"):
        return False

    # 3. Check if this client is in temp.DELIVERY_BOTS
    if hasattr(temp, "DELIVERY_BOTS") and isinstance(temp.DELIVERY_BOTS, dict):
        for bid, d_client in temp.DELIVERY_BOTS.items():
            if client == d_client:
                return False

    # 4. Check client bot token against GDBOT / BOT_TOKEN
    c_token = str(getattr(client, "bot_token", "") or "").strip().strip('"').strip("'")
    main_token = str(getattr(temp, "GDBOT_TOKEN", None) or globals().get("GDBOT") or globals().get("BOT_TOKEN") or "").strip().strip('"').strip("'")
    if c_token and main_token:
        if c_token == main_token:
            return True
        return False

    # 5. Check by registered GDBOT_ID
    gdbot_id = getattr(temp, "GDBOT_ID", None) or getattr(temp, "ME", None)
    c_me = getattr(client, "me", None)
    if c_me and getattr(c_me, "id", None) and gdbot_id:
        return int(c_me.id) == int(gdbot_id)

    return False
    # 1. Direct object identity check against GDBOT instance
    gdbot_instance = getattr(temp, "GDBOT", None)
    if gdbot_instance is not None and client == gdbot_instance:
        return True

    # 2. Check if this client is in temp.DELIVERY_BOTS
    if hasattr(temp, "DELIVERY_BOTS") and isinstance(temp.DELIVERY_BOTS, dict):
        for bid, d_client in temp.DELIVERY_BOTS.items():
            if client == d_client:
                return False

    # 3. Check by registered GDBOT_ID
    gdbot_id = getattr(temp, "GDBOT_ID", None) or getattr(temp, "ME", None)
    c_me = getattr(client, "me", None)
    if c_me and getattr(c_me, "id", None) and gdbot_id:
        return int(c_me.id) == int(gdbot_id)

    return False


def is_bot_serving_public(bot_id: int) -> bool:
    """Returns True if this bot is an active delivery bot serving searches."""
    if not bot_id:
        return True
    gdbot_id = getattr(temp, "GDBOT_ID", None) or getattr(temp, "ME", None)
    if gdbot_id and int(bot_id) == int(gdbot_id):
        return False
    return is_bot_active_in_memory(int(bot_id))


async def is_bot_active(bot_id: int) -> bool:
    """Checks whether the specified bot is ON (True) or OFF (False)."""
    if not bot_id:
        return True
    if not hasattr(temp, "BOT_STATUS") or not isinstance(temp.BOT_STATUS, dict):
        temp.BOT_STATUS = {}
    bid = int(bot_id)
    if bid in temp.BOT_STATUS:
        return temp.BOT_STATUS[bid]

    if _check_env_bot_off(bid):
        temp.BOT_STATUS[bid] = False
        return False

    try:
        from database.users_chats_db import db
        status = await db.get_bot_status(bid)
        temp.BOT_STATUS[bid] = status
        return status
    except Exception:
        return True


async def set_bot_active(bot_id: int, is_active: bool):
    """Sets whether the specified bot is ON (True) or OFF (False)."""
    if not hasattr(temp, "BOT_STATUS") or not isinstance(temp.BOT_STATUS, dict):
        temp.BOT_STATUS = {}
    bid = int(bot_id)
    temp.BOT_STATUS[bid] = is_active
    try:
        from database.users_chats_db import db
        await db.set_bot_status(bid, is_active)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"[SET BOT STATUS ERROR] {e}")


def get_child_bot_username() -> str:
    """Returns Child Bot username if active, otherwise Main Bot username."""
    if hasattr(temp, "CHILD_U_NAME") and temp.CHILD_U_NAME:
        return str(temp.CHILD_U_NAME).strip().lstrip("@")
    if hasattr(temp, "CHILD_BOT") and getattr(temp.CHILD_BOT, "me", None):
        u = getattr(temp.CHILD_BOT.me, "username", None)
        if u:
            return str(u).strip().lstrip("@")
    return get_main_bot_username()


def get_main_bot_username() -> str:
    """Returns the username of the Main Bot (without @), falling back to env vars or temp."""
    if hasattr(temp, "U_NAME") and temp.U_NAME:
        return str(temp.U_NAME).strip().lstrip("@")
    if hasattr(temp, "BOT") and getattr(temp.BOT, "me", None):
        u = getattr(temp.BOT.me, "username", None)
        if u:
            return str(u).strip().lstrip("@")
    for env_k in ["BOT_USERNAME", "MAIN_BOT_USERNAME"]:
        val = os.environ.get(env_k)
        if val:
            return str(val).strip().lstrip("@")
    return "Bot"


def set_wizard_session(user_id: int, workflow: str, state: str, data: dict = None, chat_id: int = None):
    """
    Store or update an active wizard session for a user.
    workflow: 'AUTO_MOVIE' | 'AUTO_SERIES' | 'SERIES_WIZARD' | 'THUMBNAIL'
    state: e.g. 'WAIT_IMDB', 'SCANNING', 'RESULT', 'SAVING'
    """
    import time
    session_info = {
        "user_id": user_id,
        "chat_id": chat_id or user_id,
        "workflow": workflow,
        "state": state,
        "created_at": time.time(),
        "data": data or {}
    }
    temp.WIZARD_SESSIONS[user_id] = session_info
    logger.info(f"[SESSION SET] user_id={user_id} workflow={workflow} state={state}")
    return session_info


def get_wizard_session(user_id: int, max_age_seconds: int = 900) -> dict | None:
    """
    Retrieve active wizard session with automatic 15-minute stale session expiry.
    """
    import time
    sess = temp.WIZARD_SESSIONS.get(user_id)
    if not sess:
        # Fallback to legacy dictionary checks
        if getattr(temp, "AUTO_MOVIE", {}).get(user_id):
            mdata = temp.AUTO_MOVIE[user_id]
            return {"user_id": user_id, "workflow": "AUTO_MOVIE", "state": mdata.get("state", "UNKNOWN"), "data": mdata}
        if getattr(temp, "AUTO_MOVIE_BATCH", {}).get(user_id):
            bdata = temp.AUTO_MOVIE_BATCH[user_id]
            return {"user_id": user_id, "workflow": "SUPER_MOVIE_BATCH", "state": bdata.get("state", "UNKNOWN"), "data": bdata}
        if getattr(temp, "AUTO_SERIES", {}).get(user_id):
            sdata = temp.AUTO_SERIES[user_id]
            return {"user_id": user_id, "workflow": "AUTO_SERIES", "state": sdata.get("state", "UNKNOWN"), "data": sdata}
        if getattr(temp, "SERIES_WIZARD", {}).get(user_id):
            wdata = temp.SERIES_WIZARD[user_id]
            return {"user_id": user_id, "workflow": "SERIES_WIZARD", "state": wdata.get("state", "UNKNOWN"), "data": wdata}
        if getattr(temp, "MOVIE_WIZARD", {}).get(user_id):
            mdata = temp.MOVIE_WIZARD[user_id]
            return {"user_id": user_id, "workflow": "MANUAL_MOVIE", "state": mdata.get("state", "UNKNOWN"), "data": mdata}
        return None

    # Check timeout
    created_at = sess.get("created_at", 0)
    # If scanning or saving, allow longer timeout (30 min)
    effective_max = 1800 if sess.get("state") in ("SCANNING", "SAVING") else max_age_seconds
    if time.time() - created_at > effective_max:
        logger.info(f"[SESSION EXPIRED] user_id={user_id} workflow={sess.get('workflow')} state={sess.get('state')}")
        clear_wizard_session(user_id)
        return None

    return sess


def clear_wizard_session(user_id: int):
    """
    Completely clear all session states across all wizard containers for a user.
    """
    temp.WIZARD_SESSIONS.pop(user_id, None)
    if hasattr(temp, "AUTO_MOVIE") and isinstance(temp.AUTO_MOVIE, dict):
        temp.AUTO_MOVIE.pop(user_id, None)
        # Purge any session_id keys owned by this user
        keys_to_del = [
            k for k, v in list(temp.AUTO_MOVIE.items())
            if isinstance(v, dict) and (v.get("user_id") == user_id or v.get("admin_id") == user_id)
        ]
        for k in keys_to_del:
            temp.AUTO_MOVIE.pop(k, None)
    if hasattr(temp, "AUTO_SERIES") and isinstance(temp.AUTO_SERIES, dict):
        temp.AUTO_SERIES.pop(user_id, None)
        keys_to_del = [
            k for k, v in list(temp.AUTO_SERIES.items())
            if isinstance(v, dict) and (v.get("user_id") == user_id or v.get("admin_id") == user_id)
        ]
        for k in keys_to_del:
            temp.AUTO_SERIES.pop(k, None)
    if hasattr(temp, "AUTO_MOVIE_BATCH") and isinstance(temp.AUTO_MOVIE_BATCH, dict):
        temp.AUTO_MOVIE_BATCH.pop(user_id, None)
        keys_to_del = [
            k for k, v in list(temp.AUTO_MOVIE_BATCH.items())
            if isinstance(v, dict) and (v.get("user_id") == user_id or v.get("admin_id") == user_id)
        ]
        for k in keys_to_del:
            temp.AUTO_MOVIE_BATCH.pop(k, None)
    if hasattr(temp, "SERIES_WIZARD") and isinstance(temp.SERIES_WIZARD, dict):
        temp.SERIES_WIZARD.pop(user_id, None)
    if hasattr(temp, "MOVIE_WIZARD") and isinstance(temp.MOVIE_WIZARD, dict):
        temp.MOVIE_WIZARD.pop(user_id, None)
    if hasattr(temp, "SETTING_SERIES_THUMB") and isinstance(temp.SETTING_SERIES_THUMB, dict):
        temp.SETTING_SERIES_THUMB.pop(user_id, None)
    logger.info(f"[SESSION CLEARED] user_id={user_id}")


def cancel_wizard_session(user_id: int) -> str | None:
    """
    Cancel active session and return the cancelled workflow type name.
    """
    sess = get_wizard_session(user_id)
    workflow = None
    if sess:
        workflow = sess.get("workflow")
    elif hasattr(temp, "SETTING_SERIES_THUMB") and temp.SETTING_SERIES_THUMB.get(user_id):
        workflow = "THUMBNAIL"
    elif hasattr(temp, "AUTO_MOVIE_BATCH") and (user_id in temp.AUTO_MOVIE_BATCH or any(isinstance(v, dict) and (v.get("user_id") == user_id or v.get("admin_id") == user_id) for v in temp.AUTO_MOVIE_BATCH.values())):
        workflow = "SUPER_MOVIE_BATCH"
    elif hasattr(temp, "AUTO_MOVIE") and (user_id in temp.AUTO_MOVIE or any(isinstance(v, dict) and (v.get("user_id") == user_id or v.get("admin_id") == user_id) for v in temp.AUTO_MOVIE.values())):
        workflow = "AUTO_MOVIE"
    elif hasattr(temp, "AUTO_SERIES") and (user_id in temp.AUTO_SERIES or any(isinstance(v, dict) and (v.get("user_id") == user_id or v.get("admin_id") == user_id) for v in temp.AUTO_SERIES.values())):
        workflow = "AUTO_SERIES"
    elif hasattr(temp, "SERIES_WIZARD") and temp.SERIES_WIZARD.get(user_id):
        workflow = "SERIES_WIZARD"

    clear_wizard_session(user_id)
    if workflow:
        logger.info(f"[CANCEL WIZARD] user_id={user_id} workflow={workflow}")
    return workflow


_RE_RES = re.compile(r'(?i)\b(2160|1440|1080|720|576|480|360|240)p?\b')
_RE_CODEC = re.compile(r'(?i)\b(x264|x265|h264|h265|hevc|avc|10bit|8bit|ddp?5\.1|dd5\.1|7\.1|2\.0)\b')
_RE_AUDIO_CH = re.compile(r'(?i)\b(5\.1|7\.1|2\.0)\b')
_RE_YEAR = re.compile(r'(?<!\d)(19\d{2}|20\d{2})(?!\d)')
_RE_EXT = re.compile(r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|zip|rar)$", flags=re.I)
_RE_URL = re.compile(r"(?i)https?://\S+|www\.\S+|@\w+|t\.me/\S+")
_RE_DELIMS = re.compile(r"[\._\-\+\[\]\(\)\{\}:;!?,/\\~|#*\"\'`]")
_RE_TECH_PATTERNS = [
    re.compile(r"\b(2160p|1440p|1080p|720p|576p|480p|360p|240p|4k|2k|uhd|fhd|hd|sd)\b", re.I),
    re.compile(r"\b(bluray|bdrip|brrip|web-dl|webdl|web-rip|webrip|hdrip|hdtv|dvdrip|dvd|vcd|vcdr|camrip|hdcam|web\s*dl|web\s*rip|hd\s*rip|bd\s*rip|br\s*rip|dvd\s*rip|cam\s*rip)\b", re.I),
    re.compile(r"\b(hevc|x264|x265|h264|h265|avc|10bit|8bit|hdr|hdr10|hdr10plus|hdr10\+|dv|dolby\s*vision|sdr)\b", re.I),
    re.compile(r"\b(aac|aac2\.0|aac\s*2\s*0|ac3|eac3|ddp|ddp5\.1|ddp\s*5\s*1|dd5\.1|dd\s*5\s*1|dts|dts-hd|dts\s*hd|truehd|atmos|mp3|flac|5\s*1|7\s*1|2\s*0)\b", re.I),
    re.compile(r"\b(esub|esubs|sub|subs|subtitles|english\s*subtitle|english\s*subtitles|multi\s*sub)\b", re.I),
    re.compile(r"\b(nf|amzn|dsnp|hotstar|zee5|sonyliv|aha|sunnxt|mx|voot|prime|hulu|max|apple|atvp|lionsgate)\b", re.I),
    re.compile(r"\b(proper|repack|unrated|directors\s*cut|extended|remastered|imax)\b", re.I),
    re.compile(r"\b(malayalam|tamil|telugu|hindi|kannada|english|bengali|marathi|punjabi|gujarati)\b", re.I),
    re.compile(r"\b(dual\s*audio|multi\s*audio|org\s*audio|clean\s*audio|line\s*audio|hq\s*audio|dual|multi|org|clean|hq|line)\b", re.I),
]
_RE_SERIES_TOKENS = re.compile(r"(?i)\b(?:s\d{1,2}[\s\.\-_]?e\d{1,4}|\d{1,2}x\d{1,4}|(?:season|series)\s*\d{1,2}|ep(?:isode)?\s*\d{1,4})\b")
_ROMAN_MAP = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10"}


def extract_release_year(filename: str, caption: str = None) -> str | None:
    """
    Extracts a 4-digit release year (1900-2099) from a filename or caption.
    Avoids mistaking resolutions (1080, 720, 2160, 480), codecs (x264, x265),
    or audio channel configurations (5.1, 7.1) for release years.
    """
    fn_clean = strip_file_prefix_markers(filename or "")
    cap_clean = strip_file_prefix_markers(caption or "")
    text = f"{fn_clean} {cap_clean}"
    if not text.strip():
        return None

    cleaned = _RE_RES.sub(' ', text)
    cleaned = _RE_CODEC.sub(' ', cleaned)
    cleaned = _RE_AUDIO_CH.sub(' ', cleaned)

    matches = _RE_YEAR.findall(cleaned)
    if matches:
        return matches[-1]
    return None


def normalize_title_for_matching(text: str) -> str:
    """
    Normalizes a movie or series title or filename for strict identity matching.
    Strips technical tokens, resolutions, codecs, sources, extensions, bracket tags, and years,
    while PRESERVING meaningful sequel/chapter/part/season numbers (e.g. '2', '3', 'ii', 'iii', 'chapter 2', 'part 2').
    """
    if not text:
        return ""
    
    t = str(text).strip()
    # 1. Remove file extensions
    t = _RE_EXT.sub("", t)
    # 2. Remove URLs, handles, invites
    t = _RE_URL.sub(" ", t)
    # 3. Remove bracketed noise like [430.34 MB], [mwkOTT], [TG], [VJ], @name
    t = re.sub(r"\[[^\]]*\]", " ", t)
    t = re.sub(r"\{[^\}]*\}", " ", t)
    t = re.sub(r"@\w+", " ", t)
    t = re.sub(r"(?i)\b\d+(?:\.\d+)?\s*(?:gb|mb|kb)\b", " ", t)

    # 4. Replace delimiters with spaces
    t = _RE_DELIMS.sub(" ", t)

    # 5. Remove technical patterns (resolutions, codecs, sources, audios, languages)
    for pat in _RE_TECH_PATTERNS:
        t = pat.sub(" ", t)

    # 6. Remove 4-digit years
    t = _RE_YEAR.sub(" ", t)

    words = t.lower().split()
    norm_words = [_ROMAN_MAP.get(w, w) for w in words]
    return " ".join(norm_words).strip()


TMDB_LANGUAGE_CODE_MAP = {
    "en": "English", "eng": "English", "english": "English",
    "ml": "Malayalam", "mal": "Malayalam", "malayalam": "Malayalam", "malayala": "Malayalam",
    "hi": "Hindi", "hin": "Hindi", "hindi": "Hindi",
    "ta": "Tamil", "tam": "Tamil", "tamil": "Tamil",
    "te": "Telugu", "tel": "Telugu", "telugu": "Telugu",
    "kn": "Kannada", "kan": "Kannada", "kannada": "Kannada",
    "bn": "Bengali", "ben": "Bengali", "bengali": "Bengali",
    "mr": "Marathi", "mar": "Marathi", "marathi": "Marathi",
    "pa": "Punjabi", "pun": "Punjabi", "punjabi": "Punjabi",
    "gu": "Gujarati", "guj": "Gujarati", "gujarati": "Gujarati",
    "ur": "Urdu", "urd": "Urdu", "urdu": "Urdu",
    "or": "Odia", "ori": "Odia", "oriya": "Odia", "odia": "Odia",
    "de": "German", "ger": "German", "german": "German",
    "ko": "Korean", "kor": "Korean", "korean": "Korean",
    "ja": "Japanese", "jap": "Japanese", "jpn": "Japanese", "japanese": "Japanese",
    "es": "Spanish", "spa": "Spanish", "spanish": "Spanish",
    "fr": "French", "fre": "French", "fra": "French", "french": "French",
    "ar": "Arabic", "ara": "Arabic", "arabic": "Arabic",
    "ru": "Russian", "rus": "Russian", "russian": "Russian",
    "zh": "Chinese", "chi": "Chinese", "zho": "Chinese", "chinese": "Chinese", "cn": "Chinese",
    "it": "Italian", "ita": "Italian", "italian": "Italian",
    "pt": "Portuguese", "por": "Portuguese", "portuguese": "Portuguese",
    "tr": "Turkish", "tur": "Turkish", "turkish": "Turkish",
    "th": "Thai", "thai": "Thai",
    "id": "Indonesian", "ind": "Indonesian", "indonesian": "Indonesian",
    "ms": "Malay", "may": "Malay", "msa": "Malay", "malay": "Malay",
    "vi": "Vietnamese", "vie": "Vietnamese", "vietnamese": "Vietnamese",
    "fa": "Persian", "fas": "Persian", "per": "Persian", "persian": "Persian",
    "pl": "Polish", "pol": "Polish", "polish": "Polish",
    "nl": "Dutch", "dut": "Dutch", "nld": "Dutch", "dutch": "Dutch",
    "sv": "Swedish", "swe": "Swedish", "swedish": "Swedish",
    "no": "Norwegian", "nor": "Norwegian", "norwegian": "Norwegian",
    "da": "Danish", "dan": "Danish", "danish": "Danish",
    "fi": "Finnish", "fin": "Finnish", "finnish": "Finnish",
    "he": "Hebrew", "heb": "Hebrew", "hebrew": "Hebrew",
    "el": "Greek", "gre": "Greek", "ell": "Greek", "greek": "Greek",
    "cs": "Czech", "cze": "Czech", "ces": "Czech", "czech": "Czech",
    "hu": "Hungarian", "hun": "Hungarian", "hungarian": "Hungarian",
    "ro": "Romanian", "rum": "Romanian", "ron": "Romanian", "romanian": "Romanian",
    "uk": "Ukrainian", "ukr": "Ukrainian", "ukrainian": "Ukrainian",
    "tl": "Tagalog", "tgl": "Tagalog", "tagalog": "Tagalog",
}

def normalize_language_name(lang_val: str | None) -> str | None:
    """
    Normalizes any language string or ISO code (e.g. 'en', 'ml', 'Korean', 'hi')
    into its standardized full English language name (e.g. 'English', 'Malayalam', 'Korean', 'Hindi').
    """
    if not lang_val:
        return None
    cleaned = str(lang_val).strip().lower()
    cleaned = re.sub(r"[^a-z0-9]", "", cleaned)
    if not cleaned:
        return None
    if cleaned in TMDB_LANGUAGE_CODE_MAP:
        return TMDB_LANGUAGE_CODE_MAP[cleaned]
    return str(lang_val).strip().title()


def extract_tmdb_posters_from_html(html_content: str, primary_poster: str = None) -> list[str]:
    """
    Extracts all unique, valid TMDB poster image URLs (w500) from TMDB HTML webpage.
    Preserves primary_poster as the first element if provided.
    """
    posters = []
    seen_filenames = set()

    if primary_poster and str(primary_poster).strip() and str(primary_poster).strip().upper() != "N/A":
        clean_p = str(primary_poster).strip()
        if clean_p.startswith("//"):
            clean_p = "https:" + clean_p
        posters.append(clean_p)
        m_fn = re.search(r'([a-zA-Z0-9_-]+\.(?:jpg|jpeg|png|webp))', clean_p, re.I)
        if m_fn:
            seen_filenames.add(m_fn.group(1).lower())

    if not html_content:
        return posters

    # Pattern 1: Fully qualified or protocol-relative TMDB image paths
    pattern1 = r'(?:https?:)?//(?:image|media)\.themoviedb\.org/t/p/[^"\'\s<>]+/([a-zA-Z0-9_-]+\.(?:jpg|jpeg|png|webp))'
    matches = list(re.findall(pattern1, html_content, re.IGNORECASE))
    
    # Pattern 2: Relative paths /t/p/...
    pattern2 = r'/t/p/(?:w\d+|original|w\d+_and_h\d+[^/]*)/([a-zA-Z0-9_-]+\.(?:jpg|jpeg|png|webp))'
    matches.extend(re.findall(pattern2, html_content, re.IGNORECASE))

    for img_fn in matches:
        fn_clean = img_fn.strip()
        fn_lower = fn_clean.lower()
        if any(skip in fn_lower for skip in ("avatar", "gravatar", "logo", "icon", "blank", "default", "backdrop")):
            continue
        if fn_lower in seen_filenames:
            continue
        seen_filenames.add(fn_lower)
        poster_url = f"https://image.themoviedb.org/t/p/w500/{fn_clean}"
        posters.append(poster_url)
        if len(posters) >= 12:
            break

    return posters


def get_random_filter_poster(filter_data: dict | None) -> str | None:
    """
    Randomly selects ONE valid poster from a Movie or Series filter document.
    Priority:
    1. If 'posters' array exists and contains non-empty valid poster entries, randomly pick one.
    2. Fallback to single 'poster' field if present and valid.
    3. Return None if no valid poster is available.
    """
    if not filter_data or not isinstance(filter_data, dict):
        try:
            from info import DEFAULT_POSTER
            return DEFAULT_POSTER
        except Exception:
            return "https://files.catbox.moe/zck4ym.jpg"

    posters = filter_data.get("posters")
    if isinstance(posters, list) and posters:
        valid_posters = []
        for p in posters:
            if isinstance(p, dict):
                p_val = str(p.get("file_id") or p.get("url") or "").strip()
            else:
                p_val = str(p).strip()
            if p_val and p_val.upper() != "N/A":
                valid_posters.append(p_val)
        if valid_posters:
            import random
            return random.choice(valid_posters)

    single_poster = str(filter_data.get("poster") or "").strip()
    if single_poster and single_poster.upper() != "N/A":
        return single_poster

    try:
        from info import DEFAULT_POSTER
        return DEFAULT_POSTER
    except Exception:
        return "https://files.catbox.moe/zck4ym.jpg"


def strip_file_prefix_markers(text: str) -> str:
    """
    Authoritative prefix stripper:
    Strips ALL leading prefix tags, channel names, usernames, urls, bracketed channel labels
    (e.g. [MM], (MM), {MM}, (SS), [MV], [PM], @channelid, [Channel], (Channel), (Malayalam Movies), t.me/channel, etc.)
    and leading standalone noise words (Links, PM, MV, SS, VJ, V, TG, MM, MS, HD, HQ, etc.)
    from the beginning of a filename, caption, or search string.
    
    Preserves:
    - The actual movie/series name
    - Standalone release years (1900-2099)
    - Season/Episode identifiers
    """
    if not text:
        return ""
    
    cleaned = str(text).strip()
    
    # 0. Separate concatenated year and quality/word (e.g. 2012720p -> 2012 720p, 2012BDRip -> 2012 BDRip)
    cleaned = re.sub(r"(?i)\b(19\d\d|20\d\d)(720p|1080p|480p|360p|2160p|4k|bdrip|hdrip|dvdrip|bluray|web[\s\-_]?dl|web[\s\-_]?rip|web|hevc|x264|x265|h264|h265|tamil|telugu|malayalam|hindi|english|kannada|dual|multi)", r"\1 \2", cleaned)
    
    url_pattern = re.compile(r"^(?:https?://\S+|www\.\S+|t\.me/\S+|telegram\.me/\S+)[\s\._\-\+:]*", re.IGNORECASE)
    user_pattern = re.compile(r"^(?:@[\w]+|@\[[^\]]+\]|@\([^\)]+\))[\s\._\-\+:]*", re.IGNORECASE)
    bracket_pattern = re.compile(r"^([\[\(\{【『「〔《〈])(.*?)([\]\)\}】』」〕》〉])[\s\._\-\+:]*", re.IGNORECASE)
    tag_pattern = re.compile(
        r"^(?:"
        r"links|linkz|link|pm|mv|ss|mm|ms|vj|tg|hd|hq|uhd|4k|fhd|v|"
        r"club|team|zone|hub|flix|media|world|rockers|tamilmv|movierulz|mallu|mallumovies|"
        r"kottaka|cinemakottaka|cinema|movies|movie|channel|telegram|download|join|files|"
        r"official|exclusive|original|special|film|series|dubbed|collection|"
        r"web|webdl|webrip|hdrip|dvdrip|brrip|bluray|hevc|x264|x265|d[\s\-_]*z"
        r")[\s\._\-\+:]+",
        re.IGNORECASE
    )
    symbol_pattern = re.compile(r"^[\s\._\-\+:~|•★⚡»>#=/\\;,]+", re.IGNORECASE)

    for _ in range(25):
        old_len = len(cleaned)
        
        # Strip leading decorative symbols/separators
        cleaned = symbol_pattern.sub("", cleaned).strip()

        # Check and strip URL
        m_url = url_pattern.match(cleaned)
        if m_url:
            cleaned = cleaned[m_url.end():].strip()
            continue

        # Check and strip @username / @channel
        m_usr = user_pattern.match(cleaned)
        if m_usr:
            cleaned = cleaned[m_usr.end():].strip()
            continue

        # Check and strip bracket prefix (e.g. [PM], (SS), [MV], [MM], [Channel], etc.)
        m_brk = bracket_pattern.match(cleaned)
        if m_brk:
            inner = m_brk.group(2).strip()
            is_pure_year = bool(re.match(r"^(?:19\d\d|20\d\d)$", inner))
            if not is_pure_year:
                cleaned = cleaned[m_brk.end():].strip()
                continue

        # Check and strip tag / noise word abbreviations (e.g. Links, PM, MV, SS, V, VJ, TG, etc.)
        m_tag = tag_pattern.match(cleaned)
        if m_tag:
            cleaned = cleaned[m_tag.end():].strip()
            continue

        if len(cleaned) == old_len:
            break

    cleaned = symbol_pattern.sub("", cleaned).strip()
    return cleaned


def get_filter_button_filename_text(file_name: str) -> str:
    """
    Returns a clean shortened display filename for normal movie/series filter buttons.
    Priority:
    1. If a valid standalone year (1900-2099) exists: show everything from the start up to and including the year.
    2. If NO year but a recognized quality marker exists: show everything before the quality marker.
    3. If NEITHER year nor quality: show everything before the file extension.
    """
    if not file_name:
        return ""
    
    raw = str(file_name).strip()
    
    # 1. Strip leading prefix markers (@username, (MM), [MM], (MS), [MS])
    raw = strip_file_prefix_markers(raw)
    
    # 2. Strip only the final actual file extension
    raw = re.sub(
        r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|3gp|mpeg|mpg|vob|ogv|divx|m2ts|m2v|f4v|srt|sub|zip|rar)$",
        "",
        raw,
        flags=re.IGNORECASE
    ).strip()
    
    if not raw:
        return str(file_name).strip()

    # Priority 1: Standalone year 1900-2099
    year_iter = list(re.finditer(r"(?<![0-9a-zA-Z])(19\d{2}|20\d{2})(?![0-9a-zA-Z])", raw))
    if year_iter:
        for ym in year_iter:
            y_start = ym.start()
            y_end = ym.end()
            # Avoid matching if followed by 'p' or 'i' (e.g. 1080p, 2160p)
            if y_end < len(raw) and raw[y_end].lower() in ('p', 'i', 'k'):
                continue
            # Avoid matching if preceded by 'x' (e.g. 1920x1080)
            if y_start > 0 and raw[y_start - 1].lower() == 'x':
                continue
            
            prefix_part = raw[:y_end]
            cleaned = re.sub(r'[\._]', ' ', prefix_part)
            cleaned = re.sub(r'\s+', ' ', cleaned).strip()
            cleaned = re.sub(r'[\-\:\+]+$', '', cleaned).strip()
            if cleaned:
                return cleaned

    # Priority 2: Recognized quality marker (when no year is present)
    qual_pattern = re.compile(
        r"(?i)(?:^|[\s\._\-\(\[\{])("
        r"2160p|4k|uhd|1440p|2k|1080p|1080i|fhd|720p|576p|576i|480p|480i|360p|240p|hd|"
        r"web[\s\._\-]?dl|web[\s\._\-]?rip|web[\s\._\-]?hd|bluray|bdrip|brrip|hdrip|hdtv|dvdrip|dvd|camrip|hdcam|cam|"
        r"hevc|x264|x265|h264|h265|avc|10bit|8bit"
        r")(?:[\s\._\-\)\]\}]|$)"
    )
    qm = qual_pattern.search(raw)
    if qm:
        prefix_part = raw[:qm.start(1)].strip()
        cleaned = re.sub(r'[\._]', ' ', prefix_part)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        cleaned = re.sub(r'[\-\:\+]+$', '', cleaned).strip()
        if cleaned:
            return cleaned

    # Priority 3: Neither year nor quality
    cleaned = re.sub(r'[\._]', ' ', raw)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    cleaned = re.sub(r'[\-\:\+]+$', '', cleaned).strip()
    return cleaned or raw


def get_series_filter_button_text(file_name: str, file_size=None) -> str:
    """
    Returns formatted button label for normal series filter file buttons:
    Format: (FILE SIZE) [SxxEyy] SERIES/EPISODE NAME
    Example: (300 MB) [S01E03] Killadi

    If SxxEyy cannot be detected, falls back to: [FILE SIZE] CLEAN_FILENAME
    """
    if not file_name:
        return ""

    raw = str(file_name).strip()
    # 1. Format size string
    if file_size is not None:
        if isinstance(file_size, (int, float)):
            sz_str = get_size(file_size)
        else:
            sz_str = str(file_size).strip()
    else:
        sz_str = ""

    # 2. Strip leading prefix markers (@username, (MM), [MM], (MS), [MS])
    clean_unprefixed = strip_file_prefix_markers(raw)

    # 3. Strip file extensions
    name_no_ext = re.sub(
        r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|3gp|mpeg|mpg|vob|ogv|divx|m2ts|m2v|f4v|srt|sub|zip|rar)$",
        "",
        clean_unprefixed,
        flags=re.IGNORECASE
    ).strip()

    # 4. Extract Season & Episode (SxxEyy)
    patterns = [
        re.compile(r"(?i)(?:^|[\s._\-\(\[\{])S(\d{1,2})\s*[\.\-_ ]?\s*E(\d{1,4})(?:[\s._\-\)\]\}]|$)"),
        re.compile(r"(?i)(?:^|[\s._\-\(\[\{])(\d{1,2})\s*x\s*(\d{1,4})(?:[\s._\-\)\]\}]|$)"),
        re.compile(r"(?i)(?:^|[\s._\-\(\[\{])(?:Season|S)\s*(\d{1,2})\s*[\.\-_ ]?\s*(?:Episode|Ep|E)\s*(\d{1,4})(?:[\s._\-\)\]\}]|$)"),
    ]

    m_se = None
    s_val = None
    ep_val = None
    for p in patterns:
        m = p.search(name_no_ext)
        if m:
            try:
                s_val = int(m.group(1))
                ep_val = int(m.group(2))
                m_se = m
                break
            except Exception:
                pass

    # Fallback if no valid SxxEyy found
    if not m_se or s_val is None or ep_val is None or s_val <= 0 or ep_val <= 0:
        short_fn = get_filter_button_filename_text(file_name)
        if sz_str:
            return f"[{sz_str}] {short_fn}"
        return short_fn

    s_tag = f"S{s_val:02d}E{ep_val:02d}"

    # 5. Extract series display name before SxxEyy
    cand_prefix = name_no_ext[:m_se.start()].strip(" ._+-")
    if cand_prefix:
        cleaned_title = get_filter_button_filename_text(cand_prefix)
    else:
        # If filename started with SxxEyy, check remaining part
        cand_suffix = name_no_ext[m_se.end():].strip(" ._+-")
        cleaned_title = get_filter_button_filename_text(cand_suffix)

    if not cleaned_title:
        cleaned_title = "Series"

    if sz_str:
        return f"({sz_str}) [{s_tag}] {cleaned_title}"
    return f"[{s_tag}] {cleaned_title}"


def normalize_series_identity_title(text: str) -> str:
    """
    Normalizes a series title for strict identity comparison.
    Lowercases, unifies unicode, expands ampersands to ' and ', replaces punctuation (. _ - [ ] etc.) with spaces,
    and collapses whitespace.
    DOES NOT strip meaningful words like 'The', 'Real', 'Love', 'Ishq', 'Starts', 'Today', etc.
    """
    if not text:
        return ""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(text))
    t = t.lower()
    t = re.sub(r"&", " and ", t)
    t = re.sub(r"[\._\-\+\[\]\(\)\{\}:;!?,/\\~|#*\"\'`]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def match_automatic_series_file(
    target_series_name: str,
    target_year: str | int = None,
    filename: str = "",
    caption: str = "",
    target_season: int = None,
    original_language: str = None,
    target_aliases: list = None
) -> dict:
    """
    Strict authoritative Automatic Series file matcher.
    Rule:
      Filename structure: {EXACT SERIES NAME} [YEAR] {SxxEyy} [YEAR] {METADATA}
      - ONLY the text BEFORE the SxxEyy boundary represents the candidate series name.
      - A standalone 4-digit release year (1900-2099) may appear EITHER BEFORE OR AFTER
        the SxxEyy marker and MUST NOT become part of the series name.
      - If a year is detected in filename and target_year is specified, they must match.
      - If no year in filename, exact normalized title + SxxEyy is accepted.
    """
    # Handle flexible positional argument calling: match_automatic_series_file(target, filename, ...)
    if isinstance(target_year, str) and (
        any(target_year.lower().endswith(ext) for ext in [".mkv", ".mp4", ".avi", ".mov", ".webm", ".ts", ".flv", ".m4v", ".3gp"])
        or (not filename and ("." in target_year or " " in target_year or "s0" in target_year.lower()))
    ):
        filename = target_year
        target_year = None

    if not filename:
        return {"matched": False, "status": "invalid", "reason": "empty_filename"}

    from utils import is_video_file, is_subtitle_file
    if not is_video_file(filename) or is_subtitle_file(filename):
        return {"matched": False, "status": "invalid", "reason": "not_a_video_file"}

    raw_name = str(filename).strip()
    # Strip file extensions
    name_no_ext = re.sub(
        r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|3gp|mpeg|mpg|vob|ogv|divx|m2ts|m2v|f4v)$",
        "",
        raw_name,
        flags=re.IGNORECASE
    ).strip()

    # Strip recognized leading prefix markers (@username, (MM), [MM], (MS), [MS], etc.)
    unprefixed_name = strip_file_prefix_markers(name_no_ext)

    # Remove remaining standalone usernames / URL links
    cleaned_name = ' '.join(
        filter(
            lambda x: not x.startswith('@') and not x.startswith('http://') and not x.startswith('https://') and not x.startswith('www.') and not x.startswith('t.me/'),
            unprefixed_name.split()
        )
    )

    # Search for Season/Episode marker boundary
    # Pattern 1: Standard S01E01 / S1E1 / S01.E01 / S01-E01 / S01_E01 / S01 E01 / S1 E1
    m1 = re.search(r"(?i)(?:^|[\s._\-\(\[\{])S(\d{1,3})\s*[\.\-_ ]?\s*E(\d{1,4})(?:[\s._\-\)\]\}]|$)", cleaned_name)
    # Pattern 2: Cross notation 01x01 / 1x01
    m2 = re.search(r"(?i)(?:^|[\s._\-\(\[\{])(\d{1,3})\s*x\s*(\d{1,4})(?:[\s._\-\)\]\}]|$)", cleaned_name)
    # Pattern 3: Season 1 Episode 1 / Season 01 Ep 01 / Season 1 - 01
    m3 = re.search(r"(?i)(?:^|[\s._\-\(\[\{])(?:Season|S)\s*(\d{1,3})\s*[\.\-_ ]?\s*(?:Episode|Ep|E)\s*(\d{1,4})(?:[\s._\-\)\]\}]|$)", cleaned_name)
    # Pattern 4: Separate Season ... Episode
    m4 = re.search(r"(?i)(?:^|[\s._\-\(\[\{])(?:Season|S)\s*(\d{1,3})\b.*?\b(?:Episode|Ep|E)\s*(\d{1,4})(?:[\s._\-\)\]\}]|$)", cleaned_name)
    # Pattern 5: Standalone Episode: Ep 01 / Episode 01 / E01
    m5 = re.search(r"(?i)(?:^|[\s._\-\(\[\{])(?:Episode|Ep|E)\s*(\d{1,4})(?:[\s._\-\)\]\}]|$)", cleaned_name)
    # Pattern 6: Full Season / Season Pack: S01 / Season 1 / S1
    m6 = re.search(r"(?i)(?:^|[\s._\-\(\[\{])(?:Season|S)\s*(\d{1,3})(?:[\s._\-\)\]\}]|$)", cleaned_name)

    boundary_start = -1
    boundary_end = -1
    season_val = 1
    episode_val = None

    if m1:
        boundary_start = m1.start()
        boundary_end = m1.end()
        season_val = int(m1.group(1))
        episode_val = int(m1.group(2))
    elif m2:
        boundary_start = m2.start()
        boundary_end = m2.end()
        season_val = int(m2.group(1))
        episode_val = int(m2.group(2))
    elif m3:
        boundary_start = m3.start()
        boundary_end = m3.end()
        season_val = int(m3.group(1))
        episode_val = int(m3.group(2))
    elif m4:
        boundary_start = m4.start()
        boundary_end = m4.end()
        season_val = int(m4.group(1))
        episode_val = int(m4.group(2))
    elif m5:
        boundary_start = m5.start()
        boundary_end = m5.end()
        season_val = target_season if target_season is not None else 1
        episode_val = int(m5.group(1))
    elif m6:
        boundary_start = m6.start()
        boundary_end = m6.end()
        season_val = int(m6.group(1))
        episode_val = 0

    if episode_val is None or episode_val < 0 or boundary_start < 0:
        return {
            "matched": False,
            "status": "invalid",
            "series": target_series_name,
            "reason": "missing_season_or_episode"
        }

    # Extract text strictly BEFORE SxxEyy marker
    candidate_raw = cleaned_name[:boundary_start].strip()
    remaining_text = cleaned_name[boundary_end:].strip()

    # Standalone 4-digit year detector (1900-2099)
    YEAR_REGEX = re.compile(r"(?i)(?<![0-9a-zA-Z])(19\d{2}|20\d{2})(?![0-9a-zA-Z])")

    detected_year = None
    candidate_series_name = candidate_raw

    # Check if a standalone year is present before the SxxEyy marker
    cand_year_matches = list(YEAR_REGEX.finditer(candidate_raw))
    norm_target = normalize_series_identity_title(target_series_name)

    valid_targets = {norm_target}
    if target_aliases and isinstance(target_aliases, (list, set, tuple)):
        for a in target_aliases:
            na = normalize_series_identity_title(a)
            if na:
                valid_targets.add(na)

    # Support interchangeable 'and' variants (e.g. "fast and furious" <-> "fast furious")
    extra_variants = set()
    for vt in valid_targets:
        if " and " in f" {vt} ":
            no_and = re.sub(r"\s+", " ", re.sub(r"\band\b", " ", vt)).strip()
            if no_and:
                extra_variants.add(no_and)
    valid_targets.update(extra_variants)

    # Check if stripping year from candidate_raw matches target title
    title_matched = False
    if cand_year_matches:
        # Check from last found year match before marker
        for ym in reversed(cand_year_matches):
            y_val = int(ym.group(1))
            cand_without_year = (candidate_raw[:ym.start()] + " " + candidate_raw[ym.end():]).strip()
            norm_without_year = normalize_series_identity_title(cand_without_year)
            if norm_without_year in valid_targets:
                candidate_series_name = cand_without_year
                detected_year = y_val
                title_matched = True
                break

    if not title_matched:
        # Check direct candidate_raw without year stripping
        norm_candidate = normalize_series_identity_title(candidate_raw)
        if norm_candidate in valid_targets:
            candidate_series_name = candidate_raw
            title_matched = True
        else:
            for vt in valid_targets:
                if norm_candidate.endswith(" " + vt) or norm_candidate.endswith(vt):
                    prefix_part = norm_candidate[:-len(vt)].strip()
                    if len(prefix_part.split()) <= 2:
                        candidate_series_name = target_series_name
                        title_matched = True
                        break

    # If year wasn't found before SxxEyy marker, check remaining_text / filename
    if detected_year is None:
        rem_year_matches = list(YEAR_REGEX.finditer(remaining_text))
        if rem_year_matches:
            detected_year = int(rem_year_matches[0].group(1))

    # Parse target year requirement if provided
    req_year = None
    if target_year and str(target_year).strip() not in ["N/A", "None", "0", ""]:
        try:
            req_year = int(str(target_year).strip())
        except (ValueError, TypeError):
            req_year = None

    if not title_matched or not normalize_series_identity_title(candidate_series_name):
        reason = f"series_name_mismatch: '{candidate_raw}' != '{target_series_name}'"
        logger.debug(
            f"[AUTO SERIES MATCH REJECT] "
            f"target_series={target_series_name!r} "
            f"candidate_series={candidate_series_name!r} "
            f"target_year={req_year!r} "
            f"detected_year={detected_year!r} "
            f"season={season_val!r} "
            f"episode={episode_val!r} "
            f"filename={filename!r} "
            f"reason={reason}"
        )
        return {
            "matched": False,
            "status": "invalid",
            "series": target_series_name,
            "series_name": candidate_series_name,
            "year": detected_year,
            "season": season_val,
            "episode": episode_val,
            "reason": reason
        }

    # Year validation if both target_year and detected_year exist
    # TV series release subsequent seasons in later years; do not reject future seasons of the same series
    if req_year is not None and detected_year is not None:
        is_year_mismatch = False
        if season_val == 1 and abs(detected_year - req_year) > 2:
            is_year_mismatch = True
        elif season_val > 1 and detected_year < req_year - 1:
            is_year_mismatch = True

        if is_year_mismatch:
            reason = f"year_mismatch: file year {detected_year} != target year {req_year}"
            logger.debug(
                f"[AUTO SERIES MATCH REJECT] "
                f"target_series={target_series_name!r} "
                f"candidate_series={candidate_series_name!r} "
                f"target_year={req_year!r} "
                f"detected_year={detected_year!r} "
                f"season={season_val!r} "
                f"episode={episode_val!r} "
                f"filename={filename!r} "
                f"reason={reason}"
            )
            return {
                "matched": False,
                "status": "invalid",
                "series": target_series_name,
                "series_name": candidate_series_name,
                "year": detected_year,
                "season": season_val,
                "episode": episode_val,
                "reason": reason
            }

    # Target season filter check if specified
    if target_season is not None and int(season_val) != int(target_season):
        reason = f"season_{season_val}_not_target_{target_season}"
        logger.debug(
            f"[AUTO SERIES MATCH REJECT] "
            f"target_series={target_series_name!r} "
            f"candidate_series={candidate_series_name!r} "
            f"target_year={req_year!r} "
            f"detected_year={detected_year!r} "
            f"season={season_val!r} "
            f"episode={episode_val!r} "
            f"filename={filename!r} "
            f"reason={reason}"
        )
        return {
            "matched": False,
            "status": "other_season",
            "series": target_series_name,
            "series_name": candidate_series_name,
            "year": detected_year,
            "season": season_val,
            "episode": episode_val,
            "remaining_text": remaining_text,
            "reason": reason
        }

    # Metadata extraction strictly from remaining_text / filename
    from utils import extract_quality_from_filename, normalize_language_name
    from plugins.pm_filter import resolve_file_language

    detected_quality = extract_quality_from_filename(remaining_text or raw_name)
    norm_orig = normalize_language_name(original_language) if original_language else None
    detected_lang = resolve_file_language(
        remaining_text or raw_name,
        caption=caption,
        metadata={"original_language": norm_orig or original_language},
        default_fallback=norm_orig or "English"
    )

    return {
        "matched": True,
        "status": "matched",
        "series": target_series_name,
        "series_name": candidate_series_name,
        "year": detected_year,
        "season": season_val,
        "episode": episode_val,
        "quality": detected_quality,
        "language": detected_lang,
        "remaining_text": remaining_text,
        "reason": "exact_identity_match"
    }


def extract_quality_from_filename(filename: str) -> str:
    """Extract resolution / quality tag from media filename."""
    if not filename:
        return "Unknown"
    from plugins.series import extract_quality_from_filename as _eq
    try:
        return _eq(filename)
    except Exception:
        m = re.search(r"(?i)\b(2160p|4k|1440p|2k|1080p|720p|480p|360p|240p|hdrip|bluray|web-dl|webdl|webrip|dvdrip|hevc)\b", filename)
        return m.group(1).upper() if m else "Unknown"


VIDEO_EXTENSIONS = (
    ".mkv", ".mp4", ".avi", ".mov", ".webm", ".flv", ".wmv",
    ".m4v", ".ts", ".3gp", ".mpeg", ".mpg", ".vob", ".ogv",
    ".divx", ".m2ts", ".m2v", ".f4v"
)
SUBTITLE_EXTENSIONS = (
    ".srt", ".vtt", ".sub", ".ass", ".ssa", ".idx", ".sup", ".smi"
)
RAW_VIDEO_EXTS = {ext.lstrip(".") for ext in VIDEO_EXTENSIONS}
RAW_SUBTITLE_EXTS = {ext.lstrip(".") for ext in SUBTITLE_EXTENSIONS}
NON_VIDEO_EXTS = {
    "mp3", "flac", "wav", "m4a", "aac", "ogg", "wma", "opus",
    "pdf", "apk", "zip", "rar", "7z", "tar", "gz", "iso",
    "txt", "docx", "doc", "epub", "srt", "vtt", "sub", "ass", "ssa", "idx", "sup", "smi",
    "jpg", "jpeg", "png", "webp", "gif", "exe"
}

def is_subtitle_file(file_obj_or_name) -> bool:
    """Returns True if the given file object or name is a subtitle file."""
    if not file_obj_or_name:
        return False
    if hasattr(file_obj_or_name, "document"):
        doc = getattr(file_obj_or_name, "document", None)
        if doc:
            mime = str(getattr(doc, "mime_type", "")).lower()
            if mime == "application/x-subrip" or "subtitle" in mime:
                return True
            fname = str(getattr(doc, "file_name", "") or getattr(file_obj_or_name, "caption", "") or "")
        else:
            fname = str(getattr(file_obj_or_name, "caption", "") or "")
    elif isinstance(file_obj_or_name, dict):
        mime = str(file_obj_or_name.get("mime_type", "")).lower()
        if mime == "application/x-subrip" or "subtitle" in mime:
            return True
        fname = file_obj_or_name.get("file_name", "") or file_obj_or_name.get("caption", "") or ""
    else:
        fname = str(file_obj_or_name)

    fname_lower = fname.strip().lower()
    if not fname_lower:
        return False
    if any(fname_lower.endswith(ext) for ext in SUBTITLE_EXTENSIONS):
        return True
    tokens = fname_lower.replace(".", " ").split()
    if tokens and tokens[-1] in RAW_SUBTITLE_EXTS:
        return True
    return False

def is_video_file(file_obj_or_name) -> bool:
    """Returns True if the file is a recognized video file (.mkv, .mp4, .avi, etc. or video object/mime/name)."""
    if not file_obj_or_name:
        return False
    if is_subtitle_file(file_obj_or_name):
        return False
    if hasattr(file_obj_or_name, "video") and getattr(file_obj_or_name, "video", None):
        return True
    if hasattr(file_obj_or_name, "document"):
        doc = getattr(file_obj_or_name, "document", None)
        if doc:
            mime = str(getattr(doc, "mime_type", "")).lower()
            if mime.startswith("video/"):
                return True
            fname = str(getattr(doc, "file_name", "") or getattr(file_obj_or_name, "caption", "") or "")
        else:
            fname = str(getattr(file_obj_or_name, "caption", "") or "")
    elif isinstance(file_obj_or_name, dict):
        mime = str(file_obj_or_name.get("mime_type", "")).lower()
        ftype = str(file_obj_or_name.get("file_type", "")).lower()
        if ftype == "video" or mime.startswith("video/"):
            return True
        fname = file_obj_or_name.get("file_name", "") or file_obj_or_name.get("caption", "") or ""
    else:
        fname = str(file_obj_or_name)

    fname_lower = fname.strip().lower()
    if not fname_lower:
        return False

    # Check extension with dot (e.g. .mkv, .mp4)
    if any(fname_lower.endswith(ext) for ext in VIDEO_EXTENSIONS):
        return True

    # Check space-separated tokens or cleaned extensions (e.g. "Interstellar 2014 1080p mkv")
    tokens = fname_lower.replace(".", " ").split()
    if tokens:
        if tokens[-1] in RAW_VIDEO_EXTS:
            return True
        if tokens[-1] in NON_VIDEO_EXTS:
            return False

    # If the file has video tags / resolution indicators and is not non-video
    if re.search(r"(?i)\b(s\d{1,2}[\s\.\-_]?e\d{1,4}|\d{1,2}x\d{1,4}|ep\d+|2160p|4k|1440p|2k|1080p|720p|480p|360p|240p|bluray|web-dl|webdl|webrip|dvdrip|hevc|x264|x265|h264|h265)\b", fname_lower):
        return True

    # Fallback: Check if any token is a known video extension
    if any(tok in RAW_VIDEO_EXTS for tok in tokens):
        return True

    return True


def normalize_movie_identity_title(text: str) -> str:
    """
    Normalizes a movie title for strict identity comparison.
    Lowercases, unifies unicode, replaces punctuation (. _ - [ ] etc.) with spaces,
    and collapses whitespace.
    DOES NOT strip meaningful words like 'The', 'Real', 'Love', 'Ishq', 'Starts', 'Today', etc.
    """
    return normalize_series_identity_title(text)


def match_automatic_movie_file(
    target_movie_name: str,
    target_year: str | int = None,
    filename: str = "",
    caption: str = "",
    original_language: str = None,
    target_aliases: list = None,
    imdb_id: str = None,
    tmdb_id: str = None
) -> dict:
    """
    Strict authoritative Automatic Movie file matcher.
    Rule:
      Filename structure is strictly: {EXACT MOVIE NAME} {YEAR} {OTHER FILE DETAILS}
      ONLY the text BEFORE the 4-digit release year represents candidate movie name.
      Everything AFTER the year is file metadata (quality, language, etc.)
      and MUST NOT be included in movie-name comparison.
      
      Matches iff:
        normalized_candidate_title == normalized_target_title (or exact alias)
        AND
        candidate_year == target_year (if target_year is provided)
    """
    if not filename:
        return {"matched": False, "status": "invalid", "reason": "empty_filename"}

    from utils import is_video_file, is_subtitle_file
    if not is_video_file(filename) or is_subtitle_file(filename):
        return {"matched": False, "status": "invalid", "reason": "not_a_video_file"}

    raw_name = str(filename).strip()
    cap_text = str(caption or "").strip()
    combined_text = f"{raw_name} {cap_text}"

    # 1. Exact IMDb ID match if present in file or caption
    if imdb_id and str(imdb_id).startswith("tt"):
        file_imdb = re.search(r"\b(tt\d{7,10})\b", combined_text, re.I)
        if file_imdb and file_imdb.group(1).lower() != imdb_id.lower():
            return {"matched": False, "status": "invalid", "reason": "imdb_id_mismatch"}

    # 2. Reject series files
    token_text = " " + re.sub(r"[\._\-\+\[\]\(\)\{\}]", " ", raw_name) + " "
    if re.search(r"(?i)\b(?:s\d{1,2}[\s\.\-_]?e\d{1,4}|\d{1,2}x\d{1,4}|(?:season|series)\s*\d{1,2}|ep(?:isode)?\s*\d{1,4})\b", token_text):
        return {"matched": False, "status": "invalid", "reason": "is_series"}

    # 3. Strip file extension
    name_no_ext = re.sub(
        r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|3gp|mpeg|mpg|vob|ogv|divx|m2ts|m2v|f4v)$",
        "",
        raw_name,
        flags=re.IGNORECASE
    ).strip()

    # 3.5 Strip recognized leading prefix markers (@username, (MM), [MM], (MS), [MS], etc.)
    unprefixed_name = strip_file_prefix_markers(name_no_ext)

    # 4. Clean remaining usernames / URLs
    cleaned_name = ' '.join(
        filter(
            lambda x: not x.startswith('@') and not x.startswith('http://') and not x.startswith('https://') and not x.startswith('www.') and not x.startswith('t.me/'),
            unprefixed_name.split()
        )
    )

    # 5. Parse target requirements
    norm_target = normalize_movie_identity_title(target_movie_name)
    if not norm_target:
        return {"matched": False, "status": "invalid", "reason": "empty_target_title"}

    valid_targets = {norm_target}
    if target_aliases and isinstance(target_aliases, (list, set, tuple)):
        for a in target_aliases:
            na = normalize_movie_identity_title(a)
            if na:
                valid_targets.add(na)

    # Support interchangeable 'and' variants (e.g. "fast and furious" <-> "fast furious")
    extra_variants = set()
    for vt in valid_targets:
        if " and " in f" {vt} ":
            no_and = re.sub(r"\s+", " ", re.sub(r"\band\b", " ", vt)).strip()
            if no_and:
                extra_variants.add(no_and)
    valid_targets.update(extra_variants)

    req_year = None
    if target_year and str(target_year).strip() not in ["N/A", "None", "0", ""]:
        try:
            req_year = int(str(target_year).strip())
        except (ValueError, TypeError):
            req_year = None

    # 6. Locate standalone 4-digit years (1900-2099) using zero-width lookaround
    year_iter = list(re.finditer(r"(?i)(?<![0-9a-zA-Z])(19\d{2}|20\d{2})(?![0-9a-zA-Z])", cleaned_name))
    if not year_iter and cap_text:
        year_iter = list(re.finditer(r"(?i)(?<![0-9a-zA-Z])(19\d{2}|20\d{2})(?![0-9a-zA-Z])", cap_text))
    if not year_iter:
        norm_file_title = normalize_title_for_matching(cleaned_name)
        title_matches = (norm_file_title in valid_targets or norm_file_title == norm_target)
        if not title_matches:
            for vt in valid_targets:
                if norm_file_title == vt or norm_file_title.endswith(" " + vt) or norm_file_title.endswith(vt):
                    prefix_part = norm_file_title[:-len(vt)].strip()
                    if len(prefix_part.split()) <= 2:
                        title_matches = True
                        break
        if title_matches:
            from utils import extract_quality_from_filename
            from plugins.pm_filter import detect_file_languages
            f_qual = extract_quality_from_filename(filename)
            f_langs = detect_file_languages(filename, caption, default=None)
            res_lang = f_langs[0] if f_langs else (original_language or "Malayalam")
            res_qual = f_qual if (f_qual and f_qual != "Unknown") else "720p"
            return {
                "matched": True,
                "status": "valid",
                "movie_name": target_movie_name,
                "year": req_year or "N/A",
                "quality": res_qual,
                "language": res_lang,
                "languages": f_langs or ([original_language] if original_language else ["Malayalam"])
            }
        return {"matched": False, "status": "invalid", "reason": "year_not_found_in_filename"}

    # Find the matching year boundary
    matched_candidate = None
    first_candidate = None

    for m in year_iter:
        year_start = m.start()
        year_end = m.end()
        digits_str = m.group(1)

        cand_raw = cleaned_name[:year_start].strip()
        rem_text = cleaned_name[year_end:].strip()
        c_year = int(digits_str)

        norm_cand = normalize_movie_identity_title(cand_raw)

        info = {
            "candidate_raw": cand_raw,
            "norm_candidate": norm_cand,
            "candidate_year": c_year,
            "remaining_text": rem_text,
        }

        if first_candidate is None:
            first_candidate = info

        # Check title match & year match
        title_matches = (norm_cand in valid_targets)
        if not title_matches:
            for vt in valid_targets:
                if norm_cand.endswith(" " + vt) or norm_cand.endswith(vt):
                    prefix_part = norm_cand[:-len(vt)].strip()
                    if len(prefix_part.split()) <= 2:
                        title_matches = True
                        break

        year_matches = (req_year is None or c_year == req_year)

        if title_matches and year_matches:
            matched_candidate = info
            break

    if not matched_candidate:
        eval_cand = first_candidate or {}
        c_raw = eval_cand.get("candidate_raw", "")
        n_cand = eval_cand.get("norm_candidate", "")
        c_yr = eval_cand.get("candidate_year")

        if n_cand not in valid_targets:
            reason = f"movie_name_mismatch: '{c_raw}' != '{target_movie_name}'"
        elif req_year is not None and c_yr != req_year:
            reason = f"year_mismatch: file year {c_yr} != target year {req_year}"
        else:
            reason = "movie_identity_mismatch"

        return {
            "matched": False,
            "status": "invalid",
            "movie_name": c_raw,
            "year": c_yr,
            "reason": reason
        }

    # 7. Metadata extraction from remaining_text / filename
    from utils import extract_quality_from_filename, normalize_language_name
    from plugins.pm_filter import resolve_file_language, detect_file_languages

    rem_text = matched_candidate["remaining_text"]
    c_year = matched_candidate["candidate_year"]
    cand_raw = matched_candidate["candidate_raw"]

    detected_quality = extract_quality_from_filename(rem_text or raw_name)
    norm_orig = normalize_language_name(original_language) if original_language else None

    detected_lang = resolve_file_language(
        rem_text or raw_name,
        caption=caption,
        metadata={"original_language": norm_orig or original_language},
        default_fallback=norm_orig or "English"
    )
    detected_langs = detect_file_languages(rem_text or raw_name, caption=caption, default=None)
    if not detected_langs and norm_orig:
        detected_langs = [norm_orig]
        if not detected_lang:
            detected_lang = norm_orig

    if not detected_lang:
        detected_lang = norm_orig or "English"

    return {
        "matched": True,
        "status": "matched",
        "movie_name": target_movie_name,
        "title": target_movie_name,
        "candidate_movie_name": cand_raw,
        "year": c_year,
        "quality": detected_quality,
        "language": detected_lang,
        "languages": detected_langs or [detected_lang],
        "remaining_text": rem_text,
        "reason": "exact_identity_match"
    }


def match_movie_identity(file_doc: dict, requested_title: str, requested_year: str | int = None, imdb_id: str = None, tmdb_id: str = None, known_conflicts: set = None, target_aliases: list = None, original_language: str = None) -> tuple[bool, str]:
    """
    Strict identity matcher for Auto Movie Add / Super Movie Filter synchronization.
    Enforces BOTH Title and Release Year matching to prevent cross-contamination across sequels/different years.
    Returns: (is_match: bool, reason: str)
    """
    if isinstance(file_doc, str):
        file_name = file_doc
        caption = ""
    elif isinstance(file_doc, dict):
        file_name = file_doc.get("file_name", "") or ""
        caption = file_doc.get("caption", "") or ""
    else:
        return False, "INVALID_FILE_DOC"

    res = match_automatic_movie_file(
        target_movie_name=requested_title,
        target_year=requested_year,
        filename=file_name,
        caption=caption,
        imdb_id=imdb_id,
        tmdb_id=tmdb_id,
        original_language=original_language,
        target_aliases=target_aliases
    )

    if res.get("matched"):
        return True, "EXACT_TITLE_AND_YEAR_MATCH"
    else:
        reason = res.get("reason", "MISMATCH")
        if "year_mismatch" in reason.lower():
            return False, "YEAR_MISMATCH"
        elif "year_not_found" in reason.lower():
            return False, "YEAR_NOT_FOUND_IN_FILENAME"
        elif "is_series" in reason.lower():
            return False, "IS_SERIES"
        elif "empty_filename" in reason.lower() or "not_a_video" in reason.lower():
            return False, "IS_SUBTITLE_OR_NON_VIDEO"
        else:
            return False, "TITLE_MISMATCH"


async def pub_is_subscribed(bot, query, channel):
    btn = []
    for id in channel:
        chat = await bot.get_chat(int(id))
        try:
            await bot.get_chat_member(id, query.from_user.id)
        except UserNotParticipant:
            btn.append(
                [InlineKeyboardButton(f'Join {chat.title}', url=chat.invite_link)]
            )
        except Exception as e:
            pass
    return btn

async def get_fsub_invite_link(bot, auth_channel, creates_join_request=True) -> str | None:
    """
    Generates an invite link for force subscribe channel.
    Attempts join-request invite link first if creates_join_request=True,
    falling back to standard invite link or chat invite link.
    """
    if not auth_channel:
        return None
    try:
        ch_id = int(auth_channel) if str(auth_channel).lstrip("-").isdigit() else auth_channel
        active_bot = bot
        if creates_join_request:
            try:
                link_obj = await active_bot.create_chat_invite_link(ch_id, creates_join_request=True)
                if link_obj and hasattr(link_obj, "invite_link") and link_obj.invite_link:
                    return link_obj.invite_link
                if isinstance(link_obj, str) and link_obj.startswith("http"):
                    return link_obj
            except Exception as e:
                logger.warning(f"[FSUB LINK] creates_join_request failed on bot: {e}")
                if hasattr(temp, "BOT") and temp.BOT and temp.BOT != active_bot:
                    try:
                        link_obj = await temp.BOT.create_chat_invite_link(ch_id, creates_join_request=True)
                        if link_obj and hasattr(link_obj, "invite_link") and link_obj.invite_link:
                            return link_obj.invite_link
                    except Exception:
                        pass
        try:
            link_obj = await active_bot.create_chat_invite_link(ch_id)
            if link_obj and hasattr(link_obj, "invite_link") and link_obj.invite_link:
                return link_obj.invite_link
            if isinstance(link_obj, str) and link_obj.startswith("http"):
                return link_obj
        except Exception as e:
            logger.warning(f"[FSUB LINK] standard create_chat_invite_link failed: {e}")
            if hasattr(temp, "BOT") and temp.BOT and temp.BOT != active_bot:
                try:
                    link_obj = await temp.BOT.create_chat_invite_link(ch_id)
                    if link_obj and hasattr(link_obj, "invite_link") and link_obj.invite_link:
                        return link_obj.invite_link
                except Exception:
                    pass
        try:
            chat = await active_bot.get_chat(ch_id)
            if getattr(chat, "invite_link", None):
                return chat.invite_link
            if getattr(chat, "username", None):
                return f"https://t.me/{chat.username}"
        except Exception as e:
            logger.error(f"[FSUB LINK] get_chat failed: {e}")
    except Exception as ex:
        logger.error(f"[FSUB LINK ERROR] {ex}")
    return None

async def is_subscribed(bot, query):
    if not AUTH_CHANNEL:
        return True

    if isinstance(query, int):
        user_id = query
    elif isinstance(query, str) and query.lstrip("-").isdigit():
        user_id = int(query)
    elif hasattr(query, "from_user") and query.from_user:
        user_id = query.from_user.id
    elif hasattr(query, "chat") and query.chat:
        user_id = query.chat.id
    else:
        user_id = getattr(query, "id", None)

    if not user_id:
        return False

    if user_id in ADMINS:
        return True

    try:
        user = await join_db().get_user(user_id)
        if user and int(user.get("user_id", 0)) == int(user_id):
            return True
    except Exception as e:
        logger.warning(f"[IS_SUBSCRIBED] join_db lookup error: {e}")

    try:
        auth_ch = int(AUTH_CHANNEL) if str(AUTH_CHANNEL).lstrip("-").isdigit() else AUTH_CHANNEL
        user_data = None
        try:
            user_data = await bot.get_chat_member(auth_ch, user_id)
        except Exception as be:
            if hasattr(temp, "BOT") and temp.BOT and temp.BOT != bot:
                try:
                    user_data = await temp.BOT.get_chat_member(auth_ch, user_id)
                except Exception:
                    raise be
            else:
                raise be
        if user_data:
            st = user_data.status
            if st in [enums.ChatMemberStatus.MEMBER, enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER, enums.ChatMemberStatus.RESTRICTED]:
                try:
                    u_obj = getattr(user_data, "user", None)
                    fn = getattr(u_obj, "first_name", "") if u_obj else ""
                    un = getattr(u_obj, "username", "") if u_obj else ""
                    await join_db().add_user(user_id=user_id, first_name=fn, username=un, date=datetime.now())
                except Exception:
                    pass
                return True
    except UserNotParticipant:
        pass
    except Exception as e:
        logger.warning(f"[IS_SUBSCRIBED] get_chat_member exception: {e}")
    return False

def _fetch_url_sync(url):
    import ssl
    import urllib.request
    import urllib.error
    crawlers = [
        "Googlebot/2.1 (+http://www.google.com/bot.html)",
        "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
        "Twitterbot/1.0",
        "TelegramBot (like TwitterBot)",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    ]
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for ua in crawlers:
        headers = {
            'User-Agent': ua,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'close',
        }
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, context=ctx, timeout=12) as resp:
                if resp.status == 200:
                    return resp.read().decode('utf-8', errors='ignore')
        except Exception:
            continue
    return None

async def get_public_tmdb_poster(query, bulk=False, id=False, file=None):
    """
    Fetches public TMDB movie/series metadata without any API key.
    Extracts poster (w500), title, year, rating, genres, and overview.
    """
    try:
        query_str = str(query).strip()
        year = None

        y_match = re.search(r'\b(19\d\d|20\d\d)\b', query_str)
        if y_match:
            year = y_match.group(1)
            clean_title = (query_str.replace(year, "")).strip()
        elif file is not None:
            fy_match = re.search(r'\b(19\d\d|20\d\d)\b', str(file))
            if fy_match:
                year = fy_match.group(1)
            clean_title = query_str
        else:
            clean_title = query_str

        clean_title = re.sub(r'[\._\-]', ' ', clean_title).strip()
        if not clean_title:
            return None

        import urllib.parse
        import html as _html
        url = f"https://www.themoviedb.org/search?query={urllib.parse.quote(clean_title)}"

        html_text = await asyncio.to_thread(_fetch_url_sync, url)
        candidates = []
        if html_text:
            cards = re.findall(r'<div[^>]+class="[^"]*(?:comp:media-card|card v4)[^"]*"[^>]*>(.*?)(?=<div[^>]+class="[^"]*(?:comp:media-card|card v4)[^"]*"|<div class="pagination"|<footer>|$)', html_text, re.DOTALL)
            for card in cards:
                title_match = re.search(r'<h2[^>]*>(?:<span[^>]*>)?([^<]+)', card)
                title = _html.unescape(title_match.group(1).strip()) if title_match else None

                href_match = re.search(r'href="(/[^"]+)"', card)
                rel_url = href_match.group(1) if href_match else ""

                kind = "movie"
                if "/tv/" in rel_url or 'data-media-type="tv"' in card:
                    kind = "tv series"
                elif "/movie/" in rel_url or 'data-media-type="movie"' in card:
                    kind = "movie"

                date_match = re.search(r'<span class="release_date[^"]*">([^<]+)</span>', card)
                release_date = date_match.group(1).strip() if date_match else None
                card_year = None
                if release_date:
                    cy_match = re.search(r'\b(19\d\d|20\d\d)\b', release_date)
                    if cy_match:
                        card_year = cy_match.group(1)

                poster_match = re.search(r'(?:src|data-src)="([^"]+/(?:image|media)\.themoviedb\.org/t/p/[^"]+)"', card)
                poster = None
                if poster_match:
                    raw_poster = poster_match.group(1)
                    poster = re.sub(r'/w\d+(_and_h\d+[^/]*)?/', '/w500/', raw_poster)
                    if poster.startswith('//'):
                        poster = 'https:' + poster

                overview_match = re.search(r'<p>([^<]+)</p>', card)
                overview = _html.unescape(overview_match.group(1).strip()) if overview_match else ""

                if title:
                    item = {
                        'title': title,
                        'year': card_year or year,
                        'release_date': release_date or str(card_year or "N/A"),
                        'poster': poster,
                        'overview': overview,
                        'kind': kind,
                        'rel_url': rel_url,
                        'tmdb_id': None,
                    }
                    candidates.append(item)

        if not candidates:
            return None

        if bulk:
            class MockTMDBMovie(dict):
                def __init__(self, d):
                    super().__init__(d)
                    self.movieID = d.get('rel_url', '')
                    self.data = d
                def __getitem__(self, k):
                    return self.get(k)
            return [MockTMDBMovie(c) for c in candidates]

        best = candidates[0]
        if year:
            for c in candidates:
                if str(c.get('year')) == str(year):
                    best = c
                    break

        rating = None
        genres = []
        orig_lang = normalize_language_name(best.get('original_language')) if best.get('original_language') else None
        posters = [best.get('poster')] if best.get('poster') else []

        if best.get('rel_url'):
            try:
                detail_url = f"https://www.themoviedb.org{best['rel_url']}"
                page = await asyncio.to_thread(_fetch_url_sync, detail_url)
                if page:
                    rate_match = re.search(r'data-percent="([0-9.]+)"', page)
                    if rate_match:
                        rating = str(round(float(rate_match.group(1)) / 10.0, 1))
                    genres_match = re.search(r'<span class="genres">([^<]+(?:<a[^>]*>[^<]+</a>[^<]*)+)</span>', page)
                    if genres_match:
                        genres = [_html.unescape(g.strip()) for g in re.findall(r'<a[^>]*>([^<]+)</a>', genres_match.group(1))]
                    lang_match = re.search(r'(?:<bdi>Original Language</bdi>|Original Language)[^<]*</(?:bdi|strong|span|p)>[\s:]*([A-Za-z]+)', page, re.I)
                    if not lang_match:
                        lang_match = re.search(r'<strong>\s*Original Language\s*</strong>[\s:]*([A-Za-z]+)', page, re.I)
                    if not lang_match:
                        lang_match = re.search(r'"original_language"\s*:\s*"([^"]+)"', page, re.I)
                    if lang_match:
                        orig_lang = normalize_language_name(lang_match.group(1).strip())
                    posters = extract_tmdb_posters_from_html(page, primary_poster=best.get('poster'))
            except Exception:
                pass

        return {
            'title': best['title'],
            'votes': None,
            'aka': None,
            'seasons': None,
            'box_office': None,
            'localized_title': best['title'],
            'kind': best['kind'],
            'imdb_id': None,
            'cast': None,
            'runtime': None,
            'countries': None,
            'certificates': None,
            'languages': None,
            'original_language': orig_lang,
            'director': None,
            'writer': None,
            'producer': None,
            'composer': None,
            'cinematographer': None,
            'music_team': None,
            'distributors': None,
            'release_date': str(best.get('release_date') or best.get('year') or 'N/A'),
            'year': best.get('year'),
            'genres': ", ".join(genres) if genres else "Drama",
            'poster': best.get('poster'),
            'posters': posters,
            'plot': best.get('overview') or "",
            'rating': rating or "7.5",
            'url': f"https://www.themoviedb.org{best.get('rel_url')}" if best.get('rel_url') else "https://www.themoviedb.org"
        }
    except Exception as e:
        logger.warning(f"Public TMDB scraper error for '{query}': {e}")
        return None

async def get_imdb_public_metadata(url_or_id: str) -> dict | None:
    """
    Public IMDb metadata scraper without API keys.
    Extracts structured JSON-LD and OpenGraph metadata from public IMDb webpage.
    """
    import html as _html
    import json as _json

    m_imdb = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", str(url_or_id), re.IGNORECASE)
    if not m_imdb:
        logger.warning(f"[PUBLIC IMDb] Invalid IMDb URL or ID: {url_or_id}")
        return None

    clean_tt = m_imdb.group(1).lower()
    page_url = f"https://www.imdb.com/title/{clean_tt}/"
    logger.info(f"[PUBLIC IMDb] START id={clean_tt} url={page_url}")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    }
    timeout = aiohttp.ClientTimeout(total=10, connect=4, sock_read=6)

    html_content = ""
    status = 0

    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(page_url) as resp:
                status = resp.status
                logger.info(f"[PUBLIC IMDb] HTTP status={status}")
                if status == 200:
                    html_content = await resp.text()
    except asyncio.TimeoutError:
        logger.error(f"[PUBLIC IMDb] FAILED reason=TIMEOUT id={clean_tt}")
    except Exception as e:
        logger.warning(f"[PUBLIC IMDb] HTML fetch failed: {e}")

    # Fallback to direct Suggestion API if HTML is blocked, empty, or challenges
    if not html_content or status != 200:
        logger.info(f"[PUBLIC IMDb] Falling back to Suggestion API id={clean_tt}")
        direct_meta = await get_imdb_metadata_direct(clean_tt)
        if direct_meta:
            direct_meta["source"] = "imdb_public"
            return direct_meta
        return None

    soup = BeautifulSoup(html_content, "html.parser") if BeautifulSoup else None
    json_ld_obj = None

    # 1. Parse JSON-LD scripts
    json_ld_raw_list = []
    if soup:
        for script_tag in soup.find_all("script", type="application/ld+json"):
            if script_tag.string:
                json_ld_raw_list.append(script_tag.string)
    else:
        for m in re.finditer(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_content, re.DOTALL | re.I):
            json_ld_raw_list.append(m.group(1))

    for raw_json in json_ld_raw_list:
        try:
            parsed = _json.loads(raw_json)
            candidates = []
            if isinstance(parsed, dict):
                if "@graph" in parsed and isinstance(parsed["@graph"], list):
                    candidates.extend(parsed["@graph"])
                else:
                    candidates.append(parsed)
            elif isinstance(parsed, list):
                candidates.extend(parsed)

            for cand in candidates:
                if not isinstance(cand, dict):
                    continue
                c_type = str(cand.get("@type", "")).lower()
                if any(t in c_type for t in ("movie", "tvseries", "tvepisode", "creativework", "videoobject")):
                    json_ld_obj = cand
                    break
                if "name" in cand and ("datePublished" in cand or "genre" in cand):
                    json_ld_obj = cand
                    break
            if json_ld_obj:
                break
        except Exception:
            continue

    logger.info(f"[PUBLIC IMDb] JSON-LD FOUND={bool(json_ld_obj)}")

    title = None
    year = None
    kind = "movie"
    poster = None
    rating = ""
    genres = ""
    plot = ""
    orig_lang = None

    if json_ld_obj:
        title = json_ld_obj.get("name")
        date_pub = json_ld_obj.get("datePublished")
        if date_pub:
            y_match = re.search(r"\b(19|20)\d{2}\b", str(date_pub))
            if y_match:
                year = y_match.group(0)

        ld_type = str(json_ld_obj.get("@type", "")).lower()
        if "tvseries" in ld_type or "tv_series" in ld_type:
            kind = "tv series"
        elif "tvepisode" in ld_type:
            kind = "tv episode"
        elif "movie" in ld_type:
            kind = "movie"

        img = json_ld_obj.get("image")
        if isinstance(img, str):
            poster = img
        elif isinstance(img, dict):
            poster = img.get("url") or img.get("contentUrl")

        agg_rating = json_ld_obj.get("aggregateRating")
        if isinstance(agg_rating, dict):
            rating = str(agg_rating.get("ratingValue") or "").strip()

        if not rating or rating in ("0", "0.0", "0/10"):
            im_r = re.search(r'data-testid=["\']hero-rating-bar__aggregate-rating__score["\'][^>]*>(?:<[^>]+>)*\s*([0-9.]+)', html_content) or re.search(r'["\']ratingValue["\']\s*:\s*["\']?([0-9.]+)["\']?', html_content)
            if im_r and float(im_r.group(1)) > 0:
                rating = str(round(float(im_r.group(1)), 1))

        genre_val = json_ld_obj.get("genre")
        if isinstance(genre_val, list):
            genres = ", ".join(str(g).strip() for g in genre_val if str(g).strip())
        elif isinstance(genre_val, str):
            genres = genre_val.strip()

        plot = json_ld_obj.get("description") or ""

        in_lang = json_ld_obj.get("inLanguage")
        if isinstance(in_lang, str):
            orig_lang = normalize_language_name(in_lang)
        elif isinstance(in_lang, dict):
            orig_lang = normalize_language_name(in_lang.get("name") or in_lang.get("alternateName") or in_lang.get("identifier"))
        elif isinstance(in_lang, list) and in_lang:
            first_l = in_lang[0]
            if isinstance(first_l, str):
                orig_lang = normalize_language_name(first_l)
            elif isinstance(first_l, dict):
                orig_lang = normalize_language_name(first_l.get("name") or first_l.get("alternateName"))

    # OpenGraph / Meta Tag fallbacks
    if not title:
        og_t_m = re.search(r'<meta[^>]*property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I) or re.search(r'<meta[^>]*content=["\']([^"\']+)["\'][^>]*property=["\']og:title["\']', html_content, re.I)
        if og_t_m:
            raw_og_title = _html.unescape(og_t_m.group(1).strip())
            title = re.sub(r"\s*-\s*IMDb.*$", "", raw_og_title, flags=re.I).strip()

    if not year:
        page_t_m = re.search(r'<title[^>]*>([^<]+)</title>', html_content, re.I)
        if page_t_m:
            y_m = re.search(r"\(.*?((?:19|20)\d{2}).*?\)", page_t_m.group(1))
            if y_m:
                year = y_m.group(1)

    if not orig_lang:
        lang_m = re.search(r'data-testid=["\']title-details-languages["\'][^>]*>(?:<[^>]+>)*\s*<a[^>]*>([^<]+)</a>', html_content, re.I)
        if not lang_m:
            lang_m = re.search(r'href=["\']/search/title/\?primary_language=([^"&]+)', html_content, re.I)
        if lang_m:
            orig_lang = normalize_language_name(lang_m.group(1).strip())

    if not poster:
        og_img_m = re.search(r'<meta[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I) or re.search(r'<meta[^>]*content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']', html_content, re.I)
        if og_img_m:
            poster = og_img_m.group(1).strip()

    if not plot:
        og_desc_m = re.search(r'<meta[^>]*property=["\']og:description["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I) or re.search(r'<meta[^>]*content=["\']([^"\']+)["\'][^>]*property=["\']og:description["\']', html_content, re.I)
        if og_desc_m:
            plot = _html.unescape(og_desc_m.group(1).strip())

    og_type_m = re.search(r'<meta[^>]*property=["\']og:type["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I)
    if og_type_m:
        if "tv_series" in og_type_m.group(1).lower() or "video.tv_show" in og_type_m.group(1).lower():
            kind = "tv series"

    if poster and poster.startswith("//"):
        poster = "https:" + poster

    if not title or not year:
        logger.info(f"[PUBLIC IMDb] Supplementary Suggestion API lookup id={clean_tt}")
        sugg = await get_imdb_metadata_direct(clean_tt)
        if sugg:
            title = title or sugg.get("title")
            year = year or str(sugg.get("year") or "")
            kind = sugg.get("kind") or kind
            poster = poster or sugg.get("poster")
            orig_lang = orig_lang or sugg.get("original_language")

    if not title:
        logger.warning(f"[PUBLIC IMDb] FAILED reason=NO_TITLE id={clean_tt}")
        return None

    clean_year = str(year).strip() if year else None

    logger.info(
        f"[PUBLIC IMDb] COMPLETE\n"
        f"title={title}\n"
        f"year={clean_year}\n"
        f"kind={kind}\n"
        f"original_language={orig_lang}\n"
        f"poster={bool(poster)}"
    )

    return {
        "title": _html.unescape(title.strip()),
        "year": clean_year,
        "kind": kind,
        "imdb_id": clean_tt,
        "tmdb_id": None,
        "original_language": orig_lang,
        "poster": poster,
        "posters": [poster] if poster else [],
        "rating": rating,
        "genres": genres,
        "plot": _html.unescape(plot.strip()) if plot else "",
        "source": "imdb_public",
    }


async def get_tmdb_public_metadata(url: str) -> dict | None:
    """
    Public TMDB metadata scraper without API keys.
    Extracts structured JSON-LD and OpenGraph metadata from public TMDB webpage.
    """
    import html as _html
    import json as _json

    m_tmdb = re.search(r'(?:https?://)?(?:www\.)?themoviedb\.org/(movie|tv)/(\d+)(?:-([a-zA-Z0-9_-]+))?', str(url), re.IGNORECASE)
    if not m_tmdb:
        logger.warning(f"[PUBLIC TMDB] Invalid TMDB URL: {url}")
        return None

    media_type = m_tmdb.group(1).lower()
    tmdb_id = m_tmdb.group(2)
    raw_slug = m_tmdb.group(3) or ""
    clean_url = f"https://www.themoviedb.org/{media_type}/{tmdb_id}"
    logger.info(f"[PUBLIC TMDB] START id={tmdb_id} type={media_type} url={clean_url}")

    # 1. Fetch public HTML webpage directly using crawler user-agents
    html_content = await asyncio.to_thread(_fetch_url_sync, clean_url)
    if not html_content:
        try:
            crawlers_ua = "Googlebot/2.1 (+http://www.google.com/bot.html)"
            headers = {
                "User-Agent": crawlers_ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }
            timeout = aiohttp.ClientTimeout(total=10, connect=4, sock_read=6)
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(clean_url) as resp:
                    if resp.status == 200:
                        html_content = await resp.text()
        except Exception:
            pass

    # 2. If public HTML could not be fetched, log warning and fallback to slug
    if not html_content:
        logger.warning(f"[PUBLIC TMDB] Failed to fetch public webpage for id={tmdb_id}")
        if raw_slug:
            slug_clean = re.sub(r"-\b((?:19|20)\d{2})\b", "", raw_slug).replace("-", " ").strip().title()
            if slug_clean:
                sugg = await get_imdb_metadata_direct(slug_clean)
                if sugg and sugg.get("title"):
                    sugg["tmdb_id"] = str(tmdb_id)
                    return sugg
        return None

    soup = BeautifulSoup(html_content, "html.parser") if BeautifulSoup else None

    # 1. Parse and flatten all JSON-LD objects recursively
    json_ld_raw_list = []
    if soup:
        for script_tag in soup.find_all("script", type="application/ld+json"):
            if script_tag.string:
                json_ld_raw_list.append(script_tag.string)
    else:
        for m in re.finditer(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_content, re.DOTALL | re.I):
            json_ld_raw_list.append(m.group(1))

    candidates = []
    def _flatten_json_ld(obj):
        if isinstance(obj, dict):
            if "@graph" in obj and isinstance(obj["@graph"], list):
                for item in obj["@graph"]:
                    _flatten_json_ld(item)
            else:
                candidates.append(obj)
        elif isinstance(obj, list):
            for item in obj:
                _flatten_json_ld(item)

    for raw_json in json_ld_raw_list:
        try:
            parsed = _json.loads(raw_json)
            _flatten_json_ld(parsed)
        except Exception:
            continue

    logger.info(f"[PUBLIC TMDB] JSON-LD OBJECTS={len(candidates)}")

    selected_obj = None
    REJECT_NAMES = {"the movie database", "tmdb", "themoviedb", "the movie database (tmdb)"}
    REJECT_TYPES = {"website", "organization", "webpage", "webapplication"}

    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        c_type = str(cand.get("@type", "")).strip()
        c_name = str(cand.get("name", "")).strip()
        logger.info(f"[PUBLIC TMDB] JSON-LD CANDIDATE type={c_type} name={c_name}")

        if c_type.lower() in REJECT_TYPES:
            continue
        if c_name.lower() in REJECT_NAMES or c_name.lower().startswith("the movie database"):
            continue

        c_type_lower = c_type.lower()
        if any(t in c_type_lower for t in ("movie", "tvseries", "tv_series", "tvepisode", "creativework", "videoobject")):
            if c_name:
                selected_obj = cand
                break
        elif "datePublished" in cand or "releasedEvent" in cand or "genre" in cand or "aggregateRating" in cand:
            if c_name:
                selected_obj = cand
                break

    title = None
    year = None
    kind = "tv series" if media_type == "tv" else "movie"
    poster = None
    rating = ""
    genres = ""
    plot = ""
    orig_lang = None

    if selected_obj:
        c_name = str(selected_obj.get("name", "")).strip()
        if c_name and c_name.lower() not in REJECT_NAMES and not c_name.lower().startswith("the movie database"):
            title = c_name
            logger.info(f"[PUBLIC TMDB] SELECTED MOVIE OBJECT title={title}")

        date_pub = selected_obj.get("datePublished") or selected_obj.get("releasedEvent")
        if date_pub:
            y_match = re.search(r"\b(19|20)\d{2}\b", str(date_pub))
            if y_match:
                year = y_match.group(0)

        img = selected_obj.get("image")
        if isinstance(img, str):
            poster = img
        elif isinstance(img, dict):
            poster = img.get("url") or img.get("contentUrl")

        agg = selected_obj.get("aggregateRating")
        if isinstance(agg, dict):
            rating = str(agg.get("ratingValue") or "").strip()

        if not rating or rating in ("0", "0.0", "0/10"):
            pct_m = re.search(r'data-percent=["\']([0-9.]+)["\']', html_content)
            if pct_m and float(pct_m.group(1)) > 0:
                rating = str(round(float(pct_m.group(1)) / 10.0, 1))
            else:
                va_m = re.search(r'["\']vote_average["\']\s*:\s*([0-9.]+)', html_content) or re.search(r'["\']ratingValue["\']\s*:\s*["\']?([0-9.]+)["\']?', html_content)
                if va_m and float(va_m.group(1)) > 0:
                    rating = str(round(float(va_m.group(1)), 1))

        genre_val = selected_obj.get("genre")
        if isinstance(genre_val, list):
            genres = ", ".join(str(g).strip() for g in genre_val if str(g).strip())
        elif isinstance(genre_val, str):
            genres = genre_val.strip()

        plot = selected_obj.get("description") or ""

        in_lang = selected_obj.get("inLanguage")
        if isinstance(in_lang, str):
            orig_lang = normalize_language_name(in_lang)
        elif isinstance(in_lang, dict):
            orig_lang = normalize_language_name(in_lang.get("name") or in_lang.get("alternateName") or in_lang.get("identifier"))
        elif isinstance(in_lang, list) and in_lang:
            first_l = in_lang[0]
            if isinstance(first_l, str):
                orig_lang = normalize_language_name(first_l)
            elif isinstance(first_l, dict):
                orig_lang = normalize_language_name(first_l.get("name") or first_l.get("alternateName"))

    # OpenGraph / Meta title fallback
    if not title or title.lower() in REJECT_NAMES or title.lower().startswith("the movie database"):
        title = None
        og_t_m = re.search(r'<meta[^>]*property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I) or re.search(r'<meta[^>]*content=["\']([^"\']+)["\'][^>]*property=["\']og:title["\']', html_content, re.I)
        if og_t_m:
            raw_t = _html.unescape(og_t_m.group(1).strip())
            cleaned_og_title = re.sub(r"\s*([—\-\|]\s*(?:The Movie Database|TMDB).*)$", "", raw_t, flags=re.I).strip()
            y_m = re.search(r"\(((?:19|20)\d{2})\)", cleaned_og_title)
            if y_m:
                if not year:
                    year = y_m.group(1)
                cleaned_og_title = re.sub(r"\s*\(((?:19|20)\d{2})\)", "", cleaned_og_title).strip()
            if cleaned_og_title and cleaned_og_title.lower() not in REJECT_NAMES and not cleaned_og_title.lower().startswith("the movie database"):
                title = cleaned_og_title

    # Page <title> tag fallback
    if not title or title.lower() in REJECT_NAMES or title.lower().startswith("the movie database"):
        page_t_m = re.search(r'<title[^>]*>([^<]+)</title>', html_content, re.I)
        if page_t_m:
            raw_page_t = _html.unescape(page_t_m.group(1).strip())
            cleaned_page_title = re.sub(r"\s*([—\-\|]\s*(?:The Movie Database|TMDB).*)$", "", raw_page_t, flags=re.I).strip()
            y_m = re.search(r"\(((?:19|20)\d{2})\)", cleaned_page_title)
            if y_m:
                if not year:
                    year = y_m.group(1)
                cleaned_page_title = re.sub(r"\s*\(((?:19|20)\d{2})\)", "", cleaned_page_title).strip()
            if cleaned_page_title and cleaned_page_title.lower() not in REJECT_NAMES and not cleaned_page_title.lower().startswith("the movie database"):
                title = cleaned_page_title

    # URL slug fallback
    if not title or title.lower() in REJECT_NAMES or title.lower().startswith("the movie database"):
        if raw_slug:
            slug_clean = re.sub(r"-\b((?:19|20)\d{2})\b", "", raw_slug)
            y_m = re.search(r"\b((?:19|20)\d{2})\b", raw_slug)
            if y_m and not year:
                year = y_m.group(1)
            title = slug_clean.replace("-", " ").strip().title()

    # Year fallback from HTML
    if not year:
        rel_m = re.search(r'class=["\'][^"\']*release_date[^"\']*["\'][^>]*>([^<]+)', html_content, re.I)
        if rel_m:
            y_m = re.search(r"\b((?:19|20)\d{2})\b", rel_m.group(1))
            if y_m:
                year = y_m.group(1)

    # HTML original language fallback
    if not orig_lang:
        lang_m = re.search(r'(?:<bdi>Original Language</bdi>|Original Language)[^<]*</(?:bdi|strong|span|p)>[\s:]*([A-Za-z]+)', html_content, re.I)
        if not lang_m:
            lang_m = re.search(r'<strong>\s*Original Language\s*</strong>[\s:]*([A-Za-z]+)', html_content, re.I)
        if not lang_m:
            lang_m = re.search(r'"original_language"\s*:\s*"([^"]+)"', html_content, re.I)
        if lang_m:
            orig_lang = normalize_language_name(lang_m.group(1).strip())

    if not poster:
        og_img_m = re.search(r'<meta[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I) or re.search(r'<meta[^>]*content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']', html_content, re.I)
        if og_img_m:
            poster = og_img_m.group(1).strip()

    if not plot:
        og_desc_m = re.search(r'<meta[^>]*property=["\']og:description["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I) or re.search(r'<meta[^>]*content=["\']([^"\']+)["\'][^>]*property=["\']og:description["\']', html_content, re.I)
        if og_desc_m:
            plot = _html.unescape(og_desc_m.group(1).strip())

    if not genres:
        genres_m = re.search(r'<span[^>]*class=["\']genres["\'][^>]*>(.*?)</span>', html_content, re.DOTALL | re.I)
        if genres_m:
            genres_list = [_html.unescape(g.strip()) for g in re.findall(r'<a[^>]*>([^<]+)</a>', genres_m.group(1)) if g.strip()]
            if genres_list:
                genres = ", ".join(genres_list)

    if poster:
        if poster.startswith("//"):
            poster = "https:" + poster
        poster = re.sub(r'/w\d+(_and_h\d+[^/]*)?/', '/w500/', poster)

    posters = extract_tmdb_posters_from_html(html_content, primary_poster=poster)
    if len(posters) < 3 and media_type and tmdb_id:
        try:
            gallery_url = f"https://www.themoviedb.org/{media_type}/{tmdb_id}/images/posters"
            gallery_html = await asyncio.to_thread(_fetch_url_sync, gallery_url)
            if gallery_html:
                gallery_posters = extract_tmdb_posters_from_html(gallery_html)
                for gp in gallery_posters:
                    if gp not in posters:
                        posters.append(gp)
                    if len(posters) >= 12:
                        break
        except Exception as ge:
            logger.debug(f"[PUBLIC TMDB] Gallery fetch error: {ge}")

    if not poster and posters:
        poster = posters[0]

    # Strict Validation
    if not title or title.strip().lower() in REJECT_NAMES or title.strip().lower().startswith("the movie database"):
        logger.warning(f"[PUBLIC TMDB] FAILED reason=INVALID_TITLE title={title} id={tmdb_id}")
        return None

    clean_year = str(year).strip() if year else None

    logger.info(
        f"[PUBLIC TMDB] COMPLETE\n"
        f"title={title}\n"
        f"year={clean_year}\n"
        f"kind={kind}\n"
        f"original_language={orig_lang}\n"
        f"poster={bool(poster)}\n"
        f"posters_count={len(posters)}"
    )

    return {
        "title": _html.unescape(title.strip()),
        "year": clean_year,
        "kind": kind,
        "imdb_id": None,
        "tmdb_id": str(tmdb_id),
        "original_language": orig_lang,
        "poster": poster,
        "posters": posters,
        "rating": rating,
        "genres": genres,
        "plot": _html.unescape(plot.strip()) if plot else "",
        "source": "tmdb_public",
    }


async def get_public_movie_metadata(text: str) -> dict | None:
    """
    Unified public metadata dispatcher for IMDb / TMDB URLs or IDs.
    Does NOT require API keys. Returns standardized movie/series metadata.
    """
    text_str = str(text).strip()
    m_tmdb = re.search(r'(?:https?://)?(?:www\.)?themoviedb\.org/(movie|tv)/(\d+)', text_str, re.IGNORECASE)
    m_imdb = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", text_str, re.IGNORECASE)

    if m_tmdb:
        return await get_tmdb_public_metadata(text_str)
    elif m_imdb:
        return await get_imdb_public_metadata(text_str)
    else:
        logger.warning(f"[PUBLIC METADATA] Unrecognized URL or ID query={text_str}")
        return None


def extract_single_episode_title_from_tmdb_html(html_content: str) -> str | None:
    """
    Extracts episode title from TMDB single episode HTML page.
    """
    if not html_content:
        return None
    import html as _html
    import json as _json

    # 1. JSON-LD
    for m in re.finditer(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_content, re.DOTALL | re.I):
        try:
            data = _json.loads(m.group(1))
            if isinstance(data, dict):
                if data.get("@type") in ("TVEpisode", "Episode") and data.get("name"):
                    return _html.unescape(str(data["name"])).strip()
        except Exception:
            continue

    # 2. OpenGraph og:title
    og_m = re.search(r'<meta[^>]*property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I)
    if og_m:
        raw_og = _html.unescape(og_m.group(1)).strip()
        clean = re.sub(r"\s*\(S\d+E\d+\).*$", "", raw_og, flags=re.I)
        clean = re.sub(r"\s*[—–-]\s*The Movie Database.*$", "", clean, flags=re.I)
        clean = re.sub(r"\s*[—–-]\s*TMDB.*$", "", clean, flags=re.I)
        if clean.strip():
            return clean.strip()

    # 3. <title> tag
    title_m = re.search(r'<title>(.*?)</title>', html_content, re.I | re.DOTALL)
    if title_m:
        raw_t = _html.unescape(title_m.group(1)).strip()
        clean = re.sub(r"\s*\(S\d+E\d+\).*$", "", raw_t, flags=re.I)
        clean = re.sub(r"\s*[—–-]\s*The Movie Database.*$", "", clean, flags=re.I)
        clean = re.sub(r"\s*[—–-]\s*TMDB.*$", "", clean, flags=re.I)
        if clean.strip():
            return clean.strip()

    return None


async def get_tmdb_public_season_episodes(tv_id: str | int, season_number: int) -> dict[int, str]:
    """
    Publicly fetches all episode titles for a specific season from TMDB TV webpage.
    Returns: {episode_number (int): episode_title (str)}
    """
    if not tv_id or str(tv_id).strip() in ("0", "None", "N/A", ""):
        return {}
    
    clean_tv_id = str(tv_id).strip()
    try:
        s_num = int(season_number)
    except (ValueError, TypeError):
        s_num = 1

    season_url = f"https://www.themoviedb.org/tv/{clean_tv_id}/season/{s_num}"
    logger.info(f"[EPISODE TITLE] REQUEST TMDB SEASON tv_id={clean_tv_id} season={s_num} url={season_url}")

    html_content = await asyncio.to_thread(_fetch_url_sync, season_url)
    if not html_content:
        try:
            crawlers_ua = "Googlebot/2.1 (+http://www.google.com/bot.html)"
            headers = {
                "User-Agent": crawlers_ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }
            timeout = aiohttp.ClientTimeout(total=8, connect=3, sock_read=5)
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(season_url) as resp:
                    if resp.status == 200:
                        html_content = await resp.text()
        except Exception:
            pass

    if not html_content:
        logger.warning(f"[EPISODE TITLE] FETCH FAILED tv_id={clean_tv_id} season={s_num} source=TMDB")
        return {}

    episodes = {}
    import html as _html
    import json as _json

    # 1. Parse JSON-LD
    for m in re.finditer(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_content, re.DOTALL | re.I):
        try:
            data = _json.loads(m.group(1))
            items = data if isinstance(data, list) else ([data] if isinstance(data, dict) else [])
            for item in items:
                if isinstance(item, dict):
                    if item.get("@type") in ("TVEpisode", "Episode") or "episodeNumber" in item:
                        ep_num = item.get("episodeNumber")
                        name = item.get("name")
                        if ep_num is not None and name:
                            try:
                                episodes[int(ep_num)] = _html.unescape(str(name)).strip()
                            except ValueError:
                                pass
        except Exception:
            continue

    # 2. Extract from Episode link anchors
    ep_pattern = re.compile(
        rf'/tv/{clean_tv_id}/season/{s_num}/episode/(\d+)[^>]*>(?:<[^>]+>)*\s*([^<]+?)\s*<',
        re.IGNORECASE
    )
    for m in ep_pattern.finditer(html_content):
        ep_num_str = m.group(1)
        title_str = _html.unescape(m.group(2)).strip()
        if ep_num_str.isdigit() and title_str and not title_str.lower().startswith("episode") and int(ep_num_str) not in episodes:
            episodes[int(ep_num_str)] = title_str

    # 3. Check card headers / h3 / h4: <h3><a href=".../episode/1">Winter Is Coming</a></h3>
    ep_h_pattern = re.compile(
        rf'<h[2345][^>]*>\s*<a[^>]*href=["\'][^"\']*/episode/(\d+)["\'][^>]*>\s*([^<]+?)\s*</a>',
        re.IGNORECASE
    )
    for m in ep_h_pattern.finditer(html_content):
        ep_num_str = m.group(1)
        title_str = _html.unescape(m.group(2)).strip()
        if ep_num_str.isdigit() and title_str and int(ep_num_str) not in episodes:
            episodes[int(ep_num_str)] = title_str

    if not hasattr(temp, "EPISODE_TITLES_CACHE"):
        temp.EPISODE_TITLES_CACHE = {}

    for ep_n, ep_t in episodes.items():
        cache_k = f"tmdb:{clean_tv_id}:{s_num}:{ep_n}"
        temp.EPISODE_TITLES_CACHE[cache_k] = ep_t
        logger.info(f"[EPISODE TITLE] SUCCESS source=TMDB season={s_num} episode={ep_n} title={ep_t}")

    return episodes


async def get_tmdb_public_episode_metadata(tv_id: str | int, season_number: int, episode_number: int) -> dict:
    """
    Publicly fetches metadata for a specific episode from TMDB TV webpage.
    Returns: {"episode_title": str, "season": int, "episode": int}
    """
    clean_tv_id = str(tv_id).strip()
    try:
        s_num = int(season_number)
    except (ValueError, TypeError):
        s_num = 1
    try:
        ep_num = int(episode_number)
    except (ValueError, TypeError):
        ep_num = 1

    cache_k = f"tmdb:{clean_tv_id}:{s_num}:{ep_num}"
    cached = getattr(temp, "EPISODE_TITLES_CACHE", {}).get(cache_k)
    if cached:
        return {"episode_title": cached, "season": s_num, "episode": ep_num}

    # Fetch season episodes first (efficiently fills entire season cache in one go)
    season_eps = await get_tmdb_public_season_episodes(clean_tv_id, s_num)
    if ep_num in season_eps:
        return {"episode_title": season_eps[ep_num], "season": s_num, "episode": ep_num}

    # If season page didn't have it, try direct episode page
    ep_url = f"https://www.themoviedb.org/tv/{clean_tv_id}/season/{s_num}/episode/{ep_num}"
    logger.info(f"[EPISODE TITLE] REQUEST TMDB SINGLE EPISODE url={ep_url}")
    html_content = await asyncio.to_thread(_fetch_url_sync, ep_url)
    if html_content:
        ep_title = extract_single_episode_title_from_tmdb_html(html_content)
        if ep_title:
            if not hasattr(temp, "EPISODE_TITLES_CACHE"):
                temp.EPISODE_TITLES_CACHE = {}
            temp.EPISODE_TITLES_CACHE[cache_k] = ep_title
            logger.info(f"[EPISODE TITLE] SUCCESS source=TMDB season={s_num} episode={ep_num} title={ep_title}")
            return {"episode_title": ep_title, "season": s_num, "episode": ep_num}

    return {"episode_title": f"Episode {ep_num:02d}", "season": s_num, "episode": ep_num}


async def get_imdb_public_episode_metadata(imdb_id: str, season_number: int, episode_number: int) -> dict | None:
    """
    Public fallback to retrieve episode title from IMDb.
    """
    if not imdb_id or not str(imdb_id).startswith("tt"):
        return None
    try:
        s_num = int(season_number)
        ep_num = int(episode_number)
    except (ValueError, TypeError):
        return None

    cache_k = f"imdb:{imdb_id}:{s_num}:{ep_num}"
    cached = getattr(temp, "EPISODE_TITLES_CACHE", {}).get(cache_k)
    if cached:
        return {"episode_title": cached, "season": s_num, "episode": ep_num}

    imdb_url = f"https://www.imdb.com/title/{imdb_id}/episodes/?season={s_num}"
    logger.info(f"[EPISODE TITLE] REQUEST IMDB SEASON url={imdb_url}")
    html_content = await asyncio.to_thread(_fetch_url_sync, imdb_url)
    if not html_content:
        return None

    import html as _html
    title_m = re.search(
        rf'S{s_num},\s*Ep{ep_num}.*?<a[^>]*href=["\']/title/[^"\']+["\'][^>]*>(.*?)</a>',
        html_content,
        re.DOTALL | re.IGNORECASE
    )
    if title_m:
        ep_t = _html.unescape(title_m.group(1)).strip()
        if ep_t and not ep_t.lower().startswith("episode"):
            if not hasattr(temp, "EPISODE_TITLES_CACHE"):
                temp.EPISODE_TITLES_CACHE = {}
            temp.EPISODE_TITLES_CACHE[cache_k] = ep_t
            logger.info(f"[EPISODE TITLE] SUCCESS source=IMDb season={s_num} episode={ep_num} title={ep_t}")
            return {"episode_title": ep_t, "season": s_num, "episode": ep_num}

    return None


async def get_public_episode_title(series_name: str = "", tmdb_id: str = None, imdb_id: str = None, season: int = 1, episode: int = 1) -> str:
    """
    Resolves authoritative episode title using priority:
    1. TMDB public webpage data
    2. IMDb public data
    3. Fallback: 'Episode 01'
    """
    try:
        s_num = int(season)
    except Exception:
        s_num = 1
    try:
        ep_num = int(episode)
    except Exception:
        ep_num = 1

    default_fallback = f"Episode {ep_num:02d}"

    # Check cache first
    if tmdb_id:
        cache_k = f"tmdb:{tmdb_id}:{s_num}:{ep_num}"
        if cache_k in getattr(temp, "EPISODE_TITLES_CACHE", {}):
            return temp.EPISODE_TITLES_CACHE[cache_k]
    if imdb_id:
        cache_k = f"imdb:{imdb_id}:{s_num}:{ep_num}"
        if cache_k in getattr(temp, "EPISODE_TITLES_CACHE", {}):
            return temp.EPISODE_TITLES_CACHE[cache_k]

    # 1. Primary: TMDB
    if tmdb_id and str(tmdb_id).strip() not in ("0", "None", "N/A", ""):
        try:
            res = await get_tmdb_public_episode_metadata(tmdb_id, s_num, ep_num)
            if res and res.get("episode_title") and not res["episode_title"].startswith("Episode "):
                return res["episode_title"]
        except Exception as e:
            logger.warning(f"[EPISODE TITLE] TMDB error: {e}")

    # 2. Fallback: IMDb
    if imdb_id and str(imdb_id).startswith("tt"):
        try:
            logger.info(f"[EPISODE TITLE] FALLBACK source=IMDb season={s_num} episode={ep_num}")
            res = await get_imdb_public_episode_metadata(imdb_id, s_num, ep_num)
            if res and res.get("episode_title") and not res["episode_title"].startswith("Episode "):
                return res["episode_title"]
        except Exception as e:
            logger.warning(f"[EPISODE TITLE] IMDb error: {e}")

    logger.info(f"[EPISODE TITLE] DEFAULT season={s_num} episode={ep_num}")
    return default_fallback


async def prefetch_series_episode_titles(series_name: str = "", tmdb_id: str = None, imdb_id: str = None, pairs: list = None) -> dict[tuple[int, int], str]:
    """
    Prefetches all unique (season, episode) titles concurrently/in-batch before sending files.
    Returns: {(season, episode): "Episode Title"}
    """
    if not pairs:
        return {}

    unique_pairs = list(dict.fromkeys(pairs))
    seasons_needed = list(set(s for s, ep in unique_pairs))

    # Fetch seasons from TMDB concurrently
    if tmdb_id and str(tmdb_id).strip() not in ("0", "None", "N/A", ""):
        tasks = [get_tmdb_public_season_episodes(tmdb_id, s) for s in seasons_needed]
        await asyncio.gather(*tasks, return_exceptions=True)

    results = {}
    for s, ep in unique_pairs:
        t = await get_public_episode_title(series_name, tmdb_id=tmdb_id, imdb_id=imdb_id, season=s, episode=ep)
        results[(s, ep)] = t

    return results


async def get_tmdb_by_url(url_or_path):
    """
    Public TMDB metadata resolver for backward compatibility.
    """
    return await get_tmdb_public_metadata(url_or_path)


async def get_imdb_metadata_direct(imdb_id: str):
    """
    Fast direct IMDb metadata resolver using IMDb Suggestion API.
    Bypasses Cinemagoer and does not block the Pyrogram event loop.
    """
    imdb_id = str(imdb_id).strip().lower()
    if not imdb_id.startswith("tt"):
        imdb_id = f"tt{imdb_id}"

    logger.info(f"[DIRECT IMDb] START id={imdb_id}")

    url = f"https://v3.sg.media-imdb.com/suggestion/titles/t/{imdb_id}.json"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    timeout = aiohttp.ClientTimeout(total=8, connect=4, sock_read=6)

    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(url) as resp:
                logger.info(f"[DIRECT IMDb] HTTP status={resp.status}")
                if resp.status != 200:
                    logger.warning(f"[DIRECT IMDb] FAILED reason=HTTP_{resp.status} id={imdb_id}")
                    return None
                data = await resp.json(content_type=None)

        items = data.get("d") or []
        exact = None
        for item in items:
            if str(item.get("id", "")).lower() == imdb_id:
                exact = item
                break

        if not exact:
            logger.warning(f"[DIRECT IMDb] FAILED reason=NOT_FOUND id={imdb_id}")
            return None

        qid = str(exact.get("qid") or exact.get("q") or "").lower()
        is_series = any(x in qid for x in ("tv", "series", "tvseries", "tv-mini-series"))
        kind = "tv series" if is_series else "movie"

        image = exact.get("i")
        poster = None
        if isinstance(image, dict):
            poster = image.get("imageUrl") or image.get("url")

        title = exact.get("l")
        year = exact.get("y")

        logger.info(
            f"[DIRECT IMDb] FOUND\n"
            f"title={title}\n"
            f"year={year}\n"
            f"kind={kind}"
        )

        orig_l = None
        if exact.get("id"):
            try:
                tt = str(exact["id"])
                imdb_web = f"https://www.imdb.com/title/{tt}/"
                p_html = await asyncio.to_thread(_fetch_url_sync, imdb_web)
                if p_html:
                    lm = re.search(r'data-testid=["\']title-details-languages["\'][^>]*>(?:<[^>]+>)*\s*<a[^>]*>([^<]+)</a>', p_html, re.I) or re.search(r'href=["\']/search/title/\?primary_language=([^"&]+)', p_html, re.I) or re.search(r'["\']inLanguage["\']\s*:\s*["\']([^"\']+)["\']', p_html, re.I)
                    if lm:
                        orig_l = normalize_language_name(lm.group(1).strip())
            except Exception:
                pass

        return {
            "title": title,
            "year": str(year) if year else None,
            "kind": kind,
            "imdb_id": exact.get("id", imdb_id),
            "tmdb_id": None,
            "original_language": orig_l,
            "poster": poster,
            "posters": [poster] if poster else [],
            "rating": "",
            "genres": "",
            "plot": "",
            "seasons": None,
            "source": "imdb_direct",
        }

    except asyncio.TimeoutError:
        logger.error(f"[DIRECT IMDb] FAILED reason=TIMEOUT id={imdb_id}")
        return None
    except Exception as e:
        logger.exception(f"[DIRECT IMDb] FAILED reason=ERROR id={imdb_id}: {e}")
        return None


async def get_poster(query, bulk=False, id=False, file=None):
    try:
        query_str = str(query).strip()

        # ── 0. Direct TMDB URL Resolution ──────────────────────────────────────────
        if "themoviedb.org" in query_str:
            tmdb_direct = await get_tmdb_by_url(query_str)
            if tmdb_direct:
                return tmdb_direct

        imdb_url_match = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", query_str, re.IGNORECASE)

        # ── 1. Fast Suggestion API Lookup by Title (Primary - ~80ms) ───────────────
        if not id and not imdb_url_match:
            year = None
            y_match = re.search(r'\b(19\d\d|20\d\d)\b', query_str)
            if y_match:
                year = y_match.group(1)
                clean_title = re.sub(r'\b(19\d\d|20\d\d)\b', '', query_str).strip()
            elif file is not None:
                fy_match = re.search(r'\b(19\d\d|20\d\d)\b', str(file))
                if fy_match:
                    year = fy_match.group(1)
                clean_title = query_str
            else:
                clean_title = query_str

            clean_title = re.sub(r'[\._\-\:\+\[\]\(\)\{\}\#\@\*\&]', ' ', clean_title).strip()
            clean_title = re.sub(r'\s+', ' ', clean_title).strip()

            clean_slug = re.sub(r'[^a-zA-Z0-9]+', '_', clean_title.lower()).strip('_')
            if clean_slug:
                first_ch = clean_slug[0]
                s_url = f"https://v3.sg.media-imdb.com/suggestion/titles/{first_ch}/{clean_slug}.json"
                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"}
                try:
                    timeout = aiohttp.ClientTimeout(total=3.5, connect=1.5, sock_read=2.0)
                    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                        async with session.get(s_url) as resp:
                            if resp.status == 200:
                                s_data = await resp.json(content_type=None)
                                items = s_data.get("d") or []
                                if items:
                                    if bulk:
                                        class MockMovie(dict):
                                            def __init__(self, d):
                                                super().__init__(d)
                                                self.movieID = re.sub(r"^tt", "", d.get("id", ""))
                                                self.data = d
                                            def __getitem__(self, k):
                                                return self.get(k)
                                        return [MockMovie({'title': item.get('l'), 'year': item.get('y'), 'kind': 'movie', 'id': item.get('id')}) for item in items if item.get('id')]

                                    best_item = None
                                    if year:
                                        for it in items:
                                            if str(it.get("y", "")) == str(year):
                                                best_item = it
                                                break
                                    if not best_item:
                                        best_item = items[0]

                                    p_url = best_item.get("i", {}).get("imageUrl") if isinstance(best_item.get("i"), dict) else None
                                    clean_tt = best_item.get("id")
                                    q_type = str(best_item.get("qid") or best_item.get("q") or "").lower()
                                    is_tv = any(k in q_type for k in ["tv", "series"])
                                    kind = "tv series" if is_tv else "movie"

                                    if p_url or clean_tt:
                                        res_dict = {
                                            'title': best_item.get("l") or clean_title,
                                            'votes': None,
                                            'aka': None,
                                            'seasons': None,
                                            'box_office': None,
                                            'localized_title': best_item.get("l"),
                                            'kind': kind,
                                            'imdb_id': clean_tt,
                                            'cast': best_item.get("s"),
                                            'runtime': None,
                                            'countries': None,
                                            'certificates': None,
                                            'languages': None,
                                            'original_language': None,
                                            'director': None,
                                            'writer': None,
                                            'producer': None,
                                            'composer': None,
                                            'cinematographer': None,
                                            'music_team': None,
                                            'distributors': None,
                                            'release_date': str(best_item.get("y") or year or "N/A"),
                                            'year': best_item.get("y") or year,
                                            'genres': "Drama",
                                            'poster': p_url,
                                            'plot': best_item.get("s", ""),
                                            'rating': "7.5",
                                            'url': f'https://www.imdb.com/title/{clean_tt}' if clean_tt else None
                                        }
                                        if clean_tt:
                                            try:
                                                imdb_web_url = f"https://www.imdb.com/title/{clean_tt}/"
                                                async with session.get(imdb_web_url) as page_resp:
                                                    if page_resp.status == 200:
                                                        page_html = await page_resp.text()
                                                        rm = re.search(r'data-testid="hero-rating-bar__aggregate-rating__score"[^>]*>(\d+\.?\d*)', page_html) or re.search(r'"ratingValue":\s*"([^"]+)"', page_html) or re.search(r'"aggregateRating":\s*\{[^}]*"ratingValue":\s*([0-9\.]+)', page_html)
                                                        if rm:
                                                            res_dict['rating'] = rm.group(1).strip()
                                                        vm = re.search(r'"ratingCount":\s*(\d+)', page_html) or re.search(r'data-testid="hero-rating-bar__aggregate-rating__count"[^>]*>([^<]+)</span>', page_html)
                                                        if vm:
                                                            res_dict['votes'] = vm.group(1).strip()
                                                        dm = re.search(r'data-testid="title-details-releasedate"[^>]*>(?:<[^>]+>)*\s*<a[^>]*>([^<]+)</a>', page_html) or re.search(r'"datePublished":\s*"([^"]+)"', page_html)
                                                        if dm:
                                                            res_dict['release_date'] = dm.group(1).strip()
                                                        lm = re.search(r'data-testid="title-details-languages"[^>]*>(?:<[^>]+>)*\s*<a[^>]*>([^<]+)</a>', page_html) or re.search(r'href=["\']/search/title/\?primary_language=([^"&]+)', page_html)
                                                        if lm:
                                                            res_dict['languages'] = [lm.group(1).strip()]
                                                            res_dict['original_language'] = normalize_language_name(lm.group(1).strip())
                                                        if not res_dict.get('poster'):
                                                            img_m = re.search(r'<meta property="og:image" content="([^"]+)"', page_html)
                                                            if img_m:
                                                                res_dict['poster'] = img_m.group(1).strip()
                                            except Exception:
                                                pass
                                        if res_dict.get('poster'):
                                            return res_dict
                except Exception as se:
                    logger.debug(f"[FAST IMDB SUGGESTION LOOKUP ERROR] {se}")

        # ── 2. Fast Public TMDB lookup (if enabled and not explicit tt ID) ───────────
        if TMDB_DATA and not id and not imdb_url_match:
            try:
                tmdb_res = await get_public_tmdb_poster(query, bulk=bulk, id=id, file=file)
                if tmdb_res:
                    return tmdb_res
            except Exception as te:
                logger.warning(f"Public TMDB lookup error: {te}")

        if id or (imdb_url_match and not bulk):
            if imdb_url_match:
                movieid = re.sub(r"^tt", "", imdb_url_match.group(1).strip(), flags=re.IGNORECASE)
            else:
                movieid = re.sub(r"^tt", "", query_str, flags=re.IGNORECASE)

            clean_tt = f"tt{movieid}"

            # Fast IMDb Suggestion API by ID (~100ms)
            try:
                s_url = f"https://v3.sg.media-imdb.com/suggestion/titles/t/{clean_tt}.json"
                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                page_data = await asyncio.to_thread(_fetch_url_sync, s_url)
                if page_data:
                    import json as _json
                    s_data = _json.loads(page_data)
                    if "d" in s_data and s_data["d"]:
                        item = s_data["d"][0]
                        q_type = str(item.get("qid") or item.get("q") or "").lower()
                        is_tv = any(k in q_type for k in ["tv", "series"])
                        kind = "tv series" if is_tv else "movie"
                        poster_url = item.get("i", {}).get("imageUrl") if isinstance(item.get("i"), dict) else None
                        return {
                            'title': item.get("l"),
                            'votes': None,
                            'aka': None,
                            'seasons': None,
                            'box_office': None,
                            'localized_title': item.get("l"),
                            'kind': kind,
                            'imdb_id': item.get("id", clean_tt),
                            'cast': item.get("s"),
                            'runtime': None,
                            'countries': None,
                            'certificates': None,
                            'languages': None,
                            'director': None,
                            'writer': None,
                            'producer': None,
                            'composer': None,
                            'cinematographer': None,
                            'music_team': None,
                            'distributors': None,
                            'release_date': str(item.get("y", "N/A")),
                            'year': item.get("y"),
                            'genres': "Drama",
                            'poster': poster_url,
                            'plot': item.get("s", ""),
                            'rating': "7.5",
                            'url': f'https://www.imdb.com/title/{clean_tt}'
                        }
            except Exception as se:
                logger.warning(f"Fast IMDb suggestion API lookup failed for {clean_tt}: {se}")

            # Direct IMDb HTML Scraper by ID (~200ms)
            try:
                imdb_web_url = f"https://www.imdb.com/title/{clean_tt}/"
                page_html = await asyncio.to_thread(_fetch_url_sync, imdb_web_url)
                if page_html:
                    import html as _html
                    t_m = re.search(r'<meta property="og:title" content="([^"]+)"', page_html)
                    if t_m:
                        raw_title = _html.unescape(t_m.group(1))
                        c_title = re.sub(r'\s*-\s*IMDb.*$', '', raw_title).strip()
                        y_m = re.search(r'\((\d{4})\)', c_title)
                        y_val = y_m.group(1) if y_m else None
                        c_title = re.sub(r'\s*\(\d{4}\)\s*$', '', c_title).strip()

                        img_m = re.search(r'<meta property="og:image" content="([^"]+)"', page_html)
                        p_val = img_m.group(1) if img_m else None

                        desc_m = re.search(r'<meta property="og:description" content="([^"]+)"', page_html)
                        plot_val = _html.unescape(desc_m.group(1)) if desc_m else ""

                        is_tv = any(k in page_html.lower() for k in ['"type":"tvseries"', '"type":"tvepisode"', 'tv series'])
                        kind = "tv series" if is_tv else "movie"

                        orig_l = None
                        lm = re.search(r'data-testid=["\']title-details-languages["\'][^>]*>(?:<[^>]+>)*\s*<a[^>]*>([^<]+)</a>', page_html, re.I) or re.search(r'href=["\']/search/title/\?primary_language=([^"&]+)', page_html, re.I) or re.search(r'["\']inLanguage["\']\s*:\s*["\']([^"\']+)["\']', page_html, re.I)
                        if lm:
                            orig_l = normalize_language_name(lm.group(1).strip())

                        return {
                            'title': c_title,
                            'votes': None,
                            'aka': None,
                            'seasons': None,
                            'box_office': None,
                            'localized_title': c_title,
                            'kind': kind,
                            'imdb_id': clean_tt,
                            'cast': None,
                            'runtime': None,
                            'countries': None,
                            'certificates': None,
                            'languages': None,
                            'original_language': orig_l,
                            'director': None,
                            'writer': None,
                            'producer': None,
                            'composer': None,
                            'cinematographer': None,
                            'music_team': None,
                            'distributors': None,
                            'release_date': str(y_val or "N/A"),
                            'year': y_val,
                            'genres': "Drama",
                            'poster': p_val,
                            'plot': plot_val,
                            'rating': "7.5",
                            'url': imdb_web_url
                        }
            except Exception as he:
                logger.warning(f"Direct IMDb HTML scraper lookup failed for {clean_tt}: {he}")

        else:
            query = query_str.lower()
            title = query
            year = re.findall(r'[1-2]\d{3}$', query, re.IGNORECASE)
            if year:
                year = list_to_str(year[:1])
                title = (query.replace(year, "")).strip()
            elif file is not None:
                year = re.findall(r'[1-2]\d{3}', str(file), re.IGNORECASE)
                if year:
                    year = list_to_str(year[:1]) 
            else:
                year = None

            movieid = None
            try:
                clean_q = re.sub(r"[^a-zA-Z0-9\s]", "", title).strip()
                if clean_q:
                    clean_slug = re.sub(r'[^a-zA-Z0-9]+', '_', clean_q.lower()).strip('_')
                    if clean_slug:
                        first_ch = clean_slug[0]
                        s_url = f"https://v3.sg.media-imdb.com/suggestion/titles/{first_ch}/{clean_slug}.json"
                        page_data = await asyncio.to_thread(_fetch_url_sync, s_url)
                        if page_data:
                            import json as _json
                            s_data = _json.loads(page_data)
                            if "d" in s_data and s_data["d"]:
                                first_match = s_data["d"][0]
                                if bulk:
                                    class MockMovie(dict):
                                        def __init__(self, d):
                                            super().__init__(d)
                                            self.movieID = re.sub(r"^tt", "", d.get("id", ""))
                                            self.data = d
                                        def __getitem__(self, k):
                                            return self.get(k)
                                    return [MockMovie({'title': item.get('l'), 'year': item.get('y'), 'kind': 'movie', 'id': item.get('id')}) for item in s_data["d"] if item.get('id')]
                                movieid = re.sub(r"^tt", "", str(first_match.get("id", "")))
            except Exception as fe:
                logger.warning(f"IMDb suggestion search failed for '{title}': {fe}")

            if not movieid and imdb is not None:
                try:
                    search_results = await asyncio.wait_for(
                        asyncio.to_thread(imdb.search_movie, title.lower(), results=10),
                        timeout=5.0
                    )
                    if search_results:
                        if year:
                            filtered = list(filter(lambda k: str(k.get('year')) == str(year), search_results))
                            if not filtered:
                                filtered = search_results
                        else:
                            filtered = search_results
                        candidates = list(filter(lambda k: k.get('kind') in ['movie', 'tv series', 'episode'], filtered))
                        if not candidates:
                            candidates = filtered
                        if bulk:
                            return candidates
                        if candidates:
                            movieid = getattr(candidates[0], "movieID", None) or candidates[0].get("imdbID")
                except Exception as se:
                    logger.warning(f"Cinemagoer search_movie error for '{title}': {se}")

            if not movieid:
                return None

        movie = None
        if imdb is not None:
            try:
                movie = await asyncio.wait_for(
                    asyncio.to_thread(imdb.get_movie, movieid),
                    timeout=8.0
                )
            except Exception as e:
                logger.warning(f"Cinemagoer get_movie error for {movieid}: {e}")

        if movie and movie.get("title"):
            if movie.get("original air date"):
                date = movie["original air date"]
            elif movie.get("year"):
                date = movie.get("year")
            else:
                date = "N/A"
            plot = ""
            if not LONG_IMDB_DESCRIPTION:
                plot = movie.get('plot')
                if plot and len(plot) > 0:
                    plot = plot[0]
            else:
                plot = movie.get('plot outline')
            if plot and len(plot) > 800:
                plot = plot[0:800] + "..."

            cin_langs = movie.get("languages") or []
            orig_l = None
            if isinstance(cin_langs, list) and cin_langs:
                orig_l = normalize_language_name(cin_langs[0])
            elif isinstance(cin_langs, str) and cin_langs:
                orig_l = normalize_language_name(cin_langs.split(",")[0].strip())

            return {
                'title': movie.get('title'),
                'votes': movie.get('votes'),
                "aka": list_to_str(movie.get("akas")),
                "seasons": movie.get("number of seasons"),
                "box_office": movie.get('box office'),
                'localized_title': movie.get('localized title'),
                'kind': movie.get("kind"),
                "imdb_id": f"tt{movie.get('imdbID') or movieid}",
                "cast": list_to_str(movie.get("cast")),
                "runtime": list_to_str(movie.get("runtimes")),
                "countries": list_to_str(movie.get("countries")),
                "certificates": list_to_str(movie.get("certificates")),
                "languages": list_to_str(movie.get("languages")),
                "original_language": orig_l,
                "director": list_to_str(movie.get("director")),
                "writer": list_to_str(movie.get("writer")),
                "producer": list_to_str(movie.get("producer")),
                "composer": list_to_str(movie.get("composer")),
                "cinematographer": list_to_str(movie.get("cinematographer")),
                "music_team": list_to_str(movie.get("music department")),
                "distributors": list_to_str(movie.get("distributors")),
                'release_date': str(date),
                'year': movie.get('year'),
                'genres': list_to_str(movie.get("genres")),
                'poster': movie.get('full-size cover url') or movie.get('cover url'),
                'plot': plot or "",
                'rating': str(movie.get("rating") or ""),
                'url': f'https://www.imdb.com/title/tt{movieid}'
            }

        # ── Fallback: IMDb Suggestion API by ID ─────────────────────────────────────
        try:
            clean_tt = f"tt{movieid}"
            url = f"https://v3.sg.media-imdb.com/suggestion/titles/t/{clean_tt}.json"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as session:
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if "d" in data and len(data["d"]) > 0:
                            item = data["d"][0]
                            q_type = str(item.get("qid") or item.get("q") or "").lower()
                            is_tv = any(k in q_type for k in ["tv", "series"])
                            kind = "tv series" if is_tv else "movie"
                            poster_url = item.get("i", {}).get("imageUrl") if isinstance(item.get("i"), dict) else None
                            return {
                                'title': item.get("l"),
                                'votes': None,
                                'aka': None,
                                'seasons': None,
                                'box_office': None,
                                'localized_title': item.get("l"),
                                'kind': kind,
                                'imdb_id': item.get("id", clean_tt),
                                'cast': item.get("s"),
                                'runtime': None,
                                'countries': None,
                                'certificates': None,
                                'languages': None,
                                'director': None,
                                'writer': None,
                                'producer': None,
                                'composer': None,
                                'cinematographer': None,
                                'music_team': None,
                                'distributors': None,
                                'release_date': str(item.get("y", "N/A")),
                                'year': item.get("y"),
                                'genres': "Drama",
                                'poster': poster_url,
                                'plot': item.get("s", ""),
                                'rating': "7.5",
                                'url': f'https://www.imdb.com/title/{clean_tt}'
                            }
        except Exception as e:
            logger.warning(f"IMDb suggestion API fallback failed for {movieid}: {e}")

        # ── Fallback: Direct IMDb HTML Meta-Tag Scraper ───────────────────────────
        try:
            clean_tt = f"tt{movieid}"
            imdb_web_url = f"https://www.imdb.com/title/{clean_tt}/"
            page_html = await asyncio.to_thread(_fetch_url_sync, imdb_web_url)
            if page_html:
                import html as _html
                # Title
                t_m = re.search(r'<meta property="og:title" content="([^"]+)"', page_html)
                if t_m:
                    raw_title = _html.unescape(t_m.group(1))
                    # Remove " - IMDb" and trailing year/parentheses
                    c_title = re.sub(r'\s*-\s*IMDb.*$', '', raw_title).strip()
                    y_m = re.search(r'\((\d{4})\)', c_title)
                    y_val = y_m.group(1) if y_m else None
                    c_title = re.sub(r'\s*\(\d{4}\)\s*$', '', c_title).strip()

                    # Poster
                    img_m = re.search(r'<meta property="og:image" content="([^"]+)"', page_html)
                    p_val = img_m.group(1) if img_m else None

                    # Description / Plot
                    desc_m = re.search(r'<meta property="og:description" content="([^"]+)"', page_html)
                    plot_val = _html.unescape(desc_m.group(1)) if desc_m else ""

                    is_tv = any(k in page_html.lower() for k in ['"type":"tvseries"', '"type":"tvepisode"', 'tv series'])
                    kind = "tv series" if is_tv else "movie"

                    orig_l = None
                    lm = re.search(r'data-testid=["\']title-details-languages["\'][^>]*>(?:<[^>]+>)*\s*<a[^>]*>([^<]+)</a>', page_html, re.I) or re.search(r'href=["\']/search/title/\?primary_language=([^"&]+)', page_html, re.I) or re.search(r'["\']inLanguage["\']\s*:\s*["\']([^"\']+)["\']', page_html, re.I)
                    if lm:
                        orig_l = normalize_language_name(lm.group(1).strip())

                    return {
                        'title': c_title,
                        'votes': None,
                        'aka': None,
                        'seasons': None,
                        'box_office': None,
                        'localized_title': c_title,
                        'kind': kind,
                        'imdb_id': clean_tt,
                        'cast': None,
                        'runtime': None,
                        'countries': None,
                        'certificates': None,
                        'languages': None,
                        'original_language': orig_l,
                        'director': None,
                        'writer': None,
                        'producer': None,
                        'composer': None,
                        'cinematographer': None,
                        'music_team': None,
                        'distributors': None,
                        'release_date': str(y_val or "N/A"),
                        'year': y_val,
                        'genres': "Drama",
                        'poster': p_val,
                        'plot': plot_val,
                        'rating': "7.5",
                        'url': imdb_web_url
                    }
        except Exception as he:
            logger.warning(f"Direct IMDb HTML scraper fallback failed for {movieid}: {he}")

        return None
    except Exception as e:
        logger.error(f"get_poster unexpected error for query='{query}': {e}")
        return None


async def fetch_media_original_language(title: str, year: str | int = None, imdb_id: str = None, tmdb_id: str = None) -> str | None:
    """
    Intelligently discovers and returns the standardized original language of a movie/series
    from TMDB, IMDb, Google, or search engine snippets.
    """
    import urllib.parse
    import html as _html

    clean_title = re.sub(r"[^\w\s]", " ", str(title or "")).strip()
    clean_year = str(year).strip() if year and str(year).strip() not in ("N/A", "None", "0", "") else None

    # 1. Direct TMDB Lookup (by tmdb_id)
    if tmdb_id and str(tmdb_id).strip() not in ("0", "None", "N/A", ""):
        try:
            res = await get_tmdb_public_metadata(f"https://www.themoviedb.org/movie/{tmdb_id}")
            if res and res.get("original_language"):
                return normalize_language_name(res["original_language"])
            res_tv = await get_tmdb_public_metadata(f"https://www.themoviedb.org/tv/{tmdb_id}")
            if res_tv and res_tv.get("original_language"):
                return normalize_language_name(res_tv["original_language"])
        except Exception as e:
            logger.debug(f"[FETCH ORIG LANG] TMDB direct error: {e}")

    # 2. Direct IMDb Lookup (by imdb_id)
    if imdb_id and str(imdb_id).startswith("tt"):
        try:
            res_imdb = await get_imdb_public_metadata(str(imdb_id))
            if res_imdb and res_imdb.get("original_language"):
                return normalize_language_name(res_imdb["original_language"])
        except Exception as e:
            logger.debug(f"[FETCH ORIG LANG] IMDb direct error: {e}")

    # 3. TMDB Public Search by Title
    if clean_title:
        try:
            q_search = f"{clean_title} {clean_year}" if clean_year else clean_title
            tmdb_res = await get_public_tmdb_poster(q_search)
            if tmdb_res and tmdb_res.get("original_language"):
                return normalize_language_name(tmdb_res["original_language"])
        except Exception as e:
            logger.debug(f"[FETCH ORIG LANG] TMDB search error: {e}")

    # 4. IMDb Suggestion / Scraping by Title
    if clean_title:
        try:
            q_search = f"{clean_title} {clean_year}" if clean_year else clean_title
            imdb_res = await get_poster(q_search)
            if imdb_res and imdb_res.get("original_language"):
                return normalize_language_name(imdb_res["original_language"])
            if imdb_res and imdb_res.get("languages"):
                raw_langs = imdb_res["languages"]
                if isinstance(raw_langs, str) and raw_langs:
                    first_l = raw_langs.split(",")[0].strip()
                    norm = normalize_language_name(first_l)
                    if norm:
                        return norm
        except Exception as e:
            logger.debug(f"[FETCH ORIG LANG] IMDb get_poster error: {e}")

    # 5. Search Engine / Web Fallback (DuckDuckGo / Google Search snippet)
    if clean_title:
        try:
            search_query = f"{clean_title} {clean_year or ''} movie series language wikipedia"
            ddg_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(search_query)}"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            html_text = await asyncio.to_thread(_fetch_url_sync, ddg_url)
            if html_text:
                known_langs = [
                    "Malayalam", "Tamil", "Telugu", "Hindi", "Kannada", "English",
                    "Korean", "Japanese", "Spanish", "French", "German", "Chinese",
                    "Italian", "Russian", "Arabic", "Portuguese", "Turkish", "Thai",
                    "Bengali", "Marathi", "Punjabi", "Gujarati"
                ]
                text_lower = html_text.lower()
                for kl in known_langs:
                    pattern = rf"\b(?:language|in|original language|original)\s*[:\-]?\s*{kl.lower()}\b"
                    if re.search(pattern, text_lower):
                        return kl
                    if rf"{kl.lower()}-language" in text_lower or rf"{kl.lower()} cinema" in text_lower:
                        return kl
        except Exception as e:
            logger.debug(f"[FETCH ORIG LANG] Web search fallback error: {e}")

    return None

async def broadcast_messages(user_id, message):
    try:
        await message.copy(chat_id=user_id)
        return True, "Success"
    except FloodWait as e:
        await asyncio.sleep(e.x)
        return await broadcast_messages(user_id, message)
    except InputUserDeactivated:
        await db.delete_user(int(user_id))
        logging.info(f"{user_id}-Removed from Database, since deleted account.")
        return False, "Deleted"
    except UserIsBlocked:
        await db.delete_user(int(user_id))
        logging.info(f"{user_id} -Blocked the bot.")
        return False, "Blocked"
    except PeerIdInvalid:
        await db.delete_user(int(user_id))
        logging.info(f"{user_id} - PeerIdInvalid")
        return False, "Error"
    except Exception as e:
        return False, "Error"

async def broadcast_messages_group(chat_id, message):
    try:
        kd = await message.copy(chat_id=chat_id)
        try:
            await kd.pin()
        except:
            pass
        return True, "Success"
    except FloodWait as e:
        await asyncio.sleep(e.x)
        return await broadcast_messages_group(chat_id, message)
    except Exception as e:
        return False, "Error"
    
async def search_gagala(text):
    usr_agent = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/61.0.3163.100 Safari/537.36'
    }
    text = text.replace(" ", '+')
    url = f'https://www.google.com/search?q={text}'
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=usr_agent, timeout=aiohttp.ClientTimeout(total=6)) as response:
                if response.status == 200:
                    text_content = await response.text()
                    if BeautifulSoup:
                        soup = BeautifulSoup(text_content, 'html.parser')
                        titles = soup.find_all('h3')
                        return [title.getText() for title in titles]
    except Exception as e:
        logger.warning(f"[SEARCH GAGALA ERROR] {e}")
    return []


_RELEASE_LOOKUP_CACHE: dict[str, tuple[float, dict | None]] = {}


def _ddg_extract_snippets(html_text: str) -> list[str]:
    """Extract clean text snippets (title + body) from DuckDuckGo HTML or Lite pages."""
    if not html_text:
        return []
    snippets = []
    if BeautifulSoup is not None:
        try:
            soup = BeautifulSoup(html_text, "html.parser")
            # html.duckduckgo.com
            for res in soup.select(".result"):
                t_el = res.select_one(".result__title, .result__a")
                s_el = res.select_one(".result__snippet")
                t_txt = t_el.get_text(" ", strip=True) if t_el else ""
                s_txt = s_el.get_text(" ", strip=True) if s_el else ""
                combined = f"{t_txt} — {s_txt}".strip(" —")
                if combined:
                    snippets.append(combined)
            # lite.duckduckgo.com
            if not snippets:
                for el in soup.select(".result-snippet, td.result-snippet"):
                    txt = el.get_text(" ", strip=True)
                    if txt:
                        snippets.append(txt)
        except Exception:
            pass
    if not snippets:
        cleaned = re.sub(r"<[^>]+>", " ", html_text)
        cleaned = re.sub(r"\s+", " ", cleaned)
        if cleaned:
            snippets.append(cleaned[:4000])
    return snippets[:10]


def _rss_extract_snippets(xml_text: str) -> list[tuple[str, int | None]]:
    """Extract (snippet_text, pub_year) pairs from Bing/Google News RSS XML."""
    if not xml_text:
        return []
    import xml.etree.ElementTree as ET
    import html as _html
    out = []
    try:
        root = ET.fromstring(xml_text)
        for item in root.findall(".//item")[:12]:
            t_txt = _html.unescape(item.findtext("title") or "").strip()
            d_raw = _html.unescape(item.findtext("description") or "")
            d_txt = re.sub(r"<[^>]+>", " ", d_raw)
            d_txt = re.sub(r"\s+", " ", d_txt).strip()
            pub_raw = item.findtext("pubDate") or ""
            ym = re.search(r"\b(20[1-3]\d)\b", pub_raw)
            pub_year = int(ym.group(1)) if ym else None
            combined = f"{t_txt} — {d_txt}".strip(" —") if d_txt and d_txt.lower() != t_txt.lower() else t_txt
            if combined:
                out.append((combined, pub_year))
    except Exception:
        pass
    return out


def _extract_dates_with_context(text: str, default_year: int | None = None) -> list[tuple[date, str, str]]:
    """
    Find concrete calendar dates inside `text` along with a small surrounding context window.
    When `default_year` is provided, also matches month+day dates without explicit year (e.g. "December 4").
    Returns list of (date_obj, pretty_str, context_lower).
    """
    months_map = {
        "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
        "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6,
        "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
        "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
    }
    found = []
    seen = set()
    used_spans = []

    def _overlaps(s: int, e: int) -> bool:
        return any(not (e <= us or s >= ue) for us, ue in used_spans)

    # 1. "15 August 2026" or "15 Aug 2026"
    p_dmy = re.compile(r"\b(\d{1,2})\s+(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s*,?\s*(20[1-3]\d)\b", re.I)
    for m in p_dmy.finditer(text):
        try:
            d, mon_s, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
            mon = months_map.get(mon_s)
            if mon:
                dt = date(y, mon, d)
                used_spans.append((m.start(), m.end()))
                if dt not in seen:
                    seen.add(dt)
                    ctx = text[max(0, m.start() - 80):min(len(text), m.end() + 80)].lower()
                    found.append((dt, dt.strftime("%d %b %Y"), ctx))
        except Exception:
            pass

    # 2. "August 15, 2026" or "Aug 15 2026"
    p_mdy = re.compile(r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{1,2})\s*,?\s*(20[1-3]\d)\b", re.I)
    for m in p_mdy.finditer(text):
        try:
            mon_s, d, y = m.group(1).lower(), int(m.group(2)), int(m.group(3))
            mon = months_map.get(mon_s)
            if mon:
                dt = date(y, mon, d)
                used_spans.append((m.start(), m.end()))
                if dt not in seen:
                    seen.add(dt)
                    ctx = text[max(0, m.start() - 80):min(len(text), m.end() + 80)].lower()
                    found.append((dt, dt.strftime("%d %b %Y"), ctx))
        except Exception:
            pass

    # 3. Yearless "December 4" or "4 December" when default_year (e.g. RSS pubDate year) is known
    if default_year:
        p_md = re.compile(r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{1,2})\b", re.I)
        for m in p_md.finditer(text):
            if _overlaps(m.start(), m.end()):
                continue
            try:
                mon_s, d = m.group(1).lower(), int(m.group(2))
                mon = months_map.get(mon_s)
                if mon and 1 <= d <= 31:
                    dt = date(default_year, mon, d)
                    used_spans.append((m.start(), m.end()))
                    if dt not in seen:
                        seen.add(dt)
                        ctx = text[max(0, m.start() - 80):min(len(text), m.end() + 80)].lower()
                        found.append((dt, dt.strftime("%d %b %Y"), ctx))
            except Exception:
                pass

        p_dm = re.compile(r"\b(\d{1,2})\s+(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b", re.I)
        for m in p_dm.finditer(text):
            if _overlaps(m.start(), m.end()):
                continue
            try:
                d, mon_s = int(m.group(1)), m.group(2).lower()
                mon = months_map.get(mon_s)
                if mon and 1 <= d <= 31:
                    dt = date(default_year, mon, d)
                    used_spans.append((m.start(), m.end()))
                    if dt not in seen:
                        seen.add(dt)
                        ctx = text[max(0, m.start() - 80):min(len(text), m.end() + 80)].lower()
                        found.append((dt, dt.strftime("%d %b %Y"), ctx))
            except Exception:
                pass

    return found


async def lookup_movie_release_info(query: str) -> dict | None:
    """
    Use Bing News RSS, Google News RSS, IMDb Suggestion API, TMDB Public Search,
    and DuckDuckGo fallback to check theatrical release status, release date,
    OTT release date, and OTT platform when a requested movie/series is not in DB.
    Results are cached in memory for 6 hours. Returns None if nothing reliable is detected.
    """
    import time
    import urllib.parse

    raw_q = str(query or "").strip()
    clean_q = re.sub(r"\s+", " ", re.sub(r"[^\w\s\-']", " ", raw_q)).strip()
    if not clean_q or len(clean_q) < 2:
        return None

    cache_key = clean_q.lower()
    now_ts = time.time()
    cached = _RELEASE_LOOKUP_CACHE.get(cache_key)
    if cached and (now_ts - cached[0]) < 21600:
        return cached[1]

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    async def _fetch_rss(url: str) -> list[tuple[str, int | None]]:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=4.5)) as session:
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        body = await resp.text()
                        return _rss_extract_snippets(body)
        except Exception:
            pass
        return []

    async def _fetch_ddg(q_str: str) -> list[tuple[str, int | None]]:
        urls = [
            f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(q_str)}",
            f"https://lite.duckduckgo.com/lite/?q={urllib.parse.quote(q_str)}",
        ]
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3.5)) as session:
                for u in urls:
                    try:
                        async with session.get(u, headers=headers) as resp:
                            if resp.status == 200:
                                body = await resp.text()
                                snips = _ddg_extract_snippets(body)
                                if snips:
                                    return [(s, None) for s in snips]
                    except Exception:
                        continue
        except Exception:
            pass
        return []

    async def _fetch_imdb_sug(q_str: str) -> dict | None:
        slug_source = re.sub(r"\b(19\d\d|20\d\d)\b", "", q_str).strip()
        if not slug_source:
            slug_source = q_str
        first_c = re.sub(r"[^a-z0-9]", "", slug_source.lower())
        if not first_c:
            return None
        url = f"https://v3.sg.media-imdb.com/suggestion/{first_c[0]}/{urllib.parse.quote(slug_source.lower())}.json"
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3.5)) as session:
                async with session.get(url, headers={"User-Agent": "Mozilla/5.0"}) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        items = data.get("d") or []
                        for item in items:
                            if item.get("id", "").startswith("tt"):
                                return item
        except Exception:
            pass
        return None

    async def _fetch_tmdb_sug(q_str: str) -> dict | None:
        try:
            res = await asyncio.wait_for(get_public_tmdb_poster(q_str, bulk=True), timeout=4.5)
            if isinstance(res, list) and res:
                return dict(res[0])
        except Exception:
            pass
        return None

    bing_rel_url = f"https://www.bing.com/news/search?q={urllib.parse.quote(clean_q + ' movie release date')}&format=rss"
    bing_ott_url = f"https://www.bing.com/news/search?q={urllib.parse.quote(clean_q + ' OTT release date')}&format=rss"
    gnews_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(clean_q + ' movie release OTT')}&hl=en-IN&gl=IN&ceid=IN:en"

    bing_rel, bing_ott, gnews_snips, imdb_item, tmdb_item = await asyncio.gather(
        _fetch_rss(bing_rel_url),
        _fetch_rss(bing_ott_url),
        _fetch_rss(gnews_url),
        _fetch_imdb_sug(clean_q),
        _fetch_tmdb_sug(clean_q),
        return_exceptions=True
    )
    if isinstance(bing_rel, Exception):
        bing_rel = []
    if isinstance(bing_ott, Exception):
        bing_ott = []
    if isinstance(gnews_snips, Exception):
        gnews_snips = []
    if isinstance(imdb_item, Exception):
        imdb_item = None
    if isinstance(tmdb_item, Exception):
        tmdb_item = None

    rel_snips = list(bing_rel or [])
    ott_snips = list(bing_ott or []) + list(gnews_snips or [])

    if not rel_snips and not ott_snips:
        ddg_rel, ddg_ott = await asyncio.gather(
            _fetch_ddg(f"{clean_q} movie release date"),
            _fetch_ddg(f"{clean_q} movie OTT release date platform"),
            return_exceptions=True
        )
        if not isinstance(ddg_rel, Exception):
            rel_snips.extend(ddg_rel or [])
        if not isinstance(ddg_ott, Exception):
            ott_snips.extend(ddg_ott or [])

    tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9]{3,}", clean_q) if not re.match(r"^(19|20)\d\d$", t)]
    phrase_low = re.sub(r"\s+", " ", clean_q.lower()).strip()

    def _matches_query(s: str) -> bool:
        if not tokens:
            return True
        sl = s.lower()
        if phrase_low in sl:
            return True
        if len(tokens) == 1:
            return tokens[0] in sl
        matched_cnt = sum(1 for t in tokens if t in sl)
        req_cnt = len(tokens) if len(tokens) <= 2 else (len(tokens) - 1)
        return matched_cnt >= req_cnt

    rel_filtered = [(s, py) for (s, py) in rel_snips if _matches_query(s)]
    ott_filtered = [(s, py) for (s, py) in ott_snips if _matches_query(s)]

    # Inject TMDB search release date snippet if title matches
    if isinstance(tmdb_item, dict) and tmdb_item.get("release_date"):
        t_title = str(tmdb_item.get("title") or "")
        if _matches_query(t_title):
            rel_filtered.append((f"{t_title} theatrical release date {tmdb_item['release_date']}", None))

    today = datetime.now(pytz.timezone("Asia/Kolkata")).date()

    ott_platforms = [
        ("JioHotstar", r"\bjio\s*hotstar\b"),
        ("Disney+ Hotstar", r"\b(?:disney\+?\s*hotstar|hotstar)\b"),
        ("Amazon Prime Video", r"\b(?:amazon\s*prime(?:\s*video)?|prime\s*video)\b"),
        ("Netflix", r"\bnetflix\b"),
        ("SonyLIV", r"\bsony\s*liv\b"),
        ("ZEE5", r"\bzee\s*5\b"),
        ("ManoramaMax", r"\bmanorama\s*max\b"),
        ("Sun NXT", r"\bsun\s*nxt\b"),
        ("Aha", r"\baha\s*(?:video|ott)?\b"),
        ("Saina Play", r"\bsaina\s*play\b"),
        ("Apple TV+", r"\bapple\s*tv\+?\b"),
        ("Hoichoi", r"\bhoichoi\b"),
        ("Lionsgate Play", r"\blionsgate\s*play\b"),
        ("MX Player", r"\bmx\s*player\b"),
    ]

    ott_kw = r"(?:ott|stream(?:ing)?|digital|premiere|debut|netflix|prime|hotstar|sony\s*liv|zee\s*5|manoramamax|sun\s*nxt|aha|saina)"
    theatrical_kw = r"(?:theat(?:er|re)|cinema|worldwide|release[sd]?|slated|scheduled|hit screens|box\s*office)"

    theatrical_future = []
    theatrical_past = []
    ott_future = []
    ott_past = []

    for s, py in rel_filtered + ott_filtered:
        is_rel_src = any(rs == s for rs, _ in rel_filtered)
        for dt, pretty, ctx in _extract_dates_with_context(s, default_year=py):
            is_ott_ctx = bool(re.search(ott_kw, ctx))
            if is_ott_ctx:
                if dt > today:
                    ott_future.append((dt, pretty))
                else:
                    ott_past.append((dt, pretty))
            elif re.search(theatrical_kw, ctx) or is_rel_src:
                if dt > today:
                    theatrical_future.append((dt, pretty))
                else:
                    theatrical_past.append((dt, pretty))

    ott_platform_found = None
    plat_scores: dict[str, int] = {}
    roundup_rx = re.compile(r"\b(\d+\s+new\s+movies|ott\s+releases\s+(?:this\s+week|december|january|february|march|april|may|june|july|august|september|october|november)|and\s+more\s+on)\b", re.I)
    for s, _ in (ott_filtered + rel_filtered):
        weight = 1 if roundup_rx.search(s) else 3
        for plat_name, plat_rx in ott_platforms:
            if re.search(plat_rx, s, re.I):
                plat_scores[plat_name] = plat_scores.get(plat_name, 0) + weight
    if plat_scores:
        ott_platform_found = max(plat_scores.items(), key=lambda kv: kv[1])[0]

    all_snips_low = [s.lower() for s, _ in (rel_filtered + ott_filtered)]

    unreleased_signals = any(re.search(
        r"\b(not yet released|yet to be released|upcoming\b[^.!?\n]{0,20}\b(?:movie|film|series)|slated (?:to|for) release|scheduled (?:to|for) release|in post-production|currently filming|releasing soon|hits theatres)\b",
        sl
    ) for sl in all_snips_low)
    ott_unannounced = any(re.search(
        r"\b(yet to be announced|not yet released on ott|awaiting ott|ott release date[^.!?\n]{0,30}\b(?:awaited|soon|tba|yet to be))\b",
        sl
    ) for sl in all_snips_low)
    ott_streaming_now = any(re.search(
        r"\b(now streaming|available to stream|streaming now|started streaming|released on ott|makes its [^.!?\n]{0,25} debut on|to premiere [^.!?\n]{0,25} on)\b",
        sl
    ) for sl in all_snips_low)

    imdb_year = None
    display_title = clean_q.title()
    if isinstance(imdb_item, dict):
        im_title = str(imdb_item.get("l") or "").strip()
        if im_title and _matches_query(im_title):
            display_title = im_title
            if imdb_item.get("y") and str(imdb_item["y"]).isdigit():
                imdb_year = int(imdb_item["y"])

    theatrical_date_str = None
    ott_date_str = None
    status = None

    if theatrical_future:
        theatrical_future.sort(key=lambda x: x[0])
        theatrical_date_str = theatrical_future[0][1]
        status = "not_released"
    elif imdb_year and imdb_year > today.year and not theatrical_past:
        theatrical_date_str = str(imdb_year)
        status = "not_released"
    elif ott_future:
        ott_future.sort(key=lambda x: x[0])
        ott_date_str = ott_future[0][1]
        if theatrical_past:
            theatrical_past.sort(key=lambda x: x[0], reverse=True)
            theatrical_date_str = theatrical_past[0][1]
        status = "ott_upcoming"
    elif ott_past and not ott_unannounced:
        ott_past.sort(key=lambda x: x[0], reverse=True)
        ott_date_str = ott_past[0][1]
        if theatrical_past:
            theatrical_past.sort(key=lambda x: x[0], reverse=True)
            theatrical_date_str = theatrical_past[0][1]
        status = "ott_released"
    elif ott_streaming_now and ott_platform_found and not ott_unannounced:
        if theatrical_past:
            theatrical_past.sort(key=lambda x: x[0], reverse=True)
            theatrical_date_str = theatrical_past[0][1]
        status = "ott_released"
    elif unreleased_signals and not theatrical_past:
        status = "not_released"
    elif theatrical_past:
        theatrical_past.sort(key=lambda x: x[0], reverse=True)
        theatrical_date_str = theatrical_past[0][1]
        status = "ott_upcoming" if (ott_unannounced or ott_platform_found) else "theatrical_only"
    elif ott_unannounced or ott_platform_found:
        status = "ott_upcoming"

    result = None
    if status:
        result = {
            "status": status,
            "title": display_title,
            "theatrical_date": theatrical_date_str,
            "ott_date": ott_date_str,
            "ott_platform": ott_platform_found,
        }

    if len(_RELEASE_LOOKUP_CACHE) > 2000:
        _RELEASE_LOOKUP_CACHE.clear()
    _RELEASE_LOOKUP_CACHE[cache_key] = (now_ts, result)
    return result


def strip_search_technical_suffixes(text: str) -> str:
    """
    Remove trailing/standalone format, quality, codec, and audio/language tokens
    (e.g. mkv, mp4, 1080p, 720p, hdrip, web-dl, x264, hevc, malayalam) from a user
    search query. Returns '' if the query contains ONLY technical tags.
    """
    raw = str(text or "").strip()
    if not raw:
        return ""
    tech_rx = re.compile(
        r"\b(?:"
        r"mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|3gp|"
        r"2160p|1440p|1080p|720p|480p|360p|240p|4k|8k|uhd|fhd|"
        r"hdrip|web[\s\-]?dl|webdl|web[\s\-]?rip|webrip|bluray|blu[\s\-]?ray|bdrip|brrip|"
        r"dvdrip|dvdscr|predvd|camrip|hdcam|hdtv|"
        r"hevc|x264|x265|h264|h265|10bit|aac|ddp|atmos|eac3|ac3|"
        r"esub|esubs|msub|msubs|dual[\s\-]?audio|multi[\s\-]?audio|"
        r"malayalam|tamil|hindi|telugu|kannada|english|bengali|marathi|punjabi|korean|japanese"
        r")\b",
        re.I
    )
    cleaned = tech_rx.sub(" ", raw)
    cleaned = re.sub(r"[\.\_\-\+\(\)\[\]\{\}]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def extract_release_title_from_filename(file_name: str, caption: str = "") -> dict | None:
    """
    Extract a clean base movie/series title, optional year, and is_series flag
    from an indexed Telegram file_name/caption for Unlinked DB Releases detection.
    """
    raw = str(file_name or caption or "").strip()
    if not raw:
        return None

    cleaned = strip_file_prefix_markers(raw)
    cleaned = re.sub(r"\.(?:mkv|mp4|avi|mov|webm|flv|ts|m4v|srt|ass|sub)$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"[\._]+", " ", cleaned)
    cleaned = re.sub(r"[\[\]\{\}]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None

    # Detect TV/Series markers
    series_rx = re.compile(
        r"\b(?:S\d{1,2}\s*[-–]?\s*E\d{1,3}|S\d{1,2}\b|Season\s*\d{1,2}|Episode\s*\d{1,3}|Ep\.?\s*\d{1,3})\b",
        re.I
    )
    m_ser = series_rx.search(cleaned)
    is_series = bool(m_ser)
    if m_ser and m_ser.start() >= 2:
        cleaned = cleaned[:m_ser.start()].strip()

    # Extract standalone release year (prefer last valid year before specs, e.g. "Blade Runner 2049 2017")
    year = None
    year_matches = list(re.finditer(r"(?:\(\s*(19\d\d|20[0-3]\d)\s*\)|\b(19\d\d|20[0-3]\d)\b)", cleaned))
    if year_matches:
        chosen_y = year_matches[-1]
        if chosen_y.start() >= 2:
            year = chosen_y.group(1) or chosen_y.group(2)
            cleaned = cleaned[:chosen_y.start()].strip()

    # Cut at quality / source / codec / language markers
    stop_rx = re.compile(
        r"\b(?:"
        r"2160p|1080p|720p|480p|360p|240p|4k|8k|uhd|fhd|hd|"
        r"hdrip|web[\s\-]?dl|web[\s\-]?rip|webdl|webrip|bluray|blu[\s\-]?ray|bdrip|brrip|"
        r"dvdrip|dvdscr|predvd|camrip|hdcam|hdts|hdtv|telesync|ts|remux|"
        r"hevc|x264|x265|h264|h265|10bit|aac|ddp|atmos|eac3|ac3|"
        r"malayalam|tamil|hindi|telugu|kannada|english|bengali|marathi|punjabi|korean|japanese|"
        r"dual[\s\-]?audio|multi[\s\-]?audio|esub|msub|hs|uncut|extended|complete|hq"
        r")\b",
        re.I
    )
    m_stop = stop_rx.search(cleaned)
    if m_stop and m_stop.start() >= 2:
        cleaned = cleaned[:m_stop.start()].strip()

    # Strip trailing separators/brackets
    cleaned = re.sub(r"[\-\:\(\)\[\]\|•★]+$", "", cleaned).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if len(cleaned) < 2 or not re.search(r"[A-Za-z]", cleaned):
        return None
    if cleaned.lower() in {"file", "video", "movie", "series", "episode", "unknown", "sample", "trailer"}:
        return None

    norm_title = re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()
    if len(norm_title) < 2:
        return None

    return {
        "title": cleaned,
        "norm_title": norm_title,
        "year": year,
        "is_series": is_series,
    }


async def search_title_candidates(query: str, media_type: str = "all", limit: int = 8) -> list[dict]:
    """
    Search IMDb Suggestion API and TMDB Public Search concurrently by title (and optional year).
    Returns up to `limit` deduplicated candidates with `target` ready for Auto Movie / Auto Series Add.
    """
    import urllib.parse

    raw_q = str(query or "").strip()
    if not raw_q or len(raw_q) < 2:
        return []

    target_year = None
    ym = re.search(r"\b(19\d\d|20[0-3]\d)\b", raw_q)
    if ym:
        target_year = ym.group(1)
        clean_title = re.sub(r"\b(19\d\d|20[0-3]\d)\b", " ", raw_q).strip()
    else:
        clean_title = raw_q

    clean_title = re.sub(r"[\._\-\:\+\[\]\(\)\{\}\#\@\*\&]+", " ", clean_title)
    clean_title = re.sub(r"\s+", " ", clean_title).strip()
    if not clean_title:
        clean_title = raw_q

    clean_slug = re.sub(r"[^a-zA-Z0-9]+", "_", clean_title.lower()).strip("_")

    async def _fetch_imdb_candidates() -> list[dict]:
        if not clean_slug:
            return []
        first_ch = clean_slug[0]
        urls = [
            f"https://v3.sg.media-imdb.com/suggestion/titles/{first_ch}/{clean_slug}.json",
            f"https://v3.sg.media-imdb.com/suggestion/{first_ch}/{urllib.parse.quote(clean_title.lower())}.json",
        ]
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        out = []
        try:
            timeout = aiohttp.ClientTimeout(total=5.0, connect=2.0, sock_read=3.0)
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                for u in urls:
                    try:
                        async with session.get(u) as resp:
                            if resp.status == 200:
                                data = await resp.json(content_type=None)
                                items = data.get("d") or []
                                for it in items:
                                    tid = str(it.get("id") or "").strip()
                                    if not re.match(r"^tt\d{5,12}$", tid, re.I):
                                        continue
                                    t_title = str(it.get("l") or "").strip()
                                    if not t_title:
                                        continue
                                    q_type = str(it.get("qid") or it.get("q") or "").lower()
                                    if any(skip in q_type for skip in ("game", "podcast", "musicvideo")):
                                        continue
                                    is_tv = any(k in q_type for k in ("tvseries", "tvminiseries", "tv series", "mini-series", "tv", "series"))
                                    y_val = str(it.get("y") or "").strip()
                                    out.append({
                                        "title": t_title,
                                        "year": y_val if y_val.isdigit() else "",
                                        "is_tv": is_tv,
                                        "target": tid.lower(),
                                        "source": "IMDb",
                                    })
                                if out:
                                    break
                    except Exception:
                        continue
        except Exception:
            pass
        return out

    async def _fetch_tmdb_candidates() -> list[dict]:
        out = []
        try:
            res = await asyncio.wait_for(get_public_tmdb_poster(clean_title, bulk=True), timeout=7.0)
            if isinstance(res, list):
                for it in res:
                    rel_url = str(it.get("rel_url") or "").strip()
                    t_title = str(it.get("title") or "").strip()
                    if not t_title or not rel_url:
                        continue
                    if "/movie/" not in rel_url and "/tv/" not in rel_url:
                        continue
                    is_tv = "/tv/" in rel_url or "tv" in str(it.get("kind") or "").lower()
                    y_val = str(it.get("year") or "").strip()
                    full_url = f"https://www.themoviedb.org{rel_url}" if rel_url.startswith("/") else rel_url
                    out.append({
                        "title": t_title,
                        "year": y_val if y_val.isdigit() else "",
                        "is_tv": is_tv,
                        "target": full_url,
                        "source": "TMDB",
                    })
        except Exception:
            pass
        return out

    imdb_res, tmdb_res = await asyncio.gather(
        _fetch_imdb_candidates(),
        _fetch_tmdb_candidates(),
        return_exceptions=True
    )
    if isinstance(imdb_res, Exception):
        imdb_res = []
    if isinstance(tmdb_res, Exception):
        tmdb_res = []

    merged = []
    seen = set()
    for idx, item in enumerate((imdb_res or []) + (tmdb_res or [])):
        key_title = re.sub(r"[^a-z0-9]+", "", item["title"].lower())
        dedup_key = (key_title, item["year"], item["is_tv"])
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        item["_rank"] = idx
        merged.append(item)

    if media_type in ("movie", "tv"):
        want_tv = (media_type == "tv")
        merged.sort(key=lambda c: (
            0 if c["is_tv"] == want_tv else 1,
            0 if (target_year and c["year"] == target_year) else 1,
            c["_rank"],
        ))
    elif target_year:
        merged.sort(key=lambda c: (
            0 if c["year"] == target_year else 1,
            c["_rank"],
        ))

    for c in merged:
        c.pop("_rank", None)
    return merged[:limit]

async def get_settings(group_id):
    settings = await db.get_settings(group_id)
    return settings
    
async def save_group_settings(group_id, key, value):
    current = await get_settings(group_id)
    current.update({key: value})
    await db.update_settings(group_id, current)
    
def get_size(size):
    units = ["Bytes", "KB", "MB", "GB", "TB", "PB", "EB"]
    size = float(size)
    i = 0
    while size >= 1024.0 and i < len(units):
        i += 1
        size /= 1024.0
    return "%.2f %s" % (size, units[i])

def split_list(l, n):
    for i in range(0, len(l), n):
        yield l[i:i + n]  

def get_file_id(msg: Message):
    if msg.media:
        for message_type in (
            "photo",
            "animation",
            "audio",
            "document",
            "video",
            "video_note",
            "voice",
            "sticker"
        ):
            obj = getattr(msg, message_type)
            if obj:
                setattr(obj, "message_type", message_type)
                return obj

def extract_user(message: Message) -> Union[int, str]:
    user_id = None
    user_first_name = None
    if message.reply_to_message:
        user_id = message.reply_to_message.from_user.id
        user_first_name = message.reply_to_message.from_user.first_name

    elif len(message.command) > 1:
        if (
            len(message.entities) > 1 and
            message.entities[1].type == enums.MessageEntityType.TEXT_MENTION
        ):
           
            required_entity = message.entities[1]
            user_id = required_entity.user.id
            user_first_name = required_entity.user.first_name
        else:
            user_id = message.command[1]
            # don't want to make a request -_-
            user_first_name = user_id
        try:
            user_id = int(user_id)
        except ValueError:
            pass
    else:
        user_id = message.from_user.id
        user_first_name = message.from_user.first_name
    return (user_id, user_first_name)

def list_to_str(k):
    if not k:
        return "N/A"
    elif len(k) == 1:
        return str(k[0])
    elif MAX_LIST_ELM:
        k = k[:int(MAX_LIST_ELM)]
        return ' '.join(f'{elem}, ' for elem in k)
    else:
        return ' '.join(f'{elem}, ' for elem in k)

def last_online(from_user):
    time = ""
    if from_user.is_bot:
        time += "🤖 Bot :("
    elif from_user.status == enums.UserStatus.RECENTLY:
        time += "Recently"
    elif from_user.status == enums.UserStatus.LAST_WEEK:
        time += "Within the last week"
    elif from_user.status == enums.UserStatus.LAST_MONTH:
        time += "Within the last month"
    elif from_user.status == enums.UserStatus.LONG_AGO:
        time += "A long time ago :("
    elif from_user.status == enums.UserStatus.ONLINE:
        time += "Currently Online"
    elif from_user.status == enums.UserStatus.OFFLINE:
        time += from_user.last_online_date.strftime("%a, %d %b %Y, %H:%M:%S")
    return time

def split_quotes(text: str) -> List:
    if not any(text.startswith(char) for char in START_CHAR):
        return text.split(None, 1)
    counter = 1  # ignore first char -> is some kind of quote
    while counter < len(text):
        if text[counter] == "\\":
            counter += 1
        elif text[counter] == text[0] or (text[0] == SMART_OPEN and text[counter] == SMART_CLOSE):
            break
        counter += 1
    else:
        return text.split(None, 1)

    # 1 to avoid starting quote, and counter is exclusive so avoids ending
    key = remove_escapes(text[1:counter].strip())
    # index will be in range, or `else` would have been executed and returned
    rest = text[counter + 1:].strip()
    if not key:
        key = text[0] + text[0]
    return list(filter(None, [key, rest]))

def gfilterparser(text, keyword):
    if "buttonalert" in text:
        text = (text.replace("\n", "\\n").replace("\t", "\\t"))
    buttons = []
    note_data = ""
    prev = 0
    i = 0
    alerts = []
    for match in BTN_URL_REGEX.finditer(text):
        # Check if btnurl is escaped
        n_escapes = 0
        to_check = match.start(1) - 1
        while to_check > 0 and text[to_check] == "\\":
            n_escapes += 1
            to_check -= 1

        # if even, not escaped -> create button
        if n_escapes % 2 == 0:
            note_data += text[prev:match.start(1)]
            prev = match.end(1)
            if match.group(3) == "buttonalert":
                # create a thruple with button label, url, and newline status
                if bool(match.group(5)) and buttons:
                    buttons[-1].append(InlineKeyboardButton(
                        text=match.group(2),
                        callback_data=f"gfilteralert:{i}:{keyword}"
                    ))
                else:
                    buttons.append([InlineKeyboardButton(
                        text=match.group(2),
                        callback_data=f"gfilteralert:{i}:{keyword}"
                    )])
                i += 1
                alerts.append(match.group(4))
            elif bool(match.group(5)) and buttons:
                buttons[-1].append(InlineKeyboardButton(
                    text=match.group(2),
                    url=match.group(4).replace(" ", "")
                ))
            else:
                buttons.append([InlineKeyboardButton(
                    text=match.group(2),
                    url=match.group(4).replace(" ", "")
                )])

        else:
            note_data += text[prev:to_check]
            prev = match.start(1) - 1
    else:
        note_data += text[prev:]

    try:
        return note_data, buttons, alerts
    except:
        return note_data, buttons, None

def parser(text, keyword):
    if "buttonalert" in text:
        text = (text.replace("\n", "\\n").replace("\t", "\\t"))
    buttons = []
    note_data = ""
    prev = 0
    i = 0
    alerts = []
    for match in BTN_URL_REGEX.finditer(text):
        # Check if btnurl is escaped
        n_escapes = 0
        to_check = match.start(1) - 1
        while to_check > 0 and text[to_check] == "\\":
            n_escapes += 1
            to_check -= 1

        # if even, not escaped -> create button
        if n_escapes % 2 == 0:
            note_data += text[prev:match.start(1)]
            prev = match.end(1)
            if match.group(3) == "buttonalert":
                # create a thruple with button label, url, and newline status
                if bool(match.group(5)) and buttons:
                    buttons[-1].append(InlineKeyboardButton(
                        text=match.group(2),
                        callback_data=f"alertmessage:{i}:{keyword}"
                    ))
                else:
                    buttons.append([InlineKeyboardButton(
                        text=match.group(2),
                        callback_data=f"alertmessage:{i}:{keyword}"
                    )])
                i += 1
                alerts.append(match.group(4))
            elif bool(match.group(5)) and buttons:
                buttons[-1].append(InlineKeyboardButton(
                    text=match.group(2),
                    url=match.group(4).replace(" ", "")
                ))
            else:
                buttons.append([InlineKeyboardButton(
                    text=match.group(2),
                    url=match.group(4).replace(" ", "")
                )])

        else:
            note_data += text[prev:to_check]
            prev = match.start(1) - 1
    else:
        note_data += text[prev:]

    try:
        return note_data, buttons, alerts
    except:
        return note_data, buttons, None

def remove_escapes(text: str) -> str:
    res = ""
    is_escaped = False
    for counter in range(len(text)):
        if is_escaped:
            res += text[counter]
            is_escaped = False
        elif text[counter] == "\\":
            is_escaped = True
        else:
            res += text[counter]
    return res

def humanbytes(size):
    if not size:
        return ""
    power = 2**10
    n = 0
    Dic_powerN = {0: ' ', 1: 'Ki', 2: 'Mi', 3: 'Gi', 4: 'Ti'}
    while size > power:
        size /= power
        n += 1
    return str(round(size, 2)) + " " + Dic_powerN[n] + 'B'



async def get_clone_shortlink(link, url, api):
    shortzy = Shortzy(api_key=api, base_site=url)
    link = await shortzy.convert(link)
    return link
                           
async def get_shortlink(chat_id, link):
    settings = await get_settings(chat_id) #fetching settings for group
    if 'shortlink' in settings.keys():
        URL = settings['shortlink']
        API = settings['shortlink_api']
    else:
        URL = SHORTLINK_URL
        API = SHORTLINK_API
    if URL.startswith("shorturllink") or URL.startswith("terabox.in") or URL.startswith("urlshorten.in"):
        URL = SHORTLINK_URL
        API = SHORTLINK_API
    if URL == "api.shareus.io":
        url = f'https://{URL}/easy_api'
        params = {
            "key": API,
            "link": link,
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, raise_for_status=True, ssl=False) as response:
                    data = await response.text()
                    return data
        except Exception as e:
            logger.error(e)
            return link
    else:
        shortzy = Shortzy(api_key=API, base_site=URL)
        link = await shortzy.convert(link)
        return link
    
async def get_tutorial(chat_id):
    settings = await get_settings(chat_id) #fetching settings for group
    return settings['tutorial']
        
async def get_verify_shorted_link(link, url, api):
    API = api
    URL = url
    if URL == "api.shareus.io":
        url = f'https://{URL}/easy_api'
        params = {
            "key": API,
            "link": link,
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, raise_for_status=True, ssl=False) as response:
                    data = await response.text()
                    return data
        except Exception as e:
            logger.error(e)
            return link
    else:
        shortzy = Shortzy(api_key=API, base_site=URL)
        link = await shortzy.convert(link)
        return link
        
async def check_token(bot, userid, token):
    user = await bot.get_users(userid)
    if not await db.is_user_exist(user.id):
        await db.add_user(user.id, user.first_name)
        await bot.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(user.id, user.mention))
    if user.id in TOKENS.keys():
        TKN = TOKENS[user.id]
        if token in TKN.keys():
            is_used = TKN[token]
            if is_used == True:
                return False
            else:
                return True
    else:
        return False

async def get_token(bot, userid, link):
    user = await bot.get_users(userid)
    if not await db.is_user_exist(user.id):
        await db.add_user(user.id, user.first_name)
        await bot.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(user.id, user.mention))
    token = ''.join(random.choices(string.ascii_letters + string.digits, k=7))
    TOKENS[user.id] = {token: False}
    link = f"{link}verify-{user.id}-{token}"
    shortened_verify_url = await get_verify_shorted_link(link, VERIFY_SHORTLINK_URL, VERIFY_SHORTLINK_API)
    if VERIFY_SECOND_SHORTNER == True:
        snd_link = await get_verify_shorted_link(shortened_verify_url, VERIFY_SND_SHORTLINK_URL, VERIFY_SND_SHORTLINK_API)
        return str(snd_link)
    else:
        return str(shortened_verify_url)

async def verify_user(bot, userid, token):
    user = await bot.get_users(userid)
    if not await db.is_user_exist(user.id):
        await db.add_user(user.id, user.first_name)
        await bot.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(user.id, user.mention))
    TOKENS[user.id] = {token: True}
    tz = pytz.timezone('Asia/Kolkata')
    today = date.today()
    VERIFIED[user.id] = str(today)

async def check_verification(bot, userid):
    user = await bot.get_users(userid)
    if not await db.is_user_exist(user.id):
        await db.add_user(user.id, user.first_name)
        await bot.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(user.id, user.mention))
    tz = pytz.timezone('Asia/Kolkata')
    today = date.today()
    if user.id in VERIFIED.keys():
        EXP = VERIFIED[user.id]
        years, month, day = EXP.split('-')
        comp = date(int(years), int(month), int(day))
        if comp<today:
            return False
        else:
            return True
    else:
        return False  
    
async def send_all(bot, userid, files, ident, chat_id, user_name, query):
    settings = await get_settings(chat_id)
    if 'is_shortlink' in settings.keys():
        ENABLE_SHORTLINK = settings['is_shortlink']
    else:
        await save_group_settings(chat_id, 'is_shortlink', False)
        ENABLE_SHORTLINK = False
    try:
        if ENABLE_SHORTLINK:
            for file in files:
                title = file["file_name"]
                size = get_size(file["file_size"])
                if not await db.has_premium_access(userid) and SHORTLINK_MODE == True:
                    await bot.send_message(chat_id=userid, text=f"<b>Hᴇʏ ᴛʜᴇʀᴇ {user_name} 👋🏽 \n\n✅ Sᴇᴄᴜʀᴇ ʟɪɴᴋ ᴛᴏ ʏᴏᴜʀ ғɪʟᴇ ʜᴀs sᴜᴄᴄᴇssғᴜʟʟʏ ʙᴇᴇɴ ɢᴇɴᴇʀᴀᴛᴇᴅ ᴘʟᴇᴀsᴇ ᴄʟɪᴄᴋ ᴅᴏᴡɴʟᴏᴀᴅ ʙᴜᴛᴛᴏɴ\n\n🗃️ Fɪʟᴇ Nᴀᴍᴇ : {title}\n🔖 Fɪʟᴇ Sɪᴢᴇ : {size}</b>", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📤 Dᴏᴡɴʟᴏᴀᴅ 📥", url=await get_shortlink(chat_id, f"https://telegram.me/{temp.U_NAME}?start=files_{file['file_id']}"))]]))
        else:
            for file in files:
                f_caption = file["caption"]
                title = file["file_name"]
                size = get_size(file["file_size"])
                if CUSTOM_FILE_CAPTION:
                    try:
                        f_caption = CUSTOM_FILE_CAPTION.format(
                            file_name='' if title is None else title,
                            file_size='' if size is None else size,
                            file_caption='' if f_caption is None else f_caption
                        )
                    except Exception as e:
                        print(e)
                        f_caption = f_caption
                if f_caption is None:
                    f_caption = f"{title}"
                await bot.send_cached_media(
                    chat_id=userid,
                    file_id=file["file_id"],
                    caption=f_caption,
                    protect_content=True if ident == "filep" else False,
                    reply_markup=InlineKeyboardMarkup(
                        [[
                            InlineKeyboardButton('Sᴜᴘᴘᴏʀᴛ Gʀᴏᴜᴘ', url=GRP_LNK),
                            InlineKeyboardButton('Uᴘᴅᴀᴛᴇs Cʜᴀɴɴᴇʟ', url=CHNL_LNK)
                        ],[
                            InlineKeyboardButton("Bᴏᴛ Oᴡɴᴇʀ", url=OWNER_LNK)
                        ]]
                    )
                )
    except UserIsBlocked:
        await query.answer('Uɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ ᴍᴀʜɴ !', show_alert=True)
    except PeerIdInvalid:
        await query.answer('Hᴇʏ, Sᴛᴀʀᴛ Bᴏᴛ Fɪʀsᴛ Aɴᴅ Cʟɪᴄᴋ Sᴇɴᴅ Aʟʟ', show_alert=True)
    except Exception as e:
        await query.answer('Hᴇʏ, Sᴛᴀʀᴛ Bᴏᴛ Fɪʀsᴛ Aɴᴅ Cʟɪᴄᴋ Sᴇɴᴅ Aʟʟ', show_alert=True)
        
async def get_cap(settings, remaining_seconds, files, query, total_results, search):
    if settings["imdb"]:
        IMDB_CAP = temp.IMDB_CAP.get(query.from_user.id)
        if IMDB_CAP:
            cap = IMDB_CAP
            cap+="<b>\n\n<u>🍿 Your Movie Files 👇</u></b>\n\n"
            for file in files:
                cap += f"<b>📁 <a href='https://telegram.me/{temp.U_NAME}?start=files_{file['file_id']}'>[{get_size(file['file_size'])}] {get_filter_button_filename_text(file['file_name'])}\n\n</a></b>"
        else:
            imdb = await get_poster(search, file=(files[0])["file_name"]) if settings["imdb"] else None
            if imdb:
                TEMPLATE = script.IMDB_TEMPLATE_TXT
                cap = TEMPLATE.format(
                    qurey=search,
                    title=imdb['title'],
                    votes=imdb['votes'],
                    aka=imdb["aka"],
                    seasons=imdb["seasons"],
                    box_office=imdb['box_office'],
                    localized_title=imdb['localized_title'],
                    kind=imdb['kind'],
                    imdb_id=imdb["imdb_id"],
                    cast=imdb["cast"],
                    runtime=imdb["runtime"],
                    countries=imdb["countries"],
                    certificates=imdb["certificates"],
                    languages=imdb["languages"],
                    director=imdb["director"],
                    writer=imdb["writer"],
                    producer=imdb["producer"],
                    composer=imdb["composer"],
                    cinematographer=imdb["cinematographer"],
                    music_team=imdb["music_team"],
                    distributors=imdb["distributors"],
                    release_date=imdb['release_date'],
                    year=imdb['year'],
                    genres=imdb['genres'],
                    poster=imdb['poster'],
                    plot=imdb['plot'],
                    rating=imdb['rating'],
                    url=imdb['url'],
                    **locals()
                )
                cap+="<b>\n\n<u>🍿 Your Movie Files 👇</u></b>\n\n"
                for file in files:
                    cap += f"<b>📁 <a href='https://telegram.me/{temp.U_NAME}?start=files_{file['file_id']}'>[{get_size(file['file_size'])}] {get_filter_button_filename_text(file['file_name'])}\n\n</a></b>"
            else:
                cap = f"<b>Tʜᴇ Rᴇꜱᴜʟᴛꜱ Fᴏʀ ☞ {search}\n\nRᴇǫᴜᴇsᴛᴇᴅ Bʏ ☞ {query.from_user.mention}\n\nʀᴇsᴜʟᴛ sʜᴏᴡ ɪɴ ☞ {remaining_seconds} sᴇᴄᴏɴᴅs\n\nᴘᴏᴡᴇʀᴇᴅ ʙʏ ☞ : {query.message.chat.title}\n\n⚠️ ᴀꜰᴛᴇʀ 5 ᴍɪɴᴜᴛᴇꜱ ᴛʜɪꜱ ᴍᴇꜱꜱᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴀᴜᴛᴏᴍᴀᴛɪᴄᴀʟʟʏ ᴅᴇʟᴇᴛᴇᴅ 🗑️\n\n</b>"
                cap+="<b><u>🍿 Your Movie Files 👇</u></b>\n\n"
                for file in files:
                    cap += f"<b>📁 <a href='https://telegram.me/{temp.U_NAME}?start=files_{file['file_id']}'>[{get_size(file['file_size'])}] {get_filter_button_filename_text(file['file_name'])}\n\n</a></b>"
    else:
        cap = f"<b>Tʜᴇ Rᴇꜱᴜʟᴛꜱ Fᴏʀ ☞ {search}\n\nRᴇǫᴜᴇsᴛᴇᴅ Bʏ ☞ {query.from_user.mention}\n\nʀᴇsᴜʟᴛ sʜᴏᴡ ɪɴ ☞ {remaining_seconds} sᴇᴄᴏɴᴅs\n\nᴘᴏᴡᴇʀᴇᴅ ʙʏ ☞ : {query.message.chat.title} \n\n⚠️ ᴀꜰᴛᴇʀ 5 ᴍɪɴᴜᴛᴇꜱ ᴛʜɪꜱ ᴍᴇꜱꜱᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴀᴜᴛᴏᴍᴀᴛɪᴄᴀʟʟʏ ᴅᴇʟᴇᴛᴇᴅ 🗑️\n\n</b>"
        cap+="<b><u>🍿 Your Movie Files 👇</u></b>\n\n"
        for file in files:
            cap += f"<b>📁 <a href='https://telegram.me/{temp.U_NAME}?start=files_{file['file_id']}'>[{get_size(file['file_size'])}] {get_filter_button_filename_text(file['file_name'])}\n\n</a></b>"
    return cap


async def get_seconds(time_string):
    def extract_value_and_unit(ts):
        value = ""
        unit = ""
        index = 0
        while index < len(ts) and ts[index].isdigit():
            value += ts[index]
            index += 1
        unit = ts[index:]
        if value:
            value = int(value)
        return value, unit
    value, unit = extract_value_and_unit(time_string)
    if unit == 's':
        return value
    elif unit == 'min':
        return value * 60
    elif unit == 'hour':
        return value * 3600
    elif unit == 'day':
        return value * 86400
    elif unit == 'month':
        return value * 86400 * 30
    elif unit == 'year':
        return value * 86400 * 365
    else:
        return 0


# ─── Robust Safe Message Deletion & Cleanup System ───────────────────────────
DELETE_IN_PROGRESS = set()
_DELETE_SEMAPHORE = asyncio.Semaphore(5)
_FILTER_DELETE_TASKS = {}

async def safe_delete_message(client, chat_id: int, message_id: int, retries: int = 2) -> bool:
    """
    Safely deletes a message with duplicate prevention, concurrency limiting, 
    and connection error handling to prevent Pyrogram hanging or crashing.
    """
    if not client or not chat_id or not message_id:
        return False

    delete_key = f"{chat_id}:{message_id}"
    if delete_key in DELETE_IN_PROGRESS:
        logger.info(f"[CLEANUP DELETE SKIPPED] chat={chat_id} message={message_id}")
        return False

    DELETE_IN_PROGRESS.add(delete_key)
    try:
        logger.info(f"[CLEANUP DELETE START] chat={chat_id} message={message_id}")
        async with _DELETE_SEMAPHORE:
            for attempt in range(max(1, retries)):
                try:
                    await asyncio.wait_for(
                        client.delete_messages(chat_id, message_id),
                        timeout=10.0
                    )
                    logger.info(f"[CLEANUP DELETE SUCCESS] chat={chat_id} message={message_id}")
                    return True
                except asyncio.CancelledError:
                    raise
                except asyncio.TimeoutError:
                    logger.warning(f"[CLEANUP TELEGRAM CONNECTION ERROR] Timeout on chat={chat_id} message={message_id} attempt={attempt+1}/{retries}")
                    if attempt < retries - 1:
                        await asyncio.sleep(1)
                except Exception as e:
                    err_str = str(e).lower()
                    if "connection lost" in err_str or "timeout" in err_str or "rpc" in err_str or "network" in err_str or "socket" in err_str:
                        logger.warning(f"[CLEANUP TELEGRAM CONNECTION ERROR] chat={chat_id} message={message_id} error={e}")
                    else:
                        logger.warning(f"[CLEANUP DELETE FAILED] chat={chat_id} message={message_id} error={e}")
                    
                    if attempt < retries - 1:
                        await asyncio.sleep(1)
                    else:
                        return False
            return False
    except asyncio.CancelledError:
        pass
    except Exception as e:
        logger.warning(f"[CLEANUP DELETE FAILED] chat={chat_id} message={message_id} error={e}")
        return False
    finally:
        DELETE_IN_PROGRESS.discard(delete_key)

async def safe_delete_messages(client, chat_id: int, message_ids: list[int] | set[int], retries: int = 2) -> bool:
    """Safely deletes multiple messages without throwing unhandled exceptions."""
    if not client or not chat_id or not message_ids:
        return False
    all_ok = True
    for msg_id in list(message_ids):
        try:
            res = await safe_delete_message(client, chat_id, msg_id, retries=retries)
            if not res:
                all_ok = False
        except Exception as e:
            logger.warning(f"[CLEANUP] delete skipped: {e}")
            all_ok = False
            continue
    return all_ok

async def delete_message_after(client, chat_id: int, message_id: int, delay: int = 600):
    try:
        await asyncio.sleep(delay)
        await safe_delete_message(client, chat_id, message_id)
    except asyncio.CancelledError:
        pass
    except Exception as e:
        logger.warning(f"[CLEANUP] Telegram delete failed: {e}")
    finally:
        _FILTER_DELETE_TASKS.pop((int(chat_id), int(message_id)), None)

_DELIVERY_IN_PROGRESS_USERS = set()

def is_delivery_in_progress(user_id: int) -> bool:
    """Checks if a user is currently receiving files to prevent double-clicking/spamming quality buttons."""
    try:
        return int(user_id) in _DELIVERY_IN_PROGRESS_USERS
    except Exception:
        return False

def set_delivery_in_progress(user_id: int, active: bool = True):
    """Sets or clears the file delivery lock for a user."""
    try:
        uid = int(user_id)
        if active:
            _DELIVERY_IN_PROGRESS_USERS.add(uid)
        else:
            _DELIVERY_IN_PROGRESS_USERS.discard(uid)
    except Exception:
        pass


def schedule_filter_message_delete(client, chat_id: int, message_id: int, delay: int = 600):
    """
    Schedules auto-deletion of a temporary bot filter/result message after `delay` seconds.
    For group chats (chat_id < 0), all normal filters, suggestions, and super filters auto-delete in 3 minutes (180s).
    For private messages (chat_id > 0), files and notices delete in 60s (1 min) or specified delay.
    If the message is refreshed/edited, cancels any pending task and resets the TTL.
    """
    if not client or not chat_id or not message_id:
        return None

    c_id = int(chat_id)
    # If in group chat, auto delete delay is strictly 3 minutes (180s)
    if c_id < 0:
        delay = 180

    key = (c_id, int(message_id))
    old_task = _FILTER_DELETE_TASKS.get(key)
    if old_task and not old_task.done():
        try:
            old_task.cancel()
        except Exception:
            pass

    logger.info(f"[AUTO DELETE SCHEDULED]\nchat_id={chat_id}\nmessage_id={message_id}\ndelay={delay}")
    task = asyncio.create_task(delete_message_after(client, chat_id, message_id, delay))
    _FILTER_DELETE_TASKS[key] = task
    return task

_SET_FILTER_DELETE_TASKS = {}
SET_FILTER_AUTO_DELETE_DELAY = 18000  # 5 hours = 18,000 seconds

async def delete_set_filter_reply(message_or_client, chat_id: int = None, message_id: int = None, delay: int = 18000):
    """
    Dedicated safe deletion worker ONLY for Set Filters replies.
    Waits 5 hours (18000s) and deletes the message safely with structured logging.
    """
    client = None
    target_msg = None
    if hasattr(message_or_client, "delete") and hasattr(message_or_client, "chat"):
        target_msg = message_or_client
        c_id = getattr(getattr(target_msg, "chat", None), "id", None) or chat_id
        m_id = getattr(target_msg, "id", None) or message_id
    else:
        client = message_or_client
        c_id = chat_id
        m_id = message_id

    key = (int(c_id), int(m_id)) if (c_id and m_id) else None

    try:
        await asyncio.sleep(delay)
        logger.info(
            f"[SET FILTER AUTO DELETE]\n"
            f"action=DELETE\n"
            f"chat_id={c_id}\n"
            f"message_id={m_id}"
        )
        if target_msg is not None:
            await target_msg.delete()
        elif client is not None and c_id and m_id:
            await safe_delete_message(client, c_id, m_id)
    except asyncio.CancelledError:
        pass
    except Exception as e:
        logger.warning(
            f"[SET FILTER AUTO DELETE]\n"
            f"action=FAILED\n"
            f"error={e}"
        )
    finally:
        if key:
            _SET_FILTER_DELETE_TASKS.pop(key, None)

def schedule_set_filter_reply_delete(message_or_client, chat_id: int = None, message_id: int = None, delay: int = 18000):
    """
    Schedules background auto-deletion ONLY for Set Filters replies after 5 hours (18,000s).
    Non-blocking, retains chat_id/message_id, cancels existing task to avoid duplicate tasks.
    """
    if hasattr(message_or_client, "chat") and hasattr(message_or_client, "id"):
        target_msg = message_or_client
        c_id = getattr(target_msg.chat, "id", None)
        m_id = getattr(target_msg, "id", None)
        client = None
    else:
        target_msg = None
        client = message_or_client
        c_id = chat_id
        m_id = message_id

    if not c_id or not m_id:
        return None

    key = (int(c_id), int(m_id))
    old_task = _SET_FILTER_DELETE_TASKS.get(key)
    if old_task and not old_task.done():
        try:
            old_task.cancel()
        except Exception:
            pass

    logger.info(
        f"[SET FILTER AUTO DELETE]\n"
        f"chat_id={c_id}\n"
        f"message_id={m_id}\n"
        f"delete_after={delay}"
    )

    if target_msg is not None:
        task = asyncio.create_task(delete_set_filter_reply(target_msg, delay=delay))
    else:
        task = asyncio.create_task(delete_set_filter_reply(client, chat_id=c_id, message_id=m_id, delay=delay))

    _SET_FILTER_DELETE_TASKS[key] = task
    return task

async def cleanup_expired_messages():
    """Periodic cleanup worker for expired state entries."""
    pass

async def _cleanup_scheduler_loop():
    while True:
        try:
            await cleanup_expired_messages()
        except Exception as e:
            logger.exception(f"[CLEANUP SCHEDULER ERROR] {e}")
        await asyncio.sleep(60)

def start_cleanup_schedulers(client=None):
    """Starts background cleanup scheduler safely."""
    return asyncio.create_task(_cleanup_scheduler_loop())


# ─── Resilient Telegram Message Senders with Exponential Backoff ─────────────

_TRANSIENT_EXCEPTIONS = (
    OSError,
    ConnectionError,
    TimeoutError,
    asyncio.TimeoutError,
)

async def safe_reply_text(message, text: str, max_retries: int = 3, **kwargs):
    """
    Safely reply to a message with conservative exponential backoff on transient network/connection drops.
    Catches OSError: Connection lost and prevents handler failure.
    """
    if not message:
        return None
    for attempt in range(1, max_retries + 1):
        try:
            return await message.reply_text(text, **kwargs)
        except _TRANSIENT_EXCEPTIONS as e:
            logger.warning(
                f"[TELEGRAM SEND RETRY]\n"
                f"error={e}\n"
                f"type=reply_text\n"
                f"attempt={attempt}/{max_retries}"
            )
            if attempt < max_retries:
                await asyncio.sleep(attempt * 1.0)
            else:
                logger.error(
                    f"[AUTO FILTER SEND ERROR]\n"
                    f"error={e}\n"
                    f"status=failed_after_retries\n"
                    f"action=reply_text"
                )
                return None
        except Exception as e:
            err_msg = str(e).lower()
            if "connection lost" in err_msg or "network" in err_msg or "timeout" in err_msg:
                logger.warning(f"[TELEGRAM SEND CONNECTION ERROR] attempt={attempt}/{max_retries} error={e}")
                if attempt < max_retries:
                    await asyncio.sleep(attempt * 1.0)
                    continue
            logger.warning(f"[TELEGRAM REPLY TEXT ERROR] {e}")
            return None


async def safe_reply_photo(message, photo, max_retries: int = 3, **kwargs):
    """
    Safely reply with photo with conservative exponential backoff on transient network/connection drops.
    """
    if not message:
        return None
    for attempt in range(1, max_retries + 1):
        try:
            return await message.reply_photo(photo=photo, **kwargs)
        except _TRANSIENT_EXCEPTIONS as e:
            logger.warning(
                f"[TELEGRAM SEND RETRY]\n"
                f"error={e}\n"
                f"type=reply_photo\n"
                f"attempt={attempt}/{max_retries}"
            )
            if attempt < max_retries:
                await asyncio.sleep(attempt * 1.0)
            else:
                logger.error(
                    f"[AUTO FILTER SEND ERROR]\n"
                    f"error={e}\n"
                    f"status=failed_after_retries\n"
                    f"action=reply_photo"
                )
                return None
        except Exception as e:
            err_msg = str(e).lower()
            if "connection lost" in err_msg or "network" in err_msg or "timeout" in err_msg:
                logger.warning(f"[TELEGRAM SEND CONNECTION ERROR] attempt={attempt}/{max_retries} error={e}")
                if attempt < max_retries:
                    await asyncio.sleep(attempt * 1.0)
                    continue
            # Non-transient errors (e.g. MediaEmpty) re-raised for caller fallback
            raise e


async def safe_send_message(client, chat_id, text: str, max_retries: int = 3, **kwargs):
    """
    Safely send message with conservative exponential backoff on transient network/connection drops.
    """
    if not client or not chat_id:
        return None
    for attempt in range(1, max_retries + 1):
        try:
            return await client.send_message(chat_id, text, **kwargs)
        except _TRANSIENT_EXCEPTIONS as e:
            logger.warning(
                f"[TELEGRAM SEND RETRY]\n"
                f"error={e}\n"
                f"type=send_message\n"
                f"attempt={attempt}/{max_retries}"
            )
            if attempt < max_retries:
                await asyncio.sleep(attempt * 1.0)
            else:
                logger.error(
                    f"[AUTO FILTER SEND ERROR]\n"
                    f"error={e}\n"
                    f"status=failed_after_retries\n"
                    f"action=send_message"
                )
                return None
        except Exception as e:
            err_msg = str(e).lower()
            if "connection lost" in err_msg or "network" in err_msg or "timeout" in err_msg:
                logger.warning(f"[TELEGRAM SEND CONNECTION ERROR] attempt={attempt}/{max_retries} error={e}")
                if attempt < max_retries:
                    await asyncio.sleep(attempt * 1.0)
                    continue
            logger.warning(f"[TELEGRAM SEND MESSAGE ERROR] {e}")
            return None


async def safe_edit_text(message_or_query, text: str, max_retries: int = 3, **kwargs):
    """
    Safely edit text message with conservative exponential backoff.
    """
    if not message_or_query:
        return None
    for attempt in range(1, max_retries + 1):
        try:
            return await message_or_query.edit_text(text, **kwargs)
        except _TRANSIENT_EXCEPTIONS as e:
            logger.warning(f"[TELEGRAM EDIT RETRY] error={e} attempt={attempt}/{max_retries}")
            if attempt < max_retries:
                await asyncio.sleep(attempt * 1.0)
            else:
                logger.error(f"[AUTO FILTER SEND ERROR] error={e} status=failed_after_retries action=edit_text")
                return None
        except Exception as e:
            err_msg = str(e).lower()
            if "message is not modified" in err_msg:
                return message_or_query
            if "connection lost" in err_msg or "network" in err_msg or "timeout" in err_msg:
                if attempt < max_retries:
                    await asyncio.sleep(attempt * 1.0)
                    continue
            logger.warning(f"[TELEGRAM EDIT TEXT ERROR] {e}")
            return None


# ─── Telegram Connection Watchdog ─────────────────────────────────────────────
_WATCHDOG_TASK = None
_RECONNECT_LOCK = asyncio.Lock()


async def is_client_connected(client) -> bool:
    """Verifies whether the client is connected."""
    if not client:
        return False
    return bool(getattr(client, "is_connected", False))


async def safe_reconnect_client(client, max_retries: int = 3) -> bool:
    """
    Safely reconnects a Pyrogram client with concurrency control and lock synchronization.
    Prevents concurrent reconnect attempts and never calls connect() or disconnect() on an already-connected client.
    """
    async with _RECONNECT_LOCK:
        # If client is already connected, do NOT disconnect or reconnect!
        if getattr(client, "is_connected", False):
            logger.info("[TELEGRAM CONNECTION] Client is already connected and healthy.")
            return True

        # Client is genuinely disconnected; attempt clean connect
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[TELEGRAM CONNECTION] Connecting client (attempt {attempt}/{max_retries})...")
                await client.connect()
                if getattr(client, "is_connected", False):
                    logger.info(f"[TELEGRAM CONNECTION] Client successfully connected on attempt {attempt}.")
                    return True
            except Exception as ce:
                err_s = str(ce).lower()
                if "already connected" in err_s:
                    logger.info("[TELEGRAM CONNECTION] Client already connected, verified.")
                    return True
                logger.warning(f"[TELEGRAM RECONNECT ATTEMPT {attempt} FAILED] {ce}")
                await asyncio.sleep(attempt * 2)

        return False


async def _telegram_watchdog_loop(client, check_interval: int = 60):
    """
    Single-instance connection health watchdog.
    Monitors client.is_connected state. Only acts if the connection is genuinely lost.
    Never sends artificial RPC queries or disconnects an already-connected client.
    Pauses checks during active file migration to avoid interfering with bulk operations.
    """
    logger.info("[TELEGRAM WATCHDOG] Connection health monitor active.")
    consecutive_fails = 0

    while True:
        try:
            await asyncio.sleep(check_interval)

            # Do not monitor while migration is actively running to prevent interference
            if getattr(temp, "IS_REMAP_RUNNING", False):
                consecutive_fails = 0
                continue

            # Check Pyrogram's native connection property
            is_conn = getattr(client, "is_connected", False)
            if is_conn:
                # Connection is healthy and managed natively by Pyrogram's ping_worker
                consecutive_fails = 0
                continue

            # Connection is genuinely False
            consecutive_fails += 1
            logger.warning(
                f"[TELEGRAM CONNECTION]\n"
                f"status=DISCONNECTED\n"
                f"reason=client.is_connected is False\n"
                f"consecutive_fails={consecutive_fails}/2"
            )

            # Allow Pyrogram's internal reconnect 1 interval (60s) to self-heal
            if consecutive_fails >= 2:
                logger.info(
                    f"[TELEGRAM CONNECTION]\n"
                    f"action=RECONNECT\n"
                    f"attempt={consecutive_fails}"
                )
                success = await safe_reconnect_client(client, max_retries=3)
                if success:
                    consecutive_fails = 0
                    logger.info("[TELEGRAM CONNECTION]\naction=RECONNECTED")
                else:
                    logger.warning("[TELEGRAM RECONNECT FAILED] Reconnect attempts exhausted.")
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.warning(f"[TELEGRAM WATCHDOG ERROR] {e}")


def start_telegram_watchdog(client, check_interval: int = 60):
    """Guarantees a single watchdog instance is started."""
    global _WATCHDOG_TASK
    if _WATCHDOG_TASK is not None and not _WATCHDOG_TASK.done():
        return _WATCHDOG_TASK
    _WATCHDOG_TASK = asyncio.create_task(_telegram_watchdog_loop(client, check_interval))
    return _WATCHDOG_TASK


def parse_srt_timestamp(ts: str) -> float:
    """Parses HH:MM:SS,mmm or HH:MM:SS.mmm into float seconds."""
    ts = ts.strip().replace('.', ',')
    parts = ts.split(':')
    if len(parts) == 3:
        h = int(parts[0])
        m = int(parts[1])
        s_parts = parts[2].split(',')
        s = int(s_parts[0])
        ms = int(s_parts[1]) if len(s_parts) > 1 else 0
        return h * 3600 + m * 60 + s + ms / 1000.0
    return 0.0


def format_srt_timestamp(seconds: float) -> str:
    """Formats float seconds into HH:MM:SS,mmm format."""
    if seconds < 0:
        seconds = 0.0
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s_float = seconds % 60
    s = int(s_float)
    ms = int(round((s_float - s) * 1000))
    if ms >= 1000:
        s += 1
        ms -= 1000
    if s >= 60:
        m += 1
        s -= 60
    if m >= 60:
        h += 1
        m -= 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"



def adjust_srt_timing(srt_text: str, offset_seconds: float = 0.0, drift_scale: float = 1.0) -> str:
    """
    Adjusts SRT timestamps using linear correction: corrected_time = drift_scale * original_time + offset_seconds.
    Leaves non-timestamp lines unchanged.
    """
    if offset_seconds == 0.0 and drift_scale == 1.0:
        return srt_text

    time_pat = re.compile(r'(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})')
    lines = srt_text.splitlines()
    new_lines = []
    for line in lines:
        m = time_pat.search(line)
        if m:
            start_ts = parse_srt_timestamp(m.group(1))
            end_ts = parse_srt_timestamp(m.group(2))
            new_start = drift_scale * start_ts + offset_seconds
            new_end = drift_scale * end_ts + offset_seconds
            new_lines.append(f"{format_srt_timestamp(new_start)} --> {format_srt_timestamp(new_end)}")
        else:
            new_lines.append(line)
    return "\n".join(new_lines)


def extract_poster_file_id(message, workflow: str = "UNKNOWN", state: str = "UNKNOWN") -> str | None:
    """
    Safely extracts a poster file_id, image document, or image URL from an incoming message.
    Returns:
      - str file_id or URL for valid image input
      - "" (empty string) for Skip command/text
      - None for invalid input
    """
    uid = message.from_user.id if message.from_user else 0
    has_photo = bool(message.photo)
    has_doc = bool(message.document)
    doc_mime = getattr(message.document, "mime_type", "") or "" if has_doc else ""
    doc_name = getattr(message.document, "file_name", "") or "" if has_doc else ""
    text_content = (message.text or message.caption or "").strip()

    photo_type = type(message.photo).__name__ if has_photo else "None"
    logger.info(
        f"[MANUAL POSTER INPUT]\n"
        f"user_id={uid}\n"
        f"workflow={workflow}\n"
        f"state={state}\n"
        f"message_id={message.id}\n"
        f"chat_id={message.chat.id if message.chat else 0}\n"
        f"has_photo={has_photo}\n"
        f"photo_type={photo_type}\n"
        f"has_document={has_doc}\n"
        f"document_mime={doc_mime}\n"
        f"document_file_name={doc_name}\n"
        f"text={text_content[:50]}"
    )

    # 1. Telegram Photo
    if message.photo:
        try:
            if isinstance(message.photo, (list, tuple)) and len(message.photo) > 0:
                return message.photo[-1].file_id
            return getattr(message.photo, "file_id", None) or message.photo[-1].file_id
        except Exception as e:
            logger.warning(f"[POSTER ERROR] stage=EXTRACT_PHOTO err={e}")
            return getattr(message.photo, "file_id", None)

    # 2. Telegram Image Document
    if message.document:
        mime = doc_mime.lower()
        fname = doc_name.lower()
        if mime in ("image/jpeg", "image/png", "image/webp", "image/jpg") or fname.endswith((".jpg", ".jpeg", ".png", ".webp")):
            return message.document.file_id
        else:
            logger.info(f"[POSTER REJECTED] Document not an image: mime={mime}, file_name={fname}")
            return None

    # 3. Skip command / text
    if text_content.lower() in ("skip", "/skip", "⏭ skip"):
        return ""

    # 4. URL or File-ID string
    if (
        text_content.startswith("http://")
        or text_content.startswith("https://")
        or text_content.startswith("AgAC")
        or text_content.startswith("BAAC")
    ):
        return text_content

    return None


async def _safe_delete_channel_message(client, chat_id: int | str, message_id: int):
    """Safely delete a temporary forwarded message from the distribution channel in the background."""
    if not chat_id or not message_id:
        return
    try:
        await client.delete_messages(chat_id=chat_id, message_ids=message_id)
    except Exception as e:
        logger.debug(f"[DISTRIBUTION] Delete temp message failed for {chat_id}/{message_id}: {e}")



def get_file_delete_info(dist_channel=None) -> tuple:
    """
    Returns (delete_seconds, caption_text, alert_min_str).
    If distribution channel is configured / connected:
        returns (300, "5 minutes", "5 min")
    Else:
        returns (60, "1 minute", "1 min")
    """
    from utils import temp
    import info
    has_dis = bool(dist_channel or getattr(temp, "DISTRIBUTION_CHANNEL", None) or getattr(info, "DISTRIBUTION_CHANNEL", None))
    if has_dis:
        return 300, "5 minutes", "5 min"
    return 60, "1 minute", "1 min"


async def get_async_file_delete_info() -> tuple:
    """
    Asynchronously retrieves delete info by querying the configured distribution channel.
    Returns (300, "5 minutes", "5 min") if configured, else (60, "1 minute", "1 min").
    """
    try:
        from database.series_db import get_distribution_channel
        dist_channel = await get_distribution_channel()
    except Exception:
        dist_channel = None
    return get_file_delete_info(dist_channel=dist_channel)


async def send_file_to_user_distributed(
    client,
    user_id: int,
    file_id: str,
    caption: str = "",
    protect_content: bool = False,
    reply_markup = None,
    chat_id_coord: int | str = None,
    message_id_coord: int = None,
    reply_to_message_id: int = None,
    auto_delete_delay: int = None
):
    """
    Sends a file to user with Distribution Channel support:
    - If a distribution channel is configured:
      1. Bot sends the media file to the distribution channel.
      2. Bot forwards that message from the distribution channel to the user (preserving channel mention).
      3. Bot immediately deletes the message from the distribution channel to keep it clean and copyright-free.
      4. Auto-deletes the delivered file in user's PM in 5 minutes (300s).
    - If distribution channel is not configured or fails:
      Directly delivers to the user via send_cached_media / copy_message fallback.
      Auto-deletes the delivered file in user's PM in 1 minute (60s).
    """
    import asyncio
    from pyrogram import enums
    from pyrogram.errors import FloodWait

    from database.series_db import get_distribution_channel
    dist_channel = await get_distribution_channel()

    if auto_delete_delay is None:
        auto_delete_delay = 300 if dist_channel else 60

    # 1. Try Distribution Channel routing if configured
    if dist_channel:
        try:
            dis_msg = None
            for attempt in range(2):
                try:
                    dis_msg = await client.send_cached_media(
                        chat_id=dist_channel,
                        file_id=str(file_id),
                        caption=caption,
                        parse_mode=enums.ParseMode.HTML
                    )
                    if dis_msg:
                        break
                except FloodWait as fw:
                    await asyncio.sleep(fw.value + 1)
                except Exception as ce:
                    logger.debug(f"[DISTRIBUTION] send_cached_media attempt {attempt} failed: {ce}")
                    break

            # Fallback A: copy_message from source storage channel if coords are available
            if not dis_msg and chat_id_coord and message_id_coord:
                try:
                    dis_msg = await client.copy_message(
                        chat_id=dist_channel,
                        from_chat_id=int(chat_id_coord),
                        message_id=int(message_id_coord),
                        caption=caption,
                        parse_mode=enums.ParseMode.HTML
                    )
                except Exception as cpe:
                    logger.debug(f"[DISTRIBUTION] copy_message to dist_channel failed: {cpe}")

            # Fallback B: If client is child bot, try main bot (temp.BOT) to post to dist_channel
            if not dis_msg and getattr(temp, "BOT", None) and temp.BOT != client:
                try:
                    dis_msg = await temp.BOT.send_cached_media(
                        chat_id=dist_channel,
                        file_id=str(file_id),
                        caption=caption,
                        parse_mode=enums.ParseMode.HTML
                    )
                except Exception:
                    pass
                if not dis_msg and chat_id_coord and message_id_coord:
                    try:
                        dis_msg = await temp.BOT.copy_message(
                            chat_id=dist_channel,
                            from_chat_id=int(chat_id_coord),
                            message_id=int(message_id_coord),
                            caption=caption,
                            parse_mode=enums.ParseMode.HTML
                        )
                    except Exception:
                        pass

            if dis_msg and getattr(dis_msg, "id", None):
                # Auto-update bot file cache if a new file_id was returned
                try:
                    sent_m = getattr(dis_msg, getattr(dis_msg.media, "value", "document"), None) if getattr(dis_msg, "media", None) else None
                    c_bid = str(getattr(getattr(client, "me", None), "id", ""))
                    if sent_m and getattr(sent_m, "file_id", None) and c_bid:
                        from database.ia_filterdb import unpack_new_file_id, col, sec_col
                        from info import MULTIPLE_DATABASE
                        new_fid = unpack_new_file_id(sent_m.file_id)
                        up_d = {"$set": {f"bot_file_map.{c_bid}": new_fid}, "$addToSet": {"file_ids": new_fid}}
                        col.update_one({"$or": [{"file_id": str(file_id)}, {"file_ids": str(file_id)}]}, up_d)
                        if MULTIPLE_DATABASE:
                            sec_col.update_one({"$or": [{"file_id": str(file_id)}, {"file_ids": str(file_id)}]}, up_d)
                except Exception:
                    pass

                # Forward message from distribution channel to the user (preserves channel mention header)
                forwarded = None
                try:
                    forwarded = await client.forward_messages(
                        chat_id=user_id,
                        from_chat_id=dist_channel,
                        message_ids=dis_msg.id,
                        protect_content=protect_content
                    )
                except Exception as fe:
                    logger.warning(f"[DISTRIBUTION] forward_messages via client failed: {fe}. Trying temp.BOT...")
                    if getattr(temp, "BOT", None) and temp.BOT != client:
                        try:
                            forwarded = await temp.BOT.forward_messages(
                                chat_id=user_id,
                                from_chat_id=dist_channel,
                                message_ids=dis_msg.id,
                                protect_content=protect_content
                            )
                        except Exception as fe2:
                            logger.error(f"[DISTRIBUTION] forward_messages via temp.BOT failed: {fe2}")

                user_msg = forwarded[0] if isinstance(forwarded, list) else forwarded

                # Immediately delete the message from the distribution channel in background
                asyncio.create_task(_safe_delete_channel_message(client, dist_channel, dis_msg.id))
                if getattr(temp, "BOT", None) and temp.BOT != client:
                    asyncio.create_task(_safe_delete_channel_message(temp.BOT, dist_channel, dis_msg.id))

                if user_msg and getattr(user_msg, "id", None):
                    if auto_delete_delay:
                        schedule_filter_message_delete(client, user_msg.chat.id, user_msg.id, auto_delete_delay)
                    return user_msg

        except Exception as dist_err:
            logger.error(f"[DISTRIBUTION CHANNEL ERROR] {dist_err}. Falling back to direct send.")

    # 2. Direct delivery fallback (if distribution channel not configured or delivery through it failed)
    user_msg = None
    try:
        user_msg = await client.send_cached_media(
            chat_id=user_id,
            file_id=str(file_id),
            caption=caption,
            parse_mode=enums.ParseMode.HTML,
            protect_content=protect_content,
            reply_markup=reply_markup,
            reply_to_message_id=reply_to_message_id
        )
    except Exception as d_err:
        logger.warning(f"[DIRECT SEND FAILED] file_id={file_id} err={d_err}. Trying copy fallback...")
        if chat_id_coord and message_id_coord:
            try:
                user_msg = await client.copy_message(
                    chat_id=user_id,
                    from_chat_id=int(chat_id_coord),
                    message_id=int(message_id_coord),
                    caption=caption,
                    parse_mode=enums.ParseMode.HTML,
                    protect_content=protect_content,
                    reply_markup=reply_markup,
                    reply_to_message_id=reply_to_message_id
                )
            except Exception as c_err:
                logger.error(f"[DIRECT COPY FAILED] {c_err}")

        if not user_msg and getattr(temp, "BOT", None) and temp.BOT != client:
            try:
                user_msg = await temp.BOT.send_cached_media(
                    chat_id=user_id,
                    file_id=str(file_id),
                    caption=caption,
                    parse_mode=enums.ParseMode.HTML,
                    protect_content=protect_content,
                    reply_markup=reply_markup,
                    reply_to_message_id=reply_to_message_id
                )
            except Exception:
                pass

    if user_msg and getattr(user_msg, "id", None):
        if auto_delete_delay:
            schedule_filter_message_delete(client, user_msg.chat.id, user_msg.id, auto_delete_delay)
        return user_msg

    return None


# ─── Group Ephemeral ("Only visible to you") Bot API Helpers ─────────────────

def is_ephemeral_message(chat_id: int | str, msg_id: int | str) -> dict | None:
    """Return metadata dict if (chat_id, msg_id) is a tracked ephemeral message."""
    if not chat_id or not msg_id:
        return None
    try:
        key = (int(chat_id), int(msg_id))
        info_d = getattr(temp, "EPHEMERAL_MESSAGES", {}).get(key)
        if info_d:
            return info_d
        return getattr(temp, "EPHEMERAL_MSG_BY_ID", {}).get(int(msg_id))
    except Exception:
        return None


def extract_query_chat_msg(query, key: str = None) -> tuple[int, int]:
    """Safely extract (chat_id, msg_id) from a CallbackQuery, including ephemeral messages."""
    msg = getattr(query, "message", None)
    chat_id = getattr(getattr(msg, "chat", None), "id", None) if msg else None
    ep_mid = getattr(msg, "ephemeral_message_id", None) if msg else None
    raw_mid = getattr(msg, "id", None) if msg else None
    msg_id = ep_mid if ep_mid else raw_mid

    if (not chat_id or not msg_id) and key and "-" in str(key):
        try:
            c_part, m_part = str(key).rsplit("-", 1)
            if not chat_id:
                chat_id = int(c_part)
            if not msg_id:
                msg_id = int(m_part)
        except Exception:
            pass

    if (not chat_id) and msg_id:
        ep_info = getattr(temp, "EPHEMERAL_MSG_BY_ID", {}).get(int(msg_id))
        if ep_info:
            chat_id = ep_info.get("chat_id")

    # Ensure Kurigram-parsed ephemeral callbacks are tracked even across bot restarts
    if ep_mid and chat_id:
        try:
            cid_i = int(chat_id)
            mid_i = int(ep_mid)
            if not is_ephemeral_message(cid_i, mid_i):
                recv_u = getattr(msg, "receiver_user", None)
                from_u = getattr(query, "from_user", None)
                uid_i = int(getattr(recv_u, "id", None) or getattr(from_u, "id", None) or 0)
                is_ph = bool(getattr(msg, "photo", None) or getattr(msg, "caption", None))
                _register_ephemeral_message(getattr(query, "_client", None) or getattr(msg, "_client", None), cid_i, mid_i, uid_i, is_ph, _get_ephemeral_bot_token())
        except Exception:
            pass

    return int(chat_id or 0), int(msg_id or 0)


def _get_ephemeral_bot_token(client=None) -> str:
    """Resolve the Telegram Bot API token for the given client."""
    import info
    tok = getattr(client, "bot_token", None) or getattr(client, "_bot_token", None)
    if tok:
        return str(tok).strip()
    c_bid = getattr(getattr(client, "me", None), "id", None)
    if c_bid and hasattr(temp, "DELIVERY_BOT_INFO"):
        d_info = temp.DELIVERY_BOT_INFO.get(int(c_bid))
        if isinstance(d_info, dict) and d_info.get("token"):
            return str(d_info["token"]).strip()
    return str(
        getattr(info, "BOT_TOKEN", "")
        or os.environ.get("BOT_TOKEN", "")
        or getattr(temp, "BOT_TOKEN", "")
        or ""
    ).strip()


def _serialize_ephemeral_markup(reply_markup, strip_styles: bool = False) -> dict | None:
    """Convert a Pyrogram InlineKeyboardMarkup (or list/dict) into Bot API JSON reply_markup."""
    if not reply_markup:
        return None
    if isinstance(reply_markup, dict):
        return reply_markup

    rows_src = getattr(reply_markup, "inline_keyboard", None)
    if rows_src is None and isinstance(reply_markup, list):
        rows_src = reply_markup
    if not rows_src:
        return None

    out_rows = []
    for row in rows_src:
        out_row = []
        for btn in (row if isinstance(row, list) else [row]):
            if isinstance(btn, dict):
                b_dict = dict(btn)
                if strip_styles:
                    b_dict.pop("style", None)
                    b_dict.pop("icon_custom_emoji_id", None)
                out_row.append(b_dict)
                continue
            b_dict = {"text": str(getattr(btn, "text", "") or "")}
            if getattr(btn, "url", None):
                b_dict["url"] = str(btn.url)
            elif getattr(btn, "callback_data", None):
                cb = btn.callback_data
                b_dict["callback_data"] = cb.decode("utf-8") if isinstance(cb, bytes) else str(cb)
            elif getattr(btn, "switch_inline_query_current_chat", None) is not None:
                b_dict["switch_inline_query_current_chat"] = str(btn.switch_inline_query_current_chat)
            elif getattr(btn, "switch_inline_query", None) is not None:
                b_dict["switch_inline_query"] = str(btn.switch_inline_query)
            if not strip_styles:
                style = getattr(btn, "style", None)
                if style:
                    b_dict["style"] = str(getattr(style, "value", style))
                icon_id = getattr(btn, "icon_custom_emoji_id", None)
                if icon_id:
                    b_dict["icon_custom_emoji_id"] = str(icon_id)
            out_row.append(b_dict)
        if out_row:
            out_rows.append(out_row)
    return {"inline_keyboard": out_rows} if out_rows else None


def _register_ephemeral_message(client, chat_id: int, ephem_msg_id: int, receiver_user_id: int, is_photo: bool, bot_token: str):
    """Store ephemeral message state and populate Pyrogram message_cache so callbacks resolve cleanly."""
    from pyrogram import enums
    from pyrogram.types import Message as PyroMsg, Chat as PyroChat

    cid = int(chat_id)
    mid = int(ephem_msg_id)
    uid = int(receiver_user_id)

    if not hasattr(temp, "EPHEMERAL_MESSAGES") or not isinstance(temp.EPHEMERAL_MESSAGES, dict):
        temp.EPHEMERAL_MESSAGES = {}
    if not hasattr(temp, "EPHEMERAL_MSG_BY_ID") or not isinstance(temp.EPHEMERAL_MSG_BY_ID, dict):
        temp.EPHEMERAL_MSG_BY_ID = {}

    if len(temp.EPHEMERAL_MESSAGES) > 5000:
        temp.EPHEMERAL_MESSAGES.clear()
    if len(temp.EPHEMERAL_MSG_BY_ID) > 5000:
        temp.EPHEMERAL_MSG_BY_ID.clear()

    meta = {
        "chat_id": cid,
        "msg_id": mid,
        "user_id": uid,
        "is_photo": bool(is_photo),
        "bot_token": bot_token
    }
    temp.EPHEMERAL_MESSAGES[(cid, mid)] = meta
    temp.EPHEMERAL_MSG_BY_ID[mid] = meta

    try:
        syn_chat = PyroChat(id=cid, type=enums.ChatType.SUPERGROUP, client=client)
        syn_msg = PyroMsg(
            id=mid,
            chat=syn_chat,
            from_user=getattr(client, "me", None),
            caption="ephemeral" if is_photo else None,
            text=None if is_photo else "ephemeral",
            client=client
        )
        if client and hasattr(client, "message_cache") and client.message_cache is not None:
            mc = client.message_cache
            if hasattr(mc, "__setitem__"):
                mc[(cid, mid)] = syn_msg
        return syn_msg
    except Exception:
        class _MiniChat:
            def __init__(self, cid_):
                self.id = cid_
                self.type = enums.ChatType.SUPERGROUP
        class _MiniMsg:
            def __init__(self, cid_, mid_, is_p):
                self.id = mid_
                self.chat = _MiniChat(cid_)
                self.photo = bool(is_p)
                self.caption = "ephemeral" if is_p else None
                self.text = None if is_p else "ephemeral"
        return _MiniMsg(cid, mid, is_photo)


async def send_ephemeral_group_message(
    client,
    chat_id: int,
    receiver_user_id: int,
    text: str = None,
    photo: str | list[str] = None,
    caption: str = None,
    reply_markup=None,
    reply_to_message_id: int = None,
    callback_query_id: str = None,
    allow_standard_fallback: bool = False
):
    """
    Send an ephemeral message ('Only visible to you') in a group using Telegram Bot API HTTP.
    Returns a synthetic Pyrogram Message object on success, or None on failure.
    """
    import aiohttp
    import info

    bot_tok = _get_ephemeral_bot_token(client)
    if not bot_tok or not chat_id or not receiver_user_id:
        return None

    cid = int(chat_id)
    uid = int(receiver_user_id)
    ephem_params = {"receiver_user_id": uid}
    if callback_query_id:
        ephem_params["callback_query_id"] = str(callback_query_id)

    photo_candidates = []
    if isinstance(photo, list):
        photo_candidates = [str(p).strip() for p in photo if p and str(p).strip() and str(p).strip().upper() != "N/A"]
    elif photo and str(photo).strip() and str(photo).strip().upper() != "N/A":
        photo_candidates = [str(photo).strip()]

    default_poster = getattr(info, "DEFAULT_POSTER", None) or "https://files.catbox.moe/zck4ym.jpg"
    if photo_candidates and str(default_poster) not in photo_candidates:
        photo_candidates.append(str(default_poster))

    msg_body = str(caption if caption is not None else (text or ""))
    styled_mk = _serialize_ephemeral_markup(reply_markup, strip_styles=False)
    plain_mk = _serialize_ephemeral_markup(reply_markup, strip_styles=True)

    attempts = []
    for p_url in photo_candidates[:3]:
        attempts.append(("sendPhoto", True, {
            "chat_id": cid,
            "photo": p_url,
            "caption": msg_body[:1024],
            "parse_mode": "HTML",
            "ephemeral_message_parameters": ephem_params
        }))
    attempts.append(("sendMessage", False, {
        "chat_id": cid,
        "text": msg_body[:4096],
        "parse_mode": "HTML",
        "ephemeral_message_parameters": ephem_params
    }))

    async with aiohttp.ClientSession() as session:
        ephem_modes = [True, False] if allow_standard_fallback else [True]
        for use_ephem in ephem_modes:
            for method, is_photo, base_payload in attempts:
                for mk_variant in ([styled_mk, plain_mk] if styled_mk else [None]):
                    for use_reply in ([True, False] if reply_to_message_id else [False]):
                        payload = dict(base_payload)
                        if not use_ephem:
                            payload.pop("ephemeral_message_parameters", None)
                        if mk_variant:
                            payload["reply_markup"] = mk_variant
                        if use_reply and reply_to_message_id:
                            payload["reply_parameters"] = {"message_id": int(reply_to_message_id), "allow_sending_without_reply": True}

                        api_url = f"https://api.telegram.org/bot{bot_tok}/{method}"
                        try:
                            async with session.post(api_url, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                                res_json = await resp.json()
                                if res_json.get("ok"):
                                    res_obj = res_json.get("result") or {}
                                    ephem_id = res_obj.get("ephemeral_message_id") or res_obj.get("message_id")
                                    if ephem_id:
                                        if use_ephem:
                                            return _register_ephemeral_message(client, cid, ephem_id, uid, is_photo, bot_tok)
                                        class _StdChat:
                                            def __init__(self, cid_):
                                                self.id = cid_
                                        class _StdMsg:
                                            def __init__(self, cid_, mid_, is_p):
                                                self.id = mid_
                                                self.chat = _StdChat(cid_)
                                                self.photo = bool(is_p)
                                        return _StdMsg(cid, ephem_id, is_photo)
                                desc = str(res_json.get("description", ""))
                                desc_low = desc.lower()
                                logger.warning(f"[EPHEMERAL SEND FAILED] method={method} ephem={use_ephem} chat={cid} user={uid} desc={desc}")
                                if use_reply and any(x in desc_low for x in ("reply", "message to be replied not found")):
                                    continue
                                if mk_variant is styled_mk and any(x in desc_low for x in ("style", "reply_markup", "button")):
                                    break
                                if use_ephem and ("ephemeral" in desc_low or "administrator" in desc_low or "channel" in desc_low):
                                    if allow_standard_fallback:
                                        break
                                    return None
                                break
                        except Exception as ex:
                            logger.warning(f"[EPHEMERAL SEND EXCEPTION] method={method} err={ex}")
                            break
                else:
                    continue
                if use_ephem and allow_standard_fallback:
                    break
    return None


async def edit_ephemeral_group_message(
    client,
    chat_id: int,
    message_id: int,
    receiver_user_id: int = None,
    text: str = None,
    caption: str = None,
    photo: str = None,
    reply_markup=None
) -> bool:
    """
    Edit an existing ephemeral message via Telegram Bot API HTTP
    (editEphemeralMessageMedia / editEphemeralMessageCaption / editEphemeralMessageText).
    """
    import aiohttp

    meta = is_ephemeral_message(chat_id, message_id) or {}
    uid = int(receiver_user_id or meta.get("user_id") or 0)
    bot_tok = meta.get("bot_token") or _get_ephemeral_bot_token(client)
    is_photo = meta.get("is_photo", False)
    if not uid or not bot_tok:
        return False

    cid = int(chat_id)
    mid = int(message_id)
    styled_mk = _serialize_ephemeral_markup(reply_markup, strip_styles=False)
    plain_mk = _serialize_ephemeral_markup(reply_markup, strip_styles=True)
    body = str(caption if caption is not None else (text or ""))

    if photo and str(photo).strip() and str(photo).strip().upper() != "N/A":
        method = "editEphemeralMessageMedia"
        base_payload = {
            "chat_id": cid,
            "receiver_user_id": uid,
            "ephemeral_message_id": mid,
            "media": {
                "type": "photo",
                "media": str(photo).strip(),
                "caption": body[:1024],
                "parse_mode": "HTML"
            }
        }
        new_is_photo = True
    elif caption is None and text is None and reply_markup is not None:
        method = "editEphemeralMessageReplyMarkup"
        base_payload = {
            "chat_id": cid,
            "receiver_user_id": uid,
            "ephemeral_message_id": mid
        }
        new_is_photo = is_photo
    elif is_photo:
        method = "editEphemeralMessageCaption"
        base_payload = {
            "chat_id": cid,
            "receiver_user_id": uid,
            "ephemeral_message_id": mid,
            "caption": body[:1024],
            "parse_mode": "HTML"
        }
        new_is_photo = True
    else:
        method = "editEphemeralMessageText"
        base_payload = {
            "chat_id": cid,
            "receiver_user_id": uid,
            "ephemeral_message_id": mid,
            "text": body[:4096],
            "parse_mode": "HTML"
        }
        new_is_photo = False

    async with aiohttp.ClientSession() as session:
        for mk_variant in ([styled_mk, plain_mk] if styled_mk else [None]):
            payload = dict(base_payload)
            if mk_variant:
                payload["reply_markup"] = mk_variant
            api_url = f"https://api.telegram.org/bot{bot_tok}/{method}"
            try:
                async with session.post(api_url, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    res_json = await resp.json()
                    if res_json.get("ok"):
                        _register_ephemeral_message(client, cid, mid, uid, new_is_photo, bot_tok)
                        return True
                    desc = str(res_json.get("description", ""))
                    if "message is not modified" in desc.lower():
                        return True
                    logger.warning(f"[EPHEMERAL EDIT FAILED] method={method} chat={cid} mid={mid} desc={desc}")
                    if mk_variant is styled_mk and any(x in desc.lower() for x in ("style", "reply_markup", "button")):
                        continue
                    # If editEphemeralMessageMedia failed on photo URL, try updating caption/text instead
                    if method == "editEphemeralMessageMedia":
                        fb_method = "editEphemeralMessageCaption" if is_photo else "editEphemeralMessageText"
                        fb_payload = {
                            "chat_id": cid,
                            "receiver_user_id": uid,
                            "ephemeral_message_id": mid,
                            ("caption" if is_photo else "text"): body[:1024 if is_photo else 4096],
                            "parse_mode": "HTML"
                        }
                        if mk_variant:
                            fb_payload["reply_markup"] = mk_variant
                        async with session.post(f"https://api.telegram.org/bot{bot_tok}/{fb_method}", json=fb_payload, timeout=aiohttp.ClientTimeout(total=10)) as fb_resp:
                            fb_json = await fb_resp.json()
                            if fb_json.get("ok") or "not modified" in str(fb_json.get("description", "")).lower():
                                return True
                    break
            except Exception as ex:
                logger.warning(f"[EPHEMERAL EDIT EXCEPTION] method={method} err={ex}")
                break
    return False


async def delete_ephemeral_group_message(client, chat_id: int, message_id: int, receiver_user_id: int = None) -> bool:
    """Delete an ephemeral message via Telegram Bot API deleteEphemeralMessage."""
    import aiohttp

    meta = is_ephemeral_message(chat_id, message_id) or {}
    uid = int(receiver_user_id or meta.get("user_id") or 0)
    bot_tok = meta.get("bot_token") or _get_ephemeral_bot_token(client)
    if not uid or not bot_tok:
        return False

    payload = {
        "chat_id": int(chat_id),
        "receiver_user_id": uid,
        "ephemeral_message_id": int(message_id)
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(f"https://api.telegram.org/bot{bot_tok}/deleteEphemeralMessage", json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                res_json = await resp.json()
                if res_json.get("ok"):
                    if hasattr(temp, "EPHEMERAL_MESSAGES"):
                        temp.EPHEMERAL_MESSAGES.pop((int(chat_id), int(message_id)), None)
                    if hasattr(temp, "EPHEMERAL_MSG_BY_ID"):
                        temp.EPHEMERAL_MSG_BY_ID.pop(int(message_id), None)
                    return True
    except Exception as ex:
        logger.debug(f"[EPHEMERAL DELETE ERROR] {ex}")
    return False


def _detect_bot_api_media_method(file_id: str, file_name: str = "") -> tuple[str, str, list[str]]:
    """Return (bot_api_method, media_field_name, file_id_candidates) from a Pyrogram/BotAPI file_id."""
    from pyrogram.file_id import FileId, FileType

    candidates = []
    method = "sendDocument"
    field = "document"

    try:
        decoded = FileId.decode(str(file_id))
        re_encoded = decoded.encode()
        if re_encoded and re_encoded not in candidates:
            candidates.append(re_encoded)
        if decoded.file_type in (FileType.VIDEO, FileType.VIDEO_NOTE):
            method, field = "sendVideo", "video"
        elif decoded.file_type == FileType.AUDIO:
            method, field = "sendAudio", "audio"
        elif decoded.file_type == FileType.ANIMATION:
            method, field = "sendAnimation", "animation"
    except Exception:
        fn_low = str(file_name or "").lower()
        if fn_low.endswith((".mp4", ".mkv", ".mov", ".webm", ".avi")):
            method, field = "sendVideo", "video"

    if str(file_id) not in candidates:
        candidates.append(str(file_id))
    return method, field, candidates


async def _refresh_native_bot_file_id(client, raw_file_id: str, chat_id_coord=None, message_id_coord=None) -> str | None:
    """
    Use a buffer channel (distribution channel or LOG_CHANNEL) to obtain a fresh Bot API-compatible
    file_id belonging to `client` when a legacy/cross-bot file_id is rejected by Bot API HTTP.
    """
    import info
    from pyrogram import enums

    buf_chan = None
    try:
        from database.series_db import get_distribution_channel
        buf_chan = await get_distribution_channel()
    except Exception:
        pass
    if not buf_chan:
        buf_chan = getattr(info, "LOG_CHANNEL", None)
    if not buf_chan:
        return None

    buf_msg = None
    try:
        buf_msg = await client.send_cached_media(chat_id=buf_chan, file_id=str(raw_file_id), caption="")
    except Exception:
        buf_msg = None

    if not buf_msg and chat_id_coord and message_id_coord:
        try:
            buf_msg = await client.copy_message(
                chat_id=buf_chan,
                from_chat_id=int(chat_id_coord),
                message_id=int(message_id_coord),
                caption=""
            )
        except Exception:
            buf_msg = None

    if buf_msg and getattr(buf_msg, "id", None):
        fresh_fid = None
        try:
            m_attr = getattr(buf_msg.media, "value", "document") if getattr(buf_msg, "media", None) else "document"
            media_obj = getattr(buf_msg, m_attr, None)
            if media_obj and getattr(media_obj, "file_id", None):
                fresh_fid = str(media_obj.file_id)
                c_bid = str(getattr(getattr(client, "me", None), "id", "") or "")
                if c_bid:
                    from database.ia_filterdb import unpack_new_file_id, col, sec_col
                    from info import MULTIPLE_DATABASE
                    packed_fid = unpack_new_file_id(fresh_fid)
                    up_d = {"$set": {f"bot_file_map.{c_bid}": packed_fid}, "$addToSet": {"file_ids": packed_fid}}
                    col.update_one({"$or": [{"file_id": str(raw_file_id)}, {"file_ids": str(raw_file_id)}]}, up_d)
                    if MULTIPLE_DATABASE:
                        sec_col.update_one({"$or": [{"file_id": str(raw_file_id)}, {"file_ids": str(raw_file_id)}]}, up_d)
        except Exception:
            pass
        asyncio.create_task(_safe_delete_channel_message(client, buf_chan, buf_msg.id))
        return fresh_fid
    return None


_EPHEMERAL_DELETE_TASKS = {}


async def _delete_ephemeral_after(client, chat_id: int, message_id: int, receiver_user_id: int, delay: int = 240):
    key = (int(chat_id), int(message_id), int(receiver_user_id))
    try:
        await asyncio.sleep(delay)
        await delete_ephemeral_group_message(client, int(chat_id), int(message_id), receiver_user_id=int(receiver_user_id))
    except asyncio.CancelledError:
        pass
    except Exception as ex:
        logger.debug(f"[EPHEMERAL AUTO DELETE ERROR] chat={chat_id} mid={message_id} err={ex}")
    finally:
        _EPHEMERAL_DELETE_TASKS.pop(key, None)


def schedule_ephemeral_message_delete(client, chat_id: int, message_id: int, receiver_user_id: int, delay: int = 240):
    """Schedule auto-deletion of an ephemeral group message via deleteEphemeralMessage after `delay` seconds."""
    if not chat_id or not message_id or not receiver_user_id or delay <= 0:
        return None
    key = (int(chat_id), int(message_id), int(receiver_user_id))
    old = _EPHEMERAL_DELETE_TASKS.get(key)
    if old and not old.done():
        try:
            old.cancel()
        except Exception:
            pass
    task = asyncio.create_task(_delete_ephemeral_after(client, int(chat_id), int(message_id), int(receiver_user_id), delay))
    _EPHEMERAL_DELETE_TASKS[key] = task
    return task


async def send_ephemeral_file_in_group(
    client,
    chat_id: int,
    receiver_user_id: int,
    file_doc: dict | str,
    caption: str = "",
    callback_query_id: str = None,
    auto_delete_delay: int = 240,
    allow_standard_fallback: bool = False
) -> bool:
    """
    Send a media file (document/video/audio) inside a group as an ephemeral message
    visible ONLY to `receiver_user_id`. Handles FloodWait, cross-bot file_id refresh,
    and automatic ephemeral deletion after `auto_delete_delay` seconds.
    """
    import aiohttp

    bot_tok = _get_ephemeral_bot_token(client)
    if not bot_tok or not chat_id or not receiver_user_id:
        return False

    if isinstance(file_doc, str):
        file_doc = {"file_id": file_doc}

    c_bid = str(getattr(getattr(client, "me", None), "id", "") or "")
    raw_fid = str((file_doc.get("bot_file_map") or {}).get(c_bid) or file_doc.get("file_id") or "")
    if not raw_fid:
        return False

    fname = file_doc.get("file_name", "")
    method, field, fid_candidates = _detect_bot_api_media_method(raw_fid, fname)
    ephem_params = {"receiver_user_id": int(receiver_user_id)}
    if callback_query_id:
        ephem_params["callback_query_id"] = str(callback_query_id)

    async def _post_media(sess, api_method: str, media_field: str, fid_val: str, use_ephem: bool = True) -> tuple[bool, str, int]:
        payload = {
            "chat_id": int(chat_id),
            media_field: fid_val,
            "caption": str(caption or "")[:1024],
            "parse_mode": "HTML",
        }
        if use_ephem:
            payload["ephemeral_message_parameters"] = ephem_params
        try:
            async with sess.post(f"https://api.telegram.org/bot{bot_tok}/{api_method}", json=payload, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                res_json = await resp.json()
                if res_json.get("ok"):
                    res_obj = res_json.get("result") or {}
                    ephem_id = res_obj.get("ephemeral_message_id") or res_obj.get("message_id")
                    if ephem_id:
                        if use_ephem:
                            _register_ephemeral_message(client, int(chat_id), ephem_id, int(receiver_user_id), True, bot_tok)
                            if auto_delete_delay and auto_delete_delay > 0:
                                schedule_ephemeral_message_delete(client, int(chat_id), ephem_id, int(receiver_user_id), delay=auto_delete_delay)
                        elif auto_delete_delay and auto_delete_delay > 0:
                            schedule_filter_message_delete(client, int(chat_id), ephem_id, delay=auto_delete_delay)
                    return True, "", 0
                desc = str(res_json.get("description", ""))
                retry_after = int((res_json.get("parameters") or {}).get("retry_after", 0) or 0)
                return False, desc, retry_after
        except Exception as ex:
            return False, str(ex), 0

    ephem_rejected = False
    async with aiohttp.ClientSession() as session:
        for fid_cand in fid_candidates:
            for _attempt in range(2):
                ok, desc, retry_after = await _post_media(session, method, field, fid_cand, use_ephem=not ephem_rejected)
                if ok:
                    return True
                if allow_standard_fallback and not ephem_rejected and any(x in desc.lower() for x in ("ephemeral", "not supported", "channel")):
                    ephem_rejected = True
                    ok_std, desc_std, _ = await _post_media(session, method, field, fid_cand, use_ephem=False)
                    if ok_std:
                        return True
                    desc = desc_std
                if retry_after > 0:
                    await asyncio.sleep(min(retry_after + 1, 30))
                    continue
                if method != "sendDocument" and "type" in desc.lower():
                    ok2, desc2, _ = await _post_media(session, "sendDocument", "document", fid_cand, use_ephem=not ephem_rejected)
                    if ok2:
                        return True
                break

        # Refresh file_id via buffer channel if packed/cross-bot file_id was rejected
        fresh_fid = await _refresh_native_bot_file_id(
            client,
            raw_fid,
            chat_id_coord=file_doc.get("chat_id"),
            message_id_coord=file_doc.get("message_id")
        )
        if fresh_fid:
            m2, f2, _ = _detect_bot_api_media_method(fresh_fid, fname)
            ok, desc, retry_after = await _post_media(session, m2, f2, fresh_fid, use_ephem=not ephem_rejected)
            if ok:
                return True
            if allow_standard_fallback and not ephem_rejected and any(x in desc.lower() for x in ("ephemeral", "not supported", "channel")):
                ephem_rejected = True
                ok_std, _, _ = await _post_media(session, m2, f2, fresh_fid, use_ephem=False)
                if ok_std:
                    return True
            if retry_after > 0:
                await asyncio.sleep(min(retry_after + 1, 30))
                ok, _, _ = await _post_media(session, m2, f2, fresh_fid, use_ephem=not ephem_rejected)
                if ok:
                    return True
            if m2 != "sendDocument":
                ok2, _, _ = await _post_media(session, "sendDocument", "document", fresh_fid, use_ephem=not ephem_rejected)
                if ok2:
                    return True

    return False


async def deliver_super_files_ephemeral_in_group(
    client,
    chat_id: int,
    user_id: int,
    files: list,
    filter_type: str = "movie",
    title: str = "",
    language: str = "",
    quality: str = "",
    season: int = None,
    sdoc: dict = None,
    callback_query_id: str = None
) -> int:
    """
    Deliver Super Movie or Super Series files directly inside a group as ephemeral messages
    ('Only visible to you') visible exclusively to `user_id`.
    """
    import html
    if not files:
        return 0

    # Preload missing file metadata if only file_id strings/partial dicts were passed
    missing_ids = []
    for f in files:
        if isinstance(f, str):
            missing_ids.append(f)
        elif isinstance(f, dict) and (not f.get("file_name") or not f.get("file_size")):
            if f.get("file_id"):
                missing_ids.append(f["file_id"])
    preloaded_map = {}
    if missing_ids:
        try:
            from database.ia_filterdb import get_bulk_file_details
            preloaded_map = await get_bulk_file_details(missing_ids)
        except Exception:
            pass

    ordered_files = []
    seen_ids = set()
    for f in files:
        if isinstance(f, str):
            fdoc = preloaded_map.get(f, {"file_id": f})
        elif isinstance(f, dict):
            fid = f.get("file_id")
            fdoc = {**preloaded_map[fid], **f} if (fid and fid in preloaded_map) else dict(f)
        else:
            continue
        fid = fdoc.get("file_id")
        if fid:
            if fid in seen_ids:
                continue
            seen_ids.add(fid)
        ordered_files.append(fdoc)

    if filter_type == "series":
        try:
            from plugins.series import _extract_episode_number
        except Exception:
            _extract_episode_number = None

        def _ep_sort_key(f):
            ep = f.get("episode")
            if isinstance(ep, int) and ep > 0:
                return (ep, f.get("file_name", ""))
            try:
                if ep is not None and str(ep).strip().lstrip("-").isdigit() and int(str(ep).strip()) > 0:
                    return (int(str(ep).strip()), f.get("file_name", ""))
            except Exception:
                pass
            if _extract_episode_number:
                ex = _extract_episode_number(f.get("file_name", ""))
                if ex is not None and ex > 0:
                    return (ex, f.get("file_name", ""))
            return (99999, f.get("file_name", ""))

        ordered_files.sort(key=_ep_sort_key)

    total_files = len(ordered_files)
    if total_files == 0:
        return 0

    lang_clean = str(language or "Multi").strip().replace(" ", "_")
    qual_clean = str(quality or "HD").strip().replace(" ", "_")

    if filter_type == "series":
        s_num = int(season) if (season is not None and str(season).isdigit()) else 1
        header_text = (
            f"#Series {s_num:02d}\n"
            f"#{lang_clean}\n"
            f"#{qual_clean}\n\n"
            f"<i>👁 Sending {total_files} episode(s) here (Only visible to you)...</i>"
        )
    else:
        if quality == "SRT" or language == "Subtitle":
            header_text = f"📝 <b>{html.escape(str(title))} (Subtitles)</b>\n#Subtitles\n\n<i>👁 Sending {total_files} file(s) here (Only visible to you)...</i>"
        else:
            header_text = (
                f"🎬 <b>{html.escape(str(title))}</b>\n"
                f"#{lang_clean}\n"
                f"#{qual_clean}\n\n"
                f"<i>👁 Sending {total_files} file(s) here (Only visible to you)...</i>"
            )

    hdr_msg = await send_ephemeral_group_message(
        client=client,
        chat_id=chat_id,
        receiver_user_id=user_id,
        text=header_text,
        callback_query_id=callback_query_id
    )
    if hdr_msg and getattr(hdr_msg, "id", None):
        schedule_ephemeral_message_delete(client, chat_id, hdr_msg.id, user_id, delay=240)

    ep_titles_map = {}
    file_ep_info = []
    if filter_type == "series":
        try:
            from plugins.series import _extract_episode_number, _extract_season_number
            for f in ordered_files:
                s_v = f.get("season")
                e_v = f.get("episode")
                fn = f.get("file_name", "")
                if s_v is None or str(s_v).strip() in ("0", "None", ""):
                    s_v = _extract_season_number(fn) or (season or 1)
                if e_v is None or str(e_v).strip() in ("0", "None", ""):
                    e_v = _extract_episode_number(fn) or 1
                try:
                    s_i = int(s_v)
                except Exception:
                    s_i = 1
                try:
                    e_i = int(e_v)
                except Exception:
                    e_i = 1
                file_ep_info.append((s_i, e_i))
            tmdb_id = (sdoc.get("tmdb_id") if sdoc else None) or ordered_files[0].get("tmdb_id")
            imdb_id = (sdoc.get("imdb_id") if sdoc else None) or ordered_files[0].get("imdb_id")
            ep_titles_map = await prefetch_series_episode_titles(
                series_name=title,
                tmdb_id=tmdb_id,
                imdb_id=imdb_id,
                pairs=file_ep_info
            )
        except Exception:
            pass

    delivered = 0
    for idx, fdoc in enumerate(ordered_files, 1):
        fname = html.escape(str(fdoc.get("file_name", "File")).strip()[:250])
        fsize = get_size(fdoc.get("file_size", 0)) if fdoc.get("file_size") else "Unknown Size"
        raw_lang = fdoc.get("language") or language or "Unknown"
        lang_str = html.escape(str(raw_lang).strip())
        raw_qual = fdoc.get("quality") or fdoc.get("resolution") or quality or "HD"
        res_str = html.escape(str(raw_qual).strip())

        if filter_type == "series":
            pair = file_ep_info[idx - 1] if (0 <= idx - 1 < len(file_ep_info)) else (1, idx)
            ep_title = html.escape(str(ep_titles_map.get(pair) or f"Episode {pair[1]:02d}").strip())
            raw_codec = fdoc.get("codec") or ("H.265 10bit" if ("265" in str(raw_qual).lower() or "hevc" in fname.lower()) else ("H.264" if "264" in str(raw_qual).lower() else "AAC/x264"))
            codec_str = html.escape(str(raw_codec).strip())
            cap = (
                f"o Series: {html.escape(str(title or fname))}\n"
                f"o Language: {lang_str}\n"
                f"o Resolution: {res_str}\n"
                f"o Codec: {codec_str}\n"
                f"o Episode Title: {ep_title}\n"
                f"o File Size: {fsize}\n\n"
                f"<blockquote>👁 Only visible to you • Auto-deletes in 4 minutes • Forward to Saved Messages to keep &amp; download!\n"
                f"📌 ഇത് നിങ്ങൾക്ക് മാത്രമേ കാണാൻ സാധിക്കൂ • 4 മിനിറ്റിനുള്ളിൽ ഓട്ടോമാറ്റിക്കായി ഡിലീറ്റ് ആകും • സേവ് ചെയ്യാനും ഡൗൺലോഡ് ചെയ്യാനും Saved Messages-ലേക്ക് Forward ചെയ്യുക!</blockquote>"
            )
        else:
            cap = (
                f"<i>⇝ File Name: {fname}\n"
                f"⇝ Size: {fsize}\n"
                f"⇝ Language: {lang_str}\n"
                f"⇝ Total: {idx}/{total_files}\n\n"
                f"❧ https://t.me/+5RSSPoQTypk3ZmE1</i>\n\n"
                f"<blockquote>👁 Only visible to you • Auto-deletes in 4 minutes • Forward to Saved Messages to keep &amp; download!\n"
                f"📌 ഇത് നിങ്ങൾക്ക് മാത്രമേ കാണാൻ സാധിക്കൂ • 4 മിനിറ്റിനുള്ളിൽ ഓട്ടോമാറ്റിക്കായി ഡിലീറ്റ് ആകും • സേവ് ചെയ്യാനും ഡൗൺലോഡ് ചെയ്യാനും Saved Messages-ലേക്ക് Forward ചെയ്യുക!</blockquote>"
            )

        ok = await send_ephemeral_file_in_group(
            client=client,
            chat_id=chat_id,
            receiver_user_id=user_id,
            file_doc=fdoc,
            caption=cap,
            auto_delete_delay=240
        )
        if ok:
            delivered += 1
        await asyncio.sleep(0.25)

    if delivered > 0:
        ended_text = (
            f"✅ <b>All {delivered}/{total_files} file(s) sent!</b>\n\n"
            f"<blockquote>👁 <b>Only Visible To You</b>\n"
            f"• These files are visible <b>ONLY to you</b> in this group.\n"
            f"• ⏳ <b>Auto Delete:</b> All sent files &amp; messages will be automatically deleted after <b>4 minutes</b>.\n"
            f"• 💾 <b>Save &amp; Download:</b> Forward the files to your <b>Saved Messages</b> to keep and download them anytime!\n\n"
            f"📌 <b>ശ്രദ്ധിക്കുക (Only Visible To You)</b>\n"
            f"• ഈ ഫയലുകൾ ഗ്രൂപ്പിൽ <b>നിങ്ങൾക്ക് മാത്രമേ</b> കാണാൻ കഴിയൂ (മറ്റുള്ളവർക്ക് കാണില്ല).\n"
            f"• ⏳ <b>ഓട്ടോമാറ്റിക് ഡിലീറ്റ്:</b> അയച്ച എല്ലാ ഫയലുകളും മെസ്സേജുകളും <b>4 മിനിറ്റിനുള്ളിൽ</b> ഓട്ടോമാറ്റിക്കായി ഡിലീറ്റ് ആകും.\n"
            f"• 💾 <b>സേവ് &amp; ഡൗൺലോഡ്:</b> ഫയലുകൾ നഷ്ടപ്പെടാതിരിക്കാനും ഡൗൺലോഡ് ചെയ്യാനും അവ നിങ്ങളുടെ <b>Saved Messages</b>-ലേക്ക് Forward ചെയ്യുക!</blockquote>"
        )
        end_msg = await send_ephemeral_group_message(
            client=client,
            chat_id=chat_id,
            receiver_user_id=user_id,
            text=ended_text
        )
        if end_msg and getattr(end_msg, "id", None):
            schedule_ephemeral_message_delete(client, chat_id, end_msg.id, user_id, delay=240)

    return delivered


async def trigger_channel_ephemeral_delivery(
    client,
    query,
    user_id: int,
    files: list,
    filter_type: str = "movie",
    title: str = "",
    year: str = "N/A",
    language: str = "",
    quality: str = "",
    season: int = None,
    poster: str = None,
    metadata: dict = None,
) -> bool:
    """
    Shared trigger for Super Filter (Movie/Series Quality click) and Normal Filter
    (Get All File click) when Channel Ephemeral Delivery Mode is enabled.
    Sends files into the configured channel (only visible to `user_id`, 30m auto-delete)
    and presents a clickable 'Open Channel' button to the user.
    """
    from database.series_db import get_channel_ephemeral_delivery_id
    from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from pyrogram import enums
    import info

    if not files or not user_id:
        return False

    channel_id = await get_channel_ephemeral_delivery_id()
    auth_ch = getattr(info, "AUTH_CHANNEL", None)
    admins = getattr(info, "ADMINS", []) or []
    if auth_ch and user_id not in admins:
        try:
            if not await is_subscribed(client, user_id):
                req_mode = getattr(info, "REQUEST_TO_JOIN_MODE", False)
                invite_link = await get_fsub_invite_link(client, auth_ch, creates_join_request=req_mode)
                if invite_link:
                    btn_txt = "📢 Send Join Request" if req_mode else "📢 Join Channel"
                    try:
                        await query.answer("📢 Please join our channel first!", show_alert=True)
                    except Exception:
                        pass
                    if query.message:
                        await query.message.reply_text(
                            "📢 <b>Please join our channel first to get files!</b>",
                            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(btn_txt, url=invite_link)]]),
                            parse_mode=enums.ParseMode.HTML,
                        )
                    return True
        except Exception:
            pass

    if is_delivery_in_progress(user_id):
        try:
            await query.answer("⏳ Please wait! Previous files are still sending...", show_alert=True)
        except Exception:
            pass
        return True

    channel_url = await get_ephemeral_channel_url(client, channel_id)
    try:
        await query.answer("📢 Sending files to Channel! Click Open Channel.", show_alert=False)
    except Exception:
        pass

    async def _run_delivery():
        set_delivery_in_progress(user_id, True)
        try:
            await deliver_files_to_ephemeral_channel(
                client=client,
                channel_id=channel_id,
                user_id=user_id,
                files=files,
                filter_type=filter_type,
                title=title,
                year=year,
                language=language,
                quality=quality,
                season=season,
                poster=poster,
                metadata=metadata,
            )
        finally:
            set_delivery_in_progress(user_id, False)

    asyncio.create_task(_run_delivery())

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("📢 Open Channel (Your Files)", url=channel_url)]])
    notice_text = (
        f"📢 <b>Files are being sent to the Channel!</b>\n\n"
        f"👁 <i>Only visible to you • Auto-deletes in 30 minutes</i>\n"
        f"👇 <b>Click below to open the channel:</b>"
    )
    if query.message:
        q_cid = getattr(getattr(query.message, "chat", None), "id", None)
        q_mid = getattr(query.message, "ephemeral_message_id", None) or getattr(query.message, "id", None)
        edited = False
        if q_cid and q_mid and (getattr(query.message, "ephemeral_message_id", None) or is_ephemeral_message(q_cid, q_mid)):
            try:
                edited = await edit_ephemeral_group_message(
                    client=client,
                    chat_id=q_cid,
                    message_id=q_mid,
                    receiver_user_id=user_id,
                    text=notice_text,
                    caption=notice_text,
                    reply_markup=markup,
                )
            except Exception:
                edited = False
        if not edited:
            try:
                if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                    await query.message.edit_caption(caption=notice_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                else:
                    await query.message.edit_text(text=notice_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                edited = True
            except Exception:
                try:
                    await query.message.edit_reply_markup(reply_markup=markup)
                    edited = True
                except Exception:
                    edited = False
        if edited and q_cid and q_mid:
            if is_ephemeral_message(q_cid, q_mid):
                schedule_ephemeral_message_delete(client, q_cid, q_mid, user_id, delay=180)
            else:
                schedule_filter_message_delete(client, q_cid, q_mid, delay=180 if int(q_cid) < 0 else 600)
        elif not edited:
            try:
                await client.send_message(
                    chat_id=user_id,
                    text=notice_text,
                    reply_markup=markup,
                    parse_mode=enums.ParseMode.HTML,
                )
            except Exception:
                pass
    return True


CHANNEL_REQUESTER_STICKER_ID = "CAACAgUAAxkBAAESYttrKsB3RzL7iMeNLexCZpQdqHRF6wACvAkAAtSWWVQrhBK5YikAATQ9BA"
CHANNEL_EPHEMERAL_DELETE_DELAY = 1800  # 30 minutes


def _format_duration_display(raw_val) -> str:
    """Format duration (int seconds or string) into a clean human-readable string."""
    if raw_val is None:
        return ""
    if isinstance(raw_val, (int, float)) and raw_val > 0:
        total_sec = int(raw_val)
        hrs, rem = divmod(total_sec, 3600)
        mins, secs = divmod(rem, 60)
        if hrs > 0:
            return f"{hrs}h {mins:02d}m {secs:02d}s"
        if mins > 0:
            return f"{mins}m {secs:02d}s"
        return f"{secs}s"
    s = str(raw_val).strip()
    return s if s and s.upper() != "N/A" else ""


def _extract_file_duration(file_doc: dict, fallback_runtime: str = None) -> str:
    """Extract duration from file metadata, filename/caption tags, or movie runtime fallback."""
    if isinstance(file_doc, dict):
        d_raw = file_doc.get("duration")
        formatted = _format_duration_display(d_raw)
        if formatted:
            return formatted
        text_blob = f"{file_doc.get('caption') or ''} {file_doc.get('file_name') or ''}"
        m_hms = re.search(r"(?<!\d)(\d{1,2}:\d{2}(?::\d{2})?)(?!\d)", text_blob)
        if m_hms:
            return m_hms.group(1)
        m_hm = re.search(r"(?i)(?<!\d)(\d{1,2}\s*h(?:\s*\d{1,2}\s*m)?|\d{2,3}\s*min(?:ute)?s?)(?!\w)", text_blob)
        if m_hm:
            return re.sub(r"\s+", " ", m_hm.group(1)).strip()
    fb = _format_duration_display(fallback_runtime)
    return fb if fb else "N/A"


async def get_ephemeral_channel_url(client, channel_id: int) -> str:
    """Resolve and cache a clickable Telegram invite/open URL for the target delivery channel."""
    cid = int(channel_id)
    if not hasattr(temp, "CHANNEL_DELIVERY_LINKS") or not isinstance(temp.CHANNEL_DELIVERY_LINKS, dict):
        temp.CHANNEL_DELIVERY_LINKS = {}
    if cid in temp.CHANNEL_DELIVERY_LINKS:
        return temp.CHANNEL_DELIVERY_LINKS[cid]

    url = None
    if client:
        try:
            chat = await client.get_chat(cid)
            if getattr(chat, "username", None):
                url = f"https://t.me/{chat.username}"
            elif getattr(chat, "invite_link", None):
                url = str(chat.invite_link)
        except Exception:
            pass
        if not url:
            try:
                url = str(await client.export_chat_invite_link(cid))
            except Exception:
                pass
    if not url:
        s_cid = str(abs(cid))
        short_id = s_cid[3:] if s_cid.startswith("100") and len(s_cid) > 3 else s_cid
        url = f"https://t.me/c/{short_id}"
    temp.CHANNEL_DELIVERY_LINKS[cid] = url
    return url


async def send_ephemeral_channel_sticker(
    client,
    chat_id: int,
    receiver_user_id: int,
    sticker_id: str = CHANNEL_REQUESTER_STICKER_ID,
    auto_delete_delay: int = CHANNEL_EPHEMERAL_DELETE_DELAY,
    allow_standard_fallback: bool = True,
):
    """Send an ephemeral sticker ('Only visible to you') in the target channel, falling back to standard sticker if ephemeral is unsupported."""
    import aiohttp

    bot_tok = _get_ephemeral_bot_token(client)
    if not bot_tok or not chat_id or not receiver_user_id or not sticker_id:
        return None

    cid = int(chat_id)
    uid = int(receiver_user_id)
    for use_ephem in ([True, False] if allow_standard_fallback else [True]):
        payload = {
            "chat_id": cid,
            "sticker": str(sticker_id),
        }
        if use_ephem:
            payload["ephemeral_message_parameters"] = {"receiver_user_id": uid}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"https://api.telegram.org/bot{bot_tok}/sendSticker",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as resp:
                    res_json = await resp.json()
            if res_json.get("ok"):
                res_obj = res_json.get("result") or {}
                ephem_id = res_obj.get("ephemeral_message_id") or res_obj.get("message_id")
                if ephem_id:
                    if use_ephem:
                        msg_obj = _register_ephemeral_message(client, cid, ephem_id, uid, False, bot_tok)
                        if auto_delete_delay and auto_delete_delay > 0:
                            schedule_ephemeral_message_delete(client, cid, ephem_id, uid, delay=auto_delete_delay)
                        return msg_obj
                    if auto_delete_delay and auto_delete_delay > 0:
                        schedule_filter_message_delete(client, cid, ephem_id, delay=auto_delete_delay)
                    return True
        except Exception as se:
            logger.warning(f"[EPHEMERAL STICKER ERROR] ephem={use_ephem} chat={cid} user={uid} err={se}")
    return None


async def deliver_files_to_ephemeral_channel(
    client,
    channel_id: int,
    user_id: int,
    files: list,
    filter_type: str = "movie",
    title: str = "",
    year: str = "N/A",
    language: str = "",
    quality: str = "",
    season: int = None,
    poster: str = None,
    metadata: dict = None,
    callback_query_id: str = None,
) -> int:
    """
    Deliver Super Filter (quality click) or Normal Filter (Get All File click) files
    into `channel_id` as ephemeral ('Only visible to you') messages with 30-min auto-delete:
    1. Send requester sticker
    2. Send Movie/Series details poster message before files
    3. Send & pin Stop Files control message while sending; unpin & delete after completion
    4. Send each file with full details caption including File Duration
    """
    import html
    import uuid
    import info
    from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    if not files or not channel_id or not user_id:
        return 0

    cid = int(channel_id)
    uid = int(user_id)
    del_delay = CHANNEL_EPHEMERAL_DELETE_DELAY

    # Preload missing file metadata if needed
    missing_ids = []
    for f in files:
        if isinstance(f, str):
            missing_ids.append(f)
        elif isinstance(f, dict) and (not f.get("file_name") or not f.get("file_size") or f.get("duration") is None):
            if f.get("file_id"):
                missing_ids.append(f["file_id"])
    preloaded_map = {}
    if missing_ids:
        try:
            from database.ia_filterdb import get_bulk_file_details
            preloaded_map = await get_bulk_file_details(missing_ids)
        except Exception:
            pass

    ordered_files = []
    seen_ids = set()
    for f in files:
        if isinstance(f, str):
            fdoc = preloaded_map.get(f, {"file_id": f})
        elif isinstance(f, dict):
            fid = f.get("file_id")
            fdoc = {**preloaded_map[fid], **f} if (fid and fid in preloaded_map) else dict(f)
        else:
            continue
        fid = fdoc.get("file_id")
        if fid:
            if fid in seen_ids:
                continue
            seen_ids.add(fid)
        ordered_files.append(fdoc)

    if filter_type == "series":
        try:
            from plugins.series import _extract_episode_number
        except Exception:
            _extract_episode_number = None

        def _ch_ep_sort_key(f):
            ep = f.get("episode")
            if isinstance(ep, int) and ep > 0:
                return (ep, f.get("file_name", ""))
            try:
                if ep is not None and str(ep).strip().lstrip("-").isdigit() and int(str(ep).strip()) > 0:
                    return (int(str(ep).strip()), f.get("file_name", ""))
            except Exception:
                pass
            if _extract_episode_number:
                ex = _extract_episode_number(f.get("file_name", ""))
                if ex is not None and ex > 0:
                    return (ex, f.get("file_name", ""))
            return (99999, f.get("file_name", ""))

        ordered_files.sort(key=_ch_ep_sort_key)

    total_files = len(ordered_files)
    if total_files == 0:
        return 0

    # 1. Send requester sticker first (ephemeral, 30m auto-delete)
    await send_ephemeral_channel_sticker(
        client=client,
        chat_id=cid,
        receiver_user_id=uid,
        sticker_id=CHANNEL_REQUESTER_STICKER_ID,
        auto_delete_delay=del_delay,
    )

    # 2. Resolve movie/series metadata & poster and send details card BEFORE files
    meta = dict(metadata) if isinstance(metadata, dict) else {}
    target_poster = poster or meta.get("poster")
    imdb_year = str(year or meta.get("year") or "N/A").strip()
    imdb_rating = str(meta.get("rating") or "N/A").strip()
    imdb_langs = meta.get("languages")
    imdb_runtime = meta.get("runtime") or meta.get("duration")

    if (not target_poster or str(target_poster).upper() == "N/A" or not imdb_runtime) and title:
        try:
            q_meta = f"{title} {imdb_year}" if imdb_year and imdb_year != "N/A" else title
            fetched = await asyncio.wait_for(get_poster(q_meta), timeout=1.5)
            if isinstance(fetched, dict):
                if not target_poster or str(target_poster).upper() == "N/A":
                    target_poster = fetched.get("poster")
                if imdb_year == "N/A" and fetched.get("year"):
                    imdb_year = str(fetched.get("year"))
                if imdb_rating == "N/A" and fetched.get("rating"):
                    imdb_rating = str(fetched.get("rating"))
                if not imdb_langs and fetched.get("languages"):
                    imdb_langs = fetched.get("languages")
                if not imdb_runtime and fetched.get("runtime"):
                    imdb_runtime = fetched.get("runtime")
        except Exception:
            pass

    if isinstance(imdb_langs, list):
        lang_disp = ", ".join(str(x) for x in imdb_langs if x) or (language or "Multi")
    else:
        lang_disp = str(imdb_langs or language or "Multi")
    qual_disp = str(quality or meta.get("quality") or "All Qualities")
    default_poster = getattr(info, "DEFAULT_POSTER", None) or "https://files.catbox.moe/zck4ym.jpg"
    posters = [p for p in [target_poster, default_poster] if p and str(p).startswith("http")]

    type_icon = "📺" if filter_type == "series" else "🎬"
    season_line = f"📅 <b>Season:</b> <code>S{int(season):02d}</code>\n" if (filter_type == "series" and season is not None and str(season).isdigit()) else ""
    details_caption = (
        f"{type_icon} <b>{html.escape(str(title or 'Movie'))}</b>"
        + (f" (<code>{html.escape(imdb_year)}</code>)" if imdb_year and imdb_year != "N/A" else "")
        + "\n\n"
        f"{season_line}"
        f"🌐 <b>Languages:</b> <code>{html.escape(lang_disp)}</code>\n"
        f"💿 <b>Quality:</b> <code>{html.escape(qual_disp)}</code>\n"
        f"⭐ <b>Rating:</b> <code>{html.escape(imdb_rating)}</code>\n"
        f"📁 <b>Total Files:</b> <code>{total_files}</code>\n\n"
        f"<blockquote>👁 <b>Only Visible To You</b> • Auto-deletes in <b>30 minutes</b>\n"
        f"📌 ഫയലുകൾ താഴെ വരുന്നുണ്ട് • 30 മിനിറ്റിനുള്ളിൽ ഓട്ടോമാറ്റിക്കായി ഡിലീറ്റ് ആകും!</blockquote>"
    )

    det_msg = await send_ephemeral_group_message(
        client=client,
        chat_id=cid,
        receiver_user_id=uid,
        photo=posters if posters else None,
        caption=details_caption,
        text=details_caption,
        callback_query_id=callback_query_id,
        allow_standard_fallback=True,
    )
    if det_msg and getattr(det_msg, "id", None):
        if is_ephemeral_message(cid, det_msg.id):
            schedule_ephemeral_message_delete(client, cid, det_msg.id, uid, delay=del_delay)
        else:
            schedule_filter_message_delete(client, cid, det_msg.id, delay=del_delay)

    # 3. Send & pin Stop Files control message during delivery; unpin & delete when finished
    if not hasattr(temp, "CHANNEL_DELIVERY_SESSIONS"):
        temp.CHANNEL_DELIVERY_SESSIONS = {}
    session_id = f"chdel_{uid}_{uuid.uuid4().hex[:6]}"
    temp.CHANNEL_DELIVERY_SESSIONS[session_id] = {
        "cancelled": False,
        "user_id": uid,
        "chat_id": cid,
    }
    stop_markup = InlineKeyboardMarkup([[InlineKeyboardButton("🛑 Stop Files", callback_data=f"chan_stop#{session_id}")]])

    def _ctrl_text(cur: int, tot: int) -> str:
        pct = int((cur / tot) * 100) if tot > 0 else 0
        filled = min(max(int((cur / tot) * 10) if tot > 0 else 0, 0), 10)
        bar = "▰" * filled + "▱" * (10 - filled)
        return (
            f"📥 <b>Delivering Files...</b>\n\n"
            f"📊 <b>Progress:</b> <code>[{bar}] {pct}%</code> ({cur}/{tot})\n\n"
            f"<i>ഫയലുകൾ നിർത്താൻ താഴെയുള്ള Stop ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.</i>"
        )

    ctrl_msg = await send_ephemeral_group_message(
        client=client,
        chat_id=cid,
        receiver_user_id=uid,
        text=_ctrl_text(0, total_files),
        reply_markup=stop_markup,
        allow_standard_fallback=True,
    )
    ctrl_mid = getattr(ctrl_msg, "id", None) if ctrl_msg else None
    is_pinned = False
    if ctrl_mid and client:
        try:
            await client.pin_chat_message(cid, ctrl_mid, disable_notification=True)
            is_pinned = True
        except Exception:
            pass

    delivered = 0
    try:
        for idx, fdoc in enumerate(ordered_files, 1):
            sess = temp.CHANNEL_DELIVERY_SESSIONS.get(session_id, {})
            if sess.get("cancelled"):
                logger.info(f"[CHANNEL EPHEMERAL STOP] session_id={session_id} stopped at {idx - 1}/{total_files}")
                break

            raw_fname = str(fdoc.get("file_name") or "File").strip()
            fname_esc = html.escape(raw_fname[:250])
            fsize_str = html.escape(get_size(fdoc.get("file_size", 0)) if fdoc.get("file_size") else "Unknown Size")
            dur_str = html.escape(_extract_file_duration(fdoc, fallback_runtime=imdb_runtime))
            raw_lang = fdoc.get("language") or language or lang_disp or "Multi"
            lang_str = html.escape(str(raw_lang).strip())
            raw_qual = fdoc.get("quality") or fdoc.get("resolution") or quality or "HD"
            qual_str = html.escape(str(raw_qual).strip())

            if filter_type == "series":
                s_num = fdoc.get("season") or season or 1
                e_num = fdoc.get("episode") or idx
                cap = (
                    f"📺 <b>Series:</b> {html.escape(str(title or raw_fname))}\n"
                    f"📌 <b>Episode:</b> S{int(s_num):02d}E{int(e_num):02d} ({idx}/{total_files})\n"
                    f"📁 <b>File Name:</b> <code>{fname_esc}</code>\n"
                    f"💾 <b>Size:</b> <code>{fsize_str}</code>\n"
                    f"⏱ <b>Duration:</b> <code>{dur_str}</code>\n"
                    f"🎞 <b>Quality:</b> <code>{qual_str}</code>\n"
                    f"🔊 <b>Language:</b> <code>{lang_str}</code>\n\n"
                    f"<blockquote>👁 Only visible to you • Auto-deletes in 30 minutes • Forward to Saved Messages!</blockquote>"
                )
            else:
                cap = (
                    f"🎬 <b>Movie:</b> {html.escape(str(title or raw_fname))}\n"
                    f"📁 <b>File Name:</b> <code>{fname_esc}</code>\n"
                    f"💾 <b>Size:</b> <code>{fsize_str}</code>\n"
                    f"⏱ <b>Duration:</b> <code>{dur_str}</code>\n"
                    f"🎞 <b>Quality:</b> <code>{qual_str}</code>\n"
                    f"🔊 <b>Language:</b> <code>{lang_str}</code>\n"
                    f"📦 <b>File:</b> {idx}/{total_files}\n\n"
                    f"<blockquote>👁 Only visible to you • Auto-deletes in 30 minutes • Forward to Saved Messages!</blockquote>"
                )

            ok = await send_ephemeral_file_in_group(
                client=client,
                chat_id=cid,
                receiver_user_id=uid,
                file_doc=fdoc,
                caption=cap,
                auto_delete_delay=del_delay,
                allow_standard_fallback=True,
            )
            if ok:
                delivered += 1

            if ctrl_mid and (idx == total_files or idx % 2 == 0 or total_files <= 5):
                try:
                    if is_ephemeral_message(cid, ctrl_mid):
                        await edit_ephemeral_group_message(
                            client=client,
                            chat_id=cid,
                            message_id=ctrl_mid,
                            receiver_user_id=uid,
                            text=_ctrl_text(idx, total_files),
                            reply_markup=stop_markup,
                        )
                    elif client:
                        await client.edit_message_text(
                            chat_id=cid,
                            message_id=ctrl_mid,
                            text=_ctrl_text(idx, total_files),
                            reply_markup=stop_markup,
                            parse_mode=enums.ParseMode.HTML,
                        )
                except Exception:
                    pass
            await asyncio.sleep(0.25)
    finally:
        temp.CHANNEL_DELIVERY_SESSIONS.pop(session_id, None)
        if ctrl_mid:
            if is_pinned and client:
                try:
                    await client.unpin_chat_message(cid, ctrl_mid)
                except Exception:
                    pass
            try:
                if is_ephemeral_message(cid, ctrl_mid):
                    await delete_ephemeral_group_message(client, cid, ctrl_mid, receiver_user_id=uid)
                elif client:
                    await client.delete_messages(cid, ctrl_mid)
            except Exception:
                pass

    return delivered


async def trigger_channel_ephemeral_delivery(
    client,
    query,
    user_id: int,
    files: list,
    filter_type: str = "movie",
    title: str = "",
    year: str = "N/A",
    language: str = "",
    quality: str = "",
    season: int = None,
    poster: str = None,
    metadata: dict = None,
) -> bool:
    """
    Shared trigger for Super Filter (Movie/Series Quality click) and Normal Filter
    (Get All File click) when Channel Ephemeral Delivery Mode is enabled.
    Sends files into the configured channel (only visible to `user_id`, 30m auto-delete)
    and presents a clickable 'Open Channel' button to the user.
    """
    from database.series_db import get_channel_ephemeral_delivery_id
    from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from pyrogram import enums
    import info

    if not files or not user_id:
        return False

    channel_id = await get_channel_ephemeral_delivery_id()
    auth_ch = getattr(info, "AUTH_CHANNEL", None)
    admins = getattr(info, "ADMINS", []) or []
    if auth_ch and user_id not in admins:
        try:
            if not await is_subscribed(client, user_id):
                req_mode = getattr(info, "REQUEST_TO_JOIN_MODE", False)
                invite_link = await get_fsub_invite_link(client, auth_ch, creates_join_request=req_mode)
                if invite_link:
                    btn_txt = "📢 Send Join Request" if req_mode else "📢 Join Channel"
                    try:
                        await query.answer("📢 Please join our channel first!", show_alert=True)
                    except Exception:
                        pass
                    if query.message:
                        await query.message.reply_text(
                            "📢 <b>Please join our channel first to get files!</b>",
                            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(btn_txt, url=invite_link)]]),
                            parse_mode=enums.ParseMode.HTML,
                        )
                    return True
        except Exception:
            pass

    if is_delivery_in_progress(user_id):
        try:
            await query.answer("⏳ Please wait! Previous files are still sending...", show_alert=True)
        except Exception:
            pass
        return True

    channel_url = await get_ephemeral_channel_url(client, channel_id)
    try:
        await query.answer("📢 Sending files to Channel! Click Open Channel.", show_alert=False)
    except Exception:
        pass

    async def _run_delivery():
        set_delivery_in_progress(user_id, True)
        try:
            await deliver_files_to_ephemeral_channel(
                client=client,
                channel_id=channel_id,
                user_id=user_id,
                files=files,
                filter_type=filter_type,
                title=title,
                year=year,
                language=language,
                quality=quality,
                season=season,
                poster=poster,
                metadata=metadata,
            )
        finally:
            set_delivery_in_progress(user_id, False)

    asyncio.create_task(_run_delivery())

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("📢 Open Channel (Your Files)", url=channel_url)]])
    notice_text = (
        f"📢 <b>Files are being sent to the Channel!</b>\n\n"
        f"👁 <i>Only visible to you • Auto-deletes in 30 minutes</i>\n"
        f"👇 <b>Click below to open the channel:</b>"
    )
    if query.message:
        q_cid = getattr(getattr(query.message, "chat", None), "id", None)
        q_mid = getattr(query.message, "ephemeral_message_id", None) or getattr(query.message, "id", None)
        edited = False
        if q_cid and q_mid and (getattr(query.message, "ephemeral_message_id", None) or is_ephemeral_message(q_cid, q_mid)):
            try:
                edited = await edit_ephemeral_group_message(
                    client=client,
                    chat_id=q_cid,
                    message_id=q_mid,
                    receiver_user_id=user_id,
                    text=notice_text,
                    caption=notice_text,
                    reply_markup=markup,
                )
            except Exception:
                edited = False
        if not edited:
            try:
                if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                    await query.message.edit_caption(caption=notice_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                else:
                    await query.message.edit_text(text=notice_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                edited = True
            except Exception:
                try:
                    await query.message.edit_reply_markup(reply_markup=markup)
                    edited = True
                except Exception:
                    edited = False
        if edited and q_cid and q_mid:
            if is_ephemeral_message(q_cid, q_mid):
                schedule_ephemeral_message_delete(client, q_cid, q_mid, user_id, delay=180)
            else:
                schedule_filter_message_delete(client, q_cid, q_mid, delay=180 if int(q_cid) < 0 else 600)
        elif not edited:
            try:
                await client.send_message(
                    chat_id=user_id,
                    text=notice_text,
                    reply_markup=markup,
                    parse_mode=enums.ParseMode.HTML,
                )
            except Exception:
                pass
    return True


async def should_use_group_ephemeral(chat_id: int | str, user_id: int | str, msg_id: int | str = None) -> bool:
    """
    Return True when Super Filter group replies/delivery should be sent ephemerally ('Only visible to you').
    Requires a group chat (chat_id < 0), a real user (user_id > 0), and either the message is already
    ephemeral or Group Ephemeral Mode is enabled in settings.
    """
    try:
        cid = int(chat_id or 0)
        uid = int(user_id or 0)
    except Exception:
        return False
    if cid >= 0 or uid <= 0:
        return False
    if msg_id and is_ephemeral_message(cid, msg_id):
        return True
    try:
        from database.series_db import is_group_ephemeral_mode
        return await is_group_ephemeral_mode()
    except Exception:
        return False


async def send_ephemeral_fsub_prompt(client, chat_id: int, user_id: int, req_key: str, callback_query_id: str = None) -> bool:
    """
    Checks Force Subscribe for ephemeral group delivery.
    Returns True if user is subscribed (or FSub disabled), False if an ephemeral FSub prompt was sent.
    """
    import info
    from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    auth_ch = getattr(info, "AUTH_CHANNEL", None)
    admins = getattr(info, "ADMINS", []) or []
    if not auth_ch or user_id in admins:
        return True
    try:
        if await is_subscribed(client, user_id):
            return True
    except Exception:
        return True

    req_mode = getattr(info, "REQUEST_TO_JOIN_MODE", False)
    invite_link = await get_fsub_invite_link(client, auth_ch, creates_join_request=req_mode)
    if not invite_link:
        return True

    btn_text = "📢 Send Join Request" if req_mode else "📢 Join Channel"
    text = (
        "📢 <b>Channel Join Request</b>\n\n"
        "ഫയലുകൾ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയയ്ക്കുക.\n"
        "Request അയച്ച ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
        "Please send a Join Request to our channel before getting the files, then click Try Again."
    ) if req_mode else (
        "📢 <b>Force Subscribe Channel</b>\n\n"
        "ഫയലുകൾ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n"
        "Join ചെയ്ത ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
        "Please join our channel before getting the files, then click Try Again."
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton(btn_text, url=invite_link)],
        [InlineKeyboardButton("🔄 Try Again", callback_data=f"checksub#ephem#{req_key}")]
    ])
    sent = await send_ephemeral_group_message(
        client=client,
        chat_id=chat_id,
        receiver_user_id=user_id,
        text=text,
        reply_markup=markup,
        callback_query_id=callback_query_id
    )
    return False if sent else True


_KURIGRAM_SHIMS_APPLIED = False


def apply_kurigram_compat_shims():
    """
    Ensure full compatibility when running on Kurigram (Layer 234+ for Ephemeral Callbacks):
    1. Translate legacy `disable_web_page_preview` kwarg -> `link_preview_options` on Message/CallbackQuery methods.
    2. Polyfill Pyromod `Client.listen` & `Client.ask` used by admin wizards (/broadcast, /clone, /index, etc.).
    """
    global _KURIGRAM_SHIMS_APPLIED
    if _KURIGRAM_SHIMS_APPLIED:
        return
    _KURIGRAM_SHIMS_APPLIED = True

    import inspect
    import functools
    from pyrogram import Client as _PyroClient, filters as _pyro_filters, types as _pyro_types
    from pyrogram.handlers import MessageHandler as _PyroMsgHandler

    def _wrap_compat(cls, method_name: str, is_bound_msg: bool = False):
        orig = getattr(cls, method_name, None)
        if not orig or getattr(orig, "_vj_dwp_wrapped", False):
            return
        try:
            sig = inspect.signature(orig)
            params = sig.parameters
            has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
        except Exception:
            return

        need_dwp = (not has_var_kw) and ("disable_web_page_preview" not in params)
        has_rtmid = has_var_kw or ("reply_to_message_id" in params)
        has_rp = has_var_kw or ("reply_parameters" in params)
        has_quote = has_var_kw or ("quote" in params)

        @functools.wraps(orig)
        async def _wrapper(*args, **kwargs):
            if need_dwp and "disable_web_page_preview" in kwargs:
                dwp = kwargs.pop("disable_web_page_preview")
                if dwp is not None and "link_preview_options" not in kwargs:
                    lpo_cls = getattr(_pyro_types, "LinkPreviewOptions", None)
                    if lpo_cls is not None:
                        kwargs["link_preview_options"] = lpo_cls(is_disabled=bool(dwp))
            if "reply_to_message_id" in kwargs:
                rtm_id = kwargs.get("reply_to_message_id")
                if is_bound_msg or not has_rtmid:
                    kwargs.pop("reply_to_message_id", None)
                    if rtm_id:
                        if is_bound_msg and has_quote and "quote" not in kwargs:
                            kwargs["quote"] = True
                        elif (not is_bound_msg) and has_rp and "reply_parameters" not in kwargs:
                            rp_cls = getattr(_pyro_types, "ReplyParameters", None)
                            if rp_cls is not None:
                                try:
                                    kwargs["reply_parameters"] = rp_cls(message_id=int(rtm_id))
                                except Exception:
                                    pass
            try:
                return await orig(*args, **kwargs)
            except TypeError as te:
                if "reply_to_message_id" in str(te) and "reply_to_message_id" in kwargs:
                    kwargs.pop("reply_to_message_id", None)
                    return await orig(*args, **kwargs)
                raise

        _wrapper._vj_dwp_wrapped = True
        setattr(cls, method_name, _wrapper)

    for _mname in ("reply", "reply_text", "reply_photo", "reply_document", "reply_video", "edit", "edit_text"):
        _wrap_compat(_pyro_types.Message, _mname, is_bound_msg=_mname.startswith("reply"))
    _wrap_compat(_pyro_types.CallbackQuery, "edit_message_text", is_bound_msg=False)
    for _cname in ("send_message", "send_photo", "send_document", "send_video", "edit_message_text"):
        _wrap_compat(_PyroClient, _cname, is_bound_msg=False)

    if not hasattr(_PyroClient, "listen"):
        async def _compat_listen(self, chat_id=None, filters=None, user_id=None, timeout=None):
            loop = asyncio.get_running_loop()
            fut = loop.create_future()

            async def _on_msg(c, message):
                if fut.done():
                    return
                if chat_id is not None:
                    msg_cid = getattr(getattr(message, "chat", None), "id", None)
                    if isinstance(chat_id, int) and msg_cid != chat_id:
                        return
                if user_id is not None:
                    msg_uid = getattr(getattr(message, "from_user", None), "id", None)
                    if isinstance(user_id, int) and msg_uid != user_id:
                        return
                if filters is not None:
                    try:
                        matched = await filters(c, message)
                        if not matched:
                            return
                    except Exception:
                        return
                fut.set_result(message)
                message.stop_propagation()

            handler = _PyroMsgHandler(_on_msg, _pyro_filters.incoming)
            self.add_handler(handler, group=-999)
            try:
                if timeout is not None:
                    return await asyncio.wait_for(fut, timeout=timeout)
                return await fut
            finally:
                try:
                    self.remove_handler(handler, group=-999)
                except Exception:
                    pass

        _PyroClient.listen = _compat_listen

    if not hasattr(_PyroClient, "ask"):
        async def _compat_ask(self, chat_id, text, filters=None, timeout=None, *args, **kwargs):
            listener_filters = filters
            sent = await self.send_message(chat_id, text, *args, **kwargs)
            resp = await self.listen(chat_id=chat_id, filters=listener_filters, timeout=timeout)
            try:
                setattr(resp, "sent_message", sent)
            except Exception:
                pass
            return resp

        _PyroClient.ask = _compat_ask


try:
    apply_kurigram_compat_shims()
except Exception:
    pass






