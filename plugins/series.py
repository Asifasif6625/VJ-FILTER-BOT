# Don't Remove Credit @VJ_Botz
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
#
# ─── series.py — Series & Episode Management System ──────────────────────────
#
# Admin commands:   /seriesfil   — create / manage series
#                   /sbatch      — add episode batch from channel link range
#                   /slink       — add single episode from channel link
# User flow:        Search series name in group → Language → Season → Episode → Quality → File
#

import re
import logging
import asyncio
import time
import html
from datetime import datetime, timedelta

from pyrogram import Client, filters, enums
from pyrogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    Message,
    CallbackQuery,
    ForceReply,
    InputMediaPhoto,
)
from pyrogram.errors import (
    FloodWait,
    MessageNotModified,
    BadRequest,
    ChatAdminRequired,
)

from info import ADMINS, AUTH_USERS, CHANNELS, SDATABASE_CHANNEL
from database.series_db import (
    create_series,
    get_series,
    get_series_by_name,
    get_series_by_key,
    make_series_key,
    search_series,
    update_series,
    list_all_series,
    add_series_file,
    check_episode_exists,
    replace_series_file,
    get_series_files,
    list_series_languages,
    list_series_seasons,
    list_season_qualities,
    list_quality_episodes,
    save_batch,
    get_batches,
    _ensure_indexes,
    _normalize,
    clean_series_title,
    set_announcement_channel,
    get_announcement_channel,
    delete_announcement_channel,
    is_announcement_sent,
    get_announcement,
    save_announcement,
    delete_announcement,
    get_super_movie,
    create_super_movie,
    update_super_movie,
    delete_super_movie,
    search_super_movies,
    list_all_super_movies,
    super_movies_col,
    sync_movie_filter_for_files,
    sync_existing_movie_filter,
    scan_movie_files_by_identity,
    is_filter_coming_soon,
)
try:
    from database.series_db import scan_movie_batch_by_name_year
except ImportError:
    scan_movie_batch_by_name_year = scan_movie_files_by_identity

from utils import (
    temp,
    get_poster,
    get_imdb_metadata_direct,
    get_imdb_public_metadata,
    get_tmdb_public_metadata,
    get_public_movie_metadata,
    set_wizard_session,
    get_wizard_session,
    clear_wizard_session,
    cancel_wizard_session,
    get_size,
    match_movie_identity,
    extract_release_year,
    normalize_title_for_matching,
    start_cleanup_schedulers,
    safe_delete_message,
    safe_delete_messages,
    get_filter_button_filename_text,
)

import os
logger = logging.getLogger(__name__)
print("### VJ BOT MOVIE SERIES FIX V6 ACTIVE ###", flush=True)
print("### SERIES PLUGIN LOADED ###", flush=True)
print(f"### SERIES.PY PATH = {os.path.abspath(__file__)} ###", flush=True)
print("[HANDLER REGISTERED] wizard_text_handler", flush=True)
print("[HANDLER REGISTERED] series_wizard_callback", flush=True)
print("[HANDLER REGISTERED] auto_movie_callbacks", flush=True)
logger.warning("### VJ BOT MOVIE SERIES FIX V6 ACTIVE ###")


def _is_admin(user_id: int) -> bool:
    if not user_id:
        return False
    try:
        uid = int(user_id)
        admin_str_set = {str(a).strip() for a in (ADMINS or []) if str(a).strip()}
        if AUTH_USERS:
            for au in AUTH_USERS:
                if au is not None and str(au).strip():
                    admin_str_set.add(str(au).strip())
        if str(uid) in admin_str_set:
            return True
        admin_ids = [int(a) for a in admin_str_set if a.lstrip("-").isdigit()]
        return uid in admin_ids
    except Exception:
        return False


from utils import temp, get_poster

# ─── Wizard State Names ───────────────────────────────────────────────────────
# Manual Movie States
MM_NAME            = "MM_NAME"
MM_YEAR            = "MM_YEAR"
MM_GENRES          = "MM_GENRES"
MM_RATING          = "MM_RATING"
MM_POSTER          = "MM_POSTER"
MM_LANG_SELECT     = "MM_LANG_SELECT"
MM_CUSTOM_LANG     = "MM_CUSTOM_LANG"
MM_QUAL_SELECT     = "MM_QUAL_SELECT"
MM_CUSTOM_QUAL     = "MM_CUSTOM_QUAL"
MM_BATCH_WAIT      = "MM_BATCH_WAIT"

# Manual Series States
MS_NAME            = "MS_NAME"
MS_YEAR            = "MS_YEAR"
MS_GENRES          = "MS_GENRES"
MS_RATING          = "MS_RATING"
MS_POSTER          = "MS_POSTER"
MS_LANG_SELECT     = "MS_LANG_SELECT"
MS_CUSTOM_LANG     = "MS_CUSTOM_LANG"
MS_SEASON_SELECT   = "MS_SEASON_SELECT"
MS_CUSTOM_SEASON   = "MS_CUSTOM_SEASON"
MS_QUAL_SELECT     = "MS_QUAL_SELECT"
MS_CUSTOM_QUAL     = "MS_CUSTOM_QUAL"
MS_BATCH_WAIT      = "MS_BATCH_WAIT"

# Legacy Series States (for backward compatibility)
S_NAME         = "S_NAME"
S_YEAR         = "S_YEAR"
S_RATING       = "S_RATING"
S_GENRE        = "S_GENRE"
S_DESCRIPTION  = "S_DESCRIPTION"
S_LANGUAGE     = "S_LANGUAGE"
S_SEASON       = "S_SEASON"
S_QUALITY      = "S_QUALITY"
S_SUBMIT       = "S_SUBMIT"
S_BATCH_WAIT   = "S_BATCH_WAIT"
S_COMPLETE     = "S_COMPLETE"
S_DONE         = "SAVED"

# Auto Series States
AUTO_SERIES_WAIT_IMDB          = "AUTO_SERIES_WAIT_IMDB"
AUTO_SERIES_FETCHING_METADATA  = "AUTO_SERIES_FETCHING_METADATA"
AUTO_SERIES_METADATA_COMPLETE  = "AUTO_SERIES_METADATA_COMPLETE"
AUTO_SERIES_SCANNING           = "AUTO_SERIES_SCANNING"
AUTO_SERIES_SEASON_SELECT      = "AUTO_SERIES_SEASON_SELECT"
AUTO_SERIES_SAVING             = "AUTO_SERIES_SAVING"
AUTO_SERIES_COMPLETE           = "AUTO_SERIES_COMPLETE"

# Auto Movie & Series Batch States
AUTO_MOVIE_BATCH_LANGUAGE      = "AUTO_MOVIE_BATCH_LANGUAGE"
AUTO_MOVIE_BATCH_QUALITY       = "AUTO_MOVIE_BATCH_QUALITY"
AUTO_MOVIE_BATCH_WAIT          = "AUTO_MOVIE_BATCH_WAIT"
AUTO_MOVIE_BATCH_SAVING        = "AUTO_MOVIE_BATCH_SAVING"
AUTO_MOVIE_BATCH_COMPLETE      = "AUTO_MOVIE_BATCH_COMPLETE"
AUTO_SERIES_BATCH_WAIT         = "AUTO_SERIES_BATCH_WAIT"

def to_series_font(text: str) -> str:
    """Converts regular text to small-caps series styling font."""
    table = {
        'a': 'ᴀ', 'b': 'ʙ', 'c': 'ᴄ', 'd': 'ᴅ', 'e': 'ᴇ', 'f': 'ғ', 'g': 'ɢ', 'h': 'ʜ', 'i': 'ɪ',
        'j': 'ᴊ', 'k': 'ᴋ', 'l': 'ʟ', 'm': 'ᴍ', 'n': 'ɴ', 'o': 'ᴏ', 'p': 'ᴘ', 'q': 'ǫ', 'r': 'ʀ',
        's': 's', 't': 'ᴛ', 'u': 'ᴜ', 'v': 'ᴠ', 'w': 'ᴡ', 'x': 'x', 'y': 'ʏ', 'z': 'ᴢ',
        'A': 'ᴀ', 'B': 'ʙ', 'C': 'ᴄ', 'D': 'ᴅ', 'E': 'ᴇ', 'F': 'ғ', 'G': 'ɢ', 'H': 'ʜ', 'I': 'ɪ',
        'J': 'ᴊ', 'K': 'ᴋ', 'L': 'ʟ', 'M': 'ᴍ', 'N': 'ɴ', 'O': 'ᴏ', 'P': 'ᴘ', 'Q': 'ǫ', 'R': 'ʀ',
        'S': 's', 'T': 'ᴛ', 'U': 'ᴜ', 'V': 'ᴠ', 'W': 'ᴡ', 'X': 'x', 'Y': 'ʏ', 'Z': 'ᴢ',
    }
    return "".join(table.get(c, c) for c in str(text))

# ─── Language / Season / Quality choices ─────────────────────────────────────
LANG_OPTIONS = [
    "Malayalam", "English", "Hindi", "Tamil", "Telugu",
    "Kannada", "Bengali", "Marathi", "German", "Korean",
    "Japanese", "Spanish", "French", "Other",
]
QUALITY_OPTIONS = [
    "360p", "480p", "720p", "1080p", "2160p/4K",
    "WEB-DL", "BluRay", "HDRip", "DVDRip",
]
MAX_SEASONS = 15

# ─── Auto S Add Language & Quality Mapping ──────────────────────────────────
AUTO_LANGUAGE_MAP = {
    "malayalam": "Malayalam", "malayala": "Malayalam", "mal": "Malayalam", "ml": "Malayalam",
    "english": "English", "eng": "English", "en": "English",
    "hindi": "Hindi", "hin": "Hindi", "hi": "Hindi",
    "tamil": "Tamil", "tam": "Tamil", "ta": "Tamil",
    "telugu": "Telugu", "tel": "Telugu", "te": "Telugu",
    "kannada": "Kannada", "kan": "Kannada", "kn": "Kannada",
    "bengali": "Bengali", "ben": "Bengali", "bn": "Bengali",
    "marathi": "Marathi", "mar": "Marathi", "mr": "Marathi",
    "punjabi": "Punjabi", "pun": "Punjabi", "pa": "Punjabi",
    "gujarati": "Gujarati", "guj": "Gujarati", "gu": "Gujarati",
    "urdu": "Urdu", "urd": "Urdu", "ur": "Urdu",
    "odia": "Odia", "ori": "Odia", "oriya": "Odia", "or": "Odia",
    "german": "German", "ger": "German", "de": "German",
    "korean": "Korean", "kor": "Korean", "ko": "Korean",
    "japanese": "Japanese", "jap": "Japanese", "jpn": "Japanese", "ja": "Japanese",
    "spanish": "Spanish", "spa": "Spanish", "es": "Spanish",
    "french": "French", "fre": "French", "fra": "French", "fr": "French",
    "arabic": "Arabic", "ara": "Arabic", "ar": "Arabic",
    "russian": "Russian", "rus": "Russian", "ru": "Russian",
    "chinese": "Chinese", "chi": "Chinese", "zho": "Chinese", "zh": "Chinese", "cn": "Chinese",
    "italian": "Italian", "ita": "Italian", "it": "Italian",
    "portuguese": "Portuguese", "por": "Portuguese", "pt": "Portuguese",
    "turkish": "Turkish", "tur": "Turkish", "tr": "Turkish",
    "thai": "Thai", "th": "Thai",
}

def extract_quality_from_filename(filename: str) -> str:
    """
    Extract accurate, normalized video quality from a filename.
    Supports resolution, bit-depth (10bit), HDR/Dolby Vision, and source tags in priority order.
    """
    if not filename:
        return "Unknown"

    text = str(filename)
    text = re.sub(r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts)$", "", text, flags=re.I)
    text = re.sub(r"[\._\-\+\[\]\(\)\{\}]", " ", text)
    text = " " + re.sub(r"\s+", " ", text).strip() + " "

    # 1. Detect Resolution (in priority order)
    res = None
    if re.search(r"\b2160p\b", text, re.I):
        res = "2160p"
    elif re.search(r"\b(4k|uhd)\b", text, re.I):
        res = "4K"
    elif re.search(r"\b(1440p|2k)\b", text, re.I):
        res = "1440p"
    elif re.search(r"\b1080p\b", text, re.I):
        res = "1080p"
    elif re.search(r"\b(1080i|fhd)\b", text, re.I):
        res = "1080i"
    elif re.search(r"\b720p\b", text, re.I):
        res = "720p"
    elif re.search(r"\b(576p|576i)\b", text, re.I):
        res = "576p"
    elif re.search(r"\b(480p|480i|sd)\b", text, re.I):
        res = "480p"
    elif re.search(r"\b360p\b", text, re.I):
        res = "360p"
    elif re.search(r"\b240p\b", text, re.I):
        res = "240p"
    elif re.search(r"\bhd\b", text, re.I) and not re.search(r"\b(web\s*hd|hd\s*rip|hdtv)\b", text, re.I):
        res = "720p"

    if res:
        return res

    # 2. Fallback Source Tags if no resolution was found
    if re.search(r"\b(web\s*hd|web\s*dl|webrip)\b", text, re.I):
        return "WEB-DL"
    if re.search(r"\b(bluray|bdrip|brrip)\b", text, re.I):
        return "BluRay"
    if re.search(r"\b(hdrip|hdtv)\b", text, re.I):
        return "HDRip"
    if re.search(r"\b(dvdrip|dvd)\b", text, re.I):
        return "DVDRip"

    return "Unknown"


# ─── Manual Movie & Series Wizard Keyboards ──────────────────────────────────
DEFAULT_MANUAL_LANGUAGES = [
    "Malayalam", "Tamil", "Hindi", "Telugu",
    "Kannada", "English", "Dual Audio", "Multi Audio"
]

DEFAULT_MANUAL_QUALITIES = [
    "360p", "480p", "540p", "720p",
    "1080p", "2160p", "WEB-DL", "BluRay", "HDRip"
]

def _build_manual_main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 Manual Movie Adding", callback_data="sw#mm_start")],
        [InlineKeyboardButton("📺 Manual Series Adding", callback_data="sw#ms_start")],
        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
    ])

def _build_mm_lang_keyboard(selected_lang: str = "Malayalam") -> InlineKeyboardMarkup:
    langs = list(DEFAULT_MANUAL_LANGUAGES)
    if selected_lang and selected_lang not in langs:
        langs.append(selected_lang)
    
    rows = []
    for i in range(0, len(langs), 2):
        row = []
        for l in langs[i:i+2]:
            mark = "🟢" if l == selected_lang else "⚪"
            row.append(InlineKeyboardButton(f"{mark} {l}", callback_data=f"sw#mm_lang#{l}"))
        rows.append(row)
    
    rows.append([InlineKeyboardButton("➕ Custom Language", callback_data="sw#mm_custom_lang")])
    rows.append([InlineKeyboardButton("✅ Submit", callback_data="sw#mm_lang_submit")])
    rows.append([InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")])
    return InlineKeyboardMarkup(rows)

def _build_mm_qual_keyboard(selected_qual: str = "720p", excluded_qualities: list = None) -> InlineKeyboardMarkup:
    excluded = set(excluded_qualities or [])
    available_quals = [q for q in DEFAULT_MANUAL_QUALITIES if q not in excluded]
    if selected_qual and selected_qual not in available_quals and selected_qual not in excluded:
        available_quals.append(selected_qual)
    
    rows = []
    for i in range(0, len(available_quals), 2):
        row = []
        for q in available_quals[i:i+2]:
            mark = "🔴" if q == selected_qual else "⚪"
            row.append(InlineKeyboardButton(f"{mark} {q}", callback_data=f"sw#mm_qual#{q}"))
        rows.append(row)
    
    rows.append([InlineKeyboardButton("➕ Custom Quality", callback_data="sw#mm_custom_qual")])
    rows.append([InlineKeyboardButton("✅ Submit", callback_data="sw#mm_qual_submit")])
    rows.append([
        InlineKeyboardButton("🔙 Back", callback_data="sw#mm_back_to_lang"),
        InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")
    ])
    return InlineKeyboardMarkup(rows)

def _build_mm_batch_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💾 Save Filter", callback_data="sw#mm_save_filter")],
        [InlineKeyboardButton("➕ Add Quality - Same Language", callback_data="sw#mm_add_qual_same_lang")],
        [InlineKeyboardButton("🌐 Add New Language", callback_data="sw#mm_choose_another_lang")],
        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
    ])

def _build_ms_lang_keyboard(selected_lang: str = "Malayalam") -> InlineKeyboardMarkup:
    langs = list(DEFAULT_MANUAL_LANGUAGES)
    if selected_lang and selected_lang not in langs:
        langs.append(selected_lang)
    
    rows = []
    for i in range(0, len(langs), 2):
        row = []
        for l in langs[i:i+2]:
            mark = "🟢" if l == selected_lang else "⚪"
            row.append(InlineKeyboardButton(f"{mark} {l}", callback_data=f"sw#ms_lang#{l}"))
        rows.append(row)
    
    rows.append([InlineKeyboardButton("➕ Custom Language", callback_data="sw#ms_custom_lang")])
    rows.append([InlineKeyboardButton("✅ Submit", callback_data="sw#ms_lang_submit")])
    rows.append([InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")])
    return InlineKeyboardMarkup(rows)

def _build_ms_season_keyboard(selected_season: int = 1, allow_skip: bool = True) -> InlineKeyboardMarkup:
    seasons = [1, 2, 3, 4, 5, 6, 7, 8]
    if selected_season and selected_season not in seasons:
        seasons.append(selected_season)
    
    rows = []
    for i in range(0, len(seasons), 2):
        row = []
        for s in seasons[i:i+2]:
            mark = "🔵" if s == selected_season else "⚪"
            row.append(InlineKeyboardButton(f"{mark} Season {s}", callback_data=f"sw#ms_season#{s}"))
        rows.append(row)
    
    rows.append([InlineKeyboardButton("➕ Custom Season", callback_data="sw#ms_custom_season")])
    rows.append([InlineKeyboardButton("✅ Submit", callback_data="sw#ms_season_submit")])
    
    bottom_row = []
    if allow_skip:
        bottom_row.append(InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_season"))
    bottom_row.append(InlineKeyboardButton("🔙 Back", callback_data="sw#ms_back_to_lang"))
    rows.append(bottom_row)
    rows.append([InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")])
    return InlineKeyboardMarkup(rows)

def _build_ms_qual_keyboard(selected_qual: str = "720p", excluded_qualities: list = None) -> InlineKeyboardMarkup:
    excluded = set(excluded_qualities or [])
    available_quals = [q for q in DEFAULT_MANUAL_QUALITIES if q not in excluded]
    if selected_qual and selected_qual not in available_quals and selected_qual not in excluded:
        available_quals.append(selected_qual)
    
    rows = []
    for i in range(0, len(available_quals), 2):
        row = []
        for q in available_quals[i:i+2]:
            mark = "🔴" if q == selected_qual else "⚪"
            row.append(InlineKeyboardButton(f"{mark} {q}", callback_data=f"sw#ms_qual#{q}"))
        rows.append(row)
    
    rows.append([InlineKeyboardButton("➕ Custom Quality", callback_data="sw#ms_custom_qual")])
    rows.append([InlineKeyboardButton("✅ Submit", callback_data="sw#ms_qual_submit")])
    rows.append([
        InlineKeyboardButton("🔙 Back", callback_data="sw#ms_back_to_season"),
        InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")
    ])
    return InlineKeyboardMarkup(rows)

def _build_ms_batch_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💾 Save Filter", callback_data="sw#ms_save_filter")],
        [InlineKeyboardButton("➕ Add Quality - Same Season", callback_data="sw#ms_add_qual_same_season")],
        [InlineKeyboardButton("📅 Add New Season - Same Language", callback_data="sw#ms_add_season_same_lang")],
        [InlineKeyboardButton("🌐 Add New Language", callback_data="sw#ms_choose_another_lang")],
        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
    ])



def parse_series_filename(filename: str, series_title: str, target_season: int = None, caption: str = "", original_language: str = None, target_aliases: list = None, target_year: str | int = None) -> dict:
    """
    Parse a media filename to extract series metadata strictly using match_automatic_series_file.
    Returns dict:
      {
         "status": "matched" | "other_season" | "invalid",
         "matched": bool,
         "series": series_title,
         "series_name": str,
         "year": int,
         "season": int,
         "episode": int,
         "language": str,
         "quality": str,
         "remaining_text": str,
         "reason": str,
      }
    """
    from utils import match_automatic_series_file
    return match_automatic_series_file(
        target_series_name=series_title,
        target_year=target_year,
        filename=filename,
        caption=caption,
        target_season=target_season,
        original_language=original_language,
        target_aliases=target_aliases
    )


def _fetch_movie_candidates_sync(title: str, year: str | int = None, limit: int = 2000) -> list:
    """
    Synchronous candidate search for movie/series files.
    Runs inside background thread pool.
    Uses flexible regex tokens ignoring leading stopwords/articles like 'The'/'A'/'An'.
    """
    from database.ia_filterdb import col, sec_col, MULTIPLE_DATABASE
    clean_title = re.sub(r"&", " and ", clean_series_title(title))
    clean_title = re.sub(r"[\._\-\+\[\]\(\)\{\}:;!?,/\\~|#*\"\'`]", " ", clean_title)
    raw_tokens = [w for w in clean_title.lower().split() if len(w) > 1]
    
    # Filter out common leading noise articles for broader candidate recall
    stopwords = {"the", "a", "an", "of", "and", "in", "on", "at", "to", "for"}
    meaningful_tokens = [t for t in raw_tokens if t not in stopwords]
    if not meaningful_tokens:
        meaningful_tokens = raw_tokens or ["a"]

    # Build regex patterns:
    # 1. Main token pattern (without stopwords): e.g. "walking.*dead" or "breaking.*bad"
    tok_pat1 = ".*".join(re.escape(t) for t in meaningful_tokens[:3])
    # 2. Raw token pattern: e.g. "the.*walking.*dead"
    tok_pat2 = ".*".join(re.escape(t) for t in raw_tokens[:3])

    pats = [tok_pat1]
    if tok_pat2 != tok_pat1:
        pats.append(tok_pat2)

    combined_regex = "|".join(f"(?:{p})" for p in pats)
    try:
        reg = re.compile(combined_regex, re.IGNORECASE)
    except Exception:
        reg = re.compile(re.escape(clean_title), re.IGNORECASE)

    results = []
    seen_ids = set()

    from utils import is_video_file, is_subtitle_file

    cursor = None
    try:
        cursor = col.find({"file_name": reg}).limit(limit)
        for doc in cursor:
            if not is_video_file(doc) or is_subtitle_file(doc):
                continue
            fid = doc.get("file_id")
            if fid and fid not in seen_ids:
                seen_ids.add(fid)
                results.append(doc)
    except Exception as e:
        logger.error(f"[AUTO S/M SCAN] DB QUERY ERROR {e}")
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Exception:
                pass

    if MULTIPLE_DATABASE and len(results) < limit:
        sec_cursor = None
        try:
            sec_cursor = sec_col.find({"file_name": reg}).limit(limit - len(results))
            for doc in sec_cursor:
                if not is_video_file(doc) or is_subtitle_file(doc):
                    continue
                fid = doc.get("file_id")
                if fid and fid not in seen_ids:
                    seen_ids.add(fid)
                    results.append(doc)
        except Exception as e:
            logger.error(f"[AUTO S/M SCAN] DB QUERY SEC ERROR {e}")
        finally:
            if sec_cursor is not None:
                try:
                    sec_cursor.close()
                except Exception:
                    pass

    logger.info(f"[AUTO S/M SCAN] DB QUERY DONE count={len(results)}")
    return results


async def get_movie_candidates(chat_id: int | str, title: str, year: str | int = None, limit: int = 500) -> list:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _fetch_movie_candidates_sync, title, year, limit)


async def scan_sdatabase_for_series(chat_id: int | str, title: str, season: int = None, series_id: str = None, client: Client = None, original_language: str = None, year: str | int = None) -> dict:
    """
    Scan the stored file database for files matching the given Series and Season.
    If season is None (Skip Season mode), automatically scans and detects all available seasons.
    Returns structured results with valid files, organized hierarchy, and accurate statistics.
    """
    from database.series_db import check_episode_exists, get_series
    from utils import is_video_file, is_subtitle_file

    s_aliases = []
    if series_id:
        try:
            sdoc = await get_series(series_id)
            if sdoc:
                if not year and sdoc.get("year"):
                    year = sdoc.get("year")
                if not original_language and sdoc.get("original_language"):
                    original_language = sdoc.get("original_language")
                elif not original_language and sdoc.get("languages"):
                    original_language = sdoc.get("languages")[0]
                if sdoc.get("second_name"):
                    s_aliases.append(sdoc.get("second_name"))
                if sdoc.get("aliases"):
                    s_aliases.extend(sdoc.get("aliases"))
                if sdoc.get("search_aliases"):
                    s_aliases.extend(sdoc.get("search_aliases"))
                if sdoc.get("generated_aliases"):
                    s_aliases.extend(sdoc.get("generated_aliases"))
        except Exception:
            pass
    s_aliases = list(dict.fromkeys(s_aliases))

    clean_title = clean_series_title(title)
    docs = await get_movie_candidates(chat_id, title, limit=500)

    valid_new_files = []
    duplicate_files = []
    all_matching_files = []
    total_scanned = len(docs)
    total_matched = 0
    total_new = 0
    total_duplicates = 0
    total_other_season = 0
    total_invalid = 0
    seen_file_keys = set()

    for doc in docs:
        if not is_video_file(doc) or is_subtitle_file(doc):
            total_invalid += 1
            continue
        fname = doc.get("file_name", "")
        cap = doc.get("caption", "") or ""
        parsed = parse_series_filename(fname, clean_title, season, caption=cap, original_language=original_language, target_aliases=s_aliases, target_year=year)

        status = parsed.get("status")
        if status == "invalid":
            total_invalid += 1
            logger.debug(f"[AUTO S ADD SCAN] filename={fname} match=False reason={parsed.get('reason')}")
            continue
        elif status == "other_season":
            total_other_season += 1
            logger.debug(f"[AUTO S ADD SCAN] filename={fname} match=False reason={parsed.get('reason')}")
            continue

        # Status is matched
        s_val = parsed["season"]
        ep = parsed["episode"]
        raw_qual = parsed["quality"]
        raw_lang = parsed["language"]

        # Resolve group continuity & group context
        from database.series_db import resolve_series_episode_group_context
        res_lang, res_qual, is_reliable = await resolve_series_episode_group_context(
            series_id=series_id,
            season=s_val,
            episode=ep,
            filename=fname,
            caption=cap,
            detected_lang=raw_lang,
            detected_qual=raw_qual,
            original_language=original_language,
            batch_files=all_matching_files
        )

        if not is_reliable or not res_lang:
            res_lang = raw_lang or original_language or "English"
        if not res_qual or res_qual == "Unknown":
            res_qual = raw_qual if (raw_qual and raw_qual != "Unknown") else "720p"

        total_matched += 1
        lang = res_lang
        qual = res_qual

        file_entry = {
            "language": lang,
            "season": s_val,
            "episode": ep,
            "quality": qual,
            "file_id": doc.get("file_id"),
            "file_name": doc.get("file_name"),
            "file_size": doc.get("file_size", 0),
            "caption": doc.get("caption"),
            "chat_id": doc.get("chat_id"),
            "message_id": doc.get("message_id"),
        }
        all_matching_files.append(file_entry)

        key = (lang, s_val, ep, qual, doc.get("file_id"))
        if key in seen_file_keys:
            continue
        seen_file_keys.add(key)

        is_dup = False
        if series_id:
            try:
                is_dup = await check_episode_exists(series_id, lang, s_val, ep, qual)
            except Exception:
                pass

        if is_dup:
            total_duplicates += 1
            duplicate_files.append(file_entry)
            logger.info(f"[AUTO_MOVE_ADD] parsed file={fname} season={s_val} episode={ep} quality={qual} language={lang} duplicate=True")
        else:
            total_new += 1
            valid_new_files.append(file_entry)
            logger.info(f"[AUTO_MOVE_ADD] parsed file={fname} season={s_val} episode={ep} quality={qual} language={lang} new=True")

    valid_new_files.sort(key=lambda x: (x["season"], x["language"], x["quality"], x["episode"]))
    all_matching_files.sort(key=lambda x: (x["season"], x["language"], x["quality"], x["episode"]))

    # Grouped by season from all matching files for display
    display_source = all_matching_files if all_matching_files else valid_new_files
    organized_by_season = {}
    for f in display_source:
        s = f["season"]
        l = f["language"]
        q = f["quality"]
        if s not in organized_by_season:
            organized_by_season[s] = {}
        if l not in organized_by_season[s]:
            organized_by_season[s][l] = {}
        if q not in organized_by_season[s][l]:
            organized_by_season[s][l][q] = []
        if not any(x["episode"] == f["episode"] for x in organized_by_season[s][l][q]):
            organized_by_season[s][l][q].append(f)

    # Simple flattened organization for single-season mode
    organized = {}
    for f in display_source:
        l = f["language"]
        q = f["quality"]
        if l not in organized:
            organized[l] = {}
        if q not in organized[l]:
            organized[l][q] = []
        organized[l][q].append(f)

    logger.info(f"[AUTO_SERIES SCAN] series={clean_title} scanned={total_scanned} matched={total_matched} new={total_new} duplicate={total_duplicates}")

    return {
        "valid_files": valid_new_files,
        "valid_new_files": valid_new_files,
        "all_matching_files": all_matching_files,
        "duplicate_files": duplicate_files,
        "matching_files": all_matching_files,
        "rejected_files": [],
        "organized": organized,
        "organized_by_season": organized_by_season,
        "total_scanned": total_scanned,
        "total_matched": total_matched,
        "total_new": total_new,
        "total_duplicates": total_duplicates,
        "total_other_season": total_other_season,
        "total_invalid": total_invalid,
    }


def parse_movie_filename(filename: str, movie_title: str, movie_year: str = None, imdb_id: str = None, tmdb_id: str = None, known_conflicts: set = None, caption: str = "", original_language: str = None, target_aliases: list = None) -> dict:
    """
    Parse a media filename to extract movie metadata strictly using match_automatic_movie_file.
    Returns dict:
      {
         "status": "matched" | "invalid",
         "matched": bool,
         "title": movie_title,
         "movie_name": str,
         "year": int,
         "language": str,
         "quality": str,
         "remaining_text": str,
         "reason": str,
      }
    """
    from utils import match_automatic_movie_file
    return match_automatic_movie_file(
        target_movie_name=movie_title,
        target_year=movie_year,
        filename=filename,
        caption=caption,
        original_language=original_language,
        target_aliases=target_aliases,
        imdb_id=imdb_id,
        tmdb_id=tmdb_id
    )


async def scan_sdatabase_for_movie(
    chat_id: int | str,
    title: str,
    year: str = None,
    client: Client = None,
    imdb_id: str = None,
    tmdb_id: str = None,
    movie_id: str = None,
    original_language: str = None,
) -> dict:
    """
    Scan database for files belonging strictly to the specified movie (Title + Release Year).
    Calls dedicated scan_movie_files_by_identity for canonical scanning and matching.
    """
    import time
    start_total = time.monotonic()
    from database.series_db import scan_movie_files_by_identity, get_super_movie

    existing_fids = set()
    if movie_id:
        try:
            sm = await get_super_movie(movie_id)
            if sm:
                existing_fids = set(sm.get("file_ids", []))
        except Exception:
            pass

    scan_res = await scan_movie_batch_by_name_year(
        title=title,
        year=year,
        imdb_id=imdb_id,
        tmdb_id=tmdb_id,
        original_language=original_language,
    )

    all_matching_files = scan_res.get("matching_files", [])
    valid_new_files = []
    duplicate_files = []
    seen_keys = set()
    from utils import normalize_language_name
    norm_orig = normalize_language_name(original_language) if original_language else None

    for doc in all_matching_files:
        fid = doc.get("file_id")
        lang = doc.get("language") or norm_orig or "English"
        qual = doc.get("quality", "Unknown")

        file_entry = {
            "title": title,
            "language": lang,
            "quality": qual,
            "file_id": fid,
            "file_name": doc.get("file_name", ""),
            "file_size": doc.get("file_size", 0),
            "caption": doc.get("caption"),
        }

        key = (lang, qual, fid)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        is_dup = (fid in existing_fids) if existing_fids else False
        if is_dup:
            duplicate_files.append(file_entry)
        else:
            valid_new_files.append(file_entry)

    valid_new_files.sort(key=lambda x: (x["language"], x["quality"]))
    all_matching_files.sort(key=lambda x: (x["language"], x["quality"]))

    organized = {}
    for f in (all_matching_files or valid_new_files):
        l = f["language"]
        q = f["quality"]
        if l not in organized:
            organized[l] = []
        if q not in organized[l]:
            organized[l].append(q)

    total_matched = len(all_matching_files)
    total_new = len(valid_new_files)
    total_duplicates = len(duplicate_files)
    total_scanned = scan_res.get("files_scanned", 0)
    total_rej_year = scan_res.get("year_mismatch_count", 0)
    total_rej_title = scan_res.get("title_mismatch_count", 0)
    total_unknown_year = scan_res.get("unknown_year_count", 0)

    total_dur = time.monotonic() - start_total
    logger.info(
        f"[AUTO MOVIE] MATCH DONE matched={total_matched} rejected_year={total_rej_year} rejected_title={total_rej_title} duration={total_dur:.2f}s"
    )

    return {
        "valid_files": valid_new_files,
        "valid_new_files": valid_new_files,
        "all_matching_files": all_matching_files,
        "duplicate_files": duplicate_files,
        "matching_files": all_matching_files,
        "rejected_files": [],
        "rejected_year_mismatch": total_rej_year,
        "rejected_title_mismatch": total_rej_title,
        "unknown_year": total_unknown_year,
        "organized": organized,
        "total_scanned": total_scanned,
        "total_matched": total_matched,
        "total_new": total_new,
        "total_duplicates": total_duplicates,
        "total_rejected_year": total_rej_year,
        "total_rejected_title": total_rej_title,
        "total_unknown_quality": 0,
        "total_invalid": total_scanned - total_matched,
    }


# ─── Auto Movie Add Hierarchical UI Helpers ─────────────────────────────────

LANGUAGE_FLAGS = {
    "Malayalam": "🇮🇳",
    "Tamil": "🇮🇳",
    "Hindi": "🇮🇳",
    "Telugu": "🇮🇳",
    "Kannada": "🇮🇳",
    "Bengali": "🇮🇳",
    "Marathi": "🇮🇳",
    "Punjabi": "🇮🇳",
    "Gujarati": "🇮🇳",
    "Urdu": "🇮🇳",
    "Odia": "🇮🇳",
    "English": "🇬🇧",
    "Dual Audio": "🎧",
    "Multi Audio": "🎧",
    "German": "🇩🇪",
    "Korean": "🇰🇷",
    "Japanese": "🇯🇵",
    "Spanish": "🇪🇸",
    "French": "🇫🇷",
    "Arabic": "🇸🇦",
    "Russian": "🇷🇺",
    "Chinese": "🇨🇳",
    "Italian": "🇮🇹",
    "Portuguese": "🇵🇹",
    "Turkish": "🇹🇷",
    "Thai": "🇹🇭",
}

def _group_auto_movie_files(res, orig_lang=None):
    from utils import normalize_language_name
    norm_orig = normalize_language_name(orig_lang) if orig_lang else None
    match_list = res.get("all_matching_files") or res.get("valid_files") or []
    grouped = {}
    for f in match_list:
        l = f.get("language") or norm_orig or "English"
        q = f.get("quality") or "Unknown"
        if l not in grouped:
            grouped[l] = {}
        if q not in grouped[l]:
            grouped[l][q] = []
        grouped[l][q].append(f)
    return grouped

def _build_auto_movie_lang_text(movie_data):
    import html
    res = movie_data.get("scan", {})
    grouped = movie_data.get("grouped", {})
    if not grouped:
        grouped = _group_auto_movie_files(res, orig_lang=movie_data.get("original_language"))
        movie_data["grouped"] = grouped

    title_esc = html.escape(str(movie_data.get('title', '')))
    year_esc = html.escape(str(movie_data.get('year', '')))
    genre_esc = html.escape(str(movie_data.get('genre', '')))
    rating_esc = html.escape(str(movie_data.get('rating', '')))
    runtime_esc = html.escape(str(movie_data.get('runtime', '')))

    rating_str = f"\n⭐ <b>{rating_esc}/10</b>" if rating_esc else ""
    genre_str = f"\n🎭 <b>{genre_esc}</b>" if genre_esc and genre_esc != "N/A" else ""
    runtime_str = f"\n⏱ {runtime_esc}" if runtime_esc else ""

    tot_scanned = res.get('total_scanned', 0)
    tot_matched = res.get('total_matched', 0)
    tot_new = res.get('total_new', 0)
    tot_dup = res.get('total_duplicates', 0)
    tot_rej_year = res.get('total_rejected_year', 0)
    tot_rej_title = res.get('total_rejected_title', 0)

    # Build stats block
    stats_lines = [
        f"📁 <b>Files scanned:</b> {tot_scanned}",
        f"✅ <b>Matching files:</b> {tot_matched}",
    ]
    if tot_rej_year > 0:
        stats_lines.append(f"❌ <b>Other-year files:</b> {tot_rej_year}")
    if tot_rej_title > 0:
        stats_lines.append(f"❌ <b>Other-title files:</b> {tot_rej_title}")
    if tot_new > 0:
        stats_lines.append(f"🆕 <b>New files:</b> {tot_new}")
    if tot_dup > 0:
        stats_lines.append(f"⚠️ <b>Already linked:</b> {tot_dup}")

    stats_block = "\n".join(stats_lines)

    # 1. Zero matching files
    if tot_matched == 0:
        return (
            f"🎬 <b>AUTO MOVIE ADD</b>\n\n"
            f"🎬 <b>{title_esc} ({year_esc})</b>"
            f"{rating_str}"
            f"{genre_str}"
            f"{runtime_str}\n\n"
            f"❌ <b>NO MATCHING MOVIE FILES FOUND</b>\n\n"
            f"{stats_block}\n\n"
            "<i>Make sure files in database contain exact title and year.</i>"
        )

    # 2. Languages & Qualities Breakdown string
    lang_qual_lines = []
    preferred_order = ["Malayalam", "Tamil", "Hindi", "Telugu", "Kannada", "English", "Dual Audio", "Multi Audio"]
    langs = sorted(list(grouped.keys()), key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))
    for l in langs:
        flag = LANGUAGE_FLAGS.get(l, "🌐")
        lang_qual_lines.append(f"{flag} <b>{html.escape(str(l))}</b>")
        quals_dict = grouped[l]
        quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay", "DVDRip", "HEVC", "Unknown"]
        sorted_quals = sorted(list(quals_dict.keys()), key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))
        for q in sorted_quals:
            count = len(quals_dict[q])
            lang_qual_lines.append(f"• {html.escape(str(q))} — {count}")
            logger.info(f"[AUTO_MOVIE GROUP]\nlanguage={l}\nquality={q}\nfiles={count}")
        lang_qual_lines.append("")

    breakdown_str = "\n".join(lang_qual_lines).strip()

    # 3. All matching files already exist (0 new)
    if tot_matched > 0 and tot_new == 0 and tot_dup > 0:
        return (
            f"🎬 <b>AUTO MOVIE ADD</b>\n\n"
            f"🎬 <b>{title_esc} ({year_esc})</b>"
            f"{rating_str}"
            f"{genre_str}"
            f"{runtime_str}\n\n"
            f"📊 <b>Batch Scan Result</b>\n\n"
            f"{stats_block}\n\n"
            f"♻️ <i>All {tot_matched} matching files already exist in the database. Click below to create/sync the Super Movie Filter.</i>\n\n"
            f"🌐 <b>Languages & Qualities:</b>\n\n"
            f"{breakdown_str}"
        )

    # 4. New files found (Scan Result)
    return (
        f"🎬 <b>AUTO MOVIE ADD</b>\n\n"
        f"🎬 <b>{title_esc} ({year_esc})</b>"
        f"{rating_str}"
        f"{genre_str}"
        f"{runtime_str}\n\n"
        f"📊 <b>Batch Scan Result</b>\n\n"
        f"{stats_block}\n\n"
        f"🌐 <b>Languages & Qualities:</b>\n\n"
        f"{breakdown_str}"
    )

def _build_auto_movie_lang_keyboard(session_id, movie_data):
    res = movie_data.get("scan", {})
    tot_matched = res.get("total_matched", 0)
    tot_new = res.get("total_new", 0)
    tot_dup = res.get("total_duplicates", 0)

    buttons = []
    if tot_matched > 0:
        save_label = f"💾 Save Super Movie ({tot_new} New)" if tot_new > 0 else "💾 Save Super Movie Filter"
        buttons.append([InlineKeyboardButton(save_label, callback_data=f"am_save:{session_id}")])

    buttons.append([InlineKeyboardButton("⏳ Coming Soon", callback_data=f"am_cs:{session_id}")])
    buttons.append([InlineKeyboardButton("🔍 Scan Database for Files", callback_data=f"am_scan:{session_id}")])
    buttons.append([InlineKeyboardButton("📦 Batch Add Files", callback_data=f"am_batch:{session_id}")])
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data=f"am_cancel:{session_id}")])

    return InlineKeyboardMarkup(buttons)

def _build_auto_movie_qual_text(movie_data, lang):
    import html
    title_esc = html.escape(str(movie_data.get('title', '')))
    year_esc = html.escape(str(movie_data.get('year', '')))
    rating_esc = html.escape(str(movie_data.get('rating', '')))
    rating_str = f"\n⭐ <b>Rating:</b> {rating_esc}/10" if rating_esc else ""
    return (
        f"🎬 <b>{title_esc} ({year_esc})</b>"
        f"{rating_str}\n\n"
        f"🌐 <b>Language:</b> {html.escape(str(lang))}\n\n"
        f"🎞 <b>Select Quality:</b>"
    )

def _build_auto_movie_qual_keyboard(session_id, lang, qualities):
    buttons = []
    quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay", "DVDRip", "HEVC", "Unknown"]
    qualities_sorted = sorted(qualities, key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))

    for i in range(0, len(qualities_sorted), 2):
        row = []
        for q in qualities_sorted[i:i+2]:
            row.append(InlineKeyboardButton(q, callback_data=f"am_qual:{session_id}:{lang}:{q}"))
        buttons.append(row)

    buttons.append([
        InlineKeyboardButton("⬅️ Language", callback_data=f"am_back:{session_id}:lang"),
        InlineKeyboardButton("❌ Cancel", callback_data=f"am_cancel:{session_id}")
    ])
    return InlineKeyboardMarkup(buttons)

def _build_auto_movie_file_text(movie_data, lang, qual):
    import html
    title_esc = html.escape(str(movie_data.get('title', '')))
    year_esc = html.escape(str(movie_data.get('year', '')))
    rating_esc = html.escape(str(movie_data.get('rating', '')))
    rating_str = f"\n? <b>Rating:</b> {rating_esc}/10" if rating_esc else ""
    return (
        f"?? <b>{title_esc} ({year_esc})</b>"
        f"{rating_str}\n\n"
        f"?? <b>Language:</b> {html.escape(str(lang))}\n\n"
        f"?? <b>Quality:</b> {html.escape(str(qual))}\n\n"
        f"?? <b>Select File to Download / Test:</b>"
    )

def _build_auto_movie_file_keyboard(session_id, lang, qual, files, page=0, pre="file"):
    import math
    PAGE_SIZE = 10
    total_files = len(files)
    total_pages = max(1, math.ceil(total_files / PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))

    start_idx = page * PAGE_SIZE
    end_idx = start_idx + PAGE_SIZE
    current_page_files = files[start_idx:end_idx]

    buttons = []
    for f in current_page_files:
        f_size = get_size(f.get("file_size", 0))
        disp_fn = get_filter_button_filename_text(f.get("file_name", ""))
        buttons.append([
            InlineKeyboardButton(
                f"📥 [{f_size}] {disp_fn}",
                callback_data=f"{pre}#{f['file_id']}"
            )
        ])

    if total_pages > 1:
        pag_row = []
        if page > 0:
            pag_row.append(InlineKeyboardButton("◀️ Prev", callback_data=f"am_page:{session_id}:{lang}:{qual}:{page-1}"))
        pag_row.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="pages"))
        if page < total_pages - 1:
            pag_row.append(InlineKeyboardButton("Next ▶️", callback_data=f"am_page:{session_id}:{lang}:{qual}:{page+1}"))
        buttons.append(pag_row)

    buttons.append([
        InlineKeyboardButton("⬅️ Quality", callback_data=f"am_lang:{session_id}:{lang}"),
        InlineKeyboardButton("⬅️ Language", callback_data=f"am_back:{session_id}:lang"),
        InlineKeyboardButton("❌ Cancel", callback_data=f"am_cancel:{session_id}")
    ])
    return InlineKeyboardMarkup(buttons)


AUTO_MOVIE_METADATA_TASKS = {}
AUTO_SERIES_METADATA_TASKS = {}

AUTO_MOVIE_SCAN_LOCKS = {}
AUTO_MOVIE_SCAN_TASKS = {}
AUTO_MOVIE_CANCEL_EVENTS = {}

AUTO_MOVIE_METADATA_WATCHDOGS = {}
AUTO_SERIES_METADATA_WATCHDOGS = {}


async def _safe_edit_message(message, text, reply_markup=None, parse_mode=enums.ParseMode.HTML, timeout=5):
    """
    Safely edit a message with a strict timeout to prevent indefinite hangs.
    Returns True if edit succeeded, False otherwise. Never throws.
    """
    if not message:
        return False
    try:
        await asyncio.wait_for(
            message.edit_text(
                text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            ),
            timeout=timeout
        )
        return True
    except asyncio.TimeoutError:
        logger.warning(f"[SAFE EDIT] Telegram edit timed out after {timeout}s")
        return False
    except Exception as e:
        logger.warning(f"[SAFE EDIT] Telegram edit failed: {e}")
        return False


def _log_background_task_result(task):
    try:
        exc = task.exception()
        if exc:
            logger.error(
                "[BACKGROUND TASK FAILED]",
                exc_info=exc
            )
    except asyncio.CancelledError:
        logger.info("[BACKGROUND TASK CANCELLED]")
    except Exception as e:
        logger.exception(
            f"[BACKGROUND TASK RESULT CHECK FAILED] {e}"
        )


def _launch_auto_metadata_fetch(client: Client, chat_id: int | str, loading_msg: Message, target_text: str, uid: int, workflow: str):
    """Spawn the background metadata+DB scan task for AUTO_MOVIE or AUTO_SERIES."""
    import uuid
    session_id = str(uuid.uuid4())[:8]

    if workflow == "AUTO_MOVIE":
        movie_data = temp.AUTO_MOVIE.get(uid) or {}
        movie_data.update({"session_id": session_id, "user_id": uid, "chat_id": chat_id, "state": "FETCHING_METADATA"})
        temp.AUTO_MOVIE[session_id] = movie_data
        temp.AUTO_MOVIE[uid] = movie_data
        task = asyncio.create_task(
            fetch_auto_movie_metadata(client, chat_id, loading_msg, session_id, target_text, uid)
        )
        AUTO_MOVIE_METADATA_TASKS[session_id] = task
        task.add_done_callback(lambda _t: AUTO_MOVIE_METADATA_TASKS.pop(session_id, None))
        task.add_done_callback(_log_background_task_result)
        return session_id

    s_data = temp.AUTO_SERIES.get(uid) or {}
    s_data.update({"session_id": session_id, "user_id": uid, "chat_id": chat_id, "state": "FETCHING_METADATA"})
    temp.AUTO_SERIES[session_id] = s_data
    temp.AUTO_SERIES[uid] = s_data
    task = asyncio.create_task(
        fetch_auto_series_metadata(client, chat_id, loading_msg, session_id, target_text, uid)
    )
    AUTO_SERIES_METADATA_TASKS[session_id] = task
    task.add_done_callback(lambda _t: AUTO_SERIES_METADATA_TASKS.pop(session_id, None))
    task.add_done_callback(_log_background_task_result)
    return session_id


async def _present_auto_search_candidates(
    client: Client,
    uid: int,
    chat_id: int | str,
    status_msg: Message,
    query_text: str,
    workflow: str,
    back_cb: str | None = None,
):
    """Search IMDb & TMDB by name and show clickable inline candidate buttons for Auto Movie / Auto Series."""
    import uuid
    from utils import search_title_candidates

    media_type = "movie" if workflow == "AUTO_MOVIE" else "tv"
    label = "Movie" if workflow == "AUTO_MOVIE" else "Series"

    await _safe_edit_message(
        status_msg,
        f"🔎 <b>Searching IMDb &amp; TMDB for {label}...</b>\n\n<code>{html.escape(query_text)}</code>",
        parse_mode=enums.ParseMode.HTML,
        timeout=5,
    )

    candidates = await search_title_candidates(query_text, media_type=media_type, limit=8)
    if not candidates:
        retry_cb = "sw#start_auto_movie" if workflow == "AUTO_MOVIE" else "sw#start_auto"
        btns = [[
            InlineKeyboardButton("🔎 Try Again", callback_data=retry_cb),
            InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel"),
        ]]
        if back_cb:
            btns.append([InlineKeyboardButton("« Back", callback_data=back_cb)])
        return await _safe_edit_message(
            status_msg,
            f"❌ <b>No matching {label} found on IMDb/TMDB for:</b> <code>{html.escape(query_text)}</code>\n\n"
            f"Try sending another name (with year) or paste an IMDb/TMDB link directly.",
            reply_markup=InlineKeyboardMarkup(btns),
            parse_mode=enums.ParseMode.HTML,
            timeout=5,
        )

    pick_token = str(uuid.uuid4())[:8]
    if not hasattr(temp, "AUTO_SEARCH_PICKS") or not isinstance(temp.AUTO_SEARCH_PICKS, dict):
        temp.AUTO_SEARCH_PICKS = {}
    if len(temp.AUTO_SEARCH_PICKS) > 150:
        oldest_key = next(iter(temp.AUTO_SEARCH_PICKS))
        temp.AUTO_SEARCH_PICKS.pop(oldest_key, None)

    temp.AUTO_SEARCH_PICKS[pick_token] = {
        "uid": uid,
        "workflow": workflow,
        "query": query_text,
        "candidates": candidates,
    }

    rows = []
    for idx, c in enumerate(candidates):
        icon = "📺" if c.get("is_tv") else "🎬"
        y_part = f" ({c['year']})" if c.get("year") else ""
        src = c.get("source", "IMDb")
        btn_label = f"{icon} {c['title']}{y_part} • {src}"
        if len(btn_label) > 58:
            btn_label = btn_label[:55] + "..."
        rows.append([InlineKeyboardButton(btn_label, callback_data=f"sw#pick#{pick_token}#{idx}")])

    nav_row = [
        InlineKeyboardButton(
            "🔎 Search Again",
            callback_data="sw#start_auto_movie" if workflow == "AUTO_MOVIE" else "sw#start_auto",
        ),
        InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel"),
    ]
    rows.append(nav_row)
    if back_cb:
        rows.append([InlineKeyboardButton("« Back", callback_data=back_cb)])

    await _safe_edit_message(
        status_msg,
        f"🎯 <b>Select the matching {label}:</b>\n\n"
        f"Query: <code>{html.escape(query_text)}</code>\n"
        f"<i>Tap any result below to fetch details and auto-scan DB files:</i>",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode=enums.ParseMode.HTML,
        timeout=5,
    )


async def _scan_unlinked_db_releases(scan_limit: int = 500, max_items: int = 40) -> list[dict]:
    """
    Scan the newest indexed video files in File DB and return titles that are not
    yet linked in Super Filter (super_movies / super_series).
    """
    from database.ia_filterdb import col, sec_col, MULTIPLE_DATABASE
    from database.series_db import get_cached_active_movies, get_cached_active_series, sfiles_col
    from utils import extract_release_title_from_filename, is_video_file, is_subtitle_file

    def _fetch_recent_docs() -> list[dict]:
        proj = {"file_id": 1, "file_name": 1, "caption": 1}
        docs = []
        try:
            cur = col.find({}, proj).sort([("_id", -1)]).limit(scan_limit)
            docs.extend(list(cur))
        except Exception as e:
            logger.warning(f"[UNLINKED SCAN] primary col error: {e}")
        if MULTIPLE_DATABASE and len(docs) < scan_limit:
            try:
                cur2 = sec_col.find({}, proj).sort([("_id", -1)]).limit(scan_limit - len(docs))
                docs.extend(list(cur2))
            except Exception as e:
                logger.warning(f"[UNLINKED SCAN] sec_col error: {e}")
        return docs

    recent_docs, active_movies, active_series = await asyncio.gather(
        asyncio.to_thread(_fetch_recent_docs),
        get_cached_active_movies(ttl=5.0),
        get_cached_active_series(ttl=5.0),
    )

    known_titles = set()
    linked_file_ids = set()

    def _add_known(val: str):
        if not val:
            return
        nv = re.sub(r"[^a-z0-9]+", " ", str(val).lower()).strip()
        if nv:
            known_titles.add(nv)

    for m in (active_movies or []):
        _add_known(m.get("title"))
        _add_known(m.get("normalized_title"))
        for a in (m.get("aliases") or []) + (m.get("search_aliases") or []):
            _add_known(a)
        for fid in (m.get("file_ids") or []):
            if fid:
                linked_file_ids.add(fid)

    for s in (active_series or []):
        _add_known(s.get("name"))
        _add_known(s.get("normalized_name"))
        for a in (s.get("aliases") or []) + (s.get("search_aliases") or []):
            _add_known(a)

    recent_fids = [d.get("file_id") for d in recent_docs if d.get("file_id")]
    if recent_fids:
        try:
            sf_cursor = sfiles_col.find({"file_id": {"$in": recent_fids}}, {"file_id": 1})
            async for sf in sf_cursor:
                fid = sf.get("file_id")
                if fid:
                    linked_file_ids.add(fid)
        except Exception as e:
            logger.debug(f"[UNLINKED SCAN] sfiles_col check warning: {e}")

    groups: dict[tuple[str, bool], dict] = {}
    for idx, doc in enumerate(recent_docs):
        if not is_video_file(doc) or is_subtitle_file(doc):
            continue
        fid = doc.get("file_id")
        parsed = extract_release_title_from_filename(doc.get("file_name", ""), doc.get("caption", ""))
        if not parsed:
            continue

        norm_t = parsed["norm_title"]
        is_ser = bool(parsed["is_series"])
        key = (norm_t, is_ser)

        grp = groups.get(key)
        if grp is None:
            grp = {
                "title": parsed["title"],
                "norm_title": norm_t,
                "year": parsed.get("year"),
                "is_series": is_ser,
                "count": 0,
                "first_seen_idx": idx,
                "has_linked": False,
            }
            groups[key] = grp

        grp["count"] += 1
        if not grp["year"] and parsed.get("year"):
            grp["year"] = parsed["year"]
        if fid and fid in linked_file_ids:
            grp["has_linked"] = True

    unlinked = []
    for (_norm_t, _is_ser), grp in groups.items():
        if grp["has_linked"]:
            continue
        if grp["norm_title"] in known_titles:
            continue
        unlinked.append({
            "title": grp["title"],
            "year": grp["year"],
            "is_series": grp["is_series"],
            "count": grp["count"],
            "first_seen_idx": grp["first_seen_idx"],
        })

    unlinked.sort(key=lambda x: x["first_seen_idx"])
    return unlinked[:max_items]


async def _render_unlinked_db_page(query: CallbackQuery, uid: int, page: int = 0, force_refresh: bool = False):
    """Render paginated Unlinked DB Releases inside the /series menu."""
    if not hasattr(temp, "UNLINKED_DB_CACHE") or not isinstance(temp.UNLINKED_DB_CACHE, dict):
        temp.UNLINKED_DB_CACHE = {}

    cached = temp.UNLINKED_DB_CACHE.get(uid)
    now_ts = time.time()
    if force_refresh or not cached or (now_ts - cached.get("ts", 0)) > 300:
        await _safe_edit_message(
            query.message,
            "🔄 <b>Scanning latest DB files for unlinked movies &amp; series...</b>",
            parse_mode=enums.ParseMode.HTML,
            timeout=5,
        )
        items = await _scan_unlinked_db_releases(scan_limit=500, max_items=40)
        temp.UNLINKED_DB_CACHE[uid] = {"ts": now_ts, "items": items}
    else:
        items = cached.get("items") or []

    if not items:
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Refresh Scan", callback_data="sw#unlinked#refresh")],
            [InlineKeyboardButton("« Back to Menu", callback_data="sw#main_menu")],
        ])
        return await _safe_edit_message(
            query.message,
            "✅ <b>All recent DB files are already linked in Super Filter!</b>\n\n"
            "<i>(Checked the latest 500 indexed video files.)</i>",
            reply_markup=markup,
            parse_mode=enums.ParseMode.HTML,
            timeout=5,
        )

    per_page = 8
    total = len(items)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page
    end = min(start + per_page, total)

    rows = []
    for i in range(start, end):
        it = items[i]
        icon = "📺" if it.get("is_series") else "🎬"
        y_str = f" ({it['year']})" if it.get("year") else ""
        cnt = it.get("count", 1)
        label = f"{icon} {it['title']}{y_str} • {cnt} file{'s' if cnt > 1 else ''}"
        if len(label) > 58:
            label = label[:55] + "..."
        rows.append([InlineKeyboardButton(label, callback_data=f"sw#unpick#{i}")])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"sw#unlinked#{page - 1}"))
    nav.append(InlineKeyboardButton(f"📄 {page + 1}/{total_pages}", callback_data="sw#noop"))
    if page + 1 < total_pages:
        nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"sw#unlinked#{page + 1}"))
    if nav:
        rows.append(nav)

    rows.append([
        InlineKeyboardButton("🔄 Refresh Scan", callback_data="sw#unlinked#refresh"),
        InlineKeyboardButton("« Back to Menu", callback_data="sw#main_menu"),
    ])

    await _safe_edit_message(
        query.message,
        f"🆕 <b>Unlinked DB Releases ({total} detected)</b>\n\n"
        f"<i>Latest movies &amp; series found in DB that are not in Super Filter yet.</i>\n"
        f"Tap any title below to search IMDb/TMDB &amp; auto-add:",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode=enums.ParseMode.HTML,
        timeout=5,
    )


async def fetch_auto_movie_metadata(client: Client, chat_id: int | str, loading_msg: Message, session_id: str, text: str, uid: int):
    """
    Dedicated metadata task for Auto Movie Add.
    Executes with hard deadline (15s), manages exact state transitions:
    WAIT_IMDB -> FETCHING_METADATA -> METADATA_COMPLETE -> SCANNING -> RESULT / ERROR / CANCELLED.
    """
    print("### AM_FETCH_ENTERED ###", flush=True)
    try:
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid) or {}
        movie_data.update({
            "session_id": session_id,
            "user_id": uid,
            "state": "FETCHING_METADATA",
            "metadata_complete": False,
            "title": None,
            "year": None,
            "imdb_id": None,
            "tmdb_id": None,
        })
        temp.AUTO_MOVIE[session_id] = movie_data
        temp.AUTO_MOVIE[uid] = movie_data
        set_wizard_session(uid, workflow="AUTO_MOVIE", state="FETCHING_METADATA", data=movie_data, chat_id=chat_id)

        m_imdb = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", text, re.I)
        m_tmdb = re.search(r'(?:https?://)?(?:www\.)?themoviedb\.org/(movie|tv)/(\d+)', text, re.I)

        logger.info(f"[AUTO MOVIE] METADATA ROUTE\nimdb={bool(m_imdb)}\ntmdb={bool(m_tmdb)}")
        logger.info("[AUTO MOVIE] METADATA TASK START")

        info = None
        imdb_id = None
        is_timeout = False
        is_error = False

        try:
            if m_tmdb:
                logger.info("[AUTO MOVIE] TMDB REQUEST START")
                print("### AM_STEP_02_BEFORE_TMDB ###", flush=True)
                info = await asyncio.wait_for(get_tmdb_public_metadata(text), timeout=15)
                print("### AM_STEP_03_AFTER_TMDB ###", flush=True)
                logger.info(f"[AUTO MOVIE] TMDB REQUEST DONE\ntitle={info.get('title') if info else None}\nyear={info.get('year') if info else None}")
            elif m_imdb:
                imdb_id = m_imdb.group(1).lower()
                logger.info("[AUTO MOVIE] IMDb REQUEST START")
                print("### AM_STEP_02_BEFORE_IMDB ###", flush=True)
                info = await asyncio.wait_for(get_imdb_public_metadata(imdb_id), timeout=15)
                print("### AM_STEP_03_AFTER_IMDB ###", flush=True)
                if info and info.get("title"):
                    logger.info(f"[AUTO MOVIE] IMDb PUBLIC METADATA COMPLETE\ntitle={info.get('title')}\nyear={info.get('year')}\nkind={info.get('kind')}")
                else:
                    logger.warning(f"[AUTO MOVIE] IMDb PUBLIC METADATA FAILED id={imdb_id}")
        except asyncio.TimeoutError:
            logger.error(f"[AUTO MOVIE] METADATA TIMEOUT query={text}")
            is_timeout = True
            info = None
        except asyncio.CancelledError:
            logger.info(f"[AUTO MOVIE] METADATA CANCELLED query={text}")
            movie_data["state"] = "CANCELLED"
            temp.AUTO_MOVIE[session_id] = movie_data
            if uid:
                temp.AUTO_MOVIE[uid] = movie_data
            try:
                await loading_msg.edit_text("❌ <b>Auto Movie Add cancelled.</b>", parse_mode=enums.ParseMode.HTML)
            except Exception:
                pass
            return
        except Exception as e:
            logger.exception(f"[AUTO MOVIE] METADATA ERROR query={text}: {e}")
            is_error = True
            info = None

        print("### AM_STEP_04_METADATA_HANDLER ###", flush=True)

        cand_title = str(info.get("title", "")).strip() if info else ""
        if (
            not info
            or not cand_title
            or cand_title.lower() in ("the movie database", "tmdb", "themoviedb", "the movie database (tmdb)", "none", "imdb")
            or cand_title.lower().startswith("the movie database")
        ):
            movie_data["state"] = "ERROR"
            temp.AUTO_MOVIE[session_id] = movie_data
            if uid:
                temp.AUTO_MOVIE[uid] = movie_data
                clear_wizard_session(uid)

            retry_markup = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🔄 Retry", callback_data="sw#start_auto_movie"),
                    InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")
                ]
            ])

            if is_timeout:
                err_text = (
                    "⚠️ <b>Movie metadata timed out.</b>\n\n"
                    f"Query: <code>{text}</code>\n\n"
                    "The metadata service did not respond in time. Please try again."
                )
            elif is_error:
                err_text = (
                    "❌ <b>Movie metadata failed.</b>\n\n"
                    f"Query: <code>{text}</code>\n\n"
                    "Could not fetch movie details. Please verify the URL and try again."
                )
            else:
                err_text = (
                    "❌ <b>Could not retrieve movie data.</b>\n\n"
                    f"Query: <code>{text}</code>\n\n"
                    "Please provide a valid IMDb movie URL or TMDB movie URL."
                )

            try:
                await loading_msg.edit_text(err_text, reply_markup=retry_markup, parse_mode=enums.ParseMode.HTML)
            except Exception:
                try:
                    await client.send_message(chat_id, err_text, reply_markup=retry_markup, parse_mode=enums.ParseMode.HTML)
                except Exception:
                    pass
            return

        # Check for TV Series
        kind = str(info.get("kind", "")).lower()
        is_series = kind in ["tv series", "tv mini series", "series", "tvseries", "tv mini-series"] or (info.get("seasons") and str(info["seasons"]).isdigit() and int(info["seasons"]) > 0)
        if is_series:
            clear_wizard_session(uid)
            movie_data["state"] = "ERROR"
            temp.AUTO_MOVIE.pop(uid, None)
            try:
                await loading_msg.edit_text(
                    "⚠️ <b>This title is a TV Series.</b>\n\nPlease use Auto Series Add instead.",
                    reply_markup=InlineKeyboardMarkup([[
                        InlineKeyboardButton("📺 Auto Series Add", callback_data="sw#start_auto"),
                        InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")
                    ]]),
                    parse_mode=enums.ParseMode.HTML,
                )
            except Exception:
                pass
            return

        title = str(info["title"]).strip()
        year = str(info.get("year") or "N/A").strip()
        raw_genres = info.get("genres") or "N/A"
        genre = ", ".join(str(g) for g in raw_genres) if isinstance(raw_genres, list) else str(raw_genres)
        rating = str(info.get("rating") or "").strip()
        poster = info.get("poster") or ""
        description = info.get("plot") or ""
        resolved_imdb_id = info.get("imdb_id") or imdb_id
        resolved_tmdb_id = info.get("tmdb_id")

        m_orig_lang = info.get("original_language")
        if not m_orig_lang:
            from utils import fetch_media_original_language
            m_orig_lang = await fetch_media_original_language(title, year, imdb_id=resolved_imdb_id, tmdb_id=resolved_tmdb_id)

        movie_data.update({
            "session_id": session_id,
            "user_id": uid,
            "title": title,
            "year": year,
            "genre": genre,
            "rating": rating,
            "poster": poster,
            "posters": info.get("posters") or ([poster] if poster else []),
            "description": description,
            "imdb_id": resolved_imdb_id,
            "tmdb_id": resolved_tmdb_id,
            "original_language": m_orig_lang,
            "metadata_complete": True,
            "state": "METADATA_COMPLETE",
            "created_at": time.time(),
        })
        temp.AUTO_MOVIE[session_id] = movie_data
        temp.AUTO_MOVIE[uid] = movie_data
        set_wizard_session(uid, workflow="AUTO_MOVIE", state="METADATA_COMPLETE", data=movie_data, chat_id=chat_id)

        logger.info(
            f"[AUTO MOVIE] METADATA COMPLETE\n"
            f"title={title}\n"
            f"year={year}\n"
            f"imdb_id={resolved_imdb_id}\n"
            f"tmdb_id={resolved_tmdb_id}"
        )

        rating_str = f"\n⭐ {rating}/10" if rating else ""
        genre_str = f"\n🎭 {genre}" if genre and genre != "N/A" else ""

        movie_found_text = (
            f"🎬 <b>Movie Found</b>\n\n"
            f"<b>{html.escape(title)}</b> ({year})"
            f"{rating_str}"
            f"{genre_str}\n\n"
            f"🔍 <b>Scanning database for matching files...</b>"
        )

        logger.info("[AUTO MOVIE UI] EDIT START")
        edit_ok = await _safe_edit_message(
            loading_msg,
            movie_found_text,
            parse_mode=enums.ParseMode.HTML,
            timeout=5
        )
        logger.info(f"[AUTO MOVIE UI] EDIT DONE success={edit_ok}")

        logger.info("[AUTO MOVIE] STARTING SCAN")
        print("### AM_STEP_05_START_SCAN ###", flush=True)
        await run_auto_movie_scan(client, chat_id, loading_msg, session_id, movie_data)
    finally:
        AUTO_MOVIE_METADATA_TASKS.pop(session_id, None)


async def fetch_auto_series_metadata(client: Client, chat_id: int | str, loading_msg: Message, session_id: str, text: str, uid: int):
    """
    Automatic Series Add complete workflow:
    1. Fetch Series Metadata from TMDB/IMDb
    2. Poster Fetching & Verification
    3. Automatic File Scanning across all seasons
    4. Numeric Sorting (Season ASC -> Episode ASC) & Missing Episode Detection
    5. Database Saving (create_series + add_series_file) & Duplicate Checking
    6. Confirmation / Result Display
    """
    print("### AS_FETCH_ENTERED ###", flush=True)
    logger.info(f"[AS_FETCH_ENTERED] session_id={session_id} user_id={uid} text={text}")
    try:
        s_data = temp.AUTO_SERIES.get(session_id) or temp.AUTO_SERIES.get(uid) or {}
        s_data.update({
            "session_id": session_id,
            "user_id": uid,
            "chat_id": chat_id,
            "query": text,
            "state": "FETCHING_METADATA",
            "metadata_complete": False,
            "title": None,
            "year": None,
        })
        temp.AUTO_SERIES[session_id] = s_data
        temp.AUTO_SERIES[uid] = s_data
        set_wizard_session(uid, workflow="AUTO_SERIES", state="FETCHING_METADATA", data=s_data, chat_id=chat_id)

        # Progress 1: Fetching series details
        await _safe_edit_message(
            loading_msg,
            f"🔎 <b>Fetching series details...</b>\n\n<code>{html.escape(text)}</code>",
            parse_mode=enums.ParseMode.HTML,
            timeout=5
        )

        m_imdb = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", text, re.I)
        m_tmdb = re.search(r'(?:https?://)?(?:www\.)?themoviedb\.org/(movie|tv)/(\d+)', text, re.I)

        logger.info("[AUTO SERIES] METADATA START")

        info = None
        imdb_id = ""
        tmdb_id = ""
        if m_tmdb:
            logger.info("[AUTO SERIES] TMDB START")
            info = await asyncio.wait_for(get_tmdb_public_metadata(text), timeout=15)
            logger.info("[AUTO SERIES] TMDB DONE")
            if m_tmdb.group(1).lower() == "tv":
                tmdb_id = m_tmdb.group(2)
        elif m_imdb:
            imdb_id = m_imdb.group(1).lower()
            logger.info("[AUTO SERIES] IMDb START")
            info = await asyncio.wait_for(get_imdb_public_metadata(imdb_id), timeout=15)
            if not info or not info.get("title"):
                info = await asyncio.wait_for(get_poster(imdb_id, id=True), timeout=15)
            logger.info("[AUTO SERIES] IMDb DONE")
        else:
            info = await asyncio.wait_for(get_poster(text), timeout=15)

        if not info or not info.get("title"):
            raise ValueError("Could not extract series metadata from the provided URL or ID.")

        kind = str(info.get("kind", "")).lower()
        if (kind == "movie" or "movie" in kind) and not info.get("seasons"):
            clear_wizard_session(uid)
            s_data["state"] = "ERROR"
            temp.AUTO_SERIES.pop(uid, None)
            temp.AUTO_SERIES.pop(session_id, None)
            try:
                await loading_msg.edit_text(
                    "⚠️ <b>This title is a Movie.</b>\n\nPlease use Auto Movie Add instead.",
                    reply_markup=InlineKeyboardMarkup([[
                        InlineKeyboardButton("🎬 Auto Movie Add", callback_data="sw#start_auto_movie"),
                        InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")
                    ]]),
                    parse_mode=enums.ParseMode.HTML,
                )
            except Exception:
                pass
            return

        s_title = str(info["title"]).strip()
        s_year = str(info.get("year") or "").strip()
        raw_genres = info.get("genres") or "Drama"
        s_genre = ", ".join(str(g) for g in raw_genres) if isinstance(raw_genres, list) else str(raw_genres)
        s_rating = str(info.get("rating") or "").strip()
        s_poster = info.get("poster") or ""
        s_plot = info.get("plot") or ""
        if not imdb_id and info.get("imdb_id"):
            imdb_id = str(info["imdb_id"]).lower()
        if not tmdb_id and info.get("tmdb_id"):
            tmdb_id = str(info["tmdb_id"])

        total_seasons = int(info.get("seasons") or 1)
        if total_seasons < 1:
            total_seasons = 1

        # Progress 2: Fetching poster
        await _safe_edit_message(
            loading_msg,
            f"🖼 <b>Fetching poster...</b>\n\n📺 <b>{html.escape(s_title)}</b>" + (f" ({s_year})" if s_year else ""),
            parse_mode=enums.ParseMode.HTML,
            timeout=5
        )

        if not s_poster and imdb_id:
            try:
                p_info = await asyncio.wait_for(get_poster(imdb_id, id=True), timeout=10)
                if p_info and p_info.get("poster"):
                    s_poster = p_info["poster"]
            except Exception as pe:
                logger.warning(f"[AUTO SERIES POSTER FETCH ERROR] {pe}")

        # Progress 3: Searching series files
        await _safe_edit_message(
            loading_msg,
            f"📂 <b>Searching series files...</b>\n\n📺 <b>{html.escape(s_title)}</b>" + (f" ({s_year})" if s_year else ""),
            parse_mode=enums.ParseMode.HTML,
            timeout=5
        )

        from database.series_db import (
            get_series_by_name,
            create_series,
            add_series_file,
            series_col,
        )

        s_orig_lang = info.get("original_language")
        if not s_orig_lang:
            from utils import fetch_media_original_language
            s_orig_lang = await fetch_media_original_language(s_title, s_year, imdb_id=imdb_id, tmdb_id=tmdb_id)

        scan_res = await scan_sdatabase_for_series(chat_id, s_title, season=None, client=client, original_language=s_orig_lang)
        all_files = scan_res.get("all_matching_files") or scan_res.get("valid_new_files") or []

        s_data.update({
            "session_id": session_id,
            "user_id": uid,
            "chat_id": chat_id,
            "title": s_title,
            "year": s_year,
            "genre": s_genre,
            "rating": s_rating,
            "poster": s_poster,
            "posters": info.get("posters") or ([s_poster] if s_poster else []),
            "description": s_plot,
            "imdb_id": imdb_id,
            "tmdb_id": tmdb_id,
            "original_language": s_orig_lang,
            "total_seasons": total_seasons,
            "all_files": all_files,
            "metadata_complete": True,
        })
        temp.AUTO_SERIES[session_id] = s_data
        temp.AUTO_SERIES[uid] = s_data

        if not all_files:
            # 0 files found -> Option to save Coming Soon or Rescan
            s_data["state"] = "NO_FILES"
            set_wizard_session(uid, workflow="AUTO_SERIES", state="NO_FILES", data=s_data, chat_id=chat_id)
            no_files_text = (
                f"❌ <b>No matching series files found in database.</b>\n\n"
                f"📺 <b>{html.escape(s_title)}</b>" + (f" ({s_year})" if s_year else "") + "\n"
                f"⭐ <b>Rating:</b> {html.escape(s_rating)}/10 | 🎭 <b>Genre:</b> {html.escape(s_genre)}\n\n"
                "You can save this series as <b>Coming Soon</b> or add files via /sbatch /slink and rescan."
            )
            no_files_markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("⏳ Save as Coming Soon", callback_data=f"as_cs#{session_id}")],
                [InlineKeyboardButton("🔄 Rescan", callback_data=f"as_rescan#{session_id}")],
                [InlineKeyboardButton("📦 Batch Add Files", callback_data=f"as_batch:{session_id}")],
                [InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")]
            ])
            await _safe_edit_message(loading_msg, no_files_text, reply_markup=no_files_markup, parse_mode=enums.ParseMode.HTML, timeout=5)
            return

        # Progress 4: Sorting episodes
        await _safe_edit_message(
            loading_msg,
            f"📋 <b>Sorting episodes...</b>\n\n📺 <b>{html.escape(s_title)}</b>" + (f" ({s_year})" if s_year else ""),
            parse_mode=enums.ParseMode.HTML,
            timeout=5
        )

        # Strict numeric sorting: Season ASC -> Episode ASC -> Language -> Quality
        def _ep_sort_key(f):
            try:
                s = int(f.get("season") or 1)
            except Exception:
                s = 1
            ep_val = f.get("episode")
            try:
                e = int(ep_val) if (ep_val is not None and ep_val != -1) else 9999
            except Exception:
                e = 9999
            lang = str(f.get("language") or "")
            qual = str(f.get("quality") or "")
            return (s, e, lang, qual)

        all_files.sort(key=_ep_sort_key)

        # Detect missing episodes within each season
        missing_eps_by_season = {}
        season_groups = {}
        for f in all_files:
            s_num = int(f.get("season") or 1)
            ep_num = f.get("episode")
            if ep_num is not None and ep_num > 0:
                season_groups.setdefault(s_num, set()).add(int(ep_num))

        for s_num, ep_set in sorted(season_groups.items()):
            if ep_set:
                min_ep = min(ep_set)
                max_ep = max(ep_set)
                start_ep = 1 if min_ep == 1 else min_ep
                expected = set(range(start_ep, max_ep + 1))
                missing = sorted(list(expected - ep_set))
                if missing:
                    missing_eps_by_season[s_num] = missing

        missing_warning = ""
        if missing_eps_by_season:
            missing_items = []
            for s_num, m_list in missing_eps_by_season.items():
                for m_ep in m_list:
                    missing_items.append(f"S{s_num:02d}E{m_ep:02d}")
            missing_warning = f"\n⚠️ <b>Missing episodes:</b> {', '.join(missing_items[:10])}"
            if len(missing_items) > 10:
                missing_warning += f" and {len(missing_items) - 10} more"

        # Progress 5: Saving series filter
        await _safe_edit_message(
            loading_msg,
            f"💾 <b>Saving series filter...</b>\n\n📺 <b>{html.escape(s_title)}</b>" + (f" ({s_year})" if s_year else ""),
            parse_mode=enums.ParseMode.HTML,
            timeout=5
        )

        detected_seasons = sorted(list({int(f["season"]) for f in all_files if f.get("season") is not None}))
        if not detected_seasons:
            detected_seasons = [1]
        detected_langs = sorted(list({str(f["language"]) for f in all_files if f.get("language")}))
        if not detected_langs:
            detected_langs = [s_orig_lang] if s_orig_lang else ["English"]
        detected_quals = sorted(list({str(f["quality"]) for f in all_files if f.get("quality")}))
        if not detected_quals:
            detected_quals = ["720p", "1080p"]

        series_id = await create_series({
            "name": s_title,
            "year": s_year or "N/A",
            "genre": s_genre or "Drama",
            "rating": s_rating,
            "poster": s_poster,
            "posters": s_data.get("posters") or ([s_poster] if s_poster else []),
            "description": s_plot,
            "languages": detected_langs,
            "seasons": detected_seasons,
            "qualities": detected_quals,
            "imdb_id": imdb_id,
            "tmdb_id": tmdb_id,
            "original_language": s_orig_lang or "",
            "created_by": uid,
            "status": "active",
            "coming_soon": False
        })

        # Insert files in strict sorted order
        inserted_count = 0
        for f in all_files:
            try:
                ok, _ = await add_series_file({
                    "series_id": str(series_id),
                    "language": f.get("language") or s_orig_lang or "English",
                    "season": int(f.get("season", 1)),
                    "episode": int(f.get("episode", -1)) if f.get("episode") is not None else -1,
                    "quality": f.get("quality", "720p"),
                    "chat_id": f.get("chat_id") or chat_id,
                    "file_id": f.get("file_id"),
                    "file_name": f.get("file_name"),
                    "file_size": f.get("file_size", 0)
                })
                if ok:
                    inserted_count += 1
            except Exception as fe:
                logger.error(f"[AUTO SERIES FILE ADD ERROR] {fe}")

        try:
            from database.series_db import schedule_delayed_filter_announcement
            await schedule_delayed_filter_announcement(filter_type="series", filter_id=str(series_id), delay=5)
        except Exception as ae:
            logger.warning(f"[AUTO SERIES ANNOUNCEMENT ERROR] {ae}")

        clear_wizard_session(uid)
        s_data["series_id"] = str(series_id)
        temp.AUTO_SERIES[session_id] = s_data
        temp.AUTO_SERIES.pop(uid, None)

        # Progress 6: Final Success Message
        success_text = (
            f"✅ <b>Series Added Successfully!</b>\n\n"
            f"📺 <b>{html.escape(s_title)}</b>" + (f" ({s_year})" if s_year else "") + "\n"
            f"⭐ <b>Rating:</b> {html.escape(s_rating)}/10 | 🎭 <b>Genre:</b> {html.escape(s_genre)}\n"
            f"📅 <b>Seasons:</b> {', '.join(f'Season {s}' for s in detected_seasons)}\n"
            f"🌐 <b>Languages:</b> {', '.join(detected_langs)}\n"
            f"⚡ <b>Qualities:</b> {', '.join(detected_quals)}\n"
            f"📁 <b>Total Files Linked:</b> {len(all_files)}\n"
            f"{missing_warning}\n\n"
            f"<i>Series Filter ID: <code>{series_id}</code></i>"
        )
        markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("🔎 Search Series", callback_data=f"as_search:{series_id}"),
                InlineKeyboardButton("🏠 Close", callback_data="as_close")
            ],
            [
                InlineKeyboardButton("📦 Batch Add Files", callback_data=f"as_batch:{session_id}")
            ]
        ])
        await _safe_edit_message(loading_msg, success_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML, timeout=5)

    except asyncio.TimeoutError:
        logger.error(f"[AUTO SERIES] TIMEOUT query={text}")
        clear_wizard_session(uid)
        temp.AUTO_SERIES.pop(uid, None)
        err_text = "❌ <b>Series metadata request timed out.</b>"
        retry_markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("🔄 Retry", callback_data="sw#start_auto"),
                InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")
            ]
        ])
        try:
            await loading_msg.edit_text(err_text, reply_markup=retry_markup, parse_mode=enums.ParseMode.HTML)
        except Exception:
            try:
                await client.send_message(chat_id, err_text, reply_markup=retry_markup, parse_mode=enums.ParseMode.HTML)
            except Exception:
                pass
    except asyncio.CancelledError:
        logger.info(f"[AUTO SERIES] CANCELLED query={text}")
        clear_wizard_session(uid)
        temp.AUTO_SERIES.pop(uid, None)
        try:
            await loading_msg.edit_text("❌ <b>Auto Series Add cancelled.</b>", parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
    except Exception as e:
        logger.exception(f"[AUTO SERIES] ERROR query={text}: {e}")
        clear_wizard_session(uid)
        temp.AUTO_SERIES.pop(uid, None)
        err_text = f"❌ <b>Failed to fetch series metadata.</b>\n\n<i>{str(e)[:100]}</i>"
        retry_markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("🔄 Retry", callback_data="sw#start_auto"),
                InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")
            ]
        ])
        try:
            await loading_msg.edit_text(err_text, reply_markup=retry_markup, parse_mode=enums.ParseMode.HTML)
        except Exception:
            try:
                await client.send_message(chat_id, err_text, reply_markup=retry_markup, parse_mode=enums.ParseMode.HTML)
            except Exception:
                pass
    finally:
        AUTO_SERIES_METADATA_TASKS.pop(session_id, None)


@Client.on_callback_query(filters.regex(r"^(as_search:|as_search#)"), group=-15)
async def as_search_callback(client: Client, query: CallbackQuery):
    delimiter = ":" if ":" in query.data else "#"
    series_id = query.data.split(delimiter)[1]
    from database.series_db import get_series
    series_doc = await get_series(series_id)
    if not series_doc:
        return await query.answer("❌ Series filter not found.", show_alert=True)
    await render_series_direct(client, query.message, series_doc, reply_msg=query.message, user_id=query.from_user.id)


@Client.on_callback_query(filters.regex(r"^as_close$"), group=-15)
async def as_close_callback(client: Client, query: CallbackQuery):
    try:
        await query.message.delete()
    except Exception:
        pass


@Client.on_callback_query(filters.regex(r"^(as_rescan:|as_rescan#)"), group=-15)
async def as_rescan_callback(client: Client, query: CallbackQuery):
    delimiter = ":" if ":" in query.data else "#"
    session_id = query.data.split(delimiter)[1]
    s_data = temp.AUTO_SERIES.get(session_id) or temp.AUTO_SERIES.get(query.from_user.id)
    if not s_data:
        return await query.answer("Session expired. Please restart /series.", show_alert=True)
    
    query_text = s_data.get("query") or s_data.get("title") or ""
    uid = query.from_user.id
    chat_id = query.message.chat.id
    
    await query.answer("🔄 Rescanning series files...")
    task = asyncio.create_task(
        fetch_auto_series_metadata(
            client,
            chat_id,
            query.message,
            session_id,
            query_text,
            uid
        )
    )
    AUTO_SERIES_METADATA_TASKS[session_id] = task


@Client.on_callback_query(filters.regex(r"^(as_batch:|asb_cancel:)"), group=-15)
async def as_batch_callback(client: Client, query: CallbackQuery):
    uid = query.from_user.id
    if not _is_admin(uid):
        return await query.answer("❌ Not authorized", show_alert=True)
    data = query.data
    if data.startswith("asb_cancel:"):
        clear_wizard_session(uid)
        temp.AUTO_SERIES_BATCH.pop(uid, None)
        return await query.message.edit_text("❌ <b>Series Batch Add Files cancelled.</b>", parse_mode=enums.ParseMode.HTML)

    session_id = data.split(":")[1]
    s_data = temp.AUTO_SERIES.get(session_id) or temp.AUTO_SERIES.get(uid) or {}
    if not s_data:
        return await query.answer("⚠️ Session expired. Please restart /series.", show_alert=True)

    series_id = s_data.get("series_id")
    bdata = {
        "series_id": str(series_id) if series_id else None,
        "title": s_data.get("title", "Series"),
        "year": s_data.get("year", "N/A"),
        "poster": s_data.get("poster", ""),
        "posters": s_data.get("posters", []),
        "rating": s_data.get("rating", ""),
        "genre": s_data.get("genre", "Drama"),
        "description": s_data.get("description", ""),
        "imdb_id": s_data.get("imdb_id", ""),
        "tmdb_id": s_data.get("tmdb_id", ""),
        "original_language": s_data.get("original_language", ""),
        "user_id": uid,
        "session_id": session_id,
        "mode": "auto",
        "state": AUTO_SERIES_BATCH_WAIT,
        "files_added": 0,
        "duplicates": 0
    }
    temp.AUTO_SERIES_BATCH[uid] = bdata
    set_wizard_session(uid, workflow="SUPER_SERIES_BATCH", state=AUTO_SERIES_BATCH_WAIT, data=bdata, chat_id=query.message.chat.id)

    try:
        await query.answer()
    except Exception:
        pass

    prompt_files = (
        f"📦 <b>Batch Add Series Files (Auto-Detect)</b>\n\n"
        f"📺 <b>Series:</b> <code>{html.escape(str(bdata.get('title', 'Series')))}</code> ({html.escape(str(bdata.get('year', '')) )})\n\n"
        f"✨ <b>Language, Season, Episode &amp; Quality</b> will be automatically detected from every file (even if the filename spelling differs).\n\n"
        f"👉 <b>How to map/add files:</b>\n"
        f"1. Send: <code>/sbatch &lt;first_link&gt; &lt;last_link&gt;</code>\n"
        f"2. Or paste the first &amp; last database channel links directly\n"
        f"3. Or send: <code>/slink &lt;message_link&gt;</code>\n"
        f"4. Or forward episode files here"
    )
    return await query.message.edit_text(
        prompt_files,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=f"asb_cancel:{session_id}")]]),
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_callback_query(filters.regex(r"^(as_cs#|as_cs:)"), group=-15)
async def as_cs_callback(client: Client, query: CallbackQuery):
    delimiter = ":" if ":" in query.data else "#"
    session_id = query.data.split(delimiter)[1]
    s_data = temp.AUTO_SERIES.get(session_id) or temp.AUTO_SERIES.get(query.from_user.id)
    if not s_data:
        return await query.answer("Session expired.", show_alert=True)

    uid = query.from_user.id
    s_title = s_data.get("title", "Series")
    s_year = s_data.get("year", "N/A")
    series_id = s_data.get("series_id")

    from database.series_db import get_series_by_name, create_series, series_col
    from bson import ObjectId

    if series_id:
        await series_col.update_one(
            {"_id": ObjectId(series_id)},
            {
                "$set": {
                    "status": "coming_soon",
                    "coming_soon": True,
                    "updated_at": datetime.utcnow()
                }
            }
        )
    else:
        existing = await get_series_by_name(_normalize(s_title))
        if existing:
            series_id = str(existing["_id"])
            await series_col.update_one(
                {"_id": ObjectId(series_id)},
                {
                    "$set": {
                        "name": s_title,
                        "year": s_year if s_year != "N/A" else existing.get("year", "N/A"),
                        "poster": s_data.get("poster") or existing.get("poster", ""),
                        "rating": s_data.get("rating") or existing.get("rating", ""),
                        "genre": s_data.get("genre") or existing.get("genre", "Drama"),
                        "description": s_data.get("description") or existing.get("description", ""),
                        "imdb_id": s_data.get("imdb_id") or existing.get("imdb_id", ""),
                        "tmdb_id": s_data.get("tmdb_id") or existing.get("tmdb_id", ""),
                        "status": "coming_soon",
                        "coming_soon": True,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
        else:
            series_id = await create_series({
                "name": s_title,
                "year": s_year,
                "genre": s_data.get("genre", "Drama"),
                "rating": s_data.get("rating", ""),
                "poster": s_data.get("poster", ""),
                "description": s_data.get("description", ""),
                "imdb_id": s_data.get("imdb_id", ""),
                "tmdb_id": s_data.get("tmdb_id", ""),
                "languages": [],
                "seasons": s_data.get("total_seasons") and list(range(1, int(s_data["total_seasons"]) + 1)) or [1],
                "qualities": [],
                "created_by": uid,
                "status": "coming_soon",
                "coming_soon": True
            })

    logger.info(f"[AUTO SERIES COMING SOON FILTER CREATE] series_id={series_id} name={s_title}")

    clear_wizard_session(uid)
    temp.AUTO_SERIES.pop(session_id, None)
    temp.AUTO_SERIES.pop(uid, None)

    card_text = (
        f"⏳ <b>Coming Soon Series Filter Saved!</b>\n\n"
        f"📺 <b>{html.escape(str(s_title))}</b> ({s_year})\n\n"
        f"<i>This series filter is saved as <b>Coming Soon</b>. It will show metadata & poster with 'Coming soon!' button, and will automatically activate once files are added.</i>\n\n"
        f"<i>Series Filter ID: <code>{series_id}</code></i>"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("📁 Add Files / Resync", callback_data=f"sw#sfiles:{series_id}")],
        [InlineKeyboardButton("« Back to Menu", callback_data="sw#menu")]
    ])
    return await query.message.edit_text(card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


async def _auto_movie_metadata_watchdog(client, chat_id, loading_msg, session_id):
    try:
        await asyncio.sleep(25)
        data = getattr(temp, "AUTO_MOVIE", {}).get(session_id)
        if not data:
            return
        if data.get("metadata_complete"):
            return
        try:
            await loading_msg.edit_text(
                "?? <b>Movie metadata is taking too long.</b>\n\n"
                "IMDb/TMDB did not respond in time.",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("?? Retry", callback_data="sw#auto_movie"),
                        InlineKeyboardButton("? Cancel", callback_data="sw#auto_cancel")
                    ]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
        except Exception:
            pass
    except asyncio.CancelledError:
        return
    except Exception as e:
        logger.warning(f"[AUTO MOVIE WATCHDOG ERROR] {e}")
AUTO_MOVIE_CANCEL_EVENTS = {}

async def run_auto_movie_scan(client, chat_id, target_msg, session_id, movie_data, is_callback=False, callback_query=None):
    """
    Unified execution helper for Auto Movie scan:
    - Session scan locking to prevent duplicate concurrent scans
    - Cancellation support via asyncio.Task and asyncio.Event
    - Guaranteed UI state transitions (WAIT_IMDB -> SCANNING -> RESULT or ERROR or CANCELLED)
    - Always releases lock in finally block
    """
    uid = movie_data.get("user_id")

    # 1. Lock check - use ONLY lock dictionary
    if session_id in AUTO_MOVIE_SCAN_LOCKS:
        logger.info(f"[AUTO MOVIE SCAN] Lock busy / already running for session={session_id}")
        if callback_query:
            return await callback_query.answer("Scan is already in progress...", show_alert=True)
        return

    AUTO_MOVIE_SCAN_LOCKS[session_id] = time.time()
    logger.info(f"[AUTO MOVIE SCAN] LOCK ACQUIRED session={session_id}")

    cancel_event = asyncio.Event()
    AUTO_MOVIE_CANCEL_EVENTS[session_id] = cancel_event
    curr_task = asyncio.current_task()
    AUTO_MOVIE_SCAN_TASKS[session_id] = curr_task

    movie_data["state"] = "SCANNING"
    temp.AUTO_MOVIE[session_id] = movie_data
    if uid:
        temp.AUTO_MOVIE[uid] = movie_data
        _log_wizard_step(uid, "AUTO_MOVIE", "WAIT_IMDB", "SCANNING")
        set_wizard_session(uid, workflow="AUTO_MOVIE", state="SCANNING", data=movie_data, chat_id=chat_id)

    rating_str = f"\n⭐ {movie_data['rating']}/10" if movie_data.get('rating') else ""
    genre_str = f"\n🎭 {movie_data['genre']}" if movie_data.get('genre') and movie_data['genre'] != "N/A" else ""

    loading_text = (
        f"🎬 <b>Movie Found</b>\n\n"
        f"<b>{movie_data['title']}</b> ({movie_data['year']})"
        f"{rating_str}"
        f"{genre_str}\n\n"
        f"🔍 <b>Scanning database for matching files...</b>"
    )

    try:
        await _safe_edit_message(target_msg, loading_text, parse_mode=enums.ParseMode.HTML, timeout=5)

        if cancel_event.is_set():
            raise asyncio.CancelledError()

        logger.info(
            f"[AUTO MOVIE SCAN] DB SCAN START title={movie_data.get('title')} year={movie_data.get('year')} imdb={movie_data.get('imdb_id')} tmdb={movie_data.get('tmdb_id')}"
        )

        try:
            res = await asyncio.wait_for(
                scan_sdatabase_for_movie(
                    chat_id,
                    movie_data["title"],
                    movie_data["year"],
                    client=client,
                    imdb_id=movie_data.get("imdb_id"),
                    tmdb_id=movie_data.get("tmdb_id"),
                    original_language=movie_data.get("original_language"),
                ),
                timeout=20
            )
        except asyncio.CancelledError:
            logger.info(f"[AUTO MOVIE SCAN] CANCELLED session={session_id}")
            movie_data["state"] = "CANCELLED"
            temp.AUTO_MOVIE[session_id] = movie_data
            if uid:
                temp.AUTO_MOVIE[uid] = movie_data
            await _safe_edit_message(target_msg, "❌ <b>Auto Movie Add cancelled.</b>", parse_mode=enums.ParseMode.HTML, timeout=5)
            return
        except asyncio.TimeoutError:
            logger.error(f"[AUTO MOVIE SCAN] TIMEOUT title={movie_data.get('title')} year={movie_data.get('year')}")
            movie_data["state"] = "ERROR"
            temp.AUTO_MOVIE[session_id] = movie_data
            if uid:
                temp.AUTO_MOVIE[uid] = movie_data
            timeout_txt = (
                "⚠️ <b>Movie file scan timed out.</b>\n\n"
                f"🎬 <b>{movie_data['title']} ({movie_data['year']})</b>\n\n"
                "The database scan took too long. Please try Rescan."
            )
            timeout_markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Rescan", callback_data=f"am_rescan:{session_id}")],
                [InlineKeyboardButton("📦 Batch Add Files", callback_data=f"am_batch:{session_id}")],
                [InlineKeyboardButton("❌ Cancel", callback_data=f"am_cancel:{session_id}")]
            ])
            edit_ok = await _safe_edit_message(target_msg, timeout_txt, reply_markup=timeout_markup, parse_mode=enums.ParseMode.HTML, timeout=5)
            if not edit_ok:
                try:
                    await client.send_message(chat_id=chat_id, text=timeout_txt, reply_markup=timeout_markup, parse_mode=enums.ParseMode.HTML)
                except Exception:
                    pass
            if callback_query:
                return await callback_query.answer("Scan timed out.", show_alert=True)
            return

        except Exception as e:
            logger.exception(f"[AUTO MOVIE SCAN] ERROR title={movie_data.get('title')} year={movie_data.get('year')} error={e}")
            movie_data["state"] = "ERROR"
            temp.AUTO_MOVIE[session_id] = movie_data
            if uid:
                temp.AUTO_MOVIE[uid] = movie_data
            err_txt = (
                "❌ <b>Database scan failed.</b>\n\n"
                f"🎬 <b>{movie_data['title']} ({movie_data['year']})</b>\n\n"
                f"<i>Error: {str(e)[:100]}</i>"
            )
            err_markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Rescan", callback_data=f"am_rescan:{session_id}")],
                [InlineKeyboardButton("📦 Batch Add Files", callback_data=f"am_batch:{session_id}")],
                [InlineKeyboardButton("❌ Cancel", callback_data=f"am_cancel:{session_id}")]
            ])
            edit_ok = await _safe_edit_message(target_msg, err_txt, reply_markup=err_markup, parse_mode=enums.ParseMode.HTML, timeout=5)
            if not edit_ok:
                try:
                    await client.send_message(chat_id=chat_id, text=err_txt, reply_markup=err_markup, parse_mode=enums.ParseMode.HTML)
                except Exception:
                    pass
            if callback_query:
                return await callback_query.answer("Database scan error.", show_alert=True)
            return

        if cancel_event.is_set():
            logger.info(f"[AUTO MOVIE SCAN] CANCELLED session={session_id}")
            movie_data["state"] = "CANCELLED"
            temp.AUTO_MOVIE[session_id] = movie_data
            if uid:
                temp.AUTO_MOVIE[uid] = movie_data
            await _safe_edit_message(target_msg, "❌ <b>Auto Movie Add cancelled.</b>", parse_mode=enums.ParseMode.HTML, timeout=5)
            return

        # Scan success
        logger.info(
            f"[AUTO MOVIE SCAN] DB SCAN COMPLETE matched={res.get('total_matched', 0)}"
        )
        logger.info(f"[AUTO MOVIE] MATCH RESULT matched={res.get('total_matched', 0)}")
        movie_data["scan"] = res
        movie_data["grouped"] = _group_auto_movie_files(res, orig_lang=movie_data.get("original_language"))
        movie_data["state"] = "RESULT"
        temp.AUTO_MOVIE[session_id] = movie_data
        if uid:
            temp.AUTO_MOVIE[uid] = movie_data
            _log_wizard_step(uid, "AUTO_MOVIE", "SCANNING", "RESULT")

        text_res = _build_auto_movie_lang_text(movie_data)
        markup = _build_auto_movie_lang_keyboard(session_id, movie_data)
        result_ok = await _safe_edit_message(target_msg, text_res, reply_markup=markup, parse_mode=enums.ParseMode.HTML, timeout=5)
        if not result_ok:
            logger.warning("[AUTO MOVIE] RESULT UI EDIT FAILED — sending fallback message")
            try:
                await asyncio.wait_for(
                    client.send_message(chat_id=chat_id, text=text_res, reply_markup=markup, parse_mode=enums.ParseMode.HTML),
                    timeout=5
                )
            except Exception as fe:
                logger.error(f"[AUTO MOVIE] FALLBACK RESULT SEND FAILED: {fe}")

        if callback_query:
            return await callback_query.answer(f"Scan complete: {res['total_matched']} files matched.")

    finally:
        AUTO_MOVIE_SCAN_LOCKS.pop(session_id, None)
        AUTO_MOVIE_SCAN_TASKS.pop(session_id, None)
        AUTO_MOVIE_CANCEL_EVENTS.pop(session_id, None)
        logger.info(f"[AUTO MOVIE SCAN] LOCK RELEASED session={session_id}")


def _parse_tg_link(link: str) -> tuple[int | str | None, int | None]:
    """
    Parse a Telegram message link.
    Supports:
      https://t.me/channelname/12345
      https://t.me/c/1234567890/12345
    Returns (chat_identifier, message_id).
    chat_identifier is either '@username' or '-100<chat_id>'.
    """
    link = link.strip()
    regex = re.compile(r"(https://)?(t\.me/|telegram\.me/|telegram\.dog/)(c/)?(\d+|[a-zA-Z_0-9]+)/(\d+)$")
    match = regex.match(link)
    if match:
        chat_id = match.group(4)
        msg_id = int(match.group(5))
        if chat_id.isnumeric():
            chat_id = int("-100" + chat_id)
        else:
            chat_id = "@" + chat_id
        return chat_id, msg_id
    return None, None





def _series_short_id(series_id: str) -> str:
    """Use last 8 chars of ObjectId to keep callback data short."""
    return series_id[-8:]





def _extract_episode_number(text: str) -> int | None:
    if not text:
        return None
    
    # Exclude resolution indicators to avoid matching 1080/720/480/360 as episode numbers
    clean_text = re.sub(r'\b(2160|1080|720|480|360|4k|8k)p?\b', '', text, flags=re.IGNORECASE)
    
    # Common patterns: S01E01, S1E1, E01, Episode 1, EP 01, [01], etc.
    patterns = [
        r"S\d{1,2}[\s\.\-_]?E(\d{1,4})\b",           # S01E06, S1 E6, S01-E06, S01.E06
        r"\bE[P]?[\s\.\-_]?(\d{1,4})\b",              # E06, EP06, EP 06, E-06, E.06
        r"\bEpisode[\s\.\-_]?(\d{1,4})\b",           # Episode 06, Episode-06
        r"\[(\d{1,4})\]",                             # [06], [12]
        r"\b(\d{1,4})\s*(?:st|nd|rd|th)?\s*episode\b",# 6th episode, 6 episode
        r"\b(?:ep|episode)\.?\s*(\d{1,4})\b",         # ep.06, ep 6
    ]
    for p in patterns:
        match = re.search(p, clean_text, re.IGNORECASE)
        if match:
            try:
                ep_val = int(match.group(1))
                if ep_val > 0:
                    return ep_val
            except Exception:
                continue
    return None


def _extract_season_number(text: str) -> int | None:
    if not text:
        return None
    clean_text = re.sub(r'\b(2160|1080|720|480|360|4k|8k)p?\b', '', text, flags=re.IGNORECASE)
    patterns = [
        r"\bS(\d{1,2})[\s\.\-_]?E\d{1,4}\b",          # S01E06, S1 E6, S01-E06, S01.E06
        r"\b(?:Season|S)[\s\.\-_]?(\d{1,2})\b",        # Season 1, Season-01, S01, S1
        r"\b(\d{1,2})\s*(?:st|nd|rd|th)?\s*season\b", # 1st season, 1 season
    ]
    for p in patterns:
        match = re.search(p, clean_text, re.IGNORECASE)
        if match:
            try:
                s_val = int(match.group(1))
                if s_val > 0:
                    return s_val
            except Exception:
                continue
    return None


# Reverse lookup: short_id → full_id (populated at runtime)
_SERIES_ID_MAP: dict[str, str] = {}





async def _get_full_id(short_id: str) -> str | None:
    """Resolve a short_id back to full ObjectId string."""
    if len(short_id) == 24:
        return short_id
    if short_id in _SERIES_ID_MAP:
        return _SERIES_ID_MAP[short_id]
    # Fallback: search DB for series whose _id ends in short_id
    from database.series_db import series_col
    cursor = series_col.find({"status": "active"})
    async for doc in cursor:
        full = str(doc["_id"])
        _SERIES_ID_MAP[full[-8:]] = full
    return _SERIES_ID_MAP.get(short_id)





def _register_short_id(full_id: str):
    _SERIES_ID_MAP[full_id[-8:]] = full_id


async def _normalize_series_id(value) -> str:
    if value is None:
        return ""
    val_str = str(value).strip()
    if len(val_str) == 24:
        return val_str
    full = await _get_full_id(val_str)
    return full if full else val_str


async def _match_series_id(f_sid, target_full_id) -> bool:
    if not f_sid or not target_full_id:
        return False
    str_f = str(f_sid).strip()
    str_t = str(target_full_id).strip()
    if str_f == str_t:
        return True
    norm_f = await _normalize_series_id(str_f)
    norm_t = await _normalize_series_id(str_t)
    if norm_f and norm_t and norm_f == norm_t:
        return True
    if len(str_t) == 24 and str_f == str_t[-8:]:
        return True
    if len(str_f) == 24 and str_t == str_f[-8:]:
        return True
    return False





# ─── Custom Font Mapping for Series Filter ───────────────────────────────────
MONOSPACE_MAP = {
    # Lowercase
    'a': '𝚊', 'b': '𝚋', 'c': '𝚌', 'd': '𝚍', 'e': '𝚎', 'f': '𝚏', 'g': '𝚐',
    'h': '𝚑', 'i': '𝚒', 'j': '𝚓', 'k': '𝚔', 'l': '𝚕', 'm': '𝚖', 'n': '𝚗',
    'o': '𝚘', 'p': '𝚙', 'q': '𝚚', 'r': '𝚛', 's': '𝚜', 't': '𝚝', 'u': '𝚞',
    'v': '𝚟', 'w': '𝚠', 'x': '𝚡', 'y': '𝚢', 'z': '𝚣',
    # Uppercase
    'A': '𝙰', 'B': '𝙱', 'C': '𝙲', 'D': '𝙳', 'E': '𝙴', 'F': '𝙵', 'G': '𝙶',
    'H': '𝙷', 'I': '𝙸', 'J': '𝙹', 'K': '𝙺', 'L': '𝙻', 'M': '𝙼', 'N': '𝙽',
    'O': '𝙾', 'P': '𝙿', 'Q': '𝚀', 'R': '𝚁', 'S': '𝚂', 'T': '𝚃', 'U': '𝚄',
    'V': '𝚅', 'W': '𝚆', 'X': '𝚇', 'Y': '𝚈', 'Z': '𝚉'
}

def to_series_font(text: str) -> str:
    """
    Converts alphabetical characters to Mathematical Monospace font for Series Filter.
    Preserves HTML tags, entity references, numbers, emojis, and punctuation untouched.
    """
    if not text:
        return text

    # Split by HTML tags e.g. <...>, or HTML entities e.g. &...;
    tokens = re.split(r"(<[^>]+>|&[a-zA-Z0-9#]+;)", str(text))
    result = []
    for token in tokens:
        if token.startswith("<") and token.endswith(">"):
            result.append(token)
        elif token.startswith("&") and token.endswith(";"):
            result.append(token)
        else:
            converted = "".join(MONOSPACE_MAP.get(c, c) for c in token)
            result.append(converted)
    return "".join(result)


def _series_card(series: dict, remaining_seconds: str = None) -> str:
    """Build a formatted text card for a series with custom Series font."""
    name  = series.get("name", "?")
    year  = series.get("year", "N/A")
    genre = series.get("genre", "N/A")
    rating = series.get("rating", "")
    desc  = series.get("description", "")
    
    card = f"📺 <b>{to_series_font(name)}</b>\n\n"
    sec_name = series.get("second_name")
    if sec_name:
        card += f"🏷 <b>{to_series_font('Second Name')}:</b> {sec_name}\n"
    if year and year != "N/A":
        card += f"📅 <b>{to_series_font('Year')}:</b> {year}\n"
    if genre and genre != "N/A":
        card += f"🎭 <b>{to_series_font('Genre')}:</b> {to_series_font(genre)}\n"
    if rating:
        card += f"⭐ <b>{to_series_font('Rating')}:</b> {rating}\n"
    if desc:
        card += f"\n📁 {to_series_font(desc[:300])}"
    if remaining_seconds:
        card += f"\n\n⚡ <b>{to_series_font('Result Shown in')}:</b> {remaining_seconds} <i>{to_series_font('seconds')}</i>"
    return card


def _lang_keyboard(
    selected: list[str],
    available_langs: list[str] = None,
    show_custom: bool = False,
    custom_langs: list[str] = None,
) -> InlineKeyboardMarkup:
    if available_langs is not None:
        options = available_langs
        can_custom = False
    else:
        options = list(LANG_OPTIONS)
        if custom_langs:
            for cl in custom_langs:
                if cl not in options:
                    options.append(cl)
        for sl in selected:
            if sl not in options:
                options.append(sl)
        can_custom = show_custom

    rows = []
    for i in range(0, len(options), 3):
        row = []
        for lang in options[i:i+3]:
            tick = "🟢 " if lang in selected else ""
            row.append(InlineKeyboardButton(f"{tick}{lang}", callback_data=f"sw#lang#{lang}"))
        rows.append(row)

    if can_custom:
        rows.append([InlineKeyboardButton("➕ Custom Language", callback_data="sw#custom_lang")])

    rows.append([
        InlineKeyboardButton("🟢 Submit", callback_data="sw#lang#submit"),
        InlineKeyboardButton("⬅️ Back", callback_data="sw#lang#back"),
        InlineKeyboardButton("🔴 Cancel", callback_data="sw#cancel"),
    ])
    return InlineKeyboardMarkup(rows)


def _season_keyboard(
    max_seasons: int,
    selected: list[int],
    show_skip: bool = False,
    available_seasons: list[int] = None,
) -> InlineKeyboardMarkup:
    rows = []
    if available_seasons is not None:
        for i in range(0, len(available_seasons), 3):
            row = []
            for s in available_seasons[i:i+3]:
                tick = "🟢 " if s in selected else ""
                label = f"S{s}" if s > 0 else "Direct Episodes"
                row.append(InlineKeyboardButton(f"{tick}{label}", callback_data=f"sw#season#{s}"))
            rows.append(row)
        control_row = [InlineKeyboardButton("🟢 Submit", callback_data="sw#season#submit")]
        rows.append(control_row)
    else:
        for i in range(1, max_seasons + 1, 3):
            row = []
            for s in range(i, min(i + 3, max_seasons + 1)):
                tick = "🟢 " if s in selected else ""
                row.append(InlineKeyboardButton(f"{tick}S{s}", callback_data=f"sw#season#{s}"))
            rows.append(row)
        
        control_row = [InlineKeyboardButton("🟢 Submit", callback_data="sw#season#submit")]
        if show_skip:
            control_row.append(InlineKeyboardButton("⏭️ Skip Season", callback_data="sw#season#skip"))
        rows.append(control_row)
    
    rows.append([
        InlineKeyboardButton("⬅️ Back", callback_data="sw#season#back"),
        InlineKeyboardButton("🔴 Cancel", callback_data="sw#cancel"),
    ])
    return InlineKeyboardMarkup(rows)


def _quality_keyboard(
    selected: list[str],
    already_saved: list[str] = None,
    available_qualities: list[str] = None,
    show_custom: bool = False,
    custom_quals: list[str] = None,
) -> InlineKeyboardMarkup:
    """
    selected            — qualities chosen for the CURRENT batch (shown with 🟢)
    already_saved       — qualities already committed to the series (shown with ✅)
    available_qualities — if in edit mode, show only qualities that exist in DB for this Lang+Season
    show_custom         — show [➕ Custom Quality] during first-time Series creation
    """
    already_saved = already_saved or []
    if available_qualities is not None:
        options = available_qualities
        can_custom = False
    else:
        options = list(QUALITY_OPTIONS)
        if custom_quals:
            for cq in custom_quals:
                if cq not in options:
                    options.append(cq)
        for sq in selected:
            if sq not in options:
                options.append(sq)
        can_custom = show_custom

    rows = []
    for i in range(0, len(options), 3):
        row = []
        for q in options[i:i+3]:
            if q in selected:
                tick = "🟢 "
                cb = f"sw#quality#{q}"
            elif available_qualities is None and q in already_saved:
                tick = "✅ "
                cb = f"sw#quality_used#{q}"
            else:
                tick = ""
                cb = f"sw#quality#{q}"
            row.append(InlineKeyboardButton(
                f"{tick}{q}",
                callback_data=cb
            ))
        rows.append(row)

    if can_custom:
        rows.append([InlineKeyboardButton("➕ Custom Quality", callback_data="sw#custom_qual")])

    rows.append([
        InlineKeyboardButton("🟢 Submit", callback_data="sw#quality#submit"),
        InlineKeyboardButton("⬅️ Back", callback_data="sw#quality#back"),
        InlineKeyboardButton("🔴 Cancel", callback_data="sw#cancel"),
    ])
    return InlineKeyboardMarkup(rows)


async def _get_used_qualities(wiz: dict) -> list[str]:
    series_id = wiz.get("series_id")
    if not series_id:
        return []
    langs = wiz.get("batch_langs") or wiz.get("languages") or []
    seasons = wiz.get("batch_seasons") or wiz.get("seasons") or [0]
    used = set()
    for lang in langs:
        for season in seasons:
            quals = await list_season_qualities(series_id, lang, season)
            used.update(quals)
    return list(used)


async def _get_edit_available_langs(wiz: dict) -> list[str] | None:
    if wiz.get("mode") == "edit" and wiz.get("series_id") and wiz.get("add_mode") == "episode":
        db_langs = await list_series_languages(wiz["series_id"])
        if db_langs:
            return [l for l in LANG_OPTIONS if l in db_langs] + [l for l in db_langs if l not in LANG_OPTIONS]
        return []
    return None


async def _get_edit_available_seasons(wiz: dict) -> list[int] | None:
    if wiz.get("mode") == "edit" and wiz.get("series_id") and wiz.get("add_mode") == "episode":
        langs = wiz.get("batch_langs") or []
        if langs:
            lang = langs[0]
            db_seasons = await list_series_seasons(wiz["series_id"], lang)
            return sorted(db_seasons)
        return []
    return None


async def _get_edit_available_qualities(wiz: dict) -> list[str] | None:
    if wiz.get("mode") == "edit" and wiz.get("series_id") and wiz.get("add_mode") == "episode":
        langs = wiz.get("batch_langs") or []
        seasons = wiz.get("batch_seasons") or []
        if langs and seasons:
            lang = langs[0]
            season = seasons[0]
            db_quals = await list_season_qualities(wiz["series_id"], lang, season)
            return [q for q in QUALITY_OPTIONS if q in db_quals] + [q for q in db_quals if q not in QUALITY_OPTIONS]
        return []
    return None


def _should_show_skip_season(wiz: dict) -> bool:
    """
    Check whether to display [⏭️ Skip Season] button.
    If the previous successful Add Files operation for ALL selected languages was 'explicit', hide Skip Season.
    If 'skipped' or no previous operation for the language, show Skip Season.
    """
    batch_langs = wiz.get("batch_langs") or []
    if not batch_langs:
        return True
    season_modes = wiz.get("season_modes") or {}
    for lang in batch_langs:
        if season_modes.get(lang) == "explicit":
            return False
    return True


def _config_menu_keyboard(series_id: str = None, from_viewseries: bool = False) -> InlineKeyboardMarkup:
    if series_id:
        buttons = [
            [
                InlineKeyboardButton("🌐 Edit Languages", callback_data="sw#edit#langs"),
                InlineKeyboardButton("📅 Edit Seasons", callback_data="sw#edit#seasons"),
            ],
            [
                InlineKeyboardButton("⚡ Edit Qualities", callback_data="sw#edit#quals"),
                InlineKeyboardButton("🖼 Edit Poster", callback_data="sw#edit#poster"),
            ],
            [
                InlineKeyboardButton("📁 Add Files / Resync", callback_data=f"sw#menu#batch#{series_id}"),
                InlineKeyboardButton("📢 Announcement", callback_data=f"edser#ano#{series_id}")
            ],
            [
                InlineKeyboardButton("🏷 Second Filter Name", callback_data=f"sw#edit#second_name#{series_id}"),
                InlineKeyboardButton("🗑 Delete Series", callback_data=f"edser#delete#{series_id}")
            ]
        ]
    else:
        buttons = [
            [
                InlineKeyboardButton("📁 Add Files", callback_data="sw#menu#batch")
            ]
        ]
    
    save_row = [
        InlineKeyboardButton("🟢 Save", callback_data="sw#save"),
        InlineKeyboardButton("⏳ Coming Soon", callback_data="sw#cs_manual"),
        InlineKeyboardButton("🔴 Cancel", callback_data="sw#cancel")
    ]
    if from_viewseries:
        save_row.append(InlineKeyboardButton("⬅️ Back", callback_data="sw#vser_back"))
        
    buttons.append(save_row)
    return InlineKeyboardMarkup(buttons)





def _batch_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 Yes",  callback_data="sw#bconfirm#yes"),
            InlineKeyboardButton("🔴 No",       callback_data="sw#bconfirm#no"),
        ]
    ])





def _duplicate_file_keyboard(data_key: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 Replace", callback_data=f"sw#dup#replace#{data_key}"),
            InlineKeyboardButton("🔴 Keep",    callback_data=f"sw#dup#keep#{data_key}"),
        ]
    ])





# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 
# ─── USER NAVIGATION KEYBOARD BUILDERS ───────────────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 

LANGUAGE_FLAGS = {
    "Malayalam": "🇮🇳",
    "Tamil": "🇮🇳",
    "Hindi": "🇮🇳",
    "Telugu": "🇮🇳",
    "Kannada": "🇮🇳",
    "Bengali": "🇮🇳",
    "Marathi": "🇮🇳",
    "Punjabi": "🇮🇳",
    "Gujarati": "🇮🇳",
    "Urdu": "🇮🇳",
    "Odia": "🇮🇳",
    "English": "🇬🇧",
    "Dual Audio": "🎙",
    "Multi Audio": "🎧",
    "German": "🇩🇪",
    "Korean": "🇰🇷",
    "Japanese": "🇯🇵",
    "Spanish": "🇪🇸",
    "French": "🇫🇷",
    "Arabic": "🇸🇦",
    "Russian": "🇷🇺",
    "Chinese": "🇨🇳",
    "Italian": "🇮🇹",
    "Portuguese": "🇵🇹",
    "Turkish": "🇹🇷",
    "Thai": "🇹🇭",
}

def _user_lang_keyboard(sid: str, langs: list[str]) -> InlineKeyboardMarkup:
    rows = []
    for i in range(0, len(langs), 2):
        row = []
        for l in langs[i:i+2]:
            text, style, icon_id = format_super_language_button(l)
            row.append(make_styled_button(text, callback_data=f"sr#{sid}#l#{l}", style=style, icon_custom_emoji_id=icon_id))
        rows.append(row)
    return InlineKeyboardMarkup(rows)


def _user_season_keyboard(sid: str, lang: str, seasons: list[int]) -> InlineKeyboardMarkup:
    rows = []
    for i in range(0, len(seasons), 3):
        row = []
        for s in seasons[i:i+3]:
            text, style, icon_id = format_super_season_button(s, is_direct=(s <= 0))
            row.append(make_styled_button(text, callback_data=f"sr#{sid}#l#{lang}#s#{s}", style=style, icon_custom_emoji_id=icon_id))
        rows.append(row)
    rows.append([
        make_styled_button(f"⬅️  {to_series_font('Back')}", callback_data=f"sr#{sid}#home", style="success"),
    ])
    return InlineKeyboardMarkup(rows)


async def _user_quality_keyboard(user_id: int, full_id: str, sid: str, lang: str, season: int, quals: list[str], rating: str, is_private: bool = False) -> InlineKeyboardMarkup:
    rows = []
    for i in range(0, len(quals), 3):
        row = []
        for q in quals[i:i+3]:
            text, style, icon_id = format_super_quality_button(q)
            row.append(make_styled_button(text, callback_data=f"sr#{sid}#l#{lang}#s#{season}#q#{q}", style=style, icon_custom_emoji_id=icon_id))
        rows.append(row)
    rows.append([
        make_styled_button(f"⬅️  {to_series_font('Back')}", callback_data=f"sr#{sid}#home" if season == 0 else f"sr#{sid}#l#{lang}", style="success"),
        InlineKeyboardButton(f"🏠 {to_series_font('Home')}", callback_data=f"sr#{sid}#home"),
    ])
    return InlineKeyboardMarkup(rows)









# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  
# ─── GLOBAL THUMBNAIL COMMANDS ───────────────────────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  



@Client.on_message(filters.command("thumpseries"), group=1)
async def cmd_thumpseries(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ You are not authorized to use this command.")
        
    if not hasattr(temp, "SETTING_SERIES_THUMB"):
        temp.SETTING_SERIES_THUMB = {}
        
    prompt = await message.reply_text(
        "Send me the image you want to use for Series Search.",
        reply_to_message_id=message.id,
        reply_markup=ForceReply(selective=True)
    )
    temp.SETTING_SERIES_THUMB[message.from_user.id] = {
        "command_msg_id": message.id,
        "prompt_msg_id": prompt.id
    }



@Client.on_message(filters.command("delthumbseries") & filters.private, group=1)
async def cmd_delthumbseries(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ You are not authorized to use this command.")
        
    from database.series_db import delete_series_thumbnail, get_series_thumbnail
    existing = await get_series_thumbnail()
    if existing:
        await delete_series_thumbnail()
        await message.reply_text("✅ Series search thumbnail removed.")
    else:
        await message.reply_text("ℹ️  No Series search thumbnail is currently set.")





# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  
# ─── /series & /seriesfil —” ADMIN ENTRY POINTS ──────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  


def _build_series_main_menu_markup(is_ephem: bool, is_reply_guard: bool, is_chan_deliv: bool = False) -> InlineKeyboardMarkup:
    """Build the /series management menu markup with Ephemeral Mode, Reply Guard, and Channel Delivery toggles."""
    ephem_btn_text = "👁 Group Only Sender Can See: 🟢 ON" if is_ephem else "👁 Group Only Sender Can See: 🔴 OFF"
    guard_btn_text = "🛡 Block User Replies: 🟢 ON" if is_reply_guard else "🛡 Block User Replies: 🔴 OFF"
    chan_btn_text = "📢 Channel Delivery (-1005641380494): 🟢 ON" if is_chan_deliv else "📢 Channel Delivery (-1005641380494): 🔴 OFF"
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📝 Manual Adding", callback_data="sw#start_manual"),
            InlineKeyboardButton("📺 Auto S Add", callback_data="sw#start_auto")
        ],
        [
            InlineKeyboardButton("🎬 Auto Movie Add", callback_data="sw#start_auto_movie")
        ],
        [
            InlineKeyboardButton("🆕 Unlinked DB Releases", callback_data="sw#unlinked#0")
        ],
        [
            InlineKeyboardButton(ephem_btn_text, callback_data="sw#toggle_group_ephemeral")
        ],
        [
            InlineKeyboardButton(guard_btn_text, callback_data="sw#toggle_group_reply_guard")
        ],
        [
            InlineKeyboardButton(chan_btn_text, callback_data="sw#toggle_channel_delivery")
        ]
    ])


@Client.on_message(filters.command(["series"]), group=-1)
async def cmd_series_menu(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    from utils import temp
    from utils import is_gdbot_client
    if not is_gdbot_client(client):
        gdbot_client = getattr(temp, "GDBOT", None)
        gdbot_u = getattr(getattr(gdbot_client, "me", None), "username", None) or getattr(temp, "U_NAME", "GDBOT")
        open_url = f"https://t.me/{gdbot_u}?start=series"
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("🛠 Open in GDBOT", url=open_url)
        ]])
        return await message.reply_text(
            f"⚙️ <b>Series Management is hosted on GDBOT.</b>\n\n"
            f"Click the button below to open <b>@{gdbot_u}</b>:",
            reply_markup=markup,
            parse_mode=enums.ParseMode.HTML
        )
    logger.info(f"[SERIES COMMAND] user_id={uid}")

    is_authorized = _is_admin(uid)
    if not is_authorized and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        try:
            member = await message.chat.get_member(uid)
            if member and member.status in [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]:
                is_authorized = True
        except Exception:
            pass

    if not is_authorized:
        return await message.reply_text(
            f"❌ <b>You are not authorized to use this command.</b>\n\n"
            f"Your User ID: <code>{uid}</code>\n"
            f"<i>Add this ID to ADMINS in info.py or environment variables to enable admin access.</i>",
            parse_mode=enums.ParseMode.HTML
        )

    from utils import clear_wizard_session, temp
    clear_wizard_session(uid)
    temp.AUTO_MOVIE.pop(uid, None)
    temp.AUTO_SERIES.pop(uid, None)
    temp.SERIES_WIZARD.pop(uid, None)

    from database.series_db import is_group_ephemeral_mode, is_group_reply_guard, is_channel_ephemeral_delivery
    is_ephem = await is_group_ephemeral_mode()
    is_reply_guard = await is_group_reply_guard()
    is_chan_deliv = await is_channel_ephemeral_delivery()
    markup = _build_series_main_menu_markup(is_ephem, is_reply_guard, is_chan_deliv)
    await message.reply_text(
        "🎬 <b>Series & Movie Management</b>\n\nChoose an option below to proceed:",
        reply_markup=markup,
        parse_mode=enums.ParseMode.HTML
    )


# ─── ANNOUNCEMENT CONFIGURATION COMMANDS (/add_ano, /del_ano, /get_ano) ─────────

@Client.on_message(filters.command(["add_ano", "set_ano"]), group=-1)
async def cmd_set_announcement(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized.</b>", parse_mode=enums.ParseMode.HTML)

    args = message.text.split()
    if len(args) < 2:
        return await message.reply_text(
            "⚠️ <b>Usage:</b>\n"
            "<code>/add_ano &lt;channel_id&gt;</code>\n\n"
            "<b>Example:</b>\n"
            "<code>/add_ano -1001234567890</code>",
            parse_mode=enums.ParseMode.HTML
        )

    raw_cid = args[1].strip()
    try:
        cid = int(raw_cid)
    except ValueError:
        cid = raw_cid

    from database.series_db import set_announcement_channel
    await set_announcement_channel(cid)
    logger.info(f"[ANNOUNCEMENT CONFIG] Channel set to {cid} by {uid}")

    await message.reply_text(
        f"✅ <b>Announcement channel configured successfully!</b>\n\n"
        f"📢 Channel ID: <code>{cid}</code>",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command(["del_ano", "rem_ano"]), group=-1)
async def cmd_del_announcement(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import delete_announcement_channel
    await delete_announcement_channel()
    logger.info(f"[ANNOUNCEMENT CONFIG] Channel deleted by {uid}")

    await message.reply_text(
        "✅ <b>Announcement channel setting removed.</b>",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command(["get_ano", "ano_channel"]), group=-1)
async def cmd_get_announcement(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import get_announcement_channel
    cid = await get_announcement_channel()
    if cid:
        await message.reply_text(
            f"📢 <b>Current Announcement Channel:</b> <code>{cid}</code>",
            parse_mode=enums.ParseMode.HTML
        )
    else:
        await message.reply_text(
            "⚠️ <b>Announcement channel is not configured.</b>\n\n"
            "Use <code>/add_ano &lt;channel_id&gt;</code> to set one.",
            parse_mode=enums.ParseMode.HTML
        )


# ─── SUPER FILTER BUTTON EMOJI COMMANDS (/emojiset_l, /emojiset_s, /emojiset_q, /del_emoji) ─────────

async def _handle_emojiset_command(client: Client, message: Message, target_type: str, type_name: str):
    """
    Handles setting custom emoji and fallback emoji for Super Filter buttons.
    Validates admin authorization, parameter formats, custom emoji ID, and Telegram sticker availability.
    """
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    cmd_suffix = "l" if target_type == "lang" else ("s" if target_type == "season" else "q")
    args = message.text.split()
    if len(args) < 3:
        return await message.reply_text(
            f"⚠️ <b>Invalid Command Format!</b>\n\n"
            f"<b>Usage:</b>\n"
            f"<code>/emojiset_{cmd_suffix} &lt;custom_emoji_id&gt; &lt;fallback_emoji&gt;</code>\n\n"
            f"<b>Example:</b>\n"
            f"<code>/emojiset_{cmd_suffix} 4926956800005112527 🔴</code>",
            parse_mode=enums.ParseMode.HTML
        )

    raw_emoji_id = args[1].strip()
    fallback_emoji = args[2].strip()

    # 1. Validate numeric custom emoji ID
    if not raw_emoji_id.isdigit() or int(raw_emoji_id) <= 0:
        return await message.reply_text(
            "❌ <b>Invalid Custom Emoji ID!</b>\n\n"
            "Custom Emoji ID must be a valid positive number (e.g. <code>4926956800005112527</code>).",
            parse_mode=enums.ParseMode.HTML
        )

    # 2. Validate fallback emoji
    if not fallback_emoji or fallback_emoji.startswith("/"):
        return await message.reply_text(
            "❌ <b>Invalid Fallback Emoji!</b>\n\n"
            "Please provide a valid fallback emoji (e.g. <code>🔴</code>, <code>🌐</code>, <code>📁</code>).",
            parse_mode=enums.ParseMode.HTML
        )

    # 3. Validate custom emoji existence on Telegram
    custom_emoji_id = str(raw_emoji_id)
    try:
        stickers = await client.get_custom_emoji_stickers([int(custom_emoji_id)])
        if not stickers or len(stickers) == 0:
            return await message.reply_text(
                f"❌ <b>Custom Emoji Validation Failed:</b>\n\n"
                f"Telegram could not find any custom emoji sticker for ID: <code>{custom_emoji_id}</code>.\n"
                f"Please check the ID and try again.",
                parse_mode=enums.ParseMode.HTML
            )
    except Exception as e:
        err_msg = str(e)
        logger.warning(f"[CUSTOM EMOJI VALIDATION] Query for {custom_emoji_id} returned: {err_msg}")
        if "EMOJI_INVALID" in err_msg or "DOCUMENT_INVALID" in err_msg or "STICKER_INVALID" in err_msg or "400" in err_msg:
            return await message.reply_text(
                f"❌ <b>Custom Emoji Validation Failed:</b>\n\n"
                f"Telegram rejected ID <code>{custom_emoji_id}</code>: <code>{html.escape(err_msg)}</code>",
                parse_mode=enums.ParseMode.HTML
            )

    # 4. Save setting to MongoDB & memory cache
    from database.series_db import set_super_button_emoji
    await set_super_button_emoji(target_type, custom_emoji_id, fallback_emoji)

    sample_preview = (
        f"{fallback_emoji} ᴍᴀʟᴀʏᴀʟᴀᴍ" if target_type == "lang"
        else (f"{fallback_emoji} sᴇᴀsᴏɴ 1" if target_type == "season"
        else f"{fallback_emoji} 1080ᴘ")
    )

    logger.info(f"[SUPER EMOJI SET] type={target_type} id={custom_emoji_id} fallback={fallback_emoji} by user={uid}")

    await message.reply_text(
        f"✅ <b>Super Filter {type_name} Button Emoji Updated!</b>\n\n"
        f"🆔 <b>Custom Emoji ID:</b> <code>{custom_emoji_id}</code>\n"
        f"🎨 <b>Fallback Emoji:</b> {fallback_emoji}\n"
        f"✨ <b>Entity Preview:</b> <tg-emoji emoji-id=\"{custom_emoji_id}\">{fallback_emoji}</tg-emoji>\n"
        f"🔘 <b>Button Preview:</b> <code>{sample_preview}</code>",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command("emojiset_l"), group=-1)
async def cmd_emojiset_language(client: Client, message: Message):
    """Set custom emoji for Super Filter Language buttons."""
    await _handle_emojiset_command(client, message, target_type="lang", type_name="Language")


@Client.on_message(filters.command("emojiset_s"), group=-1)
async def cmd_emojiset_season(client: Client, message: Message):
    """Set custom emoji for Super Filter Season buttons."""
    await _handle_emojiset_command(client, message, target_type="season", type_name="Season")


@Client.on_message(filters.command("emojiset_q"), group=-1)
async def cmd_emojiset_quality(client: Client, message: Message):
    """Set custom emoji for Super Filter Quality buttons."""
    await _handle_emojiset_command(client, message, target_type="quality", type_name="Quality")


@Client.on_message(filters.command(["del_emoji", "delete_emoji", "rem_emoji"]), group=-1)
async def cmd_del_emoji(client: Client, message: Message):
    """Remove all saved custom emoji settings for language, season, and quality buttons."""
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import delete_all_super_button_emojis
    deleted = await delete_all_super_button_emojis()
    logger.info(f"[SUPER EMOJI DELETED] count={deleted} by user={uid}")

    await message.reply_text(
        "✅ <b>Super Filter Emoji Settings Deleted!</b>\n\n"
        "Language, Season, and Quality buttons have been restored to their default appearance.",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command(["get_emoji", "emojilist", "emoji_settings"]), group=-1)
async def cmd_get_emoji(client: Client, message: Message):
    """View current custom emoji configuration for Super Filter buttons."""
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import get_all_super_button_emojis
    emojis = await get_all_super_button_emojis()

    lang_info = f"<code>{emojis.get('lang', {}).get('custom_emoji_id', '')}</code> ({emojis.get('lang', {}).get('fallback_emoji', '')})" if emojis.get('lang') else "<i>Default</i>"
    season_info = f"<code>{emojis.get('season', {}).get('custom_emoji_id', '')}</code> ({emojis.get('season', {}).get('fallback_emoji', '')})" if emojis.get('season') else "<i>Default</i>"
    qual_info = f"<code>{emojis.get('quality', {}).get('custom_emoji_id', '')}</code> ({emojis.get('quality', {}).get('fallback_emoji', '')})" if emojis.get('quality') else "<i>Default</i>"

    await message.reply_text(
        f"⚙️ <b>Super Filter Emoji Settings:</b>\n\n"
        f"🌐 <b>Language:</b> {lang_info}\n"
        f"📺 <b>Season:</b> {season_info}\n"
        f"🎞 <b>Quality:</b> {qual_info}\n\n"
        f"<i>Use /del_emoji to reset all settings.</i>",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command(["sync_movies", "resync_movies"]), group=-1)
async def cmd_sync_movies(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    is_authorized = _is_admin(uid)
    if not is_authorized and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        try:
            member = await message.chat.get_member(uid)
            if member and member.status in [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]:
                is_authorized = True
        except Exception:
            pass
    if not is_authorized:
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import super_movies_col, sync_existing_movie_filter, invalidate_active_filters_cache
    from bson import ObjectId
    import re

    invalidate_active_filters_cache()
    query = " ".join(message.command[1:]).strip() if len(message.command) > 1 else ""

    if query:
        status_msg = await message.reply_text(f"🔍 <b>Searching and synchronizing movie:</b> <code>{query}</code>...", parse_mode=enums.ParseMode.HTML)
        target_movie = None
        if len(query) == 24:
            try:
                target_movie = await super_movies_col.find_one({"_id": ObjectId(query), "status": {"$ne": "deleted"}})
            except Exception:
                pass
        if not target_movie:
            target_movie = await super_movies_col.find_one({
                "status": {"$ne": "deleted"},
                "$or": [
                    {"title": {"$regex": f"^{re.escape(query)}$", "$options": "i"}},
                    {"normalized_title": {"$regex": f"^{re.escape(query.lower())}$", "$options": "i"}}
                ]
            })
        if not target_movie:
            cursor = super_movies_col.find({
                "status": {"$ne": "deleted"},
                "$or": [
                    {"title": {"$regex": re.escape(query), "$options": "i"}},
                    {"second_name": {"$regex": re.escape(query), "$options": "i"}},
                    {"aliases": {"$regex": re.escape(query), "$options": "i"}}
                ]
            }).limit(5)
            candidates = [doc async for doc in cursor]
            if candidates:
                target_movie = candidates[0]
        if not target_movie:
            return await status_msg.edit_text(
                f"❌ <b>No movie filter found matching:</b> <code>{query}</code>\n\n"
                f"<i>Tip: Check the name using /viewmovies, or send <code>/resync_movies</code> without arguments to sync all movies.</i>",
                parse_mode=enums.ParseMode.HTML
            )
        movie_list = [target_movie]
    else:
        status_msg = await message.reply_text("🔄 <b>Synchronizing all Super Movie filters with database...</b>", parse_mode=enums.ParseMode.HTML)
        cursor = super_movies_col.find({"status": {"$ne": "deleted"}})
        movie_list = [doc async for doc in cursor]

    if not movie_list:
        return await status_msg.edit_text("ℹ️ <b>No active movie filters found in database to synchronize.</b>", parse_mode=enums.ParseMode.HTML)

    synced = 0
    total_added = 0
    failed = 0
    total_count = len(movie_list)

    for idx, m in enumerate(movie_list):
        try:
            mid = str(m["_id"])
            res = await sync_existing_movie_filter(mid)
            if res.get("success"):
                synced += 1
                total_added += res.get("new_files_added", 0)
            else:
                failed += 1
        except Exception as e:
            logger.error(f"[SYNC MOVIES LOOP ERROR] mid={m.get('_id')} err={e}")
            failed += 1

        if total_count > 5 and ((idx + 1) % 5 == 0 or (idx + 1) == total_count):
            try:
                await status_msg.edit_text(
                    f"🔄 <b>Synchronizing Movie Filters...</b>\n\n"
                    f"🎬 <b>Progress:</b> <code>{idx + 1}/{total_count}</code>\n"
                    f"📁 <b>New Files Linked:</b> <code>{total_added}</code>",
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                pass

    invalidate_active_filters_cache()

    if total_count == 1:
        m_title = movie_list[0].get("title", "Movie")
        await status_msg.edit_text(
            f"✅ <b>Movie Filter Synced Successfully!</b>\n\n"
            f"🎬 <b>Title:</b> <code>{m_title}</code>\n"
            f"📁 <b>New Files Linked:</b> <code>{total_added}</code>",
            parse_mode=enums.ParseMode.HTML
        )
    else:
        fail_text = f"\n⚠️ <b>Failed / Skipped:</b> <code>{failed}</code>" if failed > 0 else ""
        await status_msg.edit_text(
            f"✅ <b>Movie Filter Sync Complete!</b>\n\n"
            f"🎬 <b>Movies Synced:</b> <code>{synced}/{total_count}</code>\n"
            f"📁 <b>New Files Linked:</b> <code>{total_added}</code>{fail_text}",
            parse_mode=enums.ParseMode.HTML
        )


async def sync_existing_series_filter(series_id: str, client: Client = None) -> dict:
    """
    Synchronizes an existing Series filter with files from the database:
    - Scans stored files for this series using title, aliases, and year
    - Inserts newly found episode files into sfiles_col
    - Updates existing records with latest file_id, file_name, file_size, chat_id, message_id
    - Updates series_col with all detected languages, seasons, and qualities
    - Activates series if it has files and was in 'coming_soon'
    - Clears active filter cache
    """
    from database.series_db import (
        series_col, sfiles_col, get_series, add_series_file,
        is_filter_coming_soon, invalidate_active_filters_cache,
        _sid_query
    )
    from utils import normalize_language_name
    from bson import ObjectId
    import asyncio
    from datetime import datetime

    s = await get_series(series_id)
    if not s or s.get("status") == "deleted":
        return {"success": False, "error": "Series not found or deleted"}

    sid = str(s["_id"])
    name = s.get("name", "")
    s_year = s.get("year")
    s_orig_lang = s.get("original_language")

    if not s_orig_lang:
        if s.get("languages") and len(s.get("languages")) > 0:
            s_orig_lang = s.get("languages")[0]
        else:
            try:
                from utils import fetch_media_original_language
                s_orig_lang = await asyncio.wait_for(
                    fetch_media_original_language(name, s_year, imdb_id=s.get("imdb_id"), tmdb_id=s.get("tmdb_id")),
                    timeout=4.0
                )
                if s_orig_lang:
                    await series_col.update_one({"_id": ObjectId(sid)}, {"$set": {"original_language": s_orig_lang}})
            except Exception:
                s_orig_lang = "English"

    if s_orig_lang:
        s_orig_lang = normalize_language_name(s_orig_lang) or s_orig_lang
    else:
        s_orig_lang = "English"

    # Scan the file database for all matching files
    res = await scan_sdatabase_for_series(
        chat_id=0,
        title=name,
        season=None,
        series_id=sid,
        client=client,
        original_language=s_orig_lang,
        year=s_year
    )

    new_files = res.get("valid_new_files") or []
    all_matching = res.get("all_matching_files") or []
    new_files_added = 0

    # 1. Add valid new files
    for f in new_files:
        try:
            ok, _ = await add_series_file({
                "series_id": sid,
                "language": f["language"],
                "season": f["season"],
                "episode": f["episode"],
                "quality": f["quality"],
                "chat_id": f.get("chat_id"),
                "message_id": f.get("message_id"),
                "file_id": f.get("file_id"),
                "file_name": f.get("file_name"),
                "file_size": f.get("file_size", 0),
                "caption": f.get("caption")
            })
            if ok:
                new_files_added += 1
        except Exception as e:
            logger.error(f"[SYNC SERIES ADD ERROR] sid={sid} file={f.get('file_name')} err={e}")

    # 2. Update existing files with fresh metadata if matching
    for f in all_matching:
        try:
            fid = f.get("file_id")
            if not fid:
                continue
            update_data = {
                "file_id": fid,
                "file_name": f.get("file_name"),
                "file_size": f.get("file_size", 0),
                "caption": f.get("caption"),
                "updated_at": datetime.utcnow()
            }
            if f.get("chat_id"):
                update_data["chat_id"] = f.get("chat_id")
            if f.get("message_id"):
                update_data["message_id"] = f.get("message_id")

            await sfiles_col.update_one(
                {
                    "series_id": _sid_query(sid),
                    "language": f["language"],
                    "season": int(f["season"]),
                    "episode": int(f["episode"]),
                    "quality": f["quality"]
                },
                {"$set": update_data}
            )
        except Exception:
            pass

    # 3. Aggregate all languages, seasons, and qualities for this series
    s_cursor = sfiles_col.find({"series_id": _sid_query(sid)})
    all_stored_files = [sf async for sf in s_cursor]

    all_langs = set(s.get("languages") or [])
    all_quals = set(s.get("qualities") or [])
    all_seasons = set(s.get("seasons") or [])

    for sf in all_stored_files:
        if sf.get("language"):
            all_langs.add(sf["language"])
        if sf.get("quality") and sf["quality"] != "Unknown":
            all_quals.add(sf["quality"])
        if sf.get("season"):
            try:
                all_seasons.add(int(sf["season"]))
            except Exception:
                pass

    for mf in all_matching:
        if mf.get("language"):
            all_langs.add(mf["language"])
        if mf.get("quality") and mf["quality"] != "Unknown":
            all_quals.add(mf["quality"])
        if mf.get("season"):
            try:
                all_seasons.add(int(mf["season"]))
            except Exception:
                pass

    update_fields = {
        "languages": sorted(list(all_langs)),
        "qualities": sorted(list(all_quals)),
        "seasons": sorted(list(all_seasons)),
        "updated_at": datetime.utcnow()
    }
    if is_filter_coming_soon(s) and (all_stored_files or all_matching or all_seasons):
        update_fields["status"] = "active"
        update_fields["coming_soon"] = False

    await series_col.update_one({"_id": ObjectId(sid)}, {"$set": update_fields})
    invalidate_active_filters_cache()

    return {
        "success": True,
        "series_id": sid,
        "name": name,
        "new_files_added": new_files_added,
        "total_files": len(all_stored_files),
        "seasons": sorted(list(all_seasons)),
        "qualities": sorted(list(all_quals)),
        "languages": sorted(list(all_langs))
    }


@Client.on_message(filters.command(["sync_series", "resync_series"]), group=-1)
async def cmd_sync_series(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    is_authorized = _is_admin(uid)
    if not is_authorized and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        try:
            member = await message.chat.get_member(uid)
            if member and member.status in [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]:
                is_authorized = True
        except Exception:
            pass
    if not is_authorized:
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import series_col, invalidate_active_filters_cache
    from bson import ObjectId
    import re

    invalidate_active_filters_cache()
    query = " ".join(message.command[1:]).strip() if len(message.command) > 1 else ""

    if query:
        status_msg = await message.reply_text(f"🔍 <b>Searching and synchronizing series:</b> <code>{query}</code>...", parse_mode=enums.ParseMode.HTML)
        target_series = None
        if len(query) == 24:
            try:
                target_series = await series_col.find_one({"_id": ObjectId(query), "status": {"$ne": "deleted"}})
            except Exception:
                pass

        if not target_series:
            target_series = await series_col.find_one({
                "status": {"$ne": "deleted"},
                "$or": [
                    {"name": {"$regex": f"^{re.escape(query)}$", "$options": "i"}},
                    {"series_key": {"$regex": f"^{re.escape(query)}$", "$options": "i"}},
                    {"normalized_name": {"$regex": f"^{re.escape(query.lower())}$", "$options": "i"}}
                ]
            })

        if not target_series:
            cursor = series_col.find({
                "status": {"$ne": "deleted"},
                "$or": [
                    {"name": {"$regex": re.escape(query), "$options": "i"}},
                    {"second_name": {"$regex": re.escape(query), "$options": "i"}},
                    {"aliases": {"$regex": re.escape(query), "$options": "i"}}
                ]
            }).limit(5)
            candidates = [doc async for doc in cursor]
            if candidates:
                target_series = candidates[0]

        if not target_series:
            return await status_msg.edit_text(
                f"❌ <b>No series filter found matching:</b> <code>{query}</code>\n\n"
                f"<i>Tip: Check the name using /viewseries, or send <code>/resync_series</code> without arguments to sync all series.</i>",
                parse_mode=enums.ParseMode.HTML
            )

        series_list = [target_series]
    else:
        status_msg = await message.reply_text("🔄 <b>Synchronizing all Series filters with database...</b>", parse_mode=enums.ParseMode.HTML)
        cursor = series_col.find({"status": {"$ne": "deleted"}})
        series_list = [doc async for doc in cursor]

    if not series_list:
        return await status_msg.edit_text("ℹ️ <b>No active series filters found in database to synchronize.</b>", parse_mode=enums.ParseMode.HTML)

    synced = 0
    total_added = 0
    failed = 0
    total_count = len(series_list)
    single_res = None

    for idx, s in enumerate(series_list):
        try:
            sid = str(s["_id"])
            res = await sync_existing_series_filter(sid, client=client)
            if res.get("success"):
                synced += 1
                total_added += res.get("new_files_added", 0)
                if total_count == 1:
                    single_res = res
            else:
                failed += 1
        except Exception as e:
            logger.error(f"[SYNC SERIES LOOP ERROR] sid={s.get('_id')} err={e}")
            failed += 1

        if total_count > 5 and ((idx + 1) % 5 == 0 or (idx + 1) == total_count):
            try:
                await status_msg.edit_text(
                    f"🔄 <b>Synchronizing Series Filters...</b>\n\n"
                    f"📺 <b>Progress:</b> <code>{idx + 1}/{total_count}</code>\n"
                    f"📁 <b>New Episodes Linked:</b> <code>{total_added}</code>",
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                pass

    invalidate_active_filters_cache()

    if total_count == 1 and single_res:
        s_name = series_list[0].get("name", "Series")
        seasons_str = ", ".join(f"Season {x}" for x in single_res.get("seasons", [])) or "None"
        quals_str = ", ".join(single_res.get("qualities", [])) or "None"
        langs_str = ", ".join(single_res.get("languages", [])) or "None"
        await status_msg.edit_text(
            f"✅ <b>Series Filter Synced Successfully!</b>\n\n"
            f"📺 <b>Title:</b> <code>{s_name}</code>\n"
            f"📁 <b>New Episodes Linked:</b> <code>{total_added}</code>\n"
            f"📦 <b>Total Episodes:</b> <code>{single_res.get('total_files', 0)}</code>\n"
            f"🎞 <b>Seasons:</b> <code>{seasons_str}</code>\n"
            f"🌐 <b>Languages:</b> <code>{langs_str}</code>\n"
            f"📀 <b>Qualities:</b> <code>{quals_str}</code>",
            parse_mode=enums.ParseMode.HTML
        )
    else:
        fail_text = f"\n⚠️ <b>Failed / Skipped:</b> <code>{failed}</code>" if failed > 0 else ""
        await status_msg.edit_text(
            f"✅ <b>Series Filter Sync Complete!</b>\n\n"
            f"📺 <b>Series Synced:</b> <code>{synced}/{total_count}</code>\n"
            f"📁 <b>New Episodes Linked:</b> <code>{total_added}</code>{fail_text}",
            parse_mode=enums.ParseMode.HTML
        )


@Client.on_message(filters.command(["sync_filters", "resync_filters", "sync_all"]), group=-1)
async def cmd_sync_all_filters(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    is_authorized = _is_admin(uid)
    if not is_authorized and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        try:
            member = await message.chat.get_member(uid)
            if member and member.status in [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]:
                is_authorized = True
        except Exception:
            pass
    if not is_authorized:
        return await message.reply_text("❌ <b>You are not authorized.</b>", parse_mode=enums.ParseMode.HTML)

    status_msg = await message.reply_text("🔄 <b>Starting full synchronization of Super Movies and Series filters with database...</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import super_movies_col, series_col, sync_existing_movie_filter, invalidate_active_filters_cache

    invalidate_active_filters_cache()

    # 1. Sync Movies
    m_cursor = super_movies_col.find({"status": {"$ne": "deleted"}})
    movies = [doc async for doc in m_cursor]
    movies_synced = 0
    new_movie_files = 0
    for m in movies:
        try:
            mid = str(m["_id"])
            res = await sync_existing_movie_filter(mid)
            if res.get("success"):
                movies_synced += 1
                new_movie_files += res.get("new_files_added", 0)
        except Exception as e:
            logger.error(f"[SYNC ALL FILTERS MOVIE ERROR] mid={m.get('_id')} err={e}")

    # 2. Sync Series
    s_cursor = series_col.find({"status": {"$ne": "deleted"}})
    series_list = [doc async for doc in s_cursor]
    series_synced = 0
    new_series_files = 0
    for s in series_list:
        try:
            sid = str(s["_id"])
            res = await sync_existing_series_filter(sid, client=client)
            if res.get("success"):
                series_synced += 1
                new_series_files += res.get("new_files_added", 0)
        except Exception as e:
            logger.error(f"[SYNC ALL FILTERS SERIES ERROR] sid={s.get('_id')} err={e}")

    invalidate_active_filters_cache()

    await status_msg.edit_text(
        f"✅ <b>Full Filter Synchronization Complete!</b>\n\n"
        f"🎬 <b>Movies Synced:</b> <code>{movies_synced}/{len(movies)}</code>\n"
        f"📁 <b>New Movie Files Linked:</b> <code>{new_movie_files}</code>\n\n"
        f"📺 <b>Series Synced:</b> <code>{series_synced}/{len(series_list)}</code>\n"
        f"📁 <b>New Series Episodes Linked:</b> <code>{new_series_files}</code>",
        parse_mode=enums.ParseMode.HTML
    )


# ─── Super Filter Button Emoji Formatters ──────────────────────────────────────

def format_super_language_button(lang_name: str) -> tuple[str, str, str | None]:
    """
    Formats a Super Filter language button with custom/fallback emoji if configured.
    Returns: (text, style, icon_custom_emoji_id)
    """
    font_text = to_series_font(lang_name)
    emoji_cfg = getattr(temp, "SUPER_BUTTON_EMOJIS", {}).get("lang")
    if emoji_cfg and (emoji_cfg.get("fallback_emoji") or emoji_cfg.get("custom_emoji_id")):
        fb = emoji_cfg.get("fallback_emoji", "")
        cid = emoji_cfg.get("custom_emoji_id")
        text = f"{fb} {font_text}" if fb else font_text
        return text, "success", cid
    return font_text, "success", None


def format_super_season_button(season_val: int | str, is_direct: bool = False) -> tuple[str, str, str | None]:
    """
    Formats a Super Filter season button with custom/fallback emoji if configured.
    Returns: (text, style, icon_custom_emoji_id)
    """
    if is_direct or (isinstance(season_val, int) and season_val <= 0):
        label = to_series_font("Direct Episodes")
    else:
        label = to_series_font(f"Season {season_val}")
    emoji_cfg = getattr(temp, "SUPER_BUTTON_EMOJIS", {}).get("season")
    if emoji_cfg and (emoji_cfg.get("fallback_emoji") or emoji_cfg.get("custom_emoji_id")):
        fb = emoji_cfg.get("fallback_emoji", "")
        cid = emoji_cfg.get("custom_emoji_id")
        text = f"{fb} {label}" if fb else label
        return text, "primary", cid
    return label, "primary", None


def format_super_quality_button(quality_name: str) -> tuple[str, str, str | None]:
    """
    Formats a Super Filter quality button with custom/fallback emoji if configured.
    Returns: (text, style, icon_custom_emoji_id)
    """
    font_text = to_series_font(quality_name)
    emoji_cfg = getattr(temp, "SUPER_BUTTON_EMOJIS", {}).get("quality")
    if emoji_cfg and (emoji_cfg.get("fallback_emoji") or emoji_cfg.get("custom_emoji_id")):
        fb = emoji_cfg.get("fallback_emoji", "")
        cid = emoji_cfg.get("custom_emoji_id")
        text = f"{fb} {font_text}" if fb else font_text
        return text, "danger", cid
    return font_text, "danger", None


def make_styled_button(
    text: str,
    callback_data: str = None,
    url: str = None,
    style: str = None,
    icon_custom_emoji_id: str = None
) -> InlineKeyboardButton:
    """Creates an InlineKeyboardButton with style support (success, danger, primary) and icon_custom_emoji_id."""
    btn = None
    try:
        if style:
            btn = InlineKeyboardButton(text=text, callback_data=callback_data, url=url, style=style)
        else:
            btn = InlineKeyboardButton(text=text, callback_data=callback_data, url=url)
    except TypeError:
        btn = InlineKeyboardButton(text=text, callback_data=callback_data, url=url)
        if style:
            try:
                setattr(btn, "style", style)
            except Exception:
                pass
    except Exception:
        btn = InlineKeyboardButton(text=text, callback_data=callback_data, url=url)

    if style and btn:
        try:
            setattr(btn, "style", style)
        except Exception:
            pass
    if icon_custom_emoji_id and btn:
        try:
            setattr(btn, "icon_custom_emoji_id", str(icon_custom_emoji_id))
        except Exception:
            pass
    return btn


async def apply_pm_styled_reply_markup(
    client: Client,
    chat_id: int | str,
    message_id: int,
    markup: InlineKeyboardMarkup
) -> bool:
    """
    Ensures that custom Telegram button styles (style='success', style='danger', style='primary')
    and icon_custom_emoji_id are serialized and updated via the Telegram Bot API editMessageReplyMarkup endpoint.
    """
    import aiohttp
    import info
    
    bot_tok = (
        getattr(client, "bot_token", None)
        or getattr(client, "_bot_token", None)
        or getattr(info, "BOT_TOKEN", "")
        or os.environ.get("BOT_TOKEN", "")
        or getattr(temp, "BOT_TOKEN", "")
    )
    if not bot_tok or not markup or not message_id:
        return False

    raw_keyboard = []
    has_any_style = False
    
    if isinstance(markup, InlineKeyboardMarkup):
        rows = markup.inline_keyboard or []
    elif isinstance(markup, list):
        rows = markup
    else:
        rows = []

    for row in rows:
        raw_row = []
        for b in (row if isinstance(row, list) else [row]):
            if isinstance(b, dict):
                b_dict = dict(b)
                if b_dict.get("style") or b_dict.get("icon_custom_emoji_id"):
                    has_any_style = True
                raw_row.append(b_dict)
            else:
                b_dict = {"text": getattr(b, "text", "")}
                if getattr(b, "url", None):
                    b_dict["url"] = b.url
                elif getattr(b, "callback_data", None):
                    b_dict["callback_data"] = b.callback_data.decode("utf-8") if isinstance(b.callback_data, bytes) else str(b.callback_data)
                
                btn_style = getattr(b, "style", None)
                if btn_style:
                    b_dict["style"] = str(btn_style)
                    has_any_style = True

                btn_icon = getattr(b, "icon_custom_emoji_id", None)
                if btn_icon:
                    b_dict["icon_custom_emoji_id"] = str(btn_icon)
                    has_any_style = True

                raw_row.append(b_dict)
        raw_keyboard.append(raw_row)

    if not has_any_style:
        return False

    payload = {
        "chat_id": int(chat_id) if str(chat_id).lstrip("-").isdigit() else str(chat_id),
        "message_id": int(message_id),
        "reply_markup": {
            "inline_keyboard": raw_keyboard
        }
    }
    api_url = f"https://api.telegram.org/bot{bot_tok}/editMessageReplyMarkup"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(api_url, json=payload, timeout=aiohttp.ClientTimeout(total=6)) as resp:
                res_json = await resp.json()
                logger.info(f"[PM BUTTON STYLE API] chat_id={chat_id} msg_id={message_id} ok={res_json.get('ok')} desc={res_json.get('description')}")
                return res_json.get("ok", False)
    except Exception as e:
        logger.debug(f"[PM BUTTON STYLE API ERROR] {e}")
        return False


def create_announcement_download_button(
    text: str = None,
    url: str = None,
    style: str = "primary"
) -> InlineKeyboardButton:
    """
    Creates an InlineKeyboardButton for the announcement with style support.
    Explicitly logs debug details and applies style="primary" directly.
    """
    import info
    btn_text = text or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT", "ԃσɯɳʅσαԃ ɱσʋιҽ")
    btn_style = style or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE", "primary")

    logger.info(f"[ANNOUNCEMENT STYLE DEBUG] requested_style={btn_style}")

    # Create button with style parameter
    try:
        btn = InlineKeyboardButton(text=btn_text, url=url, style=btn_style)
        logger.info(f"[ANNOUNCEMENT STYLE DEBUG] button_class={type(btn).__name__} button_style={getattr(btn, 'style', None)} button_url={url}")
    except TypeError as te:
        logger.warning(f"[ANNOUNCEMENT STYLE DEBUG] InlineKeyboardButton does not accept style keyword directly: {te}")
        btn = InlineKeyboardButton(text=btn_text, url=url)
        try:
            setattr(btn, "style", btn_style)
        except Exception:
            pass
        logger.info(f"[ANNOUNCEMENT STYLE DEBUG] button_class={type(btn).__name__} button_style={getattr(btn, 'style', None)} button_url={url}")
    except Exception as e:
        logger.warning(f"[ANNOUNCEMENT STYLE DEBUG] Button creation error: {e}")
        btn = InlineKeyboardButton(text=btn_text, url=url)

    serialized_style = getattr(btn, "style", btn_style)
    logger.info(f"[ANNOUNCEMENT STYLE DEBUG] serialized_style={serialized_style}")
    return btn


def build_announcement_download_keyboard(
    download_url: str = None,
    existing_markup: InlineKeyboardMarkup | list = None,
    content_id: str = None,
    filter_type: str = "filter",
    button_text: str = None
) -> InlineKeyboardMarkup | None:
    """
    Builds a single full-width Download button or safely appends it to an existing keyboard.
    Ensures:
    - Only 1 button in the download row
    - Full row width
    - No duplicate download buttons
    - Preserves existing buttons
    - Respects ANNOUNCEMENT_DOWNLOAD_BUTTON_ENABLED
    - Handles missing URLs safely
    """
    import info
    enabled = getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_ENABLED", True)
    btn_text = button_text or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT", "ԃσɯɳʅσαԃ ɱσʋιҽ")
    btn_style = getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE", "primary")

    logger.info(f"[ANNOUNCEMENT BUTTON] enabled={enabled}")

    rows = []
    if existing_markup:
        if isinstance(existing_markup, InlineKeyboardMarkup):
            if existing_markup.inline_keyboard:
                rows = [list(row) for row in existing_markup.inline_keyboard]
        elif isinstance(existing_markup, list):
            rows = [list(row) if isinstance(row, list) else [row] for row in existing_markup]

    if not enabled:
        return InlineKeyboardMarkup(rows) if rows else None

    if not download_url:
        logger.warning(f"[ANNOUNCEMENT] Download URL unavailable for content_id={content_id or 'unknown'}")
        return InlineKeyboardMarkup(rows) if rows else None

    download_key = download_url.split("start=")[-1] if "start=" in download_url else "generated"
    logger.info(f"[ANNOUNCEMENT BUTTON] content_id={content_id or 'unknown'}")
    logger.info(f"[ANNOUNCEMENT BUTTON] download_key={download_key}")
    logger.info(f"[ANNOUNCEMENT BUTTON] url={download_url}")

    download_btn = create_announcement_download_button(text=btn_text, url=download_url, style=btn_style)

    # Check if download button already exists in existing rows
    found_idx = -1
    for r_idx, row in enumerate(rows):
        for b_idx, btn in enumerate(row):
            btn_txt = getattr(btn, "text", "")
            btn_u = getattr(btn, "url", "")
            if (btn_u and ("start=series_" in btn_u or "start=movie_" in btn_u or "start=all_" in btn_u or "start=files_" in btn_u)) or \
               ("download" in btn_txt.lower() or "click here" in btn_txt.lower() or "c l i c k" in btn_txt.lower() or "ԃσɯɳʅσαԃ" in btn_txt):
                found_idx = r_idx
                break
        if found_idx != -1:
            break

    if found_idx != -1:
        # Update existing download row to single full-width button
        rows[found_idx] = [download_btn]
    else:
        # Append as a separate final full-width row
        rows.append([download_btn])

    logger.info(f"[ANNOUNCEMENT BUTTON] attached=True")
    return InlineKeyboardMarkup(rows)


def _get_announcement_clients_and_tokens(client=None, bot_token: str = None) -> tuple[list, list[str]]:
    """Collect deduplicated candidate Pyrogram clients and Bot API tokens for announcement channel posting."""
    import info
    from utils import get_all_delivery_bots

    clients = []
    seen_cids = set()
    candidates = [
        client,
        getattr(temp, "BOT", None),
        getattr(temp, "MAIN_BOT", None),
        getattr(temp, "CHILD_BOT", None),
        *(get_all_delivery_bots() or [])
    ]
    for c in candidates:
        if not c:
            continue
        obj_id = id(c)
        if obj_id not in seen_cids:
            seen_cids.add(obj_id)
            clients.append(c)

    tokens = []
    seen_toks = set()
    def _add_tok(tok):
        if tok and str(tok).strip() and str(tok).strip() not in seen_toks:
            seen_toks.add(str(tok).strip())
            tokens.append(str(tok).strip())

    _add_tok(bot_token)
    for c in clients:
        _add_tok(getattr(c, "bot_token", None) or getattr(c, "_bot_token", None))
    for dinfo in (getattr(temp, "DELIVERY_BOT_INFO", {}) or {}).values():
        if isinstance(dinfo, dict):
            _add_tok(dinfo.get("token"))
    _add_tok(getattr(info, "BOT_TOKEN", ""))
    _add_tok(os.environ.get("BOT_TOKEN", ""))
    _add_tok(getattr(temp, "BOT_TOKEN", ""))
    return clients, tokens


async def send_announcement_sticker(client: Client, chat_id: int | str, sticker_id: str = None) -> bool:
    """
    Sends the configured divider sticker to the announcement channel.
    Tries all available Pyrogram clients and Bot API tokens.
    """
    import info
    stk_id = sticker_id or getattr(info, "ANNOUNCEMENT_STICKER_ID", "CAACAgUAAxkBAAESMk5q9hkLY_fO05bJ3hVEUlQBT--WSwAC8QIAAudAgFUqxt2NVqeaJT0E")
    if not stk_id or not chat_id:
        return False

    cid = int(chat_id) if str(chat_id).lstrip("-").isdigit() else str(chat_id)
    clients, tokens = _get_announcement_clients_and_tokens(client=client)

    for c in clients:
        try:
            await c.send_sticker(chat_id=cid, sticker=stk_id)
            logger.info(f"[ANNOUNCEMENT STICKER] Sent via Pyrogram to {cid}")
            return True
        except Exception as pe:
            logger.warning(f"[ANNOUNCEMENT STICKER PYROGRAM FAILED] {pe}")

    try:
        import aiohttp
        async with aiohttp.ClientSession() as sess:
            for bot_tok in tokens:
                try:
                    url = f"https://api.telegram.org/bot{bot_tok}/sendSticker"
                    payload = {"chat_id": cid, "sticker": stk_id}
                    async with sess.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                        data = await resp.json()
                        if data.get("ok"):
                            logger.info(f"[ANNOUNCEMENT STICKER] Sent via Bot API HTTP to {cid}")
                            return True
                        else:
                            logger.warning(f"[ANNOUNCEMENT STICKER HTTP ERROR] {data.get('description')}")
                except Exception as he:
                    logger.warning(f"[ANNOUNCEMENT STICKER HTTP EXCEPTION] {he}")
    except Exception as he:
        logger.warning(f"[ANNOUNCEMENT STICKER HTTP SESSION ERROR] {he}")

    return False


async def send_announcement_media(
    client: Client,
    chat_id: int | str,
    media,
    caption: str,
    reply_markup: InlineKeyboardMarkup = None
):
    """
    Sends announcement message with media (photo/video/animation/document) and caption + inline button attached,
    falling back across available bot clients, default poster, and text message if media or permissions fail.
    """
    import info
    clients, _ = _get_announcement_clients_and_tokens(client=client)
    default_poster = getattr(info, "DEFAULT_POSTER", None) or "https://files.catbox.moe/zck4ym.jpg"

    for c in clients:
        sent_msg = None
        if media:
            m_str = str(media).lower()
            if m_str.endswith((".mp4", ".mkv", ".mov", ".webm")):
                try:
                    sent_msg = await c.send_video(
                        chat_id=chat_id,
                        video=media,
                        caption=caption,
                        reply_markup=reply_markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                except Exception as e:
                    logger.warning(f"[ANNOUNCEMENT VIDEO FAILED] {e} - falling back")
            elif m_str.endswith(".gif"):
                try:
                    sent_msg = await c.send_animation(
                        chat_id=chat_id,
                        animation=media,
                        caption=caption,
                        reply_markup=reply_markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                except Exception as e:
                    logger.warning(f"[ANNOUNCEMENT ANIMATION FAILED] {e} - falling back")
            else:
                try:
                    sent_msg = await c.send_photo(
                        chat_id=chat_id,
                        photo=media,
                        caption=caption,
                        reply_markup=reply_markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                except Exception as pe:
                    logger.warning(f"[ANNOUNCEMENT PHOTO FAILED] {pe} - trying default poster/document")
                    if str(media) != str(default_poster):
                        try:
                            sent_msg = await c.send_photo(
                                chat_id=chat_id,
                                photo=default_poster,
                                caption=caption,
                                reply_markup=reply_markup,
                                parse_mode=enums.ParseMode.HTML
                            )
                        except Exception:
                            pass
                    if not sent_msg:
                        try:
                            sent_msg = await c.send_document(
                                chat_id=chat_id,
                                document=media,
                                caption=caption,
                                reply_markup=reply_markup,
                                parse_mode=enums.ParseMode.HTML
                            )
                        except Exception as de:
                            logger.warning(f"[ANNOUNCEMENT DOCUMENT FAILED] {de}")

        if not sent_msg:
            try:
                sent_msg = await c.send_message(
                    chat_id=chat_id,
                    text=caption,
                    reply_markup=reply_markup,
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception as me:
                logger.warning(f"[ANNOUNCEMENT TEXT SEND FAILED via client] {me}")

        if sent_msg:
            return sent_msg

    return None


async def send_styled_announcement_via_bot_api(
    chat_id: int | str,
    media: str | None,
    caption: str,
    download_url: str,
    button_text: str = None,
    style: str = "primary",
    client: Client = None,
    bot_token: str = None
) -> dict | None:
    """
    Directly posts the announcement via Telegram Bot API HTTP endpoint (sendPhoto / sendVideo / sendAnimation / sendMessage)
    with reply_markup containing {"style": "primary"}. Tries all available bot tokens and falls back to default poster or text.
    """
    import aiohttp
    import info

    _, tokens = _get_announcement_clients_and_tokens(client=client, bot_token=bot_token)
    if not tokens:
        logger.error(f"[TELEGRAM BUTTON STYLE API] BOT_TOKEN missing for direct send. chat_id={chat_id}")
        return None

    btn_text = button_text or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT", "ԃσɯɳʅσαԃ ɱσʋιҽ")
    btn_style = style or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE", "primary")
    default_poster = getattr(info, "DEFAULT_POSTER", None) or "https://files.catbox.moe/zck4ym.jpg"

    styled_markup = {
        "inline_keyboard": [[{"text": btn_text, "url": download_url, "style": btn_style}]]
    } if download_url else None
    plain_markup = {
        "inline_keyboard": [[{"text": btn_text, "url": download_url}]]
    } if download_url else None

    logger.info(
        f"[ANNOUNCEMENT FINAL BUTTON]\n"
        f"text={btn_text}\n"
        f"url={download_url}\n"
        f"style={btn_style}"
    )

    cid = int(chat_id) if str(chat_id).lstrip("-").isdigit() else str(chat_id)

    attempts = []
    m_str = str(media or "").strip().lower()
    is_valid_media = bool(media and (m_str.startswith("http://") or m_str.startswith("https://") or (len(str(media)) > 20 and not m_str.startswith(("/", "\\")))))
    if is_valid_media:
        if m_str.endswith((".mp4", ".mkv", ".mov", ".webm")):
            attempts.append(("sendVideo", {"chat_id": cid, "video": str(media), "caption": caption, "parse_mode": "HTML"}))
        elif m_str.endswith(".gif"):
            attempts.append(("sendAnimation", {"chat_id": cid, "animation": str(media), "caption": caption, "parse_mode": "HTML"}))
        else:
            attempts.append(("sendPhoto", {"chat_id": cid, "photo": str(media), "caption": caption, "parse_mode": "HTML"}))
    if str(media or "").strip() != str(default_poster):
        attempts.append(("sendPhoto", {"chat_id": cid, "photo": default_poster, "caption": caption, "parse_mode": "HTML"}))
    attempts.append(("sendMessage", {"chat_id": cid, "text": caption, "parse_mode": "HTML"}))

    async with aiohttp.ClientSession() as session:
        for bot_tok in tokens:
            token_perm_denied = False
            for method, base_payload in attempts:
                if token_perm_denied:
                    break
                for mk_variant in ([styled_markup, plain_markup] if styled_markup else [None]):
                    payload = dict(base_payload)
                    if mk_variant:
                        payload["reply_markup"] = mk_variant
                    api_url = f"https://api.telegram.org/bot{bot_tok}/{method}"
                    try:
                        async with session.post(api_url, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                            status = resp.status
                            res_json = await resp.json()
                            telegram_ok = res_json.get("ok", False)
                            telegram_desc = res_json.get("description", "Success" if telegram_ok else "Unknown error")
                            if telegram_ok:
                                logger.info(f"[ANNOUNCEMENT BUTTON STYLE SUCCESS] method={method} style={btn_style} msg_id={res_json.get('result', {}).get('message_id')}")
                                res_json["_used_bot_token"] = bot_tok
                                return res_json
                            logger.warning(f"[TELEGRAM BUTTON STYLE API REJECTED] method={method} status={status} description={telegram_desc}")
                            desc_low = str(telegram_desc).lower()
                            if status in (401, 403) or any(x in desc_low for x in ("chat not found", "not enough rights", "not a member", "kicked", "forbidden", "need administrator rights", "unauthorized")):
                                token_perm_denied = True
                                break
                            # Only retry plain_markup if style/button itself caused rejection; otherwise move to fallback media/text
                            if mk_variant is styled_markup and any(x in desc_low for x in ("style", "reply_markup", "button")):
                                continue
                            break
                    except Exception as e:
                        logger.error(f"[TELEGRAM BUTTON STYLE API ERROR] method={method} error={e}")
                        break
    return None


async def apply_telegram_bot_api_reply_markup(
    chat_id: int | str,
    message_id: int,
    download_url: str,
    existing_markup: InlineKeyboardMarkup | list = None,
    style: str = "primary",
    button_text: str = None,
    bot_token: str = None,
    client: Client = None
) -> dict:
    """
    Applies the styled inline download button directly via Telegram Bot API HTTP endpoint (editMessageReplyMarkup)
    to ensure the native Telegram button style (e.g. style="primary") is accepted and rendered by Telegram.
    """
    import aiohttp
    import info
    bot_tok = (
        bot_token
        or getattr(client, "bot_token", None)
        or getattr(client, "_bot_token", None)
        or getattr(info, "BOT_TOKEN", "")
        or os.environ.get("BOT_TOKEN", "")
        or getattr(temp, "BOT_TOKEN", "")
    )

    btn_text = button_text or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT", "ԃσɯɳʅσαԃ ɱσʋιҽ")
    btn_style = style or getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE", "primary")

    if not bot_tok:
        logger.error(f"[ANNOUNCEMENT BUTTON API DEBUG] BOT_TOKEN missing. chat_id={chat_id} message_id={message_id}")
        return {"ok": False, "description": "BOT_TOKEN missing"}

    # Build exact single row with button
    download_btn_dict = {
        "text": btn_text,
        "url": download_url,
        "style": btn_style
    }

    raw_keyboard = []
    if existing_markup:
        if isinstance(existing_markup, InlineKeyboardMarkup):
            for row in (existing_markup.inline_keyboard or []):
                raw_row = []
                for b in row:
                    b_dict = {"text": getattr(b, "text", "")}
                    if getattr(b, "url", None):
                        b_dict["url"] = b.url
                    elif getattr(b, "callback_data", None):
                        b_dict["callback_data"] = b.callback_data.decode("utf-8") if isinstance(b.callback_data, bytes) else str(b.callback_data)
                    raw_row.append(b_dict)
                raw_keyboard.append(raw_row)
        elif isinstance(existing_markup, list):
            for row in existing_markup:
                raw_row = []
                for b in (row if isinstance(row, list) else [row]):
                    if isinstance(b, dict):
                        raw_row.append(b)
                    else:
                        b_dict = {"text": getattr(b, "text", "")}
                        if getattr(b, "url", None):
                            b_dict["url"] = b.url
                        elif getattr(b, "callback_data", None):
                            b_dict["callback_data"] = b.callback_data.decode("utf-8") if isinstance(b.callback_data, bytes) else str(b.callback_data)
                        raw_row.append(b_dict)
                raw_keyboard.append(raw_row)

    found_idx = -1
    for r_idx, row in enumerate(raw_keyboard):
        for b_dict in row:
            u = b_dict.get("url", "")
            t = b_dict.get("text", "")
            if (u and ("start=series_" in u or "start=movie_" in u or "start=all_" in u or "start=files_" in u)) or \
               ("download" in t.lower() or "click here" in t.lower() or "c l i c k" in t.lower() or "ԃσɯɳʅσαԃ" in t):
                found_idx = r_idx
                break
        if found_idx != -1:
            break

    if found_idx != -1:
        raw_keyboard[found_idx] = [download_btn_dict]
    else:
        raw_keyboard.append([download_btn_dict])

    payload = {
        "chat_id": int(chat_id) if str(chat_id).lstrip("-").isdigit() else str(chat_id),
        "message_id": int(message_id),
        "reply_markup": {
            "inline_keyboard": raw_keyboard
        }
    }

    api_url = f"https://api.telegram.org/bot{bot_tok}/editMessageReplyMarkup"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(api_url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                status = resp.status
                res_json = await resp.json()
                telegram_ok = res_json.get("ok", False)
                telegram_desc = res_json.get("description", "Success" if telegram_ok else "Unknown error")

                logger.info(
                    f"[ANNOUNCEMENT BUTTON API DEBUG]\n"
                    f"chat_id={chat_id}\n"
                    f"message_id={message_id}\n"
                    f"button_text={btn_text}\n"
                    f"button_style={btn_style}\n"
                    f"download_url={download_url}\n"
                    f"payload={payload}\n"
                    f"http_status={status}\n"
                    f"telegram_ok={telegram_ok}\n"
                    f"telegram_description={telegram_desc}"
                )

                if telegram_ok:
                    logger.info(f"[ANNOUNCEMENT BUTTON STYLE SUCCESS] style={btn_style} message_id={message_id}")
                else:
                    logger.warning(f"[ANNOUNCEMENT BUTTON API ERROR] status={status} description={telegram_desc}")

                return res_json
    except Exception as e:
        logger.error(
            f"[ANNOUNCEMENT BUTTON API DEBUG]\n"
            f"chat_id={chat_id}\n"
            f"message_id={message_id}\n"
            f"button_text={btn_text}\n"
            f"button_style={btn_style}\n"
            f"download_url={download_url}\n"
            f"payload={payload}\n"
            f"http_status=Exception\n"
            f"telegram_ok=False\n"
            f"telegram_description={e}"
        )
        return {"ok": False, "description": str(e)}


def _truncate_text(text: str, max_len: int) -> str:
    """Truncates text with an ellipsis when it exceeds max_len characters."""
    s = str(text or "")
    if len(s) <= max_len:
        return s
    return s[: max(0, max_len - 3)].rstrip() + "..."


def _build_announcement_caption(
    emoji: str,
    label: str,
    title: str,
    year: str,
    lang_str: str,
    qual_str: str,
    max_len: int = 1020,
) -> str:
    """Builds an HTML announcement caption capped safely under Telegram's 1024-char sendPhoto limit."""
    clean_year = html.escape(year if year and year != "N/A" else "N/A")
    title_limit, lang_limit, qual_limit = 180, 200, 200
    for _ in range(4):
        caption = (
            f"{emoji} <b>{label}:</b> <code>{html.escape(_truncate_text(title, title_limit))}</code>\n"
            f"📅 <b>Year:</b> <code>{clean_year}</code>\n"
            f"🌐 <b>Languages:</b> <code>{html.escape(_truncate_text(lang_str, lang_limit))}</code>\n"
            f"💿 <b>Quality:</b> <code>{html.escape(_truncate_text(qual_str, qual_limit))}</code>\n\n"
            f"<blockquote>⚡ <b>Click Download button below to get files!</b></blockquote>"
        )
        if len(caption) <= max_len:
            return caption
        title_limit = max(60, title_limit // 2)
        lang_limit = max(60, lang_limit // 2)
        qual_limit = max(60, qual_limit // 2)
    return caption[:max_len]


async def announce_filter_created(client: Client, filter_type: str = "series", filter_id: str = None, force: bool = False) -> bool:
    """
    Sends an announcement message/photo to the configured announcement channel.
    Tracks sent state to avoid duplicate broadcasts unless force=True.
    """
    from database.series_db import (
        get_announcement_channel,
        is_announcement_sent,
        save_announcement,
        get_series,
        get_super_movie,
        list_series_languages,
        series_col,
        super_movies_col
    )
    from bson import ObjectId
    import info

    if not filter_id:
        return False

    channel_id = await get_announcement_channel()
    if not channel_id:
        logger.warning(f"[ANNOUNCEMENT] Channel not configured for {filter_type}:{filter_id}")
        return False

    ann_key = f"{filter_type}:{filter_id}"
    if not force and await is_announcement_sent(ann_key, filter_type=filter_type, filter_id=str(filter_id)):
        logger.info(f"[ANNOUNCEMENT SKIPPED] Already sent for {ann_key}")
        return True

    # Always link announcement download buttons to Child/Delivery Bot (never GDBOT)
    try:
        from utils import get_delivery_bot_username
        bot_username = get_delivery_bot_username()
    except Exception:
        bot_username = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    btn_style = getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE", "primary")
    btn_text = getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT", "📥 Download") or "📥 Download"

    try:
        if filter_type == "series":
            series = await get_series(filter_id)
            if not series:
                try:
                    series = await series_col.find_one({"_id": ObjectId(filter_id)})
                except Exception:
                    pass
            if not series:
                logger.warning(f"[ANNOUNCEMENT] Series not found id={filter_id}")
                return False

            name = series.get("name", "Series")
            year = str(series.get("year", ""))
            poster = series.get("poster")
            if not poster or str(poster).upper() == "N/A":
                try:
                    from info import DEFAULT_POSTER
                    poster = DEFAULT_POSTER
                except Exception:
                    poster = "https://files.catbox.moe/zck4ym.jpg"

            langs = await list_series_languages(str(filter_id))
            if not langs:
                langs = series.get("languages", [])
            lang_str = ", ".join(langs) if langs else "All Languages"

            quals = series.get("qualities", [])
            qual_str = ", ".join(quals) if quals else "720p, 1080p"

            download_url = f"https://t.me/{bot_username}?start=series_{filter_id}" if filter_id else None
            logger.info(
                f"[ANNOUNCEMENT PATH]\n"
                f"function=announce_filter_created\n"
                f"filter_type={filter_type}\n"
                f"filter_id={filter_id}\n"
                f"download_url={download_url}\n"
                f"button_style={btn_style}"
            )
            markup = build_announcement_download_keyboard(
                download_url=download_url,
                existing_markup=None,
                content_id=str(filter_id),
                filter_type="series",
                button_text=btn_text
            )

            caption = _build_announcement_caption("📺", "Series", name, year, lang_str, qual_str)

        elif filter_type == "movie":
            movie = await get_super_movie(filter_id)
            if not movie:
                try:
                    movie = await super_movies_col.find_one({"_id": ObjectId(filter_id)})
                except Exception:
                    pass
            if not movie:
                logger.warning(f"[ANNOUNCEMENT] Movie not found id={filter_id}")
                return False

            title = movie.get("title", "Movie")
            year = str(movie.get("year", ""))
            poster = movie.get("poster")
            if not poster or str(poster).upper() == "N/A":
                try:
                    from info import DEFAULT_POSTER
                    poster = DEFAULT_POSTER
                except Exception:
                    poster = "https://files.catbox.moe/zck4ym.jpg"
            langs = movie.get("languages", [])
            lang_str = ", ".join(langs) if langs else "Multi"
            qualities = movie.get("qualities", [])
            qual_str = ", ".join(qualities) if qualities else "1080p, 720p, 480p"

            download_url = f"https://t.me/{bot_username}?start=movie_{filter_id}" if filter_id else None
            logger.info(
                f"[ANNOUNCEMENT PATH]\n"
                f"function=announce_filter_created\n"
                f"filter_type={filter_type}\n"
                f"filter_id={filter_id}\n"
                f"download_url={download_url}\n"
                f"button_style={btn_style}"
            )
            markup = build_announcement_download_keyboard(
                download_url=download_url,
                existing_markup=None,
                content_id=str(filter_id),
                filter_type="movie",
                button_text=btn_text
            )

            caption = _build_announcement_caption("🎬", "Movie", title, year, lang_str, qual_str)
        else:
            return False

        cid_int = int(channel_id) if str(channel_id).lstrip("-").isdigit() else str(channel_id)

        # Send divider sticker before posting announcement
        try:
            await send_announcement_sticker(client, cid_int)
            await asyncio.sleep(0.5)
        except Exception as se:
            logger.warning(f"[ANNOUNCEMENT STICKER SEND ERROR]: {se}")

        # 1. First attempt: Direct Send via Telegram Bot API HTTP with primary styled button in initial message
        direct_send_res = None
        if download_url:
            direct_send_res = await send_styled_announcement_via_bot_api(
                chat_id=cid_int,
                media=poster,
                caption=caption,
                download_url=download_url,
                button_text=btn_text,
                style=btn_style,
                client=client
            )

        if direct_send_res and direct_send_res.get("ok"):
            msg_id = direct_send_res.get("result", {}).get("message_id")
            if msg_id:
                await save_announcement(
                    filter_id=str(filter_id),
                    channel_id=cid_int,
                    message_id=msg_id,
                    filter_type=filter_type
                )
                logger.info(
                    f"[ANNOUNCEMENT SENT DIRECT HTTP]\n"
                    f"message_id={msg_id}\n"
                    f"style={btn_style}\n"
                    f"filter_type={filter_type}\n"
                    f"download_url={download_url}"
                )
                return True

        # 2. Fallback attempt: Send via Pyrogram MTProto then apply style via Bot API HTTP editMessageReplyMarkup
        sent_msg = await send_announcement_media(
            client=client,
            chat_id=cid_int,
            media=poster,
            caption=caption,
            reply_markup=None
        )

        if sent_msg:
            if download_url:
                api_success = False
                send_client = getattr(sent_msg, "_client", None) or client
                try:
                    res = await apply_telegram_bot_api_reply_markup(
                        chat_id=cid_int,
                        message_id=sent_msg.id,
                        download_url=download_url,
                        existing_markup=None,
                        style=btn_style,
                        button_text=btn_text,
                        client=send_client
                    )
                    api_success = res.get("ok", False)
                except Exception as api_err:
                    logger.warning(f"[ANNOUNCEMENT STYLE API FAILED] {api_err}")

                # If Bot API call was not successful, attach Pyrogram markup
                if not api_success:
                    markup_client = getattr(sent_msg, "_client", None) or client
                    for mc in ([markup_client] + _get_announcement_clients_and_tokens(client=client)[0]):
                        try:
                            await mc.edit_message_reply_markup(
                                chat_id=cid_int,
                                message_id=sent_msg.id,
                                reply_markup=markup
                            )
                            break
                        except Exception as pe:
                            logger.warning(f"[FALLBACK PYROGRAM MARKUP FAILED] {pe}")

            await save_announcement(
                filter_id=str(filter_id),
                channel_id=cid_int,
                message_id=sent_msg.id,
                filter_type=filter_type
            )
            logger.info(
                f"[ANNOUNCEMENT SENT]\n"
                f"message_id={sent_msg.id}\n"
                f"style={btn_style}\n"
                f"filter_type={filter_type}\n"
                f"download_url={download_url}"
            )
            return True
        return False
    except Exception as e:
        logger.exception(f"[ANNOUNCEMENT BROADCAST ERROR] {e}")
        return False



# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  
# ─── /viewseries & /viewmovies —” FILTER MANAGERS ──────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  

async def send_filter_manager(query_or_message, ftype: str = "series", page: int = 0):
    """
    Renders the Series / Super Movie Filter Manager without any close button.
    Supports tab switching and pagination.
    """
    from database.series_db import series_col, super_movies_col
    from pyrogram.types import CallbackQuery

    series_count = await series_col.count_documents({"status": {"$ne": "deleted"}})
    movies_count = await super_movies_col.count_documents({"status": {"$ne": "deleted"}})

    tab_row = [
        InlineKeyboardButton(
            f"📺 Series ({series_count})" if ftype == "series" else f"Series ({series_count})",
            callback_data="vser#ser#0"
        ),
        InlineKeyboardButton(
            f"🎬 Movies ({movies_count})" if ftype == "movies" else f"Movies ({movies_count})",
            callback_data="vser#mov#0"
        )
    ]
    rows = [tab_row]
    page_size = 8

    if ftype == "series":
        cursor = series_col.find({"status": {"$ne": "deleted"}}).sort("created_at", -1).skip(page * page_size).limit(page_size)
        items = [doc async for doc in cursor]
        total_items = series_count

        for s in items:
            s_name = s.get("name", "Series")
            s_id = str(s["_id"])
            rows.append([
                InlineKeyboardButton(
                    f"📺 {s_name}",
                    callback_data=f"edser#{s_id}"
                )
            ])

        nav_row = []
        if page > 0:
            nav_row.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"vser#ser#{page - 1}"))
        if (page + 1) * page_size < total_items:
            nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"vser#ser#{page + 1}"))
        if nav_row:
            rows.append(nav_row)

        header_text = (
            "📺 <b>SERIES FILTER MANAGER</b>\n\n"
            f"Total Series: <b>{series_count}</b> (Page {page + 1})\n"
            "Select a series below to view/edit:"
        )

    else:
        cursor = super_movies_col.find({"status": {"$ne": "deleted"}}).sort("created_at", -1).skip(page * page_size).limit(page_size)
        items = [doc async for doc in cursor]
        total_items = movies_count

        for m in items:
            m_title = m.get("title", "Movie")
            m_year = m.get("year", "")
            m_id = str(m["_id"])
            label = f"🎬 {m_title} ({m_year})" if m_year and m_year != "N/A" else f"🎬 {m_title}"
            rows.append([
                InlineKeyboardButton(
                    label,
                    callback_data=f"emovie_select#{m_id}"
                )
            ])

        nav_row = []
        if page > 0:
            nav_row.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"vser#mov#{page - 1}"))
        if (page + 1) * page_size < total_items:
            nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"vser#mov#{page + 1}"))
        if nav_row:
            rows.append(nav_row)

        header_text = (
            "🎬 <b>MOVIE FILTER MANAGER</b>\n\n"
            f"Total Movies: <b>{movies_count}</b> (Page {page + 1})\n"
            "Select a movie below to view/edit:"
        )

    markup = InlineKeyboardMarkup(rows)

    if isinstance(query_or_message, CallbackQuery):
        try:
            await query_or_message.message.edit_text(header_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
    else:
        await query_or_message.reply_text(header_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


@Client.on_message(filters.command(["viewseries", "view_series", "serieslist"]), group=-1)
async def cmd_view_series(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    is_authorized = _is_admin(uid)
    if not is_authorized and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        try:
            member = await message.chat.get_member(uid)
            if member and member.status in [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]:
                is_authorized = True
        except Exception:
            pass
    if not is_authorized:
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import series_col
    count = await series_col.count_documents({"status": {"$ne": "deleted"}})
    if count == 0:
        logger.info("[VIEW FILTERS EMPTY]\ntype=series")
    else:
        logger.info(f"[VIEW SERIES]\nuser_id={uid}\ncount={count}")

    await send_filter_manager(message, ftype="series", page=0)


@Client.on_message(filters.command(["viewmovies", "view_movies", "movieslist", "movielist"]), group=-1)
async def cmd_view_movies(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    is_authorized = _is_admin(uid)
    if not is_authorized and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        try:
            member = await message.chat.get_member(uid)
            if member and member.status in [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]:
                is_authorized = True
        except Exception:
            pass
    if not is_authorized:
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import super_movies_col
    count = await super_movies_col.count_documents({"status": {"$ne": "deleted"}})
    if count == 0:
        logger.info("[VIEW FILTERS EMPTY]\ntype=movie")
    else:
        logger.info(f"[VIEW MOVIES]\nuser_id={uid}\ncount={count}")

    await send_filter_manager(message, ftype="movies", page=0)


@Client.on_message(filters.command(["add_sub", "addsubtitle", "add_subtitle", "addsub"]), group=-1)
async def cmd_add_subtitle(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not _is_admin(uid):
        return await message.reply_text("❌ You are not authorized to use this command.")

    args = message.text.split(None, 1)
    if len(args) > 1:
        query_title = args[1].strip()
        from database.series_db import search_super_movies
        matched = await search_super_movies(query_title)
        if not matched:
            return await message.reply_text(
                f"❌ <b>No movie filter found for:</b> <code>{html.escape(query_title)}</code>\n\n"
                f"Please check the name or use /viewmovies.",
                parse_mode=enums.ParseMode.HTML
            )
        if len(matched) == 1:
            m = matched[0]
            mid_str = str(m.get("_id"))
            m_title = m.get("title", "Movie")
            m_year = str(m.get("year", ""))
            from utils import set_wizard_session
            set_wizard_session(
                uid,
                workflow="MOVIE_ADD_SUBTITLE",
                state="WAIT_CHANNEL_LINK",
                data={"movie_id": mid_str, "title": m_title, "year": m_year},
                chat_id=message.chat.id
            )
            return await message.reply_text(
                f"📝 <b>Add Subtitle (SRT)</b>\n\n"
                f"🎬 <b>Selected Movie:</b> <code>{html.escape(m_title)} ({m_year})</code>\n\n"
                f"📎 <b>Please send the Telegram Channel link containing the .srt file:</b>\n"
                f"<i>Example:</i> <code>https://t.me/c/1234567890/10</code> or <code>https://t.me/channel/10</code>",
                parse_mode=enums.ParseMode.HTML
            )
        else:
            buttons = []
            for m in matched[:10]:
                mid_str = str(m.get("_id"))
                m_title = m.get("title", "Movie")
                m_year = str(m.get("year", ""))
                buttons.append([InlineKeyboardButton(f"🎬 {m_title} ({m_year})", callback_data=f"emov#add_sub#{mid_str}")])
            return await message.reply_text(
                f"🔍 <b>Multiple movies found for '{html.escape(query_title)}'.</b>\n"
                f"Please select the exact movie and year:",
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode=enums.ParseMode.HTML
            )
    else:
        from utils import set_wizard_session
        set_wizard_session(
            uid,
            workflow="ADD_SUB_SELECT_MOVIE",
            state="WAIT_MOVIE_NAME",
            data={},
            chat_id=message.chat.id
        )
        return await message.reply_text(
            "📝 <b>Add Movie Subtitle</b>\n\n"
            "🎬 <b>Please send the Movie Name:</b>",
            parse_mode=enums.ParseMode.HTML
        )



@Client.on_callback_query(filters.regex(r"^vser#"))
async def cb_vser(client: Client, query: CallbackQuery):
    await query.answer()
    parts = query.data.split("#")
    if len(parts) >= 3:
        ftype = "series" if parts[1] == "ser" else "movies"
        try:
            page = int(parts[2])
        except ValueError:
            page = 0
        return await send_filter_manager(query, ftype=ftype, page=page)


@Client.on_callback_query(filters.regex(r"^edser#"))
async def cb_edser(client: Client, query: CallbackQuery):
    try:
        await query.answer("Opening Series...")
    except Exception:
        pass

    logger.info("[VIEW SERIES EDIT] callback=%s", query.data)
    is_admin = False
    if query.message and query.message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        admin_list = await client.get_chat_members(query.message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS)
        is_admin = any(admin.user.id == query.from_user.id for admin in admin_list if admin.user)
    else:
        is_admin = query.from_user.id in ADMINS
    if not is_admin:
        return await query.answer("❌ You are not authorized.", show_alert=True)
    
    uid = query.from_user.id
    from utils import temp
    from database.series_db import get_series, delete_series_filter, delete_announcement, series_col
    from bson import ObjectId

    if query.data.startswith("edser#ano#"):
        series_id = query.data.split("#")[2]
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("❌ Series not found.", show_alert=True)
        channel_id = await get_announcement_channel()
        if not channel_id:
            return await query.message.reply_text(
                "⚠️ <b>Announcement channel is not configured.</b>\n\n"
                "Use:\n<code>/add_ano &lt;channel_id&gt;</code>",
                parse_mode=enums.ParseMode.HTML
            )
        logger.info(f"[MANUAL ANNOUNCEMENT]\ntype=series\nfilter_id={series_id}")
        try:
            success = await announce_filter_created(client, filter_type="series", filter_id=str(series_id), force=True)
            if success:
                logger.info(f"[MANUAL ANNOUNCEMENT SUCCESS]\ntype=series\nfilter_id={series_id}\nchannel={channel_id}")
                await query.answer("📢 Series announcement sent successfully!", show_alert=True)
                await query.message.reply_text(
                    "✅ <b>Series announcement sent successfully.</b>",
                    parse_mode=enums.ParseMode.HTML
                )
            else:
                await query.answer("❌ Failed to send announcement.", show_alert=True)
        except Exception as e:
            logger.error(f"[MANUAL ANNOUNCEMENT ERROR]\ntype=series\nfilter_id={series_id}\nerror={e}")
            await query.answer(f"❌ Error: {e}", show_alert=True)
        return

    if query.data.startswith("edser#delete#"):
        series_id = query.data.split("#")[2]
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("❌ Series not found.", show_alert=True)
        series_name = exact.get("name", "Unknown Series")
        confirm_markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Confirm Delete", callback_data=f"edser#delete_confirm#{series_id}")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"edser#delete_cancel#{series_id}")]
        ])
        return await query.message.edit_text(
            f"⚠️ <b>Delete Series Filter?</b>\n\n"
            f"🎬 <b>{series_name}</b>\n\n"
            f"This will remove the Series Filter.",
            reply_markup=confirm_markup,
            parse_mode=enums.ParseMode.HTML
        )

    if query.data.startswith("edser#delete_cancel#"):
        series_id = query.data.split("#")[2]
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("❌ Series not found.", show_alert=True)
        temp.SERIES_WIZARD[uid] = {
            "mode": "edit",
            "state": S_DONE,
            "name": exact["name"],
            "year": exact.get("year", ""),
            "genre": exact.get("genre", ""),
            "description": exact.get("description", ""),
            "poster": exact.get("poster", ""),
            "languages": exact.get("languages", []),
            "seasons": exact.get("seasons", []),
            "qualities": exact.get("qualities", []),
            "series_id": str(exact["_id"]),
            "season_modes": exact.get("season_modes", {}),
            "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
            "batch_data": None,
            "from_viewseries": True
        }
        wiz = temp.SERIES_WIZARD[uid]
        await query.message.edit_text(
            _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
            reply_markup=_config_menu_keyboard(series_id, True),
            parse_mode=enums.ParseMode.HTML,
        )
        return await query.answer("Deletion cancelled.")

    if query.data.startswith("edser#delete_confirm#"):
        series_id = query.data.split("#")[2]
        logger.info(f"[DELETE SERIES]\nseries_id={series_id}\nuser_id={uid}")
        exact = await get_series(series_id)
        series_name = exact.get("name", "Unknown Series") if exact else "Series"
        await delete_series_filter(series_id)
        try:
            await delete_announcement(f"series:{series_id}")
            await delete_announcement(str(series_id))
        except Exception:
            pass
        temp.SERIES_WIZARD.pop(uid, None)
        logger.info(f"[DELETE SERIES SUCCESS]\nseries_id={series_id}")
        await query.answer("✅ Series Filter Deleted Completely from Database.", show_alert=True)
        return await send_filter_manager(query, ftype="series", page=0)

    parts = query.data.split("#")
    series_id = parts[-1].strip()
    if not series_id:
        return await query.answer("❌ Invalid Series ID.", show_alert=True)

    exact = await get_series(series_id)
    if not exact and ObjectId.is_valid(series_id):
        try:
            exact = await series_col.find_one({"_id": ObjectId(series_id)})
        except Exception:
            pass

    if not exact:
        return await query.answer("❌ Series not found. Please refresh /viewseries.", show_alert=True)

    temp.SERIES_WIZARD[uid] = {
        "mode": "edit",
        "state": S_DONE,
        "name": exact["name"],
        "year": exact.get("year", ""),
        "genre": exact.get("genre", ""),
        "description": exact.get("description", ""),
        "poster": exact.get("poster", ""),
        "languages": exact.get("languages", []),
        "seasons": exact.get("seasons", []),
        "qualities": exact.get("qualities", []),
        "series_id": str(exact["_id"]),
        "season_modes": exact.get("season_modes", {}),
        "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
        "batch_data": None,
        "from_viewseries": True
    }

    wiz = temp.SERIES_WIZARD[uid]
    logger.info(
        f"[VIEW FILTER CLICK]\n"
        f"type=series\n"
        f"filter_id={series_id}\n"
        f"user_id={uid}\n\n"
        f"[VIEW FILTER OPEN]\n"
        f"type=series\n"
        f"filter_id={series_id}\n"
        f"name={exact.get('name')}"
    )

    await query.message.edit_text(
        _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
        reply_markup=_config_menu_keyboard(wiz.get("series_id"), True),
        parse_mode=enums.ParseMode.HTML,
    )


@Client.on_callback_query(filters.regex(r"^(?:emovie_select|edmov|emov)#"))
async def cb_movie_management(client: Client, query: CallbackQuery):
    data = query.data
    if not data.startswith("emov#ano#"):
        try:
            await query.answer("Opening Movie...")
        except Exception:
            pass

    uid = query.from_user.id
    is_admin = False
    if query.message and query.message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        admin_list = await client.get_chat_members(query.message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS)
        is_admin = any(admin.user.id == query.from_user.id for admin in admin_list if admin.user)
    else:
        is_admin = query.from_user.id in ADMINS
    if not is_admin:
        return await query.answer("❌ You are not authorized.", show_alert=True)

    from database.series_db import super_movies_col, get_super_movie, sync_existing_movie_filter, delete_announcement
    from bson import ObjectId

    if data == "emov#back":
        logger.info(f"[VIEW FILTER BACK]\ntype=movie\nuser_id={uid}")
        return await send_filter_manager(query, ftype="movies", page=0)

    if data.startswith("emov#ano#"):
        movie_id = data.split("#")[2]
        success = await announce_filter_created(client, filter_type="movie", filter_id=str(movie_id), force=True)
        if success:
            await query.answer("📢 Movie announcement sent successfully!", show_alert=True)
            await query.message.reply_text("✅ <b>Movie announcement sent successfully.</b>", parse_mode=enums.ParseMode.HTML)
        else:
            await query.answer("❌ Failed to send announcement or channel not configured.", show_alert=True)
        return

    if data.startswith("emov#sync#"):
        movie_id = data.split("#")[2]
        await query.message.edit_text("🔄 <b>Synchronizing files for this movie from database...</b>", parse_mode=enums.ParseMode.HTML)
        res = await sync_existing_movie_filter(movie_id)
        if res.get("success"):
            await query.answer(f"✅ Synced {res.get('new_files_added', 0)} new files!", show_alert=True)
        else:
            await query.answer("⚠️ No new files found to sync.", show_alert=True)
        data = f"emovie_select#{movie_id}"

    if data.startswith("emov#add_sub#"):
        movie_id = data.split("#")[2]
        movie = await get_super_movie(movie_id)
        if not movie:
            return await query.answer("❌ Movie not found.", show_alert=True)
        title = movie.get("title", "Movie")
        year = str(movie.get("year", ""))
        from utils import set_wizard_session
        set_wizard_session(
            uid,
            workflow="MOVIE_ADD_SUBTITLE",
            state="WAIT_CHANNEL_LINK",
            data={"movie_id": movie_id, "title": title, "year": year},
            chat_id=query.message.chat.id
        )
        return await query.message.edit_text(
            f"📝 <b>Add Subtitle (SRT)</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(title)}</code>\n"
            f"📅 <b>Year:</b> <code>{html.escape(year)}</code>\n\n"
            "📎 <b>Please send the Telegram Channel link containing the .srt file:</b>\n"
            "<i>Example:</i> <code>https://t.me/c/1234567890/10</code> or <code>https://t.me/channel/10</code>",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=f"emovie_select#{movie_id}")]]),
            parse_mode=enums.ParseMode.HTML
        )

    if data.startswith("emov#man_sub#"):
        movie_id = data.split("#")[2]
        movie = await get_super_movie(movie_id)
        if not movie:
            return await query.answer("❌ Movie not found.", show_alert=True)
        title = movie.get("title", "Movie")
        year = str(movie.get("year", ""))
        subs = movie.get("subtitles") or []
        
        sub_list_text = ""
        if subs:
            for idx, s in enumerate(subs, 1):
                slang = s.get("language", "Unknown")
                sfn = s.get("file_name", "subtitle.srt")
                sub_list_text += f"\n{idx}. 🌐 <b>{html.escape(slang)}:</b> <code>{html.escape(sfn)}</code>"
        else:
            sub_list_text = "\n<i>No subtitles attached yet.</i>"

        text = (
            f"📝 <b>Manage Subtitles</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(title)} ({year})</code>\n"
            f"<b>Attached Subtitles:</b>"
            f"{sub_list_text}"
        )
        buttons = []
        buttons.append([InlineKeyboardButton("➕ Add Subtitle", callback_data=f"emov#add_sub#{movie_id}")])
        for s in subs:
            slang = s.get("language", "Subtitle")
            buttons.append([InlineKeyboardButton(f"🗑 Delete {slang}", callback_data=f"emov#del_sub#{movie_id}#{slang}")])
        buttons.append([InlineKeyboardButton("⬅️ Back to Movie", callback_data=f"emovie_select#{movie_id}")])
        
        return await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode=enums.ParseMode.HTML)

    if data.startswith("emov#del_sub#"):
        parts_sub = data.split("#")
        movie_id = parts_sub[2]
        del_lang = parts_sub[3] if len(parts_sub) > 3 else ""
        movie = await get_super_movie(movie_id)
        if not movie:
            return await query.answer("❌ Movie not found.", show_alert=True)
        subs = movie.get("subtitles") or []
        new_subs = [s for s in subs if s.get("language") != del_lang]
        await super_movies_col.update_one(
            {"_id": ObjectId(movie_id)},
            {"$set": {"subtitles": new_subs, "updated_at": datetime.utcnow()}}
        )
        await query.answer(f"✅ Deleted {del_lang} subtitle.", show_alert=True)
        data = f"emov#man_sub#{movie_id}"

    if data.startswith("emov#del#"):
        movie_id = data.split("#")[2]
        movie = await get_super_movie(movie_id)
        if not movie:
            return await query.answer("❌ Movie not found.", show_alert=True)
        title = movie.get("title", "Movie")
        year = movie.get("year", "")
        confirm_markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Confirm Delete", callback_data=f"emov#del_confirm#{movie_id}")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"emovie_select#{movie_id}")]
        ])
        return await query.message.edit_text(
            f"⚠️ <b>Delete Movie Filter?</b>\n\n"
            f"🎬 <b>{html.escape(title)} ({year})</b>\n\n"
            f"This will remove the Super Movie Filter. Original files are preserved.",
            reply_markup=confirm_markup,
            parse_mode=enums.ParseMode.HTML
        )

    if data.startswith("emov#second_name#"):
        movie_id = data.split("#")[2]
        movie = await get_super_movie(movie_id)
        if not movie:
            return await query.answer("❌ Movie not found.", show_alert=True)
        title = movie.get("title", "Movie")
        cur_sec = movie.get("second_name") or "None"
        from utils import set_wizard_session
        set_wizard_session(
            uid,
            workflow="MOVIE_EDIT_SECOND_NAME",
            state="WAIT_SECOND_NAME",
            data={"movie_id": movie_id, "title": title},
            chat_id=query.message.chat.id
        )
        return await query.message.edit_text(
            f"🏷 <b>Edit Second Filter Name (Alias)</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(title)}</code>\n"
            f"<b>Current Second Name:</b> <code>{html.escape(cur_sec)}</code>\n\n"
            "📝 Please send the new <b>Second Filter Name / Alias</b> for this movie:\n"
            "<i>(Send /remove to clear, or click Cancel)</i>",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=f"emovie_select#{movie_id}")]]),
            parse_mode=enums.ParseMode.HTML
        )

    if data.startswith("emov#edit_poster#"):
        movie_id = data.split("#")[2]
        from utils import set_wizard_session
        set_wizard_session(uid, workflow="MOVIE_EDIT_POSTER", state="WAIT_POSTER", data={"movie_id": movie_id}, chat_id=query.message.chat.id)
        return await query.message.edit_text(
            "🖼 <b>Edit Movie Poster</b>\n\nPlease send the <b>new Poster Photo or URL</b>:\n(or click Cancel to return)",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=f"emovie_select#{movie_id}")]]),
            parse_mode=enums.ParseMode.HTML
        )

    if data.startswith("emov#del_confirm#"):
        movie_id = data.split("#")[2]
        await delete_super_movie(movie_id)
        try:
            await delete_announcement(f"movie:{movie_id}")
            await delete_announcement(str(movie_id))
        except Exception:
            pass
        await query.answer("✅ Movie Filter Deleted Completely from Database.", show_alert=True)
        return await send_filter_manager(query, ftype="movies", page=0)

    # View movie detail card
    parts = data.split("#")
    movie_id = parts[-1].strip()
    movie = await get_super_movie(movie_id)
    if not movie and ObjectId.is_valid(movie_id):
        try:
            doc = await super_movies_col.find_one({"_id": ObjectId(movie_id), "status": {"$ne": "deleted"}})
            if doc:
                movie = doc
        except Exception:
            pass

    if not movie or movie.get("status") == "deleted":
        return await query.answer("❌ Movie not found. Please refresh /viewmovies.", show_alert=True)

    title = movie.get("title", "Movie")
    logger.info(
        f"[VIEW FILTER CLICK]\n"
        f"type=movie\n"
        f"filter_id={movie_id}\n"
        f"user_id={uid}\n\n"
        f"[VIEW FILTER OPEN]\n"
        f"type=movie\n"
        f"filter_id={movie_id}\n"
        f"name={title}"
    )

    card_text, markup = _build_movie_edit_card_and_markup(movie)
    await query.message.edit_text(card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


def _build_movie_edit_card_and_markup(movie: dict) -> tuple[str, InlineKeyboardMarkup]:
    movie_id = str(movie.get("_id", ""))
    title = movie.get("title", "Movie")
    year = str(movie.get("year", ""))
    year_str = f" ({year})" if year and year != "N/A" else ""
    sec_name = movie.get("second_name")
    sec_str = f"\n🏷 <b>Second Name:</b> <code>{html.escape(sec_name)}</code>" if sec_name else ""
    rating = str(movie.get("rating", ""))
    rating_str = f"\n⭐ <b>Rating:</b> {rating}/10" if rating else ""
    genre = movie.get("genre", "")
    genre_str = f"\n🎭 <b>Genre:</b> {genre}" if genre and genre != "N/A" else ""
    langs = movie.get("languages", [])
    lang_str = ", ".join(langs) if langs else "Multi"
    quals = movie.get("qualities", [])
    qual_str = ", ".join(quals) if quals else "1080p, 720p, 480p"
    tot_files = len(movie.get("file_ids") or [])
    tot_subs = len(movie.get("subtitles") or [])
    sub_info_str = f"\n📝 <b>Subtitles:</b> {tot_subs} attached" if tot_subs else ""

    card_text = (
        f"🎬 <b>Movie Filter Configuration</b>\n\n"
        f"🎬 <b>Title:</b> <code>{html.escape(title)}{year_str}</code>"
        f"{sec_str}"
        f"{rating_str}"
        f"{genre_str}\n"
        f"🌐 <b>Languages:</b> <code>{html.escape(lang_str)}</code>\n"
        f"⚡ <b>Qualities:</b> <code>{html.escape(qual_str)}</code>\n"
        f"📁 <b>Linked Files:</b> {tot_files}"
        f"{sub_info_str}\n"
        f"<i>ID: <code>{movie_id}</code></i>"
    )

    markup = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📁 Add Files / Resync", callback_data=f"emov#sync#{movie_id}"),
            InlineKeyboardButton("📢 Announcement", callback_data=f"emov#ano#{movie_id}")
        ],
        [
            InlineKeyboardButton("🏷 Second Filter Name", callback_data=f"emov#second_name#{movie_id}"),
            InlineKeyboardButton("🖼 Edit Poster", callback_data=f"emov#edit_poster#{movie_id}")
        ],
        [
            InlineKeyboardButton("📝 Add Subtitle", callback_data=f"emov#add_sub#{movie_id}"),
            InlineKeyboardButton("📝 Manage Subtitles", callback_data=f"emov#man_sub#{movie_id}")
        ],
        [
            InlineKeyboardButton("🗑 Delete Movie", callback_data=f"emov#del#{movie_id}"),
            InlineKeyboardButton("⬅️ Back", callback_data="emov#back")
        ]
    ])
    return card_text, markup


@Client.on_message(filters.command(["edt", "edit", "quick_edit"]) & (filters.private | filters.group), group=1)
async def cmd_quick_edit(client: Client, message: Message):
    try:
        message.stop_propagation()
    except Exception:
        pass
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ You are not authorized to use this command.")

    uid = message.from_user.id
    chat_id = message.chat.id
    from utils import temp

    from utils import is_gdbot_client
    if not is_gdbot_client(client):
        # Admin called /edt on Child/Delivery Bot -> redirect to GDBOT
        import base64
        args = message.text.split(None, 1)
        query_text = args[1].strip().strip('"').strip("'") if len(args) > 1 else None

        target_id = None
        if not query_text:
            ctx = temp.LAST_SEARCH_CONTEXT.get(uid) or temp.LAST_SEARCH_CONTEXT.get(chat_id)
            if ctx:
                target_id = ctx.get("id")

        if target_id:
            deep_param = f"edt_{target_id}"
        elif query_text:
            b64_q = base64.urlsafe_b64encode(query_text.encode('utf-8')).decode('ascii').rstrip('=')
            if len(b64_q) <= 55:
                deep_param = f"edq_{b64_q}"
            else:
                token = hex(abs(hash(query_text)))[2:10]
                if not hasattr(temp, "PENDING_EDT") or not isinstance(temp.PENDING_EDT, dict):
                    temp.PENDING_EDT = {}
                temp.PENDING_EDT[token] = query_text
                deep_param = f"edp_{token}"
        else:
            deep_param = "edt"

        gdbot_client = getattr(temp, "GDBOT", None)
        gdbot_u = getattr(getattr(gdbot_client, "me", None), "username", None) or getattr(temp, "U_NAME", "GDBOT")

        open_url = f"https://t.me/{gdbot_u}?start={deep_param}"
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("🛠 Open in GDBOT to Edit", url=open_url)
        ]])

        display_name = f" for <b>{html.escape(query_text)}</b>" if query_text else ""
        return await message.reply_text(
            f"⚙️ <b>Super Filter Management is hosted on GDBOT.</b>\n\n"
            f"Click the button below to edit{display_name} directly in <b>@{gdbot_u}</b>:",
            reply_markup=markup,
            parse_mode=enums.ParseMode.HTML
        )
    from database.series_db import (
        get_super_movie, get_series, search_super_movies, search_series, super_movies_col, series_col
    )
    from bson import ObjectId

    args = message.text.split(None, 1)
    query_text = args[1].strip().strip('"').strip("'") if len(args) > 1 else None

    target_type = None
    target_id = None

    if not query_text:
        # Context lookup
        ctx = temp.LAST_SEARCH_CONTEXT.get(uid) or temp.LAST_SEARCH_CONTEXT.get(chat_id)
        if not ctx:
            return await message.reply_text(
                "⚠️ <b>No recent Super Filter search found.</b>\n\n"
                "<i>Usage:</i> <code>/edt &lt;filter_name&gt;</code> or search/view a Super Filter first and send <code>/edt</code>.",
                parse_mode=enums.ParseMode.HTML
            )
        target_type = ctx.get("type")
        target_id = ctx.get("id")

    if target_type == "movie" or (query_text and ObjectId.is_valid(query_text)):
        if not target_id:
            target_id = query_text
        movie = await get_super_movie(target_id)
        if movie:
            card_text, markup = _build_movie_edit_card_and_markup(movie)
            return await message.reply_text(card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)

    if target_type == "series" or (query_text and ObjectId.is_valid(query_text)):
        if not target_id:
            target_id = query_text
        exact = await get_series(target_id)
        if exact:
            temp.SERIES_WIZARD[uid] = {
                "mode": "edit",
                "state": S_DONE,
                "name": exact["name"],
                "year": exact.get("year", ""),
                "genre": exact.get("genre", ""),
                "description": exact.get("description", ""),
                "poster": exact.get("poster", ""),
                "languages": exact.get("languages", []),
                "seasons": exact.get("seasons", []),
                "qualities": exact.get("qualities", []),
                "series_id": str(exact["_id"]),
                "second_name": exact.get("second_name"),
                "season_modes": exact.get("season_modes", {}),
                "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
                "batch_data": None,
                "from_viewseries": True
            }
            wiz = temp.SERIES_WIZARD[uid]
            return await message.reply_text(
                _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                reply_markup=_config_menu_keyboard(str(exact["_id"]), True),
                parse_mode=enums.ParseMode.HTML
            )

    # If query_text is given as a string
    clean_q = clean_series_title(query_text)
    movies = await search_super_movies(query_text)
    series_list = await search_series(clean_q)

    valid_movies = [m for m in movies if m.get("status") != "deleted"]
    valid_series = [s for s in series_list if s.get("status") != "deleted"]
    total = len(valid_movies) + len(valid_series)

    if total == 0:
        return await message.reply_text(
            f"❌ <b>No Super Filter found matching:</b> <code>{html.escape(query_text)}</code>",
            parse_mode=enums.ParseMode.HTML
        )

    if total == 1:
        if valid_movies:
            movie = valid_movies[0]
            card_text, markup = _build_movie_edit_card_and_markup(movie)
            return await message.reply_text(card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        else:
            exact = valid_series[0]
            temp.SERIES_WIZARD[uid] = {
                "mode": "edit",
                "state": S_DONE,
                "name": exact["name"],
                "year": exact.get("year", ""),
                "genre": exact.get("genre", ""),
                "description": exact.get("description", ""),
                "poster": exact.get("poster", ""),
                "languages": exact.get("languages", []),
                "seasons": exact.get("seasons", []),
                "qualities": exact.get("qualities", []),
                "series_id": str(exact["_id"]),
                "second_name": exact.get("second_name"),
                "season_modes": exact.get("season_modes", {}),
                "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
                "batch_data": None,
                "from_viewseries": True
            }
            wiz = temp.SERIES_WIZARD[uid]
            return await message.reply_text(
                _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                reply_markup=_config_menu_keyboard(str(exact["_id"]), True),
                parse_mode=enums.ParseMode.HTML
            )

    rows = []
    for m in valid_movies[:10]:
        t = m.get("title", "Movie")
        y = str(m.get("year", "")).strip()
        y_str = f" ({y})" if y and y != "N/A" else ""
        rows.append([InlineKeyboardButton(f"🎬 {t}{y_str} (Edit)", callback_data=f"emovie_select#{str(m['_id'])}")])

    for s in valid_series[:10]:
        n = s.get("name", "Series")
        y = str(s.get("year", "")).strip()
        y_str = f" ({y})" if y and y != "N/A" else ""
        rows.append([InlineKeyboardButton(f"📺 {n}{y_str} (Edit)", callback_data=f"edser#{str(s['_id'])}")])

    return await message.reply_text(
        f"🔍 <b>Select Super Filter to Edit:</b> ({total} matches)",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode=enums.ParseMode.HTML
    )





@Client.on_message(filters.command(["ed_series"]), group=1)
async def cmd_ed_series(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ You are not authorized to use this command.")



    args = message.text.split(None, 1)
    if len(args) < 2:
        return await message.reply_text(
            "Usage: <code>/ed_series SERIES_NAME</code> or <code>/ed_series SERIES_ID</code>\n",
            parse_mode=enums.ParseMode.HTML,
        )



    arg = args[1].strip().strip('"').strip("'")
    from database.series_db import search_series, get_series_by_name, _normalize
    import re



    exact = None
    if re.fullmatch(r"[0-9a-fA-F]{24}", arg):
        exact = await get_series(arg)
    else:
        normalized = _normalize(arg)
        exact = await get_series_by_name(normalized)
        if not exact:
            matches = await search_series(arg)
            if matches:
                exact = matches[0]



    if not exact:
        return await message.reply_text(f"❌ No series found matching '<b>{arg}</b>'.", parse_mode=enums.ParseMode.HTML)



    uid = message.from_user.id
    temp.SERIES_WIZARD[uid] = {
        "mode": "edit",
        "state": S_DONE,
        "name": exact["name"],
        "year": exact.get("year", ""),
        "genre": exact.get("genre", ""),
        "description": exact.get("description", ""),
        "poster": exact.get("poster", ""),
        "languages": exact.get("languages", []),
        "seasons": exact.get("seasons", []),
        "qualities": exact.get("qualities", []),
        "series_id": str(exact["_id"]),
        "season_modes": exact.get("season_modes", {}),
        "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
        "batch_data": None,
        "from_viewseries": False
    }
    
    wiz = temp.SERIES_WIZARD[uid]
    logger.info(f"[SERIES EDIT]\nuser_id={uid}\nseries_id={wiz['series_id']}\naction=OPEN")
    await message.reply_text(
        _series_card(wiz) + "\n\n⚙️ <b>Series Configuration</b>\nChoose an option to edit or click Save:",
        reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", False)),
        parse_mode=enums.ParseMode.HTML,
    )





# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 
# ─── /cancel — ABORT WIZARD ──────────────────────────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 

@Client.on_message(filters.command("cancel"), group=-1)
async def cmd_cancel(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else 0

    # 1. Cancel any active metadata tasks for this user
    for sess_id, t in list(AUTO_MOVIE_METADATA_TASKS.items()):
        m_data = getattr(temp, "AUTO_MOVIE", {}).get(sess_id, {})
        if m_data.get("user_id") == uid or m_data.get("admin_id") == uid:
            if t and not t.done():
                t.cancel()
            AUTO_MOVIE_METADATA_TASKS.pop(sess_id, None)

    for sess_id, t in list(AUTO_SERIES_METADATA_TASKS.items()):
        s_data = getattr(temp, "AUTO_SERIES", {}).get(sess_id, {})
        if s_data.get("user_id") == uid or s_data.get("admin_id") == uid:
            if t and not t.done():
                t.cancel()
            AUTO_SERIES_METADATA_TASKS.pop(sess_id, None)

    # 2. Cancel any active running Auto Movie scans for this user
    for sess_id, t in list(AUTO_MOVIE_SCAN_TASKS.items()):
        m_data = getattr(temp, "AUTO_MOVIE", {}).get(sess_id, {})
        if m_data.get("user_id") == uid or m_data.get("admin_id") == uid:
            ev = AUTO_MOVIE_CANCEL_EVENTS.get(sess_id)
            if ev:
                ev.set()
            if t and not t.done():
                t.cancel()
            AUTO_MOVIE_SCAN_TASKS.pop(sess_id, None)

    workflow = cancel_wizard_session(uid)
    clear_wizard_session(uid)
    logger.info(f"[WIZARD CANCEL] user_id={uid} workflow={workflow}")

    if workflow == "AUTO_MOVIE" or uid in getattr(temp, "AUTO_MOVIE", {}):
        temp.AUTO_MOVIE.pop(uid, None)
        return await message.reply_text("❌ <b>Auto Movie Add cancelled.</b>", parse_mode=enums.ParseMode.HTML)
    elif workflow in ("AUTO_SERIES", "SERIES_WIZARD") or uid in getattr(temp, "AUTO_SERIES", {}):
        temp.AUTO_SERIES.pop(uid, None)
        temp.SERIES_WIZARD.pop(uid, None)
        return await message.reply_text("❌ <b>Auto Series Add cancelled.</b>", parse_mode=enums.ParseMode.HTML)
    elif workflow == "THUMBNAIL":
        return await message.reply_text("❌ <b>Series thumbnail update cancelled.</b>", parse_mode=enums.ParseMode.HTML)
    elif workflow:
        return await message.reply_text("❌ <b>Action cancelled.</b>", parse_mode=enums.ParseMode.HTML)
    else:
        return await message.reply_text("No active wizard or session to cancel.")


# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 
# ─── TEXT HANDLER — WIZARD STEPS ─────────────────────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 

async def _is_in_wizard_session_filter(_, client, message: Message) -> bool:
    if not message.from_user:
        return False
    from utils import get_wizard_session, is_gdbot_client, temp
    uid = message.from_user.id
    msg_cid = message.chat.id if message.chat else 0
    is_pm = bool(message.chat and message.chat.type == enums.ChatType.PRIVATE)

    if is_pm and getattr(temp, "SETTING_SERIES_THUMB", {}).get(uid):
        return True

    # /series wizards run exclusively on GDBOT; never let GDBOT wizard state block Delivery Bot searches
    if not is_gdbot_client(client):
        return False

    sess = get_wizard_session(uid)
    if sess is not None:
        w_cid = sess.get("chat_id") or (sess.get("data", {}) if isinstance(sess.get("data"), dict) else {}).get("chat_id")
        return bool(is_pm or (w_cid and int(w_cid) == int(msg_cid)))

    if not is_pm:
        return False
    if (uid in getattr(temp, "AUTO_SERIES", {}) or 
        uid in getattr(temp, "AUTO_MOVIE", {}) or 
        uid in getattr(temp, "SERIES_WIZARD", {}) or
        uid in getattr(temp, "MOVIE_WIZARD", {}) or
        uid in getattr(temp, "AUTO_MOVIE_BATCH", {}) or
        uid in getattr(temp, "AUTO_SERIES_BATCH", {}) or
        getattr(temp, "SETTING_SERIES_THUMB", {}).get(uid)):
        return True
    return False

wizard_filter = filters.create(_is_in_wizard_session_filter)


def _log_wizard_step(user_id: int, workflow: str, old_state: str, new_state: str):
    log_str = (
        f"[WIZARD STEP]\n"
        f"user_id={user_id}\n"
        f"workflow={workflow}\n"
        f"old_state={old_state}\n"
        f"new_state={new_state}"
    )
    print(log_str, flush=True)
    logger.info(log_str)


def _log_wizard_prompt(user_id: int, workflow: str, state: str, message_id: int):
    log_str = (
        f"[WIZARD PROMPT]\n"
        f"user_id={user_id}\n"
        f"workflow={workflow}\n"
        f"state={state}\n"
        f"message_id={message_id}"
    )
    print(log_str, flush=True)
    logger.info(log_str)


@Client.on_message(
    (filters.text | filters.photo | filters.document) & wizard_filter,
    group=-10
)
async def wizard_text_handler(client: Client, message: Message):
    text = message.text.strip() if message.text else ""

    # Allow wizard control commands (/skip, /remove, /clear, /none, /cancel) to pass through to the wizard handler
    if text and text.startswith("/"):
        lower_cmd = text.lower().split()[0]
        if lower_cmd not in ["/skip", "/remove", "/clear", "/none", "/cancel"]:
            return

    try:
        message.stop_propagation()
    except Exception:
        pass

    uid = message.from_user.id if message.from_user else 0
    chat_id = message.chat.id if message.chat else uid

    from utils import get_wizard_session, clear_wizard_session, set_wizard_session, temp

    sess = get_wizard_session(uid)
    # Fallback session support
    if not sess:
        if getattr(temp, "AUTO_SERIES", {}).get(uid):
            sess = {"user_id": uid, "workflow": "AUTO_SERIES", "state": temp.AUTO_SERIES[uid].get("state", "WAIT_IMDB"), "data": temp.AUTO_SERIES[uid]}
        elif getattr(temp, "AUTO_MOVIE", {}).get(uid):
            sess = {"user_id": uid, "workflow": "AUTO_MOVIE", "state": temp.AUTO_MOVIE[uid].get("state", "WAIT_IMDB"), "data": temp.AUTO_MOVIE[uid]}
        elif getattr(temp, "MOVIE_WIZARD", {}).get(uid):
            sess = {"user_id": uid, "workflow": "MANUAL_MOVIE", "state": temp.MOVIE_WIZARD[uid].get("state", MM_NAME), "data": temp.MOVIE_WIZARD[uid]}
        elif getattr(temp, "SERIES_WIZARD", {}).get(uid):
            sess = {"user_id": uid, "workflow": "MANUAL_SERIES", "state": temp.SERIES_WIZARD[uid].get("state", MS_NAME), "data": temp.SERIES_WIZARD[uid]}
        elif getattr(temp, "AUTO_MOVIE_BATCH", {}).get(uid):
            sess = {"user_id": uid, "workflow": "SUPER_MOVIE_BATCH", "state": temp.AUTO_MOVIE_BATCH[uid].get("state", "WAIT_INPUT"), "data": temp.AUTO_MOVIE_BATCH[uid]}
        elif getattr(temp, "AUTO_SERIES_BATCH", {}).get(uid):
            sess = {"user_id": uid, "workflow": "SUPER_SERIES_BATCH", "state": temp.AUTO_SERIES_BATCH[uid].get("state", AUTO_SERIES_BATCH_WAIT), "data": temp.AUTO_SERIES_BATCH[uid]}

    if not sess:
        return

    workflow = sess.get("workflow")
    state = sess.get("state")
    log_input = (
        f"[WIZARD INPUT]\n"
        f"user_id={uid}\n"
        f"workflow={workflow}\n"
        f"state={state}\n"
        f"text={text}"
    )
    print(log_input, flush=True)
    logger.info(log_input)
    # ── Auto Movie Add IMDb/TMDB Input Handler ─────────────────────────────────
    if workflow == "AUTO_MOVIE":
        movie_data = sess.get("data") or temp.AUTO_MOVIE.get(uid, {})
        if sess.get("state") in ("WAIT_IMDB", "FETCHING_METADATA") or movie_data.get("state") in ("WAIT_IMDB", "FETCHING_METADATA"):
            m_imdb = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", text, re.I)
            m_tmdb = re.search(r'(?:https?://)?(?:www\.)?themoviedb\.org/(movie|tv)/(\d+)', text, re.I)

            prompt_msg_id = movie_data.get("prompt_msg_id") or movie_data.get("prompt_message_id")
            await safe_delete_message(client, chat_id, message.id)
            if prompt_msg_id:
                await safe_delete_message(client, chat_id, prompt_msg_id)

            if not m_imdb and not m_tmdb:
                search_msg = await client.send_message(
                    chat_id=chat_id,
                    text=f"🔎 <b>Searching IMDb &amp; TMDB for Movie...</b>\n\n<code>{html.escape(text)}</code>",
                    parse_mode=enums.ParseMode.HTML
                )
                movie_data["prompt_msg_id"] = search_msg.id
                movie_data["prompt_message_id"] = search_msg.id
                await _present_auto_search_candidates(client, uid, chat_id, search_msg, text, "AUTO_MOVIE")
                return

            logger.info(f"[AUTO MOVIE INPUT]\ntext={text}")
            loading_msg = await client.send_message(
                chat_id=chat_id,
                text=(
                    "🔎 <b>Processing Movie Data...</b>\n\n"
                    f"Query:\n<code>{html.escape(text)}</code>\n\n"
                    "Please wait..."
                ),
                parse_mode=enums.ParseMode.HTML
            )
            print("### AM_STEP_01_PROCESSING_SENT ###", flush=True)
            logger.info("[AUTO MOVIE] PROCESSING MESSAGE SENT")

            _launch_auto_metadata_fetch(client, chat_id, loading_msg, text, uid, "AUTO_MOVIE")

            print("### AM_TASK_CREATED ###", flush=True)
            logger.info("[AUTO MOVIE] METADATA TASK CREATED")
            return

    # ── Auto Series Add Handler ──────────────────────────────────────────────
    elif workflow == "AUTO_SERIES":
        s_data = sess.get("data") or temp.AUTO_SERIES.get(uid, {})
        m_imdb = re.search(r"(?:imdb\.com/title/)?(tt\d{5,12})", text, re.I)
        m_tmdb = re.search(r'(?:https?://)?(?:www\.)?themoviedb\.org/(movie|tv)/(\d+)', text, re.I)

        if not m_imdb and not m_tmdb:
            search_msg = await message.reply_text(
                f"🔎 <b>Searching IMDb &amp; TMDB for Series...</b>\n\n<code>{html.escape(text)}</code>",
                parse_mode=enums.ParseMode.HTML
            )
            s_data["prompt_msg_id"] = search_msg.id
            await _present_auto_search_candidates(client, uid, chat_id, search_msg, text, "AUTO_SERIES")
            return

        print("### AS_INPUT ###", flush=True)
        logger.info(f"[AS_INPUT] text={text}")
        loading_msg = await message.reply_text(
            f"🔎 <b>Fetching series details...</b>\n\n<code>{html.escape(text)}</code>",
            parse_mode=enums.ParseMode.HTML
        )
        print("### AS_PROCESSING_SENT ###", flush=True)
        logger.info(f"[AS_PROCESSING_SENT] user_id={uid} chat_id={chat_id}")

        session_id = _launch_auto_metadata_fetch(client, chat_id, loading_msg, text, uid, "AUTO_SERIES")

        print("### AS_TASK_CREATED ###", flush=True)
        logger.info(f"[AS_TASK_CREATED] session_id={session_id}")
        return

    # ── Manual Movie Wizard Handler ──────────────────────────────────────────
    elif workflow == "MANUAL_MOVIE":
        wiz = temp.MOVIE_WIZARD.get(uid) or sess.get("data", {})
        cur_state = wiz.get("state", MM_NAME)

        if cur_state == MM_NAME:
            name = text.strip()
            if not name:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please enter a valid Movie Name:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["name"] = name
            wiz["state"] = MM_YEAR
            logger.info(f"[MANUAL MOVIE] NAME {wiz['name']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=(
                    f"🎬 Movie Name: <b>{html.escape(wiz['name'])}</b>\n\n"
                    "📅 Please send the <b>Release Year</b> (e.g. <code>2010</code>):"
                ),
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.MOVIE_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_YEAR, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MM_YEAR:
            year = text.strip()
            if not year.isdigit() or len(year) != 4:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ <b>Invalid Year.</b>\n\nPlease send a valid 4-digit year (e.g. <code>2010</code>):",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["year"] = year
            wiz["state"] = MM_GENRES
            logger.info(f"[MANUAL MOVIE] YEAR {wiz['year']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text="🎭 Please send the <b>Genres</b> (e.g. <code>Action, Sci-Fi</code>) or click <b>Skip</b>:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_genre")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.MOVIE_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_GENRES, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MM_GENRES:
            genre = text.strip()
            if not genre:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send valid Genres or click <b>Skip</b>:",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_genre")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["genre"] = genre
            wiz["state"] = MM_RATING
            logger.info(f"[MANUAL MOVIE] GENRES {wiz['genre']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text="⭐ Please send the <b>Rating</b> (e.g. <code>8.8</code>) or click <b>Skip</b>:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_rating")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.MOVIE_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_RATING, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MM_RATING:
            rating = text.strip()
            if not rating:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send a valid Rating or click <b>Skip</b>:",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_rating")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["rating"] = rating
            wiz["state"] = MM_POSTER
            logger.info(f"[MANUAL MOVIE] RATING {wiz['rating']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text="🖼 Please send the <b>Poster Image</b> (photo or image URL) or click <b>Skip</b>:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_poster")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.MOVIE_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_POSTER, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MM_POSTER:
            from utils import extract_poster_file_id
            poster = extract_poster_file_id(message, workflow="MANUAL_MOVIE", state="MM_POSTER")

            if poster is None:
                return await client.send_message(
                    chat_id=chat_id,
                    text=(
                        "❌ <b>Invalid Poster</b>\n\n"
                        "Please send:\n"
                        "• a Telegram photo\n"
                        "• an image file\n"
                        "• a valid image URL\n"
                        "• or click Skip"
                    ),
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_poster")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            # Delete old prompt & user message without breaking wizard on deletion failure
            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                try:
                    await safe_delete_message(client, chat_id, old_prompt_id)
                except Exception as de:
                    logger.warning(f"[POSTER ERROR] stage=DELETE_PROMPT workflow=MANUAL_MOVIE err={de}")

            try:
                await safe_delete_message(client, chat_id, message.id)
            except Exception as de:
                logger.warning(f"[POSTER ERROR] stage=DELETE_USER_MSG workflow=MANUAL_MOVIE err={de}")

            try:
                wiz["poster"] = poster
                wiz["state"] = MM_LANG_SELECT
                wiz.setdefault("selected_language", "Malayalam")
                temp.MOVIE_WIZARD[uid] = wiz
                set_wizard_session(
                    uid,
                    workflow="MANUAL_MOVIE",
                    state=MM_LANG_SELECT,
                    data=wiz,
                    chat_id=chat_id
                )
                logger.info("[MANUAL MOVIE] POSTER FILE_ID SAVED")
                logger.info("[MANUAL MOVIE] STATE -> MM_LANG_SELECT")
            except Exception as se:
                logger.error(f"[POSTER ERROR] stage=SAVE_STATE workflow=MANUAL_MOVIE err={se}")

            try:
                pmsg = await client.send_message(
                    chat_id=chat_id,
                    text="🌐 <b>Select Language</b> (Select one):",
                    reply_markup=_build_mm_lang_keyboard(wiz["selected_language"]),
                    parse_mode=enums.ParseMode.HTML
                )
                wiz["prompt_message_id"] = pmsg.id if pmsg else None
                temp.MOVIE_WIZARD[uid] = wiz
                set_wizard_session(
                    uid,
                    workflow="MANUAL_MOVIE",
                    state=MM_LANG_SELECT,
                    data=wiz,
                    chat_id=chat_id
                )
            except Exception as pe:
                logger.error(f"[POSTER ERROR] stage=SEND_LANGUAGE workflow=MANUAL_MOVIE err={pe}")
            return


        elif cur_state == MM_CUSTOM_LANG:
            custom_lang = text.strip()
            if not custom_lang:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send a valid language name:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["selected_language"] = custom_lang
            if custom_lang not in wiz.get("languages", []):
                wiz.setdefault("languages", []).append(custom_lang)
            wiz["state"] = MM_LANG_SELECT
            logger.info(f"[MANUAL MOVIE] CUSTOM LANG {custom_lang}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=f"🌐 <b>Language set to:</b> <code>{html.escape(custom_lang)}</code>\n\nSelect language and click <b>✅ Submit</b>:",
                reply_markup=_build_mm_lang_keyboard(custom_lang),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.MOVIE_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_LANG_SELECT, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MM_CUSTOM_QUAL:
            custom_qual = text.strip()
            cur_lang = wiz.get("selected_language", "Malayalam")
            excluded = wiz.get("added_pairs", {}).get(cur_lang, [])
            if not custom_qual:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send a valid quality name:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )
            if custom_qual in excluded:
                return await client.send_message(
                    chat_id=chat_id,
                    text=f"❌ <b>Quality '{html.escape(custom_qual)}' has already been added for {html.escape(cur_lang)}.</b>\n\nPlease send a different quality:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["selected_quality"] = custom_qual
            if custom_qual not in wiz.get("qualities", []):
                wiz.setdefault("qualities", []).append(custom_qual)
            wiz["state"] = MM_QUAL_SELECT
            logger.info(f"[MANUAL MOVIE] CUSTOM QUAL {custom_qual}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=f"⚡ <b>Quality set to:</b> <code>{html.escape(custom_qual)}</code>\n\nSelect quality and click <b>✅ Submit</b>:",
                reply_markup=_build_mm_qual_keyboard(custom_qual, excluded_qualities=excluded),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.MOVIE_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_QUAL_SELECT, data=wiz, chat_id=chat_id)
            return

    # ── Manual Series Wizard Handler ─────────────────────────────────────────
    elif workflow in ("MANUAL_SERIES", "SERIES_WIZARD"):
        wiz = temp.SERIES_WIZARD.get(uid) or sess.get("data", {})
        cur_state = wiz.get("state", MS_NAME)

        if cur_state in (MS_NAME, S_NAME):
            name = text.strip()
            if not name:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please enter a valid Series Name:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["name"] = name
            wiz["state"] = MS_YEAR
            logger.info(f"[MANUAL SERIES] NAME {wiz['name']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=(
                    f"📺 Series Name: <b>{html.escape(wiz['name'])}</b>\n\n"
                    "📅 Please send the <b>Release Year</b> (e.g. <code>2021</code>):"
                ),
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_YEAR, data=wiz, chat_id=chat_id)
            return

        elif cur_state in (MS_YEAR, S_YEAR):
            year = text.strip()
            if not year.isdigit() or len(year) != 4:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ <b>Invalid Year.</b>\n\nPlease send a valid 4-digit year (e.g. <code>2021</code>):",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["year"] = year
            wiz["state"] = MS_GENRES
            logger.info(f"[MANUAL SERIES] YEAR {wiz['year']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text="🎭 Please send the <b>Genres</b> (e.g. <code>Action, Drama</code>) or click <b>Skip</b>:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_genre")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_GENRES, data=wiz, chat_id=chat_id)
            return

        elif cur_state in (MS_GENRES, S_GENRE):
            genre = text.strip()
            if not genre:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send valid Genres or click <b>Skip</b>:",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_genre")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["genre"] = genre
            wiz["state"] = MS_RATING
            logger.info(f"[MANUAL SERIES] GENRES {wiz['genre']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text="⭐ Please send the <b>Rating</b> (e.g. <code>8.5</code>) or click <b>Skip</b>:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_rating")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_RATING, data=wiz, chat_id=chat_id)
            return

        elif cur_state in (MS_RATING, S_RATING):
            rating = text.strip()
            if not rating:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send a valid Rating or click <b>Skip</b>:",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_rating")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["rating"] = rating
            wiz["state"] = MS_POSTER
            logger.info(f"[MANUAL SERIES] RATING {wiz['rating']}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text="🖼 Please send the <b>Poster Image</b> (photo or image URL) or click <b>Skip</b>:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_poster")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                ]),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_POSTER, data=wiz, chat_id=chat_id)
            return

        elif cur_state in (MS_POSTER, S_DESCRIPTION):
            from utils import extract_poster_file_id
            poster = extract_poster_file_id(message, workflow="MANUAL_SERIES", state="MS_POSTER")

            if poster is None:
                return await client.send_message(
                    chat_id=chat_id,
                    text=(
                        "❌ <b>Invalid Poster</b>\n\n"
                        "Please send:\n"
                        "• a Telegram photo\n"
                        "• an image file\n"
                        "• a valid image URL\n"
                        "• or click Skip"
                    ),
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_poster")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            # Delete old prompt & user message without breaking wizard on deletion failure
            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                try:
                    await safe_delete_message(client, chat_id, old_prompt_id)
                except Exception as de:
                    logger.warning(f"[POSTER ERROR] stage=DELETE_PROMPT workflow=MANUAL_SERIES err={de}")

            try:
                await safe_delete_message(client, chat_id, message.id)
            except Exception as de:
                logger.warning(f"[POSTER ERROR] stage=DELETE_USER_MSG workflow=MANUAL_SERIES err={de}")

            try:
                wiz["poster"] = poster
                wiz["state"] = MS_LANG_SELECT
                wiz.setdefault("selected_language", "Malayalam")
                temp.SERIES_WIZARD[uid] = wiz
                set_wizard_session(
                    uid,
                    workflow="MANUAL_SERIES",
                    state=MS_LANG_SELECT,
                    data=wiz,
                    chat_id=chat_id
                )
                logger.info("[MANUAL SERIES] POSTER FILE_ID SAVED")
                logger.info("[MANUAL SERIES] STATE -> MS_LANG_SELECT")
            except Exception as se:
                logger.error(f"[POSTER ERROR] stage=SAVE_STATE workflow=MANUAL_SERIES err={se}")

            try:
                pmsg = await client.send_message(
                    chat_id=chat_id,
                    text="🌐 <b>Select Language</b> (Select one):",
                    reply_markup=_build_ms_lang_keyboard(wiz["selected_language"]),
                    parse_mode=enums.ParseMode.HTML
                )
                wiz["prompt_message_id"] = pmsg.id if pmsg else None
                temp.SERIES_WIZARD[uid] = wiz
                set_wizard_session(
                    uid,
                    workflow="MANUAL_SERIES",
                    state=MS_LANG_SELECT,
                    data=wiz,
                    chat_id=chat_id
                )
                return
            except Exception as pe:
                logger.error(f"[POSTER ERROR] stage=SEND_LANGUAGE workflow=MANUAL_SERIES err={pe}")
                return


        elif cur_state == MS_CUSTOM_LANG:
            custom_lang = text.strip()
            if not custom_lang:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send a valid language name:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["selected_language"] = custom_lang
            if custom_lang not in wiz.get("languages", []):
                wiz.setdefault("languages", []).append(custom_lang)
            wiz["state"] = MS_LANG_SELECT
            logger.info(f"[MANUAL SERIES] CUSTOM LANG {custom_lang}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=f"🌐 <b>Language set to:</b> <code>{html.escape(custom_lang)}</code>\n\nSelect language and click <b>✅ Submit</b>:",
                reply_markup=_build_ms_lang_keyboard(custom_lang),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_LANG_SELECT, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MS_CUSTOM_SEASON:
            if not text.strip().isdigit() or int(text.strip()) <= 0:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ <b>Invalid Season Number.</b>\n\nPlease enter a positive number (e.g. <code>1</code>, <code>2</code>):",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )
            s_num = int(text.strip())

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["selected_season"] = s_num
            if s_num not in wiz.get("seasons", []):
                wiz.setdefault("seasons", []).append(s_num)
            wiz["state"] = MS_SEASON_SELECT
            logger.info(f"[MANUAL SERIES] CUSTOM SEASON {s_num}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=f"📅 <b>Season set to:</b> <code>Season {s_num}</code>\n\nSelect season and click <b>✅ Submit</b>:",
                reply_markup=_build_ms_season_keyboard(s_num, allow_skip=wiz.get("is_first_setup", True)),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_SEASON_SELECT, data=wiz, chat_id=chat_id)
            return

        elif cur_state == MS_CUSTOM_QUAL:
            custom_qual = text.strip()
            cur_lang = wiz.get("selected_language", "Malayalam")
            cur_season = wiz.get("selected_season")
            pair_key = f"{cur_lang}#{cur_season}"
            excluded = wiz.get("added_pairs", {}).get(pair_key, [])
            if not custom_qual:
                return await client.send_message(
                    chat_id=chat_id,
                    text="❌ Please send a valid quality name:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )
            if custom_qual in excluded:
                return await client.send_message(
                    chat_id=chat_id,
                    text=f"❌ <b>Quality '{html.escape(custom_qual)}' has already been added for {html.escape(cur_lang)} Season {cur_season}.</b>\n\nPlease send a different quality:",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            old_prompt_id = wiz.get("prompt_message_id")
            if old_prompt_id:
                await safe_delete_message(client, chat_id, old_prompt_id)
            await safe_delete_message(client, chat_id, message.id)

            wiz["selected_quality"] = custom_qual
            if custom_qual not in wiz.get("qualities", []):
                wiz.setdefault("qualities", []).append(custom_qual)
            wiz["state"] = MS_QUAL_SELECT
            logger.info(f"[MANUAL SERIES] CUSTOM QUAL {custom_qual}")
            pmsg = await client.send_message(
                chat_id=chat_id,
                text=f"⚡ <b>Quality set to:</b> <code>{html.escape(custom_qual)}</code>\n\nSelect quality and click <b>✅ Submit</b>:",
                reply_markup=_build_ms_qual_keyboard(custom_qual, excluded_qualities=excluded),
                parse_mode=enums.ParseMode.HTML
            )
            wiz["prompt_message_id"] = pmsg.id if pmsg else None
            temp.SERIES_WIZARD[uid] = wiz
            set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_QUAL_SELECT, data=wiz, chat_id=chat_id)
            return


    # ── Super Movie / Series Batch Handler ───────────────────────────────────
    elif workflow in ("SUPER_MOVIE_BATCH", "SUPER_SERIES_BATCH"):
        links_found = re.findall(r"(?:https?://)?(?:t\.me|telegram\.me|telegram\.dog)/[^\s]+", text or "")
        if links_found:
            status_msg = await message.reply_text("🔄 <b>Fetching batch files from channel link(s)...</b>", parse_mode=enums.ParseMode.HTML)
            target_msgs = await _fetch_batch_messages_from_links(client, links_found, is_range=(len(links_found) >= 2))
            if not target_msgs:
                return await status_msg.edit_text("❌ <b>No media files found in the provided link(s).</b>", parse_mode=enums.ParseMode.HTML)
            try:
                await status_msg.delete()
            except Exception:
                pass
            if workflow == "SUPER_SERIES_BATCH":
                return await _process_auto_batch_series_files(client, target_msgs, uid, message)
            return await _process_auto_batch_movie_files(client, target_msgs, uid, message)

        if workflow == "SUPER_MOVIE_BATCH":
            batch_data = temp.AUTO_MOVIE_BATCH.get(uid, {})
            movie_id = batch_data.get("movie_id")
            if movie_id:
                from database.series_db import sync_existing_movie_filter
                res = await sync_existing_movie_filter(movie_id)
                clear_wizard_session(uid)
                temp.AUTO_MOVIE_BATCH.pop(uid, None)
                return await message.reply_text(
                    f"✅ <b>Files batch synced to Super Movie!</b>\n\nTotal Files: <b>{res.get('total_files', 0)}</b>",
                    parse_mode=enums.ParseMode.HTML
                )
        return await message.reply_text(
            "📥 <b>Please send database channel links or forward files:</b>\n\n"
            "• <code>/sbatch &lt;first_link&gt; &lt;last_link&gt;</code>\n"
            "• Or paste the first and last channel links\n"
            "• Or forward the files directly here\n"
            "• Send <code>/cancel</code> to cancel",
            parse_mode=enums.ParseMode.HTML
        )

    elif workflow == "SERIES_WIZARD_EDIT_POSTER":
        from utils import extract_poster_file_id
        wiz = temp.SERIES_WIZARD.get(uid) or sess.get("data", {})
        poster_url = extract_poster_file_id(message, workflow="SERIES_WIZARD_EDIT_POSTER", state="EDIT_POSTER")
        if poster_url is None:
            return await message.reply_text("❌ <b>Invalid Poster.</b> Please send an image or /skip.", parse_mode=enums.ParseMode.HTML)
        if poster_url:
            wiz["poster"] = poster_url
            temp.SERIES_WIZARD[uid] = wiz
            if wiz.get("series_id"):
                from database.series_db import series_col
                from bson import ObjectId
                try:
                    await series_col.update_one({"_id": ObjectId(wiz["series_id"])}, {"$set": {"poster": poster_url, "updated_at": datetime.utcnow()}})
                except Exception as e:
                    logger.warning(f"[POSTER ERROR] stage=SAVE_DB workflow=SERIES_WIZARD_EDIT_POSTER err={e}")
        clear_wizard_session(uid)
        return await message.reply_text(
            _series_card(wiz) + "\n\n✅ <b>Poster updated!</b>\n⚙️ <b>Series Configuration:</b>",
            reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
            parse_mode=enums.ParseMode.HTML
        )

    elif workflow == "MOVIE_EDIT_POSTER":
        from utils import extract_poster_file_id
        movie_data = sess.get("data", {})
        movie_id = movie_data.get("movie_id")
        poster_url = extract_poster_file_id(message, workflow="MOVIE_EDIT_POSTER", state="EDIT_POSTER")
        if poster_url is None:
            return await message.reply_text("❌ <b>Invalid Poster.</b> Please send an image or /skip.", parse_mode=enums.ParseMode.HTML)
        if poster_url and movie_id:
            from database.series_db import super_movies_col
            from bson import ObjectId
            try:
                await super_movies_col.update_one({"_id": ObjectId(movie_id)}, {"$set": {"poster": poster_url, "updated_at": datetime.utcnow()}})
            except Exception as e:
                logger.warning(f"[POSTER ERROR] stage=SAVE_DB workflow=MOVIE_EDIT_POSTER err={e}")
        clear_wizard_session(uid)
        return await message.reply_text(
            "✅ <b>Movie poster updated!</b>\nUse /viewmovies to inspect.",
            parse_mode=enums.ParseMode.HTML
        )

    elif workflow == "MOVIE_EDIT_SECOND_NAME":
        movie_data = sess.get("data", {})
        movie_id = movie_data.get("movie_id")
        raw_input = text.strip()

        if not raw_input:
            return await message.reply_text(
                "❌ <b>Invalid Input.</b>\n\nPlease send a valid <b>Second Filter Name</b> (e.g. <code>Khalifa</code>), or send /remove to clear, or /cancel to abort:",
                parse_mode=enums.ParseMode.HTML
            )

        if raw_input.lower() in ["/cancel", "cancel"]:
            clear_wizard_session(uid)
            from database.series_db import get_super_movie
            movie = await get_super_movie(movie_id) if movie_id else None
            if movie:
                card_text, markup = _build_movie_edit_card_and_markup(movie)
                return await message.reply_text("❌ <b>Action cancelled.</b>\n\n" + card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
            return await message.reply_text("❌ <b>Action cancelled.</b>", parse_mode=enums.ParseMode.HTML)

        new_sec = None if raw_input.lower() in ["/remove", "/clear", "/none", "none"] else raw_input
        if movie_id:
            from database.series_db import update_super_movie_second_name, get_super_movie
            await update_super_movie_second_name(movie_id, new_sec)
        clear_wizard_session(uid)
        movie = await get_super_movie(movie_id) if movie_id else None
        if movie:
            card_text, markup = _build_movie_edit_card_and_markup(movie)
            status_msg = f"✅ <b>Second Filter Name saved:</b> <code>{html.escape(new_sec)}</code>" if new_sec else "✅ <b>Second Filter Name cleared!</b>"
            return await message.reply_text(
                f"{status_msg}\n\n" + card_text,
                reply_markup=markup,
                parse_mode=enums.ParseMode.HTML
            )
        status_msg = f"✅ <b>Second Filter Name saved:</b> <code>{html.escape(new_sec)}</code>" if new_sec else "✅ <b>Second Filter Name cleared!</b>"
        return await message.reply_text(status_msg, parse_mode=enums.ParseMode.HTML)

    elif workflow == "SERIES_EDIT_SECOND_NAME":
        wiz_data = sess.get("data", {})
        series_id = wiz_data.get("series_id")
        raw_input = text.strip()

        if not raw_input:
            return await message.reply_text(
                "❌ <b>Invalid Input.</b>\n\nPlease send a valid <b>Second Filter Name</b>, or send /remove to clear, or /cancel to abort:",
                parse_mode=enums.ParseMode.HTML
            )

        if raw_input.lower() in ["/cancel", "cancel"]:
            clear_wizard_session(uid)
            from database.series_db import get_series
            exact = await get_series(series_id) if series_id else None
            wiz = temp.SERIES_WIZARD.get(uid) or wiz_data
            return await message.reply_text(
                _series_card(wiz) + "\n\n❌ <b>Action cancelled.</b>\n⚙️ <b>Series Configuration:</b>",
                reply_markup=_config_menu_keyboard(series_id, True),
                parse_mode=enums.ParseMode.HTML
            )

        new_sec = None if raw_input.lower() in ["/remove", "/clear", "/none", "none"] else raw_input
        if series_id:
            from database.series_db import update_series_second_name, get_series
            await update_series_second_name(series_id, new_sec)
            exact = await get_series(series_id)
            if exact:
                temp.SERIES_WIZARD[uid] = {
                    "mode": "edit",
                    "state": S_DONE,
                    "name": exact["name"],
                    "year": exact.get("year", ""),
                    "genre": exact.get("genre", ""),
                    "description": exact.get("description", ""),
                    "poster": exact.get("poster", ""),
                    "languages": exact.get("languages", []),
                    "seasons": exact.get("seasons", []),
                    "qualities": exact.get("qualities", []),
                    "series_id": str(exact["_id"]),
                    "second_name": exact.get("second_name"),
                    "season_modes": exact.get("season_modes", {}),
                    "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
                    "batch_data": None,
                    "from_viewseries": True
                }
        clear_wizard_session(uid)
        wiz = temp.SERIES_WIZARD.get(uid) or wiz_data
        status_msg = f"✅ <b>Second Filter Name saved:</b> <code>{html.escape(new_sec)}</code>" if new_sec else "✅ <b>Second Filter Name cleared!</b>"
        return await message.reply_text(
            _series_card(wiz) + f"\n\n{status_msg}\n⚙️ <b>Series Configuration:</b>",
            reply_markup=_config_menu_keyboard(series_id, True),
            parse_mode=enums.ParseMode.HTML
        )

    elif workflow == "MOVIE_ADD_SUBTITLE":
        movie_data = sess.get("data", {})
        movie_id = movie_data.get("movie_id")
        title = movie_data.get("title", "Movie")
        year = str(movie_data.get("year", "")).strip()

        parsed = _parse_telegram_link(text)
        if not parsed:
            return await message.reply_text(
                "❌ <b>Invalid Telegram channel message link.</b>\n\n"
                "Please send a valid Telegram link (e.g. <code>https://t.me/channel/123</code> or <code>https://t.me/c/1234567890/123</code>).",
                parse_mode=enums.ParseMode.HTML
            )
        cid, mid = parsed
        try:
            target_msg = await client.get_messages(cid, mid)
        except Exception as e:
            logger.warning(f"[ADD_SUBTITLE] get_messages failed: {e}")
            target_msg = None

        if not target_msg or not target_msg.document:
            return await message.reply_text(
                "❌ <b>No subtitle file was found in that channel message.</b>",
                parse_mode=enums.ParseMode.HTML
            )

        doc = target_msg.document
        doc_fname = getattr(doc, "file_name", "") or ""
        if not doc_fname.lower().endswith(".srt"):
            return await message.reply_text(
                "❌ <b>The linked file is not an SRT subtitle file.</b>",
                parse_mode=enums.ParseMode.HTML
            )

        # 1. Strict Year Validation
        fname_years = re.findall(r"\b(19\d\d|20\d\d)\b", doc_fname)
        if year and year != "N/A" and fname_years:
            if year not in fname_years:
                return await message.reply_text(
                    f"❌ <b>Movie year does not match the selected filter.</b>\n\n"
                    f"Filter Year: <code>{html.escape(year)}</code>\n"
                    f"SRT Filename: <code>{html.escape(doc_fname)}</code>",
                    parse_mode=enums.ParseMode.HTML
                )

        # 2. Strict Title Validation
        norm_title = re.sub(r"[^\w\s]", " ", title.lower()).strip()
        norm_fname = re.sub(r"[^\w\s]", " ", doc_fname.lower()).strip()
        title_words = [w for w in norm_title.split() if len(w) > 1 and not w.isdigit()]
        generic_sub_prefixes = ("sub", "malayalam", "english", "tamil", "hindi", "telugu", "kannada")
        if title_words and not any(doc_fname.lower().startswith(x) for x in generic_sub_prefixes):
            matched_words = sum(1 for w in title_words if w in norm_fname)
            if matched_words < max(1, int(len(title_words) * 0.5)):
                return await message.reply_text(
                    f"❌ <b>Subtitle filename does not match the selected movie.</b>\n\n"
                    f"Selected Movie: <code>{html.escape(title)} ({year})</code>\n"
                    f"SRT Filename: <code>{html.escape(doc_fname)}</code>",
                    parse_mode=enums.ParseMode.HTML
                )

        # Detect subtitle language
        detected_langs = detect_file_languages(doc_fname, target_msg.caption.html if target_msg.caption else "")
        detected_lang = detected_langs[0] if detected_langs else "Malayalam"

        from database.series_db import super_movies_col, get_super_movie
        from bson import ObjectId

        movie = await get_super_movie(movie_id)
        if not movie and ObjectId.is_valid(movie_id):
            try:
                movie = await super_movies_col.find_one({"_id": ObjectId(movie_id)})
            except Exception:
                pass

        if not movie:
            clear_wizard_session(uid)
            return await message.reply_text("❌ <b>Movie filter not found.</b>", parse_mode=enums.ParseMode.HTML)

        existing_subs = movie.get("subtitles") or []
        new_subs = [s for s in existing_subs if s.get("language") != detected_lang]
        sub_entry = {
            "file_id": doc.file_id,
            "file_name": doc_fname,
            "file_size": getattr(doc, "file_size", 0),
            "language": detected_lang,
            "channel_id": cid,
            "message_id": mid,
            "source_link": text.strip(),
            "movie_id": str(movie_id),
            "movie_title": title,
            "movie_year": year
        }
        new_subs.append(sub_entry)

        await super_movies_col.update_one(
            {"_id": ObjectId(movie_id)},
            {"$set": {"subtitles": new_subs, "updated_at": datetime.utcnow()}}
        )

        # Immediate DB Re-read Verification
        updated_movie = await get_super_movie(movie_id)
        if not updated_movie:
            try:
                updated_movie = await super_movies_col.find_one({"_id": ObjectId(movie_id)})
            except Exception:
                pass

        verified_sub = any(s.get("file_id") == doc.file_id for s in (updated_movie.get("subtitles") or [])) if updated_movie else False

        if not verified_sub:
            logger.error(
                f"[SUBTITLE SYNC FAILED]\n"
                f"movie_id={movie_id}\n"
                f"title={title}\n"
                f"year={year}\n"
                f"file_id={doc.file_id}"
            )
            return await message.reply_text("❌ Subtitle could not be linked to this movie filter.", parse_mode=enums.ParseMode.HTML)

        logger.info(
            f"[SUBTITLE SYNC SUCCESS]\n"
            f"movie_id={movie_id}\n"
            f"title={title}\n"
            f"year={year}\n"
            f"file_id={doc.file_id}\n"
            f"language={detected_lang}"
        )

        clear_wizard_session(uid)
        return await message.reply_text(
            f"✅ <b>Subtitle added successfully!</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(title)} ({year})</code>\n"
            f"🌐 <b>Language:</b> <code>{html.escape(detected_lang)}</code>\n"
            f"📁 <b>File:</b> <code>{html.escape(doc_fname)}</code>\n\n"
            f"Use /viewmovies to inspect.",
            parse_mode=enums.ParseMode.HTML
        )


    elif workflow == "ADD_SUB_SELECT_MOVIE":
        from database.series_db import search_super_movies
        query_title = text.strip()
        matched = await search_super_movies(query_title)
        if not matched:
            return await message.reply_text(
                f"❌ <b>No movie filter found for:</b> <code>{html.escape(query_title)}</code>\n\n"
                f"Please verify the movie title or create a filter first.",
                parse_mode=enums.ParseMode.HTML
            )
        if len(matched) == 1:
            m = matched[0]
            mid_str = str(m.get("_id"))
            m_title = m.get("title", "Movie")
            m_year = str(m.get("year", ""))
            set_wizard_session(
                uid,
                workflow="MOVIE_ADD_SUBTITLE",
                state="WAIT_CHANNEL_LINK",
                data={"movie_id": mid_str, "title": m_title, "year": m_year},
                chat_id=message.chat.id
            )
            return await message.reply_text(
                f"📝 <b>Add Subtitle (SRT)</b>\n\n"
                f"🎬 <b>Selected Movie:</b> <code>{html.escape(m_title)} ({m_year})</code>\n\n"
                f"📎 <b>Please send the Telegram Channel link containing the .srt file:</b>\n"
                f"<i>Example:</i> <code>https://t.me/c/1234567890/10</code> or <code>https://t.me/channel/10</code>",
                parse_mode=enums.ParseMode.HTML
            )
        else:
            buttons = []
            for m in matched[:10]:
                mid_str = str(m.get("_id"))
                m_title = m.get("title", "Movie")
                m_year = str(m.get("year", ""))
                buttons.append([InlineKeyboardButton(f"🎬 {m_title} ({m_year})", callback_data=f"emov#add_sub#{mid_str}")])
            clear_wizard_session(uid)
            return await message.reply_text(
                f"🔍 <b>Multiple movies found for '{html.escape(query_title)}'.</b>\n"
                f"Please select the exact movie and year:",
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode=enums.ParseMode.HTML
            )



def _parse_telegram_link(link: str) -> tuple[int | str, int] | None:
    link = str(link).strip()
    m_priv = re.search(r"(?:t\.me|telegram\.me|telegram\.dog)/c/(\d+)/(?:\d+/)?(\d+)", link)
    if m_priv:
        cid = int(f"-100{m_priv.group(1)}")
        mid = int(m_priv.group(2))
        return cid, mid
    m_pub = re.search(r"(?:t\.me|telegram\.me|telegram\.dog)/([a-zA-Z0-9_]+)/(?:\d+/)?(\d+)", link)
    if m_pub:
        cid = m_pub.group(1)
        mid = int(m_pub.group(2))
        return cid, mid
    return None


async def _fetch_batch_messages_from_links(client: Client, args: list[str], is_range: bool = True) -> list[Message]:
    """Fetch media messages cleanly in batches of 100 from /sbatch range or individual /slink args."""
    target_msgs = []
    if is_range and len(args) >= 2:
        p1 = _parse_telegram_link(args[0])
        p2 = _parse_telegram_link(args[1])
        if not p1 or not p2 or p1[0] != p2[0]:
            return []
        c_id = p1[0]
        start_id = min(p1[1], p2[1])
        end_id = max(p1[1], p2[1])
        all_ids = list(range(start_id, end_id + 1))
        for idx in range(0, len(all_ids), 100):
            chunk = all_ids[idx:idx + 100]
            try:
                res = await client.get_messages(c_id, chunk if len(chunk) > 1 else chunk[0])
                msgs = res if isinstance(res, list) else ([res] if res else [])
                for msg in msgs:
                    if msg and (getattr(msg, "document", None) or getattr(msg, "video", None)):
                        target_msgs.append(msg)
            except Exception as ex:
                logger.warning(f"[BATCH FETCH CHUNK ERROR] chat={c_id} err={ex}")
        return target_msgs

    for arg in args:
        p = _parse_telegram_link(arg)
        if p:
            try:
                msg = await client.get_messages(p[0], p[1])
                if msg and (getattr(msg, "document", None) or getattr(msg, "video", None)):
                    target_msgs.append(msg)
            except Exception:
                pass
    return target_msgs

async def _extract_media_file_doc(media_msg: Message) -> dict | None:
    if not media_msg or not media_msg.media:
        return None
    media = getattr(media_msg, media_msg.media.value, None)
    if not media:
        return None
    from database.ia_filterdb import unpack_new_file_id, save_file
    try:
        res = unpack_new_file_id(media.file_id)
        file_id = res[0] if isinstance(res, (tuple, list)) else res
    except Exception:
        file_id = getattr(media, "file_id", None)
    if not file_id:
        return None
    caption_html = getattr(media_msg.caption, "html", str(media_msg.caption)) if media_msg.caption else None
    fname = getattr(media, "file_name", None) or f"file_{file_id[:8]}"
    fsize = getattr(media, "file_size", 0)

    try:
        await save_file(media)
    except Exception:
        pass

    return {
        "file_id": file_id,
        "file_name": fname,
        "file_size": fsize,
        "caption": caption_html,
        "message_id": media_msg.id,
        "chat_id": media_msg.chat.id
    }

async def _handle_incoming_media_for_series(client: Client, message: Message, uid: int, send_reply: bool = True):
    wiz = temp.SERIES_WIZARD.get(uid)
    if not wiz:
        return
    f_doc = await _extract_media_file_doc(message)
    if not f_doc:
        return

    from database.series_db import add_series_file, series_col, create_series, get_series_by_name, _normalize
    from bson import ObjectId

    s_name = wiz.get("name", "Unknown Series")
    s_year = wiz.get("year", "N/A")
    s_lang = wiz.get("selected_language", "Malayalam")
    s_season = wiz.get("selected_season") or 1
    s_qual = wiz.get("selected_quality", "720p")

    # If series record not yet created in DB, create it now
    if not wiz.get("series_id"):
        existing = await get_series_by_name(_normalize(s_name))
        if existing:
            series_id = str(existing["_id"])
            await series_col.update_one(
                {"_id": existing["_id"]},
                {
                    "$addToSet": {
                        "languages": s_lang,
                        "qualities": s_qual,
                        **({"seasons": s_season} if s_season else {})
                    },
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
        else:
            series_id = await create_series({
                "name": s_name,
                "year": s_year,
                "genre": wiz.get("genre", "N/A"),
                "rating": wiz.get("rating", "N/A"),
                "poster": wiz.get("poster", ""),
                "description": wiz.get("description", "N/A"),
                "languages": [s_lang],
                "seasons": [s_season] if s_season else [],
                "qualities": [s_qual],
                "created_by": uid
            })
        wiz["series_id"] = str(series_id)

    series_id = wiz["series_id"]
    ep = _extract_episode_number(f_doc["file_name"]) or -1
    inserted, status = await add_series_file({
        "series_id": series_id,
        "language": s_lang,
        "season": s_season,
        "episode": ep,
        "quality": s_qual,
        "chat_id": f_doc["chat_id"],
        "message_id": f_doc["message_id"],
        "file_id": f_doc["file_id"],
        "file_name": f_doc["file_name"],
        "file_size": f_doc["file_size"]
    })

    if inserted:
        wiz["files_added"] = wiz.get("files_added", 0) + 1
        logger.info(f"[MANUAL SERIES] FILE SAVED file={f_doc['file_name']} ep={ep}")
    else:
        wiz["duplicates"] = wiz.get("duplicates", 0) + 1

    if s_lang not in wiz.get("languages", []):
        wiz.setdefault("languages", []).append(s_lang)
    if s_season and s_season not in wiz.get("seasons", []):
        wiz.setdefault("seasons", []).append(s_season)
    if s_qual not in wiz.get("qualities", []):
        wiz.setdefault("qualities", []).append(s_qual)

    pair_key = f"{s_lang}#{s_season}"
    if s_qual not in wiz.setdefault("added_pairs", {}).setdefault(pair_key, []):
        wiz["added_pairs"][pair_key].append(s_qual)

    temp.SERIES_WIZARD[uid] = wiz

    if send_reply:
        summary = (
            "✅ <b>Series File Added</b>\n\n"
            f"📺 <b>Series:</b> <code>{html.escape(s_name)}</code>\n"
            f"📅 <b>Year:</b> <code>{s_year}</code>\n"
            f"🌐 <b>Language:</b> <code>{s_lang}</code>\n"
            f"📅 <b>Season:</b> <code>{s_season}</code>\n"
            f"⚡ <b>Quality:</b> <code>{s_qual}</code>\n\n"
            f"📁 <b>Files Added:</b> <code>{wiz['files_added']}</code>\n"
            f"♻️ <b>Duplicates:</b> <code>{wiz.get('duplicates', 0)}</code>"
        )
        await message.reply_text(summary, reply_markup=_build_ms_batch_keyboard(), parse_mode=enums.ParseMode.HTML)

async def _handle_incoming_media_for_movie(client: Client, message: Message, uid: int, send_reply: bool = True):
    if uid in getattr(temp, "MOVIE_WIZARD", {}):
        wiz = temp.MOVIE_WIZARD[uid]
        f_doc = await _extract_media_file_doc(message)
        if not f_doc:
            return

        m_title = wiz.get("name", "Movie")
        m_year = wiz.get("year", "N/A")
        m_lang = wiz.get("selected_language", "Malayalam")
        m_qual = wiz.get("selected_quality", "720p")

        fid = f_doc["file_id"]
        if "file_ids" not in wiz:
            wiz["file_ids"] = []
        if "file_associations" not in wiz:
            wiz["file_associations"] = {}
        if "file_map" not in wiz:
            wiz["file_map"] = {}

        wiz["file_associations"][fid] = {"language": m_lang, "quality": m_qual}
        wiz["file_map"][fid] = {"language": m_lang, "quality": m_qual}

        if fid not in wiz["file_ids"]:
            wiz["file_ids"].append(fid)
            wiz["files_added"] = len(wiz["file_ids"])
            logger.info(f"[MANUAL MOVIE] FILE ADDED file={f_doc['file_name']} total={wiz['files_added']}")
        else:
            wiz["duplicates"] = wiz.get("duplicates", 0) + 1

        if m_lang not in wiz.get("languages", []):
            wiz.setdefault("languages", []).append(m_lang)
        if m_qual not in wiz.get("qualities", []):
            wiz.setdefault("qualities", []).append(m_qual)

        if m_qual not in wiz.setdefault("added_pairs", {}).setdefault(m_lang, []):
            wiz["added_pairs"][m_lang].append(m_qual)

        movie_id = wiz.get("movie_id")
        if movie_id:
            from database.series_db import super_movies_col
            from bson import ObjectId
            await super_movies_col.update_one(
                {"_id": ObjectId(movie_id)},
                {
                    "$addToSet": {
                        "file_ids": fid,
                        "languages": m_lang,
                        "qualities": m_qual
                    },
                    "$set": {
                        f"file_associations.{fid}": {"language": m_lang, "quality": m_qual},
                        f"file_map.{fid}": {"language": m_lang, "quality": m_qual}
                    }
                }
            )

        temp.MOVIE_WIZARD[uid] = wiz

        if send_reply:
            summary = (
                "📥 <b>Movie File Added</b>\n\n"
                f"🎬 <b>Movie:</b> <code>{html.escape(m_title)}</code>\n"
                f"📅 <b>Year:</b> <code>{html.escape(str(m_year))}</code>\n\n"
                f"🌐 <b>Language:</b> <code>{html.escape(m_lang)}</code>\n"
                f"⚡ <b>Quality:</b> <code>{html.escape(m_qual)}</code>\n\n"
                f"📁 <b>Total Files Linked:</b> <code>{wiz['files_added']}</code>\n"
                f"♻️ <b>Duplicates:</b> <code>{wiz.get('duplicates', 0)}</code>\n\n"
                "Choose an option below to proceed:"
            )
            return await message.reply_text(summary, reply_markup=_build_mm_batch_keyboard(), parse_mode=enums.ParseMode.HTML)

async def _ensure_auto_batch_movie_id(uid: int, bdata: dict) -> str | None:
    """Create or resolve a Super Movie document for Auto Movie Batch even if not saved yet."""
    if bdata.get("movie_id"):
        return str(bdata["movie_id"])
    from database.series_db import create_super_movie
    sess_id = bdata.get("session_id")
    m_src = (temp.AUTO_MOVIE.get(sess_id) if sess_id else None) or temp.AUTO_MOVIE.get(uid) or {}
    scan_res = m_src.get("scan") or {}
    matched = scan_res.get("matching_files") or []
    init_fids = [f["file_id"] for f in matched if isinstance(f, dict) and f.get("file_id")]
    grouped = m_src.get("grouped") or {}
    init_langs = list(grouped.keys()) if grouped else []
    init_quals = list({q for l in grouped.values() for q in l.keys()}) if grouped else []
    poster = bdata.get("poster") or m_src.get("poster") or ""
    posters = bdata.get("posters") or m_src.get("posters") or ([poster] if poster else [])
    movie_id = await create_super_movie({
        "title": bdata.get("title") or m_src.get("title") or "Movie",
        "year": bdata.get("year") or m_src.get("year") or "N/A",
        "genre": bdata.get("genre") or m_src.get("genre") or "N/A",
        "rating": bdata.get("rating") or m_src.get("rating") or "",
        "poster": poster,
        "posters": posters,
        "description": bdata.get("description") or m_src.get("description") or "",
        "languages": init_langs,
        "qualities": init_quals,
        "file_ids": init_fids,
        "imdb_id": bdata.get("imdb_id") or m_src.get("imdb_id"),
        "tmdb_id": bdata.get("tmdb_id") or m_src.get("tmdb_id"),
        "original_language": bdata.get("original_language") or m_src.get("original_language") or "",
        "created_by": uid,
        "status": "active",
        "coming_soon": False
    })
    bdata["movie_id"] = str(movie_id)
    if sess_id and sess_id in getattr(temp, "AUTO_MOVIE", {}):
        temp.AUTO_MOVIE[sess_id]["movie_id"] = str(movie_id)
    temp.AUTO_MOVIE_BATCH[uid] = bdata
    return str(movie_id)


async def _ensure_auto_batch_series_id(uid: int, bdata: dict) -> str | None:
    """Create or resolve a Super Series document for Auto Series Batch."""
    if bdata.get("series_id"):
        return str(bdata["series_id"])
    from database.series_db import get_series_by_name, create_series, _normalize
    sess_id = bdata.get("session_id")
    s_src = (temp.AUTO_SERIES.get(sess_id) if sess_id else None) or temp.AUTO_SERIES.get(uid) or {}
    s_title = bdata.get("title") or s_src.get("title") or "Series"
    existing = await get_series_by_name(_normalize(s_title))
    if existing:
        series_id = str(existing["_id"])
    else:
        poster = bdata.get("poster") or s_src.get("poster") or ""
        posters = bdata.get("posters") or s_src.get("posters") or ([poster] if poster else [])
        series_id = await create_series({
            "name": s_title,
            "year": bdata.get("year") or s_src.get("year") or "N/A",
            "genre": bdata.get("genre") or s_src.get("genre") or "Drama",
            "rating": bdata.get("rating") or s_src.get("rating") or "",
            "poster": poster,
            "posters": posters,
            "description": bdata.get("description") or s_src.get("description") or "",
            "languages": [],
            "seasons": [],
            "qualities": [],
            "imdb_id": bdata.get("imdb_id") or s_src.get("imdb_id") or "",
            "tmdb_id": bdata.get("tmdb_id") or s_src.get("tmdb_id") or "",
            "original_language": bdata.get("original_language") or s_src.get("original_language") or "",
            "created_by": uid,
            "status": "active",
            "coming_soon": False
        })
    bdata["series_id"] = str(series_id)
    if sess_id and sess_id in getattr(temp, "AUTO_SERIES", {}):
        temp.AUTO_SERIES[sess_id]["series_id"] = str(series_id)
    temp.AUTO_SERIES_BATCH[uid] = bdata
    return str(series_id)


async def _process_auto_batch_movie_files(client: Client, target_msgs: list, uid: int, reply_target: Message):
    """Map channel batch/forwarded files to a Super Movie with automatic Language & Quality detection."""
    from database.series_db import super_movies_col, get_super_movie, schedule_delayed_filter_announcement
    from plugins.pm_filter import resolve_file_language
    from utils import normalize_language_name
    from bson import ObjectId

    bdata = temp.AUTO_MOVIE_BATCH.get(uid) or {}
    movie_id = await _ensure_auto_batch_movie_id(uid, bdata)
    if not movie_id:
        return await reply_target.reply_text("❌ <b>Could not create/resolve Super Movie record.</b>", parse_mode=enums.ParseMode.HTML)

    existing_doc = await get_super_movie(movie_id) or {}
    existing_fids = set(existing_doc.get("file_ids") or [])

    m_title = bdata.get("title", "Movie")
    m_year = bdata.get("year", "N/A")
    orig_lang = normalize_language_name(bdata.get("original_language")) if bdata.get("original_language") else None
    is_manual = (bdata.get("mode") == "manual" and bdata.get("language") and bdata.get("quality"))

    added_fids = []
    assoc_updates = {}
    langs_seen = set()
    quals_seen = set()
    breakdown = {}
    added_count = 0
    dup_count = 0

    for tmsg in target_msgs:
        f_doc = await _extract_media_file_doc(tmsg)
        if not f_doc:
            continue
        fid = f_doc["file_id"]
        fname = f_doc.get("file_name", "")
        cap = f_doc.get("caption") or ""

        if is_manual:
            m_lang = bdata["language"]
            m_qual = bdata["quality"]
        else:
            m_lang = resolve_file_language(fname, cap, metadata=bdata, default_fallback=orig_lang or "Malayalam")
            m_qual = extract_quality_from_filename(f"{fname} {cap}")

        langs_seen.add(m_lang)
        quals_seen.add(m_qual)
        breakdown.setdefault(m_lang, {})[m_qual] = breakdown.get(m_lang, {}).get(m_qual, 0) + 1
        assoc_updates[f"file_associations.{fid}"] = {"language": m_lang, "quality": m_qual}
        assoc_updates[f"file_map.{fid}"] = {"language": m_lang, "quality": m_qual}

        if fid in existing_fids or fid in added_fids:
            dup_count += 1
        else:
            added_fids.append(fid)
            added_count += 1

    if assoc_updates or added_fids:
        update_ops = {
            "$set": {
                **assoc_updates,
                "status": "active",
                "coming_soon": False,
                "updated_at": datetime.utcnow()
            }
        }
        add_sets = {}
        if added_fids:
            add_sets["file_ids"] = {"$each": added_fids}
        if langs_seen:
            add_sets["languages"] = {"$each": sorted(list(langs_seen))}
        if quals_seen:
            add_sets["qualities"] = {"$each": sorted(list(quals_seen))}
        if add_sets:
            update_ops["$addToSet"] = add_sets
        await super_movies_col.update_one({"_id": ObjectId(movie_id)}, update_ops)

        try:
            await schedule_delayed_filter_announcement(filter_type="movie", filter_id=str(movie_id), delay=5)
        except Exception as ae:
            logger.warning(f"[AUTO MOVIE BATCH ANNOUNCEMENT ERROR] {ae}")

    bdata["files_added"] = bdata.get("files_added", 0) + added_count
    bdata["duplicates"] = bdata.get("duplicates", 0) + dup_count
    temp.AUTO_MOVIE_BATCH[uid] = bdata

    lines = []
    for l_name, q_map in breakdown.items():
        q_str = ", ".join(f"{q} ({cnt})" for q, cnt in q_map.items())
        lines.append(f"• <b>{html.escape(l_name)}:</b> {html.escape(q_str)}")
    breakdown_text = "\n".join(lines) if lines else "• <i>No files parsed</i>"

    summary = (
        "✅ <b>BATCH FILES CONFIRMED &amp; ADDED! (OK)</b>\n\n"
        f"🎬 <b>Movie:</b> <code>{html.escape(str(m_title))}</code> ({html.escape(str(m_year))})\n"
        f"📥 <b>Files Scanned in Range:</b> <code>{len(target_msgs)}</code>\n"
        f"🆕 <b>New Files Added:</b> <code>{added_count}</code>\n"
        f"♻️ <b>Already Linked / Duplicates:</b> <code>{dup_count}</code>\n\n"
        f"🌐 <b>Detected Languages &amp; Qualities:</b>\n"
        f"{breakdown_text}\n\n"
        f"✔️ <b>Status: OK — Super Movie Filter updated &amp; ready!</b>"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔎 Search Movie", callback_data=f"amb_search:{movie_id}")],
        [InlineKeyboardButton("📦 Add More Batch", callback_data=f"am_batch:{bdata.get('session_id')}")],
        [InlineKeyboardButton("🏠 Close", callback_data="amb_close")]
    ])
    return await reply_target.reply_text(summary, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


async def _process_auto_batch_series_files(client: Client, target_msgs: list, uid: int, reply_target: Message):
    """Map channel batch/forwarded files to a Super Series with automatic Language, Season, Episode & Quality detection."""
    from database.series_db import add_series_file, series_col, schedule_delayed_filter_announcement
    from plugins.pm_filter import resolve_file_language
    from utils import normalize_language_name
    from bson import ObjectId

    bdata = temp.AUTO_SERIES_BATCH.get(uid) or {}
    series_id = await _ensure_auto_batch_series_id(uid, bdata)
    if not series_id:
        return await reply_target.reply_text("❌ <b>Could not create/resolve Super Series record.</b>", parse_mode=enums.ParseMode.HTML)

    s_title = bdata.get("title", "Series")
    s_year = bdata.get("year", "N/A")
    orig_lang = normalize_language_name(bdata.get("original_language")) if bdata.get("original_language") else None

    added_count = 0
    dup_count = 0
    langs_seen = set()
    seasons_seen = set()
    quals_seen = set()
    breakdown = {}

    for tmsg in target_msgs:
        f_doc = await _extract_media_file_doc(tmsg)
        if not f_doc:
            continue
        fname = f_doc.get("file_name", "")
        cap = f_doc.get("caption") or ""

        s_lang = resolve_file_language(fname, cap, metadata=bdata, default_fallback=orig_lang or "English")
        s_season = _extract_season_number(fname) or _extract_season_number(cap) or 1
        s_ep = _extract_episode_number(fname) or _extract_episode_number(cap) or -1
        s_qual = extract_quality_from_filename(f"{fname} {cap}")
        if not s_qual or s_qual == "Unknown":
            s_qual = "720p"

        inserted, _ = await add_series_file({
            "series_id": str(series_id),
            "language": s_lang,
            "season": int(s_season),
            "episode": int(s_ep),
            "quality": s_qual,
            "chat_id": f_doc["chat_id"],
            "message_id": f_doc["message_id"],
            "file_id": f_doc["file_id"],
            "file_name": fname,
            "file_size": f_doc.get("file_size", 0)
        })

        langs_seen.add(s_lang)
        seasons_seen.add(int(s_season))
        quals_seen.add(s_qual)
        breakdown.setdefault(int(s_season), {}).setdefault(s_lang, {})[s_qual] = breakdown.get(int(s_season), {}).get(s_lang, {}).get(s_qual, 0) + 1

        if inserted:
            added_count += 1
        else:
            dup_count += 1

    if langs_seen or seasons_seen or quals_seen:
        add_sets = {}
        if langs_seen:
            add_sets["languages"] = {"$each": sorted(list(langs_seen))}
        if seasons_seen:
            add_sets["seasons"] = {"$each": sorted(list(seasons_seen))}
        if quals_seen:
            add_sets["qualities"] = {"$each": sorted(list(quals_seen))}
        await series_col.update_one(
            {"_id": ObjectId(series_id)},
            {
                "$addToSet": add_sets,
                "$set": {"status": "active", "coming_soon": False, "updated_at": datetime.utcnow()}
            }
        )
        try:
            await schedule_delayed_filter_announcement(filter_type="series", filter_id=str(series_id), delay=5)
        except Exception as ae:
            logger.warning(f"[AUTO SERIES BATCH ANNOUNCEMENT ERROR] {ae}")

    bdata["files_added"] = bdata.get("files_added", 0) + added_count
    bdata["duplicates"] = bdata.get("duplicates", 0) + dup_count
    temp.AUTO_SERIES_BATCH[uid] = bdata

    lines = []
    for s_num in sorted(breakdown.keys()):
        lang_parts = []
        for l_name, q_map in breakdown[s_num].items():
            q_str = ", ".join(f"{q}: {cnt}" for q, cnt in q_map.items())
            lang_parts.append(f"{html.escape(l_name)} ({html.escape(q_str)})")
        lines.append(f"• <b>Season {s_num:02d}:</b> " + " | ".join(lang_parts))
    breakdown_text = "\n".join(lines) if lines else "• <i>No files parsed</i>"

    summary = (
        "✅ <b>SERIES BATCH FILES CONFIRMED &amp; ADDED! (OK)</b>\n\n"
        f"📺 <b>Series:</b> <code>{html.escape(str(s_title))}</code> ({html.escape(str(s_year))})\n"
        f"📥 <b>Files Scanned in Range:</b> <code>{len(target_msgs)}</code>\n"
        f"🆕 <b>New Episodes Added:</b> <code>{added_count}</code>\n"
        f"♻️ <b>Already Linked / Duplicates:</b> <code>{dup_count}</code>\n\n"
        f"📅 <b>Detected Seasons, Languages &amp; Qualities:</b>\n"
        f"{breakdown_text}\n\n"
        f"✔️ <b>Status: OK — Super Series Filter updated &amp; ready!</b>"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔎 Search Series", callback_data=f"as_search:{series_id}")],
        [InlineKeyboardButton("📦 Add More Batch", callback_data=f"as_batch:{bdata.get('session_id')}")],
        [InlineKeyboardButton("🏠 Close", callback_data="as_close")]
    ])
    return await reply_target.reply_text(summary, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


    bdata = temp.AUTO_MOVIE_BATCH.get(uid)
    if not bdata:
        return
    await _process_auto_batch_movie_files(client, [message], uid, message)
    return


@Client.on_message(filters.command(["sbatch", "slink"]) & filters.private, group=-8)
async def sbatch_slink_commands(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not _is_admin(uid):
        return await message.reply_text("❌ Not authorized.")

    sess = get_wizard_session(uid)
    workflow = sess.get("workflow") if sess else None
    state = sess.get("state") if sess else None

    is_series_batch = (workflow in ("SERIES_WIZARD", "MANUAL_SERIES") and (state in (S_BATCH_WAIT, MS_BATCH_WAIT) or temp.SERIES_WIZARD.get(uid)))
    is_auto_series_batch = (workflow == "SUPER_SERIES_BATCH" or state == AUTO_SERIES_BATCH_WAIT or uid in getattr(temp, "AUTO_SERIES_BATCH", {}))
    is_movie_batch = (workflow in ("SUPER_MOVIE_BATCH", "MANUAL_MOVIE") and (state in (AUTO_MOVIE_BATCH_WAIT, MM_BATCH_WAIT) or temp.MOVIE_WIZARD.get(uid) or temp.AUTO_MOVIE_BATCH.get(uid)))

    if not is_series_batch and not is_auto_series_batch and not is_movie_batch:
        return await message.reply_text(
            "❌ <b>No active batch session.</b>\n\n"
            "Please start Auto Movie/Series Batch Add or Manual Series/Movie Add first.",
            parse_mode=enums.ParseMode.HTML
        )

    cmd = message.command[0].lower()
    args = message.command[1:]
    if not args:
        return await message.reply_text(
            f"ℹ️ <b>Usage:</b>\n"
            f"• <code>/{cmd} https://t.me/c/123/10 https://t.me/c/123/20</code>\n"
            f"• Or <code>/{cmd} https://t.me/channel/10</code>",
            parse_mode=enums.ParseMode.HTML
        )

    status_msg = await message.reply_text("🔄 <b>Fetching batch file(s) from database channel...</b>", parse_mode=enums.ParseMode.HTML)

    if len(args) >= 2 and cmd == "sbatch":
        p1 = _parse_telegram_link(args[0])
        p2 = _parse_telegram_link(args[1])
        if not p1 or not p2 or p1[0] != p2[0]:
            return await status_msg.edit_text("❌ <b>Invalid message link range.</b> Both links must be from the same channel.", parse_mode=enums.ParseMode.HTML)
        target_msgs = await _fetch_batch_messages_from_links(client, args, is_range=True)
    else:
        target_msgs = await _fetch_batch_messages_from_links(client, args, is_range=False)

    if not target_msgs:
        return await status_msg.edit_text("❌ <b>No media files found in the provided link(s).</b>", parse_mode=enums.ParseMode.HTML)

    try:
        await status_msg.delete()
    except Exception:
        pass

    if is_auto_series_batch:
        return await _process_auto_batch_series_files(client, target_msgs, uid, message)

    if is_movie_batch and uid not in getattr(temp, "MOVIE_WIZARD", {}) and uid in getattr(temp, "AUTO_MOVIE_BATCH", {}):
        return await _process_auto_batch_movie_files(client, target_msgs, uid, message)

    for tmsg in target_msgs:
        if is_series_batch:
            await _handle_incoming_media_for_series(client, tmsg, uid, send_reply=False)
        elif is_movie_batch:
            await _handle_incoming_media_for_movie(client, tmsg, uid, send_reply=False)

    if is_movie_batch and uid in getattr(temp, "MOVIE_WIZARD", {}):
        wiz = temp.MOVIE_WIZARD[uid]
        m_title = wiz.get("name", "Movie")
        m_year = wiz.get("year", "N/A")
        m_lang = wiz.get("selected_language", "Malayalam")
        m_qual = wiz.get("selected_quality", "720p")
        summary = (
            "📥 <b>Movie Files Added</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(m_title)}</code>\n"
            f"📅 <b>Year:</b> <code>{html.escape(str(m_year))}</code>\n\n"
            f"🌐 <b>Language:</b> <code>{html.escape(m_lang)}</code>\n"
            f"⚡ <b>Quality:</b> <code>{html.escape(m_qual)}</code>\n\n"
            f"📁 <b>Total Files Linked:</b> <code>{wiz.get('files_added', len(wiz.get('file_ids', [])))}</code>\n"
            f"♻️ <b>Duplicates:</b> <code>{wiz.get('duplicates', 0)}</code>\n\n"
            "Choose an option below to proceed:"
        )
        return await message.reply_text(summary, reply_markup=_build_mm_batch_keyboard(), parse_mode=enums.ParseMode.HTML)
    elif is_series_batch and uid in getattr(temp, "SERIES_WIZARD", {}):
        wiz = temp.SERIES_WIZARD[uid]
        s_name = wiz.get("name", "Unknown Series")
        s_year = wiz.get("year", "N/A")
        s_lang = wiz.get("selected_language", "Malayalam")
        s_season = wiz.get("selected_season") or 1
        s_qual = wiz.get("selected_quality", "720p")
        summary = (
            "✅ <b>Series Files Added</b>\n\n"
            f"📺 <b>Series:</b> <code>{html.escape(s_name)}</code>\n"
            f"📅 <b>Year:</b> <code>{s_year}</code>\n"
            f"🌐 <b>Language:</b> <code>{s_lang}</code>\n"
            f"📅 <b>Season:</b> <code>{s_season}</code>\n"
            f"⚡ <b>Quality:</b> <code>{s_qual}</code>\n\n"
            f"📁 <b>Files Added:</b> <code>{wiz.get('files_added', 0)}</code>\n"
            f"♻️ <b>Duplicates:</b> <code>{wiz.get('duplicates', 0)}</code>"
        )
        return await message.reply_text(summary, reply_markup=_build_ms_batch_keyboard(), parse_mode=enums.ParseMode.HTML)


@Client.on_message(filters.private & (filters.document | filters.video), group=-6)
async def series_and_movie_batch_media_receiver(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not _is_admin(uid):
        return

    sess = get_wizard_session(uid)
    workflow = sess.get("workflow") if sess else None
    state = sess.get("state") if sess else None

    if (workflow in ("SERIES_WIZARD", "MANUAL_SERIES")) and (state in (S_BATCH_WAIT, MS_BATCH_WAIT) or temp.SERIES_WIZARD.get(uid)):
        await _handle_incoming_media_for_series(client, message, uid)
    elif workflow == "SUPER_SERIES_BATCH" or state == AUTO_SERIES_BATCH_WAIT or uid in getattr(temp, "AUTO_SERIES_BATCH", {}):
        await _process_auto_batch_series_files(client, [message], uid, message)
    elif (workflow in ("SUPER_MOVIE_BATCH", "MANUAL_MOVIE")) and (state in (AUTO_MOVIE_BATCH_WAIT, MM_BATCH_WAIT) or temp.MOVIE_WIZARD.get(uid) or temp.AUTO_MOVIE_BATCH.get(uid)):
        await _handle_incoming_media_for_movie(client, message, uid)



# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 
# ─── CANONICAL SERIES WIZARD CALLBACK HANDLER (sw#) ───────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 

@Client.on_callback_query(filters.regex(r"^sw#"), group=-20)
async def series_wizard_callback(client: Client, query: CallbackQuery):
    print(f"### SW BUTTON RECEIVED data={query.data} user={query.from_user.id}", flush=True)
    try:
        await query.answer()
    except Exception:
        pass

    uid = query.from_user.id
    if not _is_admin(uid):
        return await query.answer("❌ Not authorized", show_alert=True)

    data = query.data
    chat_id = query.message.chat.id if query.message and query.message.chat else uid

    if data == "sw#toggle_group_ephemeral":
        from database.series_db import is_group_ephemeral_mode, set_group_ephemeral_mode, is_group_reply_guard, is_channel_ephemeral_delivery
        current = await is_group_ephemeral_mode()
        new_val = not current
        await set_group_ephemeral_mode(new_val)
        is_reply_guard = await is_group_reply_guard()
        is_chan_deliv = await is_channel_ephemeral_delivery()
        status_str = "ENABLED (ON) 🟢" if new_val else "DISABLED (OFF) 🔴"
        try:
            await query.answer(f"👁 Group Only-Sender-Visible Mode is now {status_str}!", show_alert=True)
        except Exception:
            pass
        markup = _build_series_main_menu_markup(new_val, is_reply_guard, is_chan_deliv)
        try:
            await query.message.edit_reply_markup(reply_markup=markup)
        except Exception:
            pass
        return

    if data == "sw#toggle_group_reply_guard":
        from database.series_db import is_group_ephemeral_mode, is_group_reply_guard, set_group_reply_guard, is_channel_ephemeral_delivery
        current = await is_group_reply_guard()
        new_val = not current
        await set_group_reply_guard(new_val)
        is_ephem = await is_group_ephemeral_mode()
        is_chan_deliv = await is_channel_ephemeral_delivery()
        status_str = "ENABLED (ON) 🟢" if new_val else "DISABLED (OFF) 🔴"
        try:
            await query.answer(f"🛡 Block User Replies is now {status_str}!", show_alert=True)
        except Exception:
            pass
        markup = _build_series_main_menu_markup(is_ephem, new_val, is_chan_deliv)
        try:
            await query.message.edit_reply_markup(reply_markup=markup)
        except Exception:
            pass
        return

    if data == "sw#toggle_channel_delivery":
        from database.series_db import is_group_ephemeral_mode, is_group_reply_guard, is_channel_ephemeral_delivery, set_channel_ephemeral_delivery
        current = await is_channel_ephemeral_delivery()
        new_val = not current
        await set_channel_ephemeral_delivery(new_val)
        is_ephem = await is_group_ephemeral_mode()
        is_reply_guard = await is_group_reply_guard()
        status_str = "ENABLED (ON) 🟢" if new_val else "DISABLED (OFF) 🔴"
        try:
            await query.answer(f"📢 Channel Ephemeral Delivery (-1005641380494) is now {status_str}!", show_alert=True)
        except Exception:
            pass
        markup = _build_series_main_menu_markup(is_ephem, is_reply_guard, new_val)
        try:
            await query.message.edit_reply_markup(reply_markup=markup)
        except Exception:
            pass
        return

    if data == "sw#noop":
        return

    if data == "sw#main_menu":
        clear_wizard_session(uid)
        temp.AUTO_MOVIE.pop(uid, None)
        temp.AUTO_SERIES.pop(uid, None)
        temp.MOVIE_WIZARD.pop(uid, None)
        temp.SERIES_WIZARD.pop(uid, None)
        from database.series_db import is_group_ephemeral_mode, is_group_reply_guard, is_channel_ephemeral_delivery
        is_ephem = await is_group_ephemeral_mode()
        is_reply_guard = await is_group_reply_guard()
        is_chan_deliv = await is_channel_ephemeral_delivery()
        markup = _build_series_main_menu_markup(is_ephem, is_reply_guard, is_chan_deliv)
        return await _safe_edit_message(
            query.message,
            "🎬 <b>Series &amp; Movie Management</b>\n\nChoose an option below to proceed:",
            reply_markup=markup,
            parse_mode=enums.ParseMode.HTML,
            timeout=5,
        )

    if data.startswith("sw#unlinked#"):
        arg = data.split("#", 2)[2]
        force_refresh = (arg == "refresh")
        page = 0 if force_refresh else int(arg) if arg.isdigit() else 0
        return await _render_unlinked_db_page(query, uid, page=page, force_refresh=force_refresh)

    if data.startswith("sw#unpick#"):
        idx_str = data.split("#", 2)[2]
        idx = int(idx_str) if idx_str.isdigit() else -1
        cached = getattr(temp, "UNLINKED_DB_CACHE", {}).get(uid) or {}
        items = cached.get("items") or []
        if idx < 0 or idx >= len(items):
            return await query.answer("List expired. Please refresh.", show_alert=True)
        item = items[idx]
        workflow = "AUTO_SERIES" if item.get("is_series") else "AUTO_MOVIE"
        q_str = f"{item['title']} {item['year']}".strip() if item.get("year") else item["title"]
        clear_wizard_session(uid)
        if workflow == "AUTO_SERIES":
            temp.AUTO_SERIES[uid] = {"state": "WAIT_IMDB", "user_id": uid, "chat_id": chat_id, "created_at": time.time()}
        else:
            temp.AUTO_MOVIE[uid] = {"state": "WAIT_IMDB", "user_id": uid, "chat_id": chat_id, "created_at": time.time()}
        set_wizard_session(uid, workflow=workflow, state="WAIT_IMDB", data={}, chat_id=chat_id)
        return await _present_auto_search_candidates(
            client, uid, chat_id, query.message, q_str, workflow, back_cb="sw#unlinked#0"
        )

    if data.startswith("sw#pick#"):
        parts = data.split("#")
        if len(parts) < 4:
            return await query.answer("Invalid selection.", show_alert=True)
        pick_token, idx_str = parts[2], parts[3]
        idx = int(idx_str) if idx_str.isdigit() else -1
        pick_entry = getattr(temp, "AUTO_SEARCH_PICKS", {}).get(pick_token)
        if not pick_entry:
            return await query.answer("Search results expired. Please search again.", show_alert=True)
        if pick_entry.get("uid") != uid and not _is_admin(uid):
            return await query.answer("❌ Not your search menu.", show_alert=True)
        cands = pick_entry.get("candidates") or []
        if idx < 0 or idx >= len(cands):
            return await query.answer("Invalid item.", show_alert=True)
        cand = cands[idx]
        target = cand["target"]
        workflow = pick_entry["workflow"]
        await _safe_edit_message(
            query.message,
            f"🔎 <b>Processing {'Movie' if workflow == 'AUTO_MOVIE' else 'Series'} Data...</b>\n\n"
            f"<b>{html.escape(cand['title'])}</b>\n"
            f"<code>{html.escape(target)}</code>\n\n"
            f"Please wait...",
            parse_mode=enums.ParseMode.HTML,
            timeout=5,
        )
        _launch_auto_metadata_fetch(client, chat_id, query.message, target, uid, workflow)
        return

    if data == "sw#start_manual":
        clear_wizard_session(uid)
        temp.AUTO_MOVIE.pop(uid, None)
        temp.AUTO_SERIES.pop(uid, None)
        temp.MOVIE_WIZARD.pop(uid, None)
        temp.SERIES_WIZARD.pop(uid, None)
        logger.info("[MANUAL ADDING] MAIN MENU")
        return await query.message.edit_text(
            "🎬 <b>Manual Movie & Series Adding</b>\n\nChoose an option below to proceed:",
            reply_markup=_build_manual_main_menu_keyboard(),
            parse_mode=enums.ParseMode.HTML
        )

    # ═════════════════════════════════════════════════════════════════════════
    # ─── MANUAL MOVIE ADDING CALLBACKS ───────────────────────────────────────
    # ═════════════════════════════════════════════════════════════════════════

    elif data == "sw#mm_start":
        clear_wizard_session(uid)
        temp.MOVIE_WIZARD[uid] = {
            "mode": "create",
            "state": MM_NAME,
            "name": "",
            "year": "N/A",
            "rating": "N/A",
            "genre": "N/A",
            "poster": "",
            "languages": [],
            "qualities": [],
            "selected_language": "Malayalam",
            "selected_quality": "720p",
            "added_pairs": {},
            "file_ids": [],
            "files_added": 0,
            "duplicates": 0,
            "prompt_message_id": query.message.id if query.message else None
        }
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_NAME, data=temp.MOVIE_WIZARD[uid], chat_id=chat_id)
        logger.info("[MANUAL MOVIE] START")
        prompt_text = (
            "🎬 <b>Manual Movie Add</b>\n\n"
            "Please send the <b>Movie Name</b>:\n\n"
            "Example:\n<code>Inception</code>"
        )
        msg = await query.message.edit_text(
            prompt_text,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        temp.MOVIE_WIZARD[uid]["prompt_message_id"] = msg.id if msg else query.message.id
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_NAME, data=temp.MOVIE_WIZARD[uid], chat_id=chat_id)
        return

    elif data == "sw#mm_skip_genre":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["genre"] = "N/A"
        wiz["state"] = MM_RATING
        logger.info("[MANUAL MOVIE] SKIP GENRE")
        pmsg = await query.message.edit_text(
            "⭐ Please send the <b>Rating</b> (e.g. <code>8.8</code>) or click <b>Skip</b>:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_rating")],
                [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
            ]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_RATING, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#mm_skip_rating":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["rating"] = "N/A"
        wiz["state"] = MM_POSTER
        logger.info("[MANUAL MOVIE] SKIP RATING")
        pmsg = await query.message.edit_text(
            "🖼 Please send the <b>Poster Image</b> (photo or image URL) or click <b>Skip</b>:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ Skip", callback_data="sw#mm_skip_poster")],
                [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
            ]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_POSTER, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#mm_skip_poster":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["poster"] = ""
        wiz["state"] = MM_LANG_SELECT
        wiz.setdefault("selected_language", "Malayalam")
        logger.info("[MANUAL MOVIE] SKIP POSTER")
        pmsg = await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_mm_lang_keyboard(wiz["selected_language"]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_LANG_SELECT, data=wiz, chat_id=chat_id)
        return

    elif data.startswith("sw#mm_lang#"):
        lang = data.split("#")[-1]
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["selected_language"] = lang
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_LANG_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_mm_lang_keyboard(lang),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#mm_custom_lang":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["state"] = MM_CUSTOM_LANG
        logger.info("[MANUAL MOVIE] PROMPT CUSTOM LANG")
        pmsg = await query.message.edit_text(
            "🌐 <b>Enter Custom Language:</b>\n\nPlease send the custom language name in chat (e.g. <code>Korean</code>):",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_CUSTOM_LANG, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#mm_lang_submit":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        if cur_lang not in wiz.get("languages", []):
            wiz.setdefault("languages", []).append(cur_lang)
        wiz["state"] = MM_QUAL_SELECT
        
        excluded = wiz.get("added_pairs", {}).get(cur_lang, [])
        available = [q for q in DEFAULT_MANUAL_QUALITIES if q not in excluded]
        if wiz.get("selected_quality") in excluded or not wiz.get("selected_quality"):
            wiz["selected_quality"] = available[0] if available else "720p"

        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_QUAL_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n\n⚡ <b>Select Quality</b> (Select one):",
            reply_markup=_build_mm_qual_keyboard(wiz["selected_quality"], excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#mm_qual#"):
        qual = data.split("#")[-1]
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        excluded = wiz.get("added_pairs", {}).get(cur_lang, [])
        wiz["selected_quality"] = qual
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_QUAL_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n\n⚡ <b>Select Quality</b> (Select one):",
            reply_markup=_build_mm_qual_keyboard(qual, excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#mm_custom_qual":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["state"] = MM_CUSTOM_QUAL
        logger.info("[MANUAL MOVIE] PROMPT CUSTOM QUAL")
        pmsg = await query.message.edit_text(
            "⚡ <b>Enter Custom Quality:</b>\n\nPlease send the custom quality name in chat (e.g. <code>4K IMAX</code>):",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_CUSTOM_QUAL, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#mm_back_to_lang":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        wiz["state"] = MM_LANG_SELECT
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_LANG_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_mm_lang_keyboard(wiz.get("selected_language", "Malayalam")),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#mm_qual_submit":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_qual = wiz.get("selected_quality", "720p")
        if cur_qual not in wiz.get("qualities", []):
            wiz.setdefault("qualities", []).append(cur_qual)
        wiz["state"] = MM_BATCH_WAIT
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_BATCH_WAIT, data=wiz, chat_id=chat_id)

        prompt_files = (
            f"📥 <b>Send Movie Files</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(wiz.get('name', 'Movie'))}</code> ({wiz.get('year', 'N/A')})\n"
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n"
            f"⚡ <b>Quality:</b> <code>{html.escape(cur_qual)}</code>\n\n"
            "👉 <b>How to add files:</b>\n"
            "1. <b>Forward</b> video/document files directly here.\n"
            "2. Or send: <code>/sbatch &lt;from_link&gt; &lt;to_link&gt;</code>\n"
            "3. Or send: <code>/slink &lt;message_link&gt;</code>\n\n"
            "Send your files now using /sbatch or /slink or forward."
        )
        return await query.message.edit_text(prompt_files, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]), parse_mode=enums.ParseMode.HTML)

    elif data == "sw#mm_add_qual_same_lang":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_qual = wiz.get("selected_quality", "720p")
        if cur_qual not in wiz.setdefault("added_pairs", {}).setdefault(cur_lang, []):
            wiz["added_pairs"][cur_lang].append(cur_qual)
        
        excluded = wiz["added_pairs"][cur_lang]
        available = [q for q in DEFAULT_MANUAL_QUALITIES if q not in excluded]
        next_qual = available[0] if available else "720p"
        wiz["selected_quality"] = next_qual
        wiz["state"] = MM_QUAL_SELECT
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_QUAL_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n\n⚡ <b>Select Next Quality:</b>",
            reply_markup=_build_mm_qual_keyboard(next_qual, excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#mm_choose_another_lang":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_qual = wiz.get("selected_quality", "720p")
        if cur_qual not in wiz.setdefault("added_pairs", {}).setdefault(cur_lang, []):
            wiz["added_pairs"][cur_lang].append(cur_qual)

        wiz["state"] = MM_LANG_SELECT
        temp.MOVIE_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_MOVIE", state=MM_LANG_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_mm_lang_keyboard(cur_lang),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#mm_save_filter":
        wiz = temp.MOVIE_WIZARD.get(uid) or {}
        from database.series_db import create_super_movie, super_movies_col
        from bson import ObjectId

        m_title = wiz.get("name", "Movie")
        m_year = wiz.get("year", "N/A")
        m_poster = wiz.get("poster", "")
        m_rating = wiz.get("rating", "")
        m_genre = wiz.get("genre", "")
        m_langs = wiz.get("languages", [])
        if wiz.get("selected_language") and wiz["selected_language"] not in m_langs:
            m_langs.append(wiz["selected_language"])
        m_quals = wiz.get("qualities", [])
        if wiz.get("selected_quality") and wiz["selected_quality"] not in m_quals:
            m_quals.append(wiz["selected_quality"])
        m_fids = wiz.get("file_ids", [])
        is_cs = len(m_fids) == 0

        movie_id = await create_super_movie({
            "title": m_title,
            "year": m_year,
            "genre": m_genre,
            "rating": m_rating,
            "poster": m_poster,
            "languages": m_langs,
            "qualities": m_quals,
            "file_ids": m_fids,
            "file_associations": wiz.get("file_associations", {}),
            "file_map": wiz.get("file_map", wiz.get("file_associations", {})),
            "coming_soon": is_cs,
            "status": "coming_soon" if is_cs else "active",
            "created_by": uid
        })

        clear_wizard_session(uid)
        temp.MOVIE_WIZARD.pop(uid, None)

        try:
            if movie_id and not is_cs:
                from database.series_db import schedule_delayed_filter_announcement
                await schedule_delayed_filter_announcement(filter_type="movie", filter_id=str(movie_id), delay=5)
        except Exception as ae:
            logger.warning(f"[MANUAL MOVIE ANNOUNCEMENT ERROR] {ae}")

        return await query.message.edit_text(
            f"✅ <b>Movie Filter Completed Successfully!</b>\n\n"
            f"🎬 <b>{html.escape(m_title)}</b> ({m_year})\n"
            f"🌐 <b>Languages:</b> {', '.join(m_langs) or 'All'}\n"
            f"⚡ <b>Qualities:</b> {', '.join(m_quals) or 'All'}\n"
            f"📁 <b>Files Linked:</b> <code>{len(m_fids)}</code>" + (" (<i>Coming Soon</i>)" if is_cs else "") + f"\n\n"
            f"<i>Movie Filter ID: <code>{movie_id}</code></i>\n\n"
            "All added files are now active and searchable.",
            parse_mode=enums.ParseMode.HTML
        )

    # ═════════════════════════════════════════════════════════════════════════
    # ─── MANUAL SERIES ADDING CALLBACKS ──────────────────────────────────────
    # ═════════════════════════════════════════════════════════════════════════

    elif data == "sw#ms_start":
        clear_wizard_session(uid)
        temp.SERIES_WIZARD[uid] = {
            "mode": "create",
            "state": MS_NAME,
            "name": "",
            "year": "N/A",
            "rating": "N/A",
            "genre": "N/A",
            "description": "N/A",
            "poster": "",
            "languages": [],
            "seasons": [],
            "qualities": [],
            "selected_language": "Malayalam",
            "selected_season": 1,
            "selected_quality": "720p",
            "added_pairs": {},
            "files_added": 0,
            "duplicates": 0,
            "is_first_setup": True,
            "prompt_message_id": query.message.id if query.message else None
        }
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_NAME, data=temp.SERIES_WIZARD[uid], chat_id=chat_id)
        logger.info("[MANUAL SERIES] START")
        prompt_text = (
            "📺 <b>Manual Series Add</b>\n\n"
            "Please send the <b>Series Name</b>:\n\n"
            "Example:\n<code>Loki</code>"
        )
        msg = await query.message.edit_text(
            prompt_text,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        temp.SERIES_WIZARD[uid]["prompt_message_id"] = msg.id if msg else query.message.id
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_NAME, data=temp.SERIES_WIZARD[uid], chat_id=chat_id)
        return

    elif data in ("sw#ms_skip_genre", "sw#skip#genre"):
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["genre"] = "N/A"
        wiz["state"] = MS_RATING
        logger.info("[MANUAL SERIES] SKIP GENRE")
        pmsg = await query.message.edit_text(
            "⭐ Please send the <b>Rating</b> (e.g. <code>8.5</code>) or click <b>Skip</b>:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_rating")],
                [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
            ]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_RATING, data=wiz, chat_id=chat_id)
        return

    elif data in ("sw#ms_skip_rating", "sw#skip#rating"):
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["rating"] = "N/A"
        wiz["state"] = MS_POSTER
        logger.info("[MANUAL SERIES] SKIP RATING")
        pmsg = await query.message.edit_text(
            "🖼 Please send the <b>Poster Image</b> (photo or image URL) or click <b>Skip</b>:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ Skip", callback_data="sw#ms_skip_poster")],
                [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
            ]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_POSTER, data=wiz, chat_id=chat_id)
        return

    elif data in ("sw#ms_skip_poster", "sw#skip#desc"):
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["poster"] = ""
        wiz["state"] = MS_LANG_SELECT
        wiz.setdefault("selected_language", "Malayalam")
        logger.info("[MANUAL SERIES] SKIP POSTER")
        pmsg = await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_ms_lang_keyboard(wiz["selected_language"]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_LANG_SELECT, data=wiz, chat_id=chat_id)
        return

    elif data.startswith("sw#ms_lang#") or data.startswith("sw#sel_lang#"):
        lang = data.split("#")[-1]
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["selected_language"] = lang
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_LANG_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_ms_lang_keyboard(lang),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_custom_lang":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["state"] = MS_CUSTOM_LANG
        logger.info("[MANUAL SERIES] PROMPT CUSTOM LANG")
        pmsg = await query.message.edit_text(
            "🌐 <b>Enter Custom Language:</b>\n\nPlease send the custom language name in chat (e.g. <code>Korean</code>):",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_CUSTOM_LANG, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#ms_lang_submit":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        if cur_lang not in wiz.get("languages", []):
            wiz.setdefault("languages", []).append(cur_lang)
        wiz["state"] = MS_SEASON_SELECT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_SEASON_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n\n📅 <b>Select Season:</b>",
            reply_markup=_build_ms_season_keyboard(wiz.get("selected_season", 1), allow_skip=wiz.get("is_first_setup", True)),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#ms_season#") or data.startswith("sw#sel_season#"):
        s_val = data.split("#")[-1]
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        if s_val.isdigit():
            s_num = int(s_val)
            wiz["selected_season"] = s_num
            season_disp = f"Season {s_num}"
        else:
            wiz["selected_season"] = None
            season_disp = "None (Skipped)"
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_SEASON_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(wiz.get('selected_language', 'Malayalam'))}</code>\n\n📅 <b>Select Season:</b>",
            reply_markup=_build_ms_season_keyboard(wiz.get("selected_season", 1), allow_skip=wiz.get("is_first_setup", True)),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_custom_season":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["state"] = MS_CUSTOM_SEASON
        logger.info("[MANUAL SERIES] PROMPT CUSTOM SEASON")
        pmsg = await query.message.edit_text(
            "📅 <b>Enter Custom Season:</b>\n\nPlease send the season number in chat (e.g. <code>9</code>):",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_CUSTOM_SEASON, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#ms_skip_season":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["selected_season"] = None
        wiz["state"] = MS_QUAL_SELECT
        cur_lang = wiz.get("selected_language", "Malayalam")
        pair_key = f"{cur_lang}#None"
        excluded = wiz.get("added_pairs", {}).get(pair_key, [])
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_QUAL_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n📅 <b>Season:</b> <code>None (Skipped)</code>\n\n⚡ <b>Select Quality:</b>",
            reply_markup=_build_ms_qual_keyboard(wiz.get("selected_quality", "720p"), excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_back_to_lang":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["state"] = MS_LANG_SELECT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_LANG_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_ms_lang_keyboard(wiz.get("selected_language", "Malayalam")),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_season_submit":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_season = wiz.get("selected_season")
        if cur_season and cur_season not in wiz.get("seasons", []):
            wiz.setdefault("seasons", []).append(cur_season)
        wiz["state"] = MS_QUAL_SELECT
        
        cur_lang = wiz.get("selected_language", "Malayalam")
        pair_key = f"{cur_lang}#{cur_season}"
        excluded = wiz.get("added_pairs", {}).get(pair_key, [])
        available = [q for q in DEFAULT_MANUAL_QUALITIES if q not in excluded]
        if wiz.get("selected_quality") in excluded or not wiz.get("selected_quality"):
            wiz["selected_quality"] = available[0] if available else "720p"

        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_QUAL_SELECT, data=wiz, chat_id=chat_id)
        season_disp = f"Season {cur_season}" if cur_season else "None"
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n📅 <b>Season:</b> <code>{html.escape(season_disp)}</code>\n\n⚡ <b>Select Quality</b> (Select one):",
            reply_markup=_build_ms_qual_keyboard(wiz["selected_quality"], excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#ms_qual#") or data.startswith("sw#sel_qual#"):
        qual = data.split("#")[-1]
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_season = wiz.get("selected_season")
        pair_key = f"{cur_lang}#{cur_season}"
        excluded = wiz.get("added_pairs", {}).get(pair_key, [])
        wiz["selected_quality"] = qual
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_QUAL_SELECT, data=wiz, chat_id=chat_id)
        season_disp = f"Season {cur_season}" if cur_season else "None"
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n📅 <b>Season:</b> <code>{html.escape(season_disp)}</code>\n\n⚡ <b>Select Quality</b> (Select one):",
            reply_markup=_build_ms_qual_keyboard(qual, excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_custom_qual":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["state"] = MS_CUSTOM_QUAL
        logger.info("[MANUAL SERIES] PROMPT CUSTOM QUAL")
        pmsg = await query.message.edit_text(
            "⚡ <b>Enter Custom Quality:</b>\n\nPlease send the custom quality name in chat (e.g. <code>4K IMAX</code>):",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )
        wiz["prompt_message_id"] = pmsg.id if pmsg else query.message.id
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_CUSTOM_QUAL, data=wiz, chat_id=chat_id)
        return

    elif data == "sw#ms_back_to_season":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        wiz["state"] = MS_SEASON_SELECT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_SEASON_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(wiz.get('selected_language', 'Malayalam'))}</code>\n\n📅 <b>Select Season:</b>",
            reply_markup=_build_ms_season_keyboard(wiz.get("selected_season", 1), allow_skip=wiz.get("is_first_setup", True)),
            parse_mode=enums.ParseMode.HTML
        )

    elif data in ("sw#ms_qual_submit", "sw#submit_manual"):
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_season = wiz.get("selected_season")
        cur_qual = wiz.get("selected_quality", "720p")
        if cur_qual not in wiz.get("qualities", []):
            wiz.setdefault("qualities", []).append(cur_qual)

        # Mark first setup false so future rounds in this session omit skip on season
        wiz["is_first_setup"] = False
        wiz["state"] = MS_BATCH_WAIT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_BATCH_WAIT, data=wiz, chat_id=chat_id)

        prompt_files = (
            f"📥 <b>Send Series Files</b>\n\n"
            f"📺 <b>Series:</b> <code>{html.escape(wiz.get('name', 'Series'))}</code> ({wiz.get('year', 'N/A')})\n"
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n"
            f"📅 <b>Season:</b> <code>{cur_season or 'N/A'}</code>\n"
            f"⚡ <b>Quality:</b> <code>{html.escape(cur_qual)}</code>\n\n"
            "👉 <b>How to add files:</b>\n"
            "1. <b>Forward</b> video/document files directly here.\n"
            "2. Or send: <code>/sbatch &lt;from_link&gt; &lt;to_link&gt;</code>\n"
            "3. Or send: <code>/slink &lt;message_link&gt;</code>\n\n"
            "Send your files now using /sbatch or /slink or forward."
        )
        return await query.message.edit_text(prompt_files, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]), parse_mode=enums.ParseMode.HTML)

    elif data in ("sw#ms_add_qual_same_season", "sw#ms_add_qual_same_lang", "sw#restart_batch"):
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_season = wiz.get("selected_season")
        cur_qual = wiz.get("selected_quality", "720p")
        pair_key = f"{cur_lang}#{cur_season}"
        if cur_qual not in wiz.setdefault("added_pairs", {}).setdefault(pair_key, []):
            wiz["added_pairs"][pair_key].append(cur_qual)

        excluded = wiz["added_pairs"][pair_key]
        available = [q for q in DEFAULT_MANUAL_QUALITIES if q not in excluded]
        next_qual = available[0] if available else "720p"
        wiz["selected_quality"] = next_qual
        wiz["state"] = MS_QUAL_SELECT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_QUAL_SELECT, data=wiz, chat_id=chat_id)
        season_disp = f"Season {cur_season}" if cur_season else "None"
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n📅 <b>Season:</b> <code>{html.escape(season_disp)}</code>\n\n⚡ <b>Select Next Quality:</b>",
            reply_markup=_build_ms_qual_keyboard(next_qual, excluded_qualities=excluded),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_add_season_same_lang":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_season = wiz.get("selected_season")
        cur_qual = wiz.get("selected_quality", "720p")
        pair_key = f"{cur_lang}#{cur_season}"
        if cur_qual not in wiz.setdefault("added_pairs", {}).setdefault(pair_key, []):
            wiz["added_pairs"][pair_key].append(cur_qual)

        # Move to season selection keeping current language
        wiz["state"] = MS_SEASON_SELECT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_SEASON_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            f"🌐 <b>Language:</b> <code>{html.escape(cur_lang)}</code>\n\n📅 <b>Select Season:</b>",
            reply_markup=_build_ms_season_keyboard(wiz.get("selected_season", 1), allow_skip=False),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#ms_choose_another_lang":
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        cur_lang = wiz.get("selected_language", "Malayalam")
        cur_season = wiz.get("selected_season")
        cur_qual = wiz.get("selected_quality", "720p")
        pair_key = f"{cur_lang}#{cur_season}"
        if cur_qual not in wiz.setdefault("added_pairs", {}).setdefault(pair_key, []):
            wiz["added_pairs"][pair_key].append(cur_qual)

        wiz["state"] = MS_LANG_SELECT
        temp.SERIES_WIZARD[uid] = wiz
        set_wizard_session(uid, workflow="MANUAL_SERIES", state=MS_LANG_SELECT, data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🌐 <b>Select Language</b> (Select one):",
            reply_markup=_build_ms_lang_keyboard(cur_lang),
            parse_mode=enums.ParseMode.HTML
        )

    elif data in ("sw#ms_save_filter", "sw#finish_manual"):
        wiz = temp.SERIES_WIZARD.get(uid) or {}
        from database.series_db import create_series, series_col, get_series_by_name, _normalize
        from bson import ObjectId

        s_name = wiz.get("name", "Unknown Series")
        s_year = wiz.get("year", "N/A")
        s_langs = wiz.get("languages", [])
        if wiz.get("selected_language") and wiz["selected_language"] not in s_langs:
            s_langs.append(wiz["selected_language"])
        s_seasons = wiz.get("seasons", [])
        if wiz.get("selected_season") and wiz["selected_season"] not in s_seasons:
            s_seasons.append(wiz["selected_season"])
        s_quals = wiz.get("qualities", [])
        if wiz.get("selected_quality") and wiz["selected_quality"] not in s_quals:
            s_quals.append(wiz["selected_quality"])

        series_id = wiz.get("series_id")
        if not series_id:
            existing = await get_series_by_name(_normalize(s_name))
            if existing:
                series_id = str(existing["_id"])
                await series_col.update_one(
                    {"_id": existing["_id"]},
                    {
                        "$addToSet": {
                            "languages": {"$each": s_langs},
                            "qualities": {"$each": s_quals},
                            "seasons": {"$each": s_seasons}
                        },
                        "$set": {"updated_at": datetime.utcnow()}
                    }
                )
            else:
                series_id = await create_series({
                    "name": s_name,
                    "year": s_year,
                    "genre": wiz.get("genre", "N/A"),
                    "rating": wiz.get("rating", "N/A"),
                    "poster": wiz.get("poster", ""),
                    "description": wiz.get("description", "N/A"),
                    "languages": s_langs,
                    "seasons": s_seasons,
                    "qualities": s_quals,
                    "created_by": uid
                })

        clear_wizard_session(uid)
        temp.SERIES_WIZARD.pop(uid, None)

        try:
            if series_id:
                from database.series_db import schedule_delayed_filter_announcement
                await schedule_delayed_filter_announcement(filter_type="series", filter_id=str(series_id), delay=5)
        except Exception as ae:
            logger.warning(f"[MANUAL SERIES ANNOUNCEMENT ERROR] {ae}")

        return await query.message.edit_text(
            f"✅ <b>Series Filter Completed Successfully!</b>\n\n"
            f"📺 <b>{html.escape(s_name)}</b> ({s_year})\n"
            f"🌐 <b>Languages:</b> {', '.join(s_langs) or 'All'}\n"
            f"📅 <b>Seasons:</b> {', '.join(str(s) for s in s_seasons) or 'All'}\n"
            f"⚡ <b>Qualities:</b> {', '.join(s_quals) or 'All'}\n"
            f"📁 <b>Files Linked:</b> <code>{wiz.get('files_added', 0)}</code>\n\n"
            f"<i>Series Filter ID: <code>{series_id}</code></i>\n\n"
            "All added episodes are now active and searchable.",
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#start_auto":
        print("### AUTO SERIES BUTTON REACHED", flush=True)
        clear_wizard_session(uid)
        temp.AUTO_MOVIE.pop(uid, None)
        temp.SERIES_WIZARD.pop(uid, None)
        auto_data = {
            "state": "WAIT_IMDB",
            "user_id": uid,
            "chat_id": chat_id,
            "created_at": time.time(),
            "prompt_msg_id": query.message.id
        }
        temp.AUTO_SERIES[uid] = auto_data
        set_wizard_session(uid, workflow="AUTO_SERIES", state="WAIT_IMDB", data=auto_data, chat_id=chat_id)
        _log_wizard_step(uid, "AUTO_SERIES", "IDLE", "WAIT_IMDB")

        prompt_text = (
            "📺 <b>Automatic Series Add</b>\n\n"
            "🔎 Send the <b>Series Name</b> (e.g. <code>Breaking Bad</code> or <code>Reacher 2022</code>)\n"
            "<b>OR</b> paste an IMDb / TMDB link:\n\n"
            "<i>Accepted examples:</i>\n"
            "• <code>Stranger Things</code>\n"
            "• <code>https://www.imdb.com/title/tt9288030/</code>\n"
            "• <code>https://www.themoviedb.org/tv/12345</code>\n"
            "• <code>tt9288030</code>"
        )
        return await query.message.edit_text(
            prompt_text,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data in ("sw#start_auto_movie", "sw#auto_movie"):
        print("### AUTO MOVIE BUTTON REACHED", flush=True)
        clear_wizard_session(uid)
        temp.AUTO_SERIES.pop(uid, None)
        temp.SERIES_WIZARD.pop(uid, None)
        import uuid
        session_id = str(uuid.uuid4())[:8]
        movie_data = {
            "session_id": session_id,
            "state": "WAIT_IMDB",
            "user_id": uid,
            "chat_id": chat_id,
            "created_at": time.time(),
            "prompt_msg_id": query.message.id
        }
        temp.AUTO_MOVIE[session_id] = movie_data
        temp.AUTO_MOVIE[uid] = movie_data
        set_wizard_session(uid, workflow="AUTO_MOVIE", state="WAIT_IMDB", data=movie_data, chat_id=chat_id)
        _log_wizard_step(uid, "AUTO_MOVIE", "IDLE", "WAIT_IMDB")

        prompt_text = (
            "🎬 <b>Auto Movie Add</b>\n\n"
            "🔎 Send the <b>Movie Name</b> (e.g. <code>Marco 2024</code>)\n"
            "<b>OR</b> paste an IMDb / TMDB URL or ID:\n\n"
            "<i>Examples:</i>\n"
            "• <code>Marco 2024</code>\n"
            "• <code>https://www.imdb.com/title/tt11948256/</code>\n"
            "• <code>https://www.themoviedb.org/movie/863530</code>\n"
            "• <code>tt11948256</code>"
        )
        return await query.message.edit_text(
            prompt_text,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#auto_cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#vser_back":
        logger.info(f"[VIEW SERIES BACK]\nuser_id={uid}")
        temp.SERIES_WIZARD.pop(uid, None)
        return await send_filter_manager(query, ftype="series", page=0)

    elif data == "sw#save":
        wiz = temp.SERIES_WIZARD.get(uid)
        if wiz and wiz.get("series_id"):
            from database.series_db import series_col
            from bson import ObjectId
            try:
                await series_col.update_one(
                    {"_id": ObjectId(wiz["series_id"])},
                    {
                        "$set": {
                            "name": wiz.get("name"),
                            "year": wiz.get("year", ""),
                            "genre": wiz.get("genre", ""),
                            "description": wiz.get("description", ""),
                            "poster": wiz.get("poster", ""),
                            "languages": wiz.get("languages", []),
                            "seasons": wiz.get("seasons", []),
                            "qualities": wiz.get("qualities", []),
                            "updated_at": datetime.utcnow()
                        }
                    }
                )
            except Exception:
                pass
        if wiz and wiz.get("from_viewseries"):
            temp.SERIES_WIZARD.pop(uid, None)
            await query.answer("✅ Series saved successfully!", show_alert=True)
            return await send_filter_manager(query, ftype="series", page=0)
    elif data.startswith("sw#sfiles:") or data.startswith("sw#sfiles#"):
        series_id = data.split(":" if ":" in data else "#")[-1].strip()
        from database.series_db import get_series, scan_sdatabase_for_series, add_series_file
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("Series not found in database.", show_alert=True)
        s_name = exact.get("name", "Series")
        await query.message.edit_text(f"🔄 <b>Scanning database for files matching '{html.escape(s_name)}'...</b>", parse_mode=enums.ParseMode.HTML)
        scan_res = await scan_sdatabase_for_series(chat_id, s_name, season=None, series_id=series_id, client=client)
        new_files = scan_res.get("valid_new_files") or []
        for f in new_files:
            try:
                await add_series_file({
                    "series_id": series_id,
                    "language": f["language"],
                    "season": f["season"],
                    "episode": f["episode"],
                    "quality": f["quality"],
                    "chat_id": chat_id,
                    "file_id": f.get("file_id"),
                    "file_name": f.get("file_name"),
                    "file_size": f.get("file_size", 0)
                })
            except Exception:
                pass
        await query.answer(f"✅ Added {len(new_files)} new files!", show_alert=True)
        temp.SERIES_WIZARD[uid] = {
            "mode": "edit",
            "state": S_DONE,
            "name": exact["name"],
            "year": exact.get("year", ""),
            "genre": exact.get("genre", ""),
            "description": exact.get("description", ""),
            "poster": exact.get("poster", ""),
            "languages": exact.get("languages", []),
            "seasons": exact.get("seasons", []),
            "qualities": exact.get("qualities", []),
            "series_id": str(exact["_id"]),
            "season_modes": exact.get("season_modes", {}),
            "batch_langs": [], "batch_seasons": [], "batch_qualities": [],
            "batch_data": None,
            "from_viewseries": True
        }
        wiz = temp.SERIES_WIZARD[uid]
        return await query.message.edit_text(
            _series_card(wiz) + f"\n\n📁 <b>Synced {len(new_files)} new files.</b>\n⚙️ <b>Series Configuration:</b>",
            reply_markup=_config_menu_keyboard(series_id, True),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#sthumb:") or data.startswith("sw#sthumb#"):
        series_id = data.split(":" if ":" in data else "#")[-1].strip()
        from database.series_db import get_series
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("Series not found.", show_alert=True)
        temp.SERIES_WIZARD[uid] = {
            "mode": "edit",
            "state": S_DONE,
            "name": exact["name"],
            "year": exact.get("year", ""),
            "genre": exact.get("genre", ""),
            "description": exact.get("description", ""),
            "poster": exact.get("poster", ""),
            "languages": exact.get("languages", []),
            "seasons": exact.get("seasons", []),
            "qualities": exact.get("qualities", []),
            "series_id": str(exact["_id"]),
            "from_viewseries": True
        }
        set_wizard_session(uid, workflow="SERIES_WIZARD_EDIT_POSTER", state="WAIT_POSTER", data=temp.SERIES_WIZARD[uid], chat_id=chat_id)
        return await query.message.edit_text(
            f"🖼 <b>Edit Poster for {html.escape(exact['name'])}</b>\n\nPlease send the <b>new Poster Photo or URL</b>:\n(or click Cancel to return)",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#edit#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#sdel:") or data.startswith("sw#sdel#"):
        series_id = data.split(":" if ":" in data else "#")[-1].strip()
        from database.series_db import get_series
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("Series not found.", show_alert=True)
        confirm_markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Confirm Delete", callback_data=f"edser#delete_confirm#{series_id}")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"edser#delete_cancel#{series_id}")]
        ])
        return await query.message.edit_text(
            f"⚠️ <b>Delete Series Filter?</b>\n\n"
            f"🎬 <b>{html.escape(exact.get('name', 'Series'))}</b>\n\n"
            f"This will remove the Series Filter.",
            reply_markup=confirm_markup,
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#menu":
        temp.SERIES_WIZARD.pop(uid, None)
        temp.AUTO_SERIES.pop(uid, None)
        clear_wizard_session(uid)
        return await cmd_series_menu(client, query.message)

    elif data.startswith("sw#menu#batch"):
        wiz = temp.SERIES_WIZARD.get(uid)
        series_id = wiz.get("series_id") if wiz else None
        if not series_id and "#" in data:
            parts = data.split("#")
            if len(parts) >= 4:
                series_id = parts[3]
        if not series_id:
            return await query.answer("Series ID not found.", show_alert=True)

        from database.series_db import scan_sdatabase_for_series, add_series_file, get_series
        exact = await get_series(series_id)
        s_name = exact.get("name", "Series") if exact else "Series"
        await query.message.edit_text(f"🔄 <b>Scanning database for files matching '{s_name}'...</b>", parse_mode=enums.ParseMode.HTML)
        scan_res = await scan_sdatabase_for_series(chat_id, s_name, season=None, series_id=series_id, client=client)
        new_files = scan_res.get("valid_new_files") or []
        for f in new_files:
            try:
                await add_series_file({
                    "series_id": series_id,
                    "language": f["language"],
                    "season": f["season"],
                    "episode": f["episode"],
                    "quality": f["quality"],
                    "chat_id": chat_id,
                    "file_id": f.get("file_id"),
                    "file_name": f.get("file_name"),
                    "file_size": f.get("file_size", 0)
                })
            except Exception:
                pass
        await query.answer(f"✅ Synced {len(new_files)} files!", show_alert=True)
        if wiz:
            return await query.message.edit_text(
                _series_card(wiz) + f"\n\n📁 <b>Synced {len(new_files)} new files.</b>\n⚙️ <b>Series Configuration:</b>",
                reply_markup=_config_menu_keyboard(series_id, wiz.get("from_viewseries", True)),
                parse_mode=enums.ParseMode.HTML
            )
        else:
            return await send_filter_manager(query, ftype="series", page=0)

    elif data.startswith("sw#menu#add_ep"):
        return await query.answer("Use '📁 Add Files' to scan database or forward episode files to the channel.", show_alert=True)

    elif data.startswith("sw#edit#langs"):
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)
        langs = wiz.get("languages", [])
        return await query.message.edit_text(
            _series_card(wiz) + "\n\n🌐 <b>Toggle Available Languages:</b>\nClick a language to add/remove, then click Submit:",
            reply_markup=_lang_keyboard(langs, show_custom=False),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#edit#seasons"):
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)
        seasons = wiz.get("seasons", [])
        return await query.message.edit_text(
            _series_card(wiz) + "\n\n📅 <b>Toggle Available Seasons:</b>\nClick a season to add/remove, then click Submit:",
            reply_markup=_season_keyboard(MAX_SEASONS, seasons, show_skip=False),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#edit#quals"):
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)
        quals = wiz.get("qualities", [])
        return await query.message.edit_text(
            _series_card(wiz) + "\n\n⚡ <b>Toggle Available Qualities:</b>\nClick a quality to add/remove, then click Submit:",
            reply_markup=_quality_keyboard(quals, show_custom=False),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#edit#poster"):
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)
        set_wizard_session(uid, workflow="SERIES_WIZARD_EDIT_POSTER", state="WAIT_POSTER", data=wiz, chat_id=chat_id)
        return await query.message.edit_text(
            "🖼 <b>Edit Series Poster</b>\n\nPlease send the <b>new Poster Photo or URL</b>:\n(or click Cancel to return)",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#edit#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("sw#edit#second_name"):
        wiz = temp.SERIES_WIZARD.get(uid)
        series_id = None
        if "#" in data:
            parts = data.split("#")
            if len(parts) >= 4:
                series_id = parts[3]
        if not series_id and wiz:
            series_id = wiz.get("series_id")
        if not series_id:
            return await query.answer("Series ID not found.", show_alert=True)

        from database.series_db import get_series
        exact = await get_series(series_id)
        if not exact:
            return await query.answer("Series not found.", show_alert=True)
        s_name = exact.get("name", "Series")
        cur_sec = exact.get("second_name") or "None"

        set_wizard_session(
            uid,
            workflow="SERIES_EDIT_SECOND_NAME",
            state="WAIT_SECOND_NAME",
            data={"series_id": series_id, "name": s_name},
            chat_id=chat_id
        )
        return await query.message.edit_text(
            f"🏷 <b>Edit Second Filter Name (Alias)</b>\n\n"
            f"📺 <b>Series:</b> <code>{html.escape(s_name)}</code>\n"
            f"<b>Current Second Name:</b> <code>{html.escape(cur_sec)}</code>\n\n"
            "📝 Please send the new <b>Second Filter Name / Alias</b> for this series:\n"
            "<i>(Send /remove to clear, or click Cancel)</i>",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#edit#cancel")]]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#edit#cancel":
        wiz = temp.SERIES_WIZARD.get(uid)
        clear_wizard_session(uid)
        if wiz:
            return await query.message.edit_text(
                _series_card(wiz) + "\n\n⚙️ <b>Series Configuration</b>\nChoose an option to edit:",
                reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                parse_mode=enums.ParseMode.HTML
            )
        else:
            return await send_filter_manager(query, ftype="series", page=0)

    elif data in ("sw#cancel", "sw#auto_cancel", "sw#auto_movie_cancel"):
        wiz = temp.SERIES_WIZARD.get(uid)
        if wiz and wiz.get("from_viewseries"):
            temp.SERIES_WIZARD.pop(uid, None)
            return await send_filter_manager(query, ftype="series", page=0)

        for sess_id, t in list(AUTO_MOVIE_METADATA_TASKS.items()):
            m_data = getattr(temp, "AUTO_MOVIE", {}).get(sess_id, {})
            if m_data.get("user_id") == uid or m_data.get("admin_id") == uid:
                if t and not t.done():
                    t.cancel()
                AUTO_MOVIE_METADATA_TASKS.pop(sess_id, None)

        for sess_id, t in list(AUTO_SERIES_METADATA_TASKS.items()):
            s_data = getattr(temp, "AUTO_SERIES", {}).get(sess_id, {})
            if s_data.get("user_id") == uid or s_data.get("admin_id") == uid:
                if t and not t.done():
                    t.cancel()
                AUTO_SERIES_METADATA_TASKS.pop(sess_id, None)

        for sess_id, t in list(AUTO_MOVIE_SCAN_TASKS.items()):
            m_data = getattr(temp, "AUTO_MOVIE", {}).get(sess_id, {})
            if m_data.get("user_id") == uid or m_data.get("admin_id") == uid:
                ev = AUTO_MOVIE_CANCEL_EVENTS.get(sess_id)
                if ev:
                    ev.set()
                if t and not t.done():
                    t.cancel()
                AUTO_MOVIE_SCAN_TASKS.pop(sess_id, None)

        cancel_wizard_session(uid)
        clear_wizard_session(uid)
        temp.AUTO_MOVIE.pop(uid, None)
        temp.AUTO_SERIES.pop(uid, None)
        temp.MOVIE_WIZARD.pop(uid, None)
        temp.SERIES_WIZARD.pop(uid, None)
        return await query.message.edit_text(
            "❌ <b>Action cancelled.</b>",
            parse_mode=enums.ParseMode.HTML
        )

    # ── Wizard Selection Steps ───────────────────────────────────────────────
    wiz = temp.SERIES_WIZARD.get(uid)
    if not wiz:
        return await query.answer("Session expired. Please start over.", show_alert=True)

    if data.startswith("sw#lang#"):
        val = data.split("#")[2]
        if val == "submit":
            if not wiz.get("languages"):
                return await query.answer("Please select at least one language.", show_alert=True)
            if wiz.get("mode") == "edit":
                return await query.message.edit_text(
                    _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                    reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                    parse_mode=enums.ParseMode.HTML
                )
            wiz["state"] = S_SEASONS
            set_wizard_session(uid, workflow="SERIES_WIZARD", state=S_SEASONS, data=wiz, chat_id=chat_id)
            return await query.message.edit_text(
                _series_card(wiz) + "\n\n📅 <b>Select Available Seasons:</b>",
                reply_markup=_season_keyboard(MAX_SEASONS, wiz.get("seasons", []), show_skip=True),
                parse_mode=enums.ParseMode.HTML
            )
        elif val == "back":
            if wiz.get("mode") == "edit":
                return await query.message.edit_text(
                    _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                    reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                    parse_mode=enums.ParseMode.HTML
                )
            wiz["state"] = S_POSTER
            set_wizard_session(uid, workflow="SERIES_WIZARD", state=S_POSTER, data=wiz, chat_id=chat_id)
            return await query.message.edit_text(
                "Please send a <b>Poster URL / Photo</b> or /skip:",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                parse_mode=enums.ParseMode.HTML
            )
        else:
            langs = wiz.setdefault("languages", [])
            if val in langs:
                langs.remove(val)
            else:
                langs.append(val)
            return await query.message.edit_reply_markup(reply_markup=_lang_keyboard(langs, show_custom=(wiz.get("mode") != "edit")))

    elif data == "sw#season_scan_prompt":
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)
        wiz["state"] = "WAIT_SCAN_SEASON"
        set_wizard_session(uid, workflow="SERIES_WIZARD", state="WAIT_SCAN_SEASON", data=wiz, chat_id=chat_id)
        season_markup = _season_keyboard(10, [], show_skip=True)
        return await query.message.edit_text(
            f"📺 Series: <b>{html.escape(wiz.get('name', 'Series'))}</b>\n\n"
            "📅 <b>Select or Enter Season to Scan:</b>\n"
            "Click a season below or send season number (e.g. <code>1</code>, <code>2</code>) or /skip for All Seasons:",
            reply_markup=season_markup,
            parse_mode=enums.ParseMode.HTML
        )

    elif data == "sw#save_manual":
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)

        s_title = wiz.get("name", "Series")
        s_year = wiz.get("year", "N/A")
        scan_res = wiz.get("scan_res") or {}
        valid_files = scan_res.get("valid_new_files") or scan_res.get("all_matching_files") or []

        from database.series_db import get_series_by_name, create_series, add_series_file, series_col
        from bson import ObjectId

        existing = await get_series_by_name(_normalize(s_title))
        org_seasons = scan_res.get("organized_by_season") or {}
        seasons_found = sorted([int(s) for s in org_seasons.keys() if str(s).isdigit()]) if org_seasons else (wiz.get("seasons") or [wiz.get("target_season") or 1])

        all_langs = set()
        all_quals = set()
        for f in valid_files:
            if f.get("language"):
                all_langs.add(f["language"])
            if f.get("quality"):
                all_quals.add(f["quality"])

        languages_list = sorted(list(all_langs)) if all_langs else (wiz.get("languages") or ["Malayalam", "Tamil", "Hindi", "English"])
        qualities_list = sorted(list(all_quals)) if all_quals else (wiz.get("qualities") or ["480p", "720p", "1080p"])

        if existing:
            series_id = str(existing["_id"])
            await series_col.update_one(
                {"_id": ObjectId(series_id)},
                {
                    "$addToSet": {
                        "languages": {"$each": languages_list},
                        "seasons": {"$each": seasons_found},
                        "qualities": {"$each": qualities_list}
                    },
                    "$set": {
                        "year": s_year if s_year != "N/A" else existing.get("year", "N/A"),
                        "poster": wiz.get("poster") or existing.get("poster", ""),
                        "rating": wiz.get("rating") or existing.get("rating", ""),
                        "genre": wiz.get("genre") or existing.get("genre", "Drama"),
                        "description": wiz.get("description") or existing.get("description", ""),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
        else:
            series_id = await create_series({
                "name": s_title,
                "year": s_year,
                "genre": wiz.get("genre", "Drama"),
                "rating": wiz.get("rating", ""),
                "poster": wiz.get("poster", ""),
                "description": wiz.get("description", ""),
                "languages": languages_list,
                "seasons": seasons_found,
                "qualities": qualities_list,
                "created_by": uid
            })

        for f in valid_files:
            try:
                await add_series_file({
                    "series_id": str(series_id),
                    "language": f["language"],
                    "season": f["season"],
                    "episode": f["episode"],
                    "quality": f["quality"],
                    "chat_id": chat_id,
                    "file_id": f.get("file_id"),
                    "file_name": f.get("file_name"),
                    "file_size": f.get("file_size", 0)
                })
            except Exception as fe:
                logger.error(f"[MANUAL SERIES SAVE ERROR] {fe}")

        clear_wizard_session(uid)
        temp.SERIES_WIZARD.pop(uid, None)
        try:
            from database.series_db import schedule_delayed_filter_announcement
            await schedule_delayed_filter_announcement(filter_type="series", filter_id=str(series_id), delay=5)
        except Exception:
            pass

        card_text = (
            f"📺 <b>Manual Series Filter Saved!</b>\n\n"
            f"<b>{html.escape(str(s_title))}</b> ({s_year})\n"
            f"📁 <b>Matching Episodes Linked:</b> {len(valid_files)}\n"
            f"🌐 <b>Languages:</b> {', '.join(languages_list)}\n"
            f"⚡ <b>Qualities:</b> {', '.join(qualities_list)}\n\n"
            "Series is ready and searchable by users."
        )
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Add More Episodes", callback_data=f"sw#sfiles:{series_id}")],
            [InlineKeyboardButton("🖼 Change Poster", callback_data=f"sw#sthumb:{series_id}")],
            [InlineKeyboardButton("🗑 Delete Series", callback_data=f"sw#sdel:{series_id}")],
            [InlineKeyboardButton("« Back to Menu", callback_data="sw#menu")]
        ])
        return await query.message.edit_text(card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)

    elif data == "sw#cs_manual":
        wiz = temp.SERIES_WIZARD.get(uid)
        if not wiz:
            return await query.answer("Session expired.", show_alert=True)

        s_title = wiz.get("name", "Series")
        s_year = wiz.get("year", "N/A")

        from database.series_db import get_series_by_name, create_series, series_col
        from bson import ObjectId

        existing = await get_series_by_name(_normalize(s_title))
        languages_list = wiz.get("languages") or []
        qualities_list = wiz.get("qualities") or []
        seasons_found = wiz.get("seasons") or ([wiz.get("target_season")] if wiz.get("target_season") else [1])

        if existing:
            series_id = str(existing["_id"])
            await series_col.update_one(
                {"_id": ObjectId(series_id)},
                {
                    "$set": {
                        "name": s_title,
                        "year": s_year if s_year != "N/A" else existing.get("year", "N/A"),
                        "poster": wiz.get("poster") or existing.get("poster", ""),
                        "rating": wiz.get("rating") or existing.get("rating", ""),
                        "genre": wiz.get("genre") or existing.get("genre", "Drama"),
                        "description": wiz.get("description") or existing.get("description", ""),
                        "status": "coming_soon",
                        "coming_soon": True,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
        else:
            series_id = await create_series({
                "name": s_title,
                "year": s_year,
                "genre": wiz.get("genre", "Drama"),
                "rating": wiz.get("rating", ""),
                "poster": wiz.get("poster", ""),
                "description": wiz.get("description", ""),
                "languages": languages_list,
                "seasons": seasons_found,
                "qualities": qualities_list,
                "created_by": uid,
                "status": "coming_soon",
                "coming_soon": True
            })

        logger.info(f"[MANUAL SERIES COMING SOON FILTER CREATE] series_id={series_id} name={s_title}")

        clear_wizard_session(uid)
        temp.SERIES_WIZARD.pop(uid, None)

        card_text = (
            f"⏳ <b>Coming Soon Series Filter Saved!</b>\n\n"
            f"📺 <b>{html.escape(str(s_title))}</b> ({s_year})\n\n"
            f"<i>This series filter is saved as <b>Coming Soon</b>. It will show metadata & poster with 'Coming soon!' button, and will automatically activate once files are added.</i>\n\n"
            f"<i>Series Filter ID: <code>{series_id}</code></i>"
        )
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📁 Add Files / Resync", callback_data=f"sw#sfiles:{series_id}")],
            [InlineKeyboardButton("« Back to Menu", callback_data="sw#menu")]
        ])
        return await query.message.edit_text(card_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)

    elif data.startswith("sw#season#"):
        val = data.split("#")[2]
        if wiz.get("mode") == "edit":
            if val in ("submit", "skip"):
                return await query.message.edit_text(
                    _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                    reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                    parse_mode=enums.ParseMode.HTML
                )
            elif val == "back":
                return await query.message.edit_text(
                    _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                    reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                    parse_mode=enums.ParseMode.HTML
                )
            else:
                try:
                    s_int = int(val)
                    seasons = wiz.setdefault("seasons", [])
                    if s_int in seasons:
                        seasons.remove(s_int)
                    else:
                        seasons.append(s_int)
                    return await query.message.edit_reply_markup(reply_markup=_season_keyboard(MAX_SEASONS, seasons, show_skip=False))
                except Exception:
                    pass
        else:
            # Create mode: Trigger scan for series + season
            if val == "back":
                wiz["state"] = S_NAME
                set_wizard_session(uid, workflow="SERIES_WIZARD", state=S_NAME, data=wiz, chat_id=chat_id)
                return await query.message.edit_text(
                    "📝 <b>Manual Series Adding</b>\n\nPlease send the <b>Series Name</b>.\n\nExample:\n<code>Loki</code>",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]]),
                    parse_mode=enums.ParseMode.HTML
                )

            target_season = int(val) if val.isdigit() else None
            await query.message.edit_text(
                f"🔍 <b>Searching files for '{html.escape(wiz['name'])}'...</b>",
                parse_mode=enums.ParseMode.HTML
            )
            from database.series_db import scan_sdatabase_for_series
            scan_res = await scan_sdatabase_for_series(chat_id, wiz["name"], season=target_season, client=client)
            wiz["scan_res"] = scan_res
            wiz["target_season"] = target_season
            temp.SERIES_WIZARD[uid] = wiz

            valid_files = scan_res.get("valid_new_files") or scan_res.get("all_matching_files") or []
            tot_matched = scan_res.get("total_matched", 0)

            if tot_matched == 0:
                return await query.message.edit_text(
                    f"❌ <b>No matching files found for '{html.escape(wiz['name'])}'.</b>\n\n"
                    "Please ensure episode files exist in your database with Series Name and Season/Episode (e.g. <code>S01E01</code>).",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⏳ Coming Soon", callback_data="sw#cs_manual")],
                        [InlineKeyboardButton("🔄 Try Another Name", callback_data="sw#start_manual")],
                        [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
                    ]),
                    parse_mode=enums.ParseMode.HTML
                )

            org_seasons = scan_res.get("organized_by_season", {})
            seasons_disp = ", ".join(f"Season {s}" for s in sorted(org_seasons.keys())) if org_seasons else f"Season {target_season or 1}"

            langs = set(f["language"] for f in valid_files if f.get("language"))
            quals = set(f["quality"] for f in valid_files if f.get("quality"))

            res_text = (
                f"📊 <b>Manual Series Scan Result</b>\n\n"
                f"📺 <b>Series:</b> <code>{html.escape(wiz['name'])}</code>\n"
                f"📅 <b>Seasons:</b> {seasons_disp}\n"
                f"🌐 <b>Languages:</b> {', '.join(langs) or 'English'}\n"
                f"⚡ <b>Qualities:</b> {', '.join(quals) or '720p'}\n"
                f"📁 <b>Matching Files:</b> {tot_matched}\n"
                f"🆕 <b>New Files:</b> {len(scan_res.get('valid_new_files', []))}\n\n"
                "Click <b>Save Series Filter</b> below to save."
            )

            save_markup = InlineKeyboardMarkup([
                [InlineKeyboardButton(f"💾 Save Series Filter ({tot_matched} Files)", callback_data="sw#save_manual")],
                [InlineKeyboardButton("⏳ Coming Soon", callback_data="sw#cs_manual")],
                [InlineKeyboardButton("❌ Cancel", callback_data="sw#cancel")]
            ])
            return await query.message.edit_text(res_text, reply_markup=save_markup, parse_mode=enums.ParseMode.HTML)

    elif data.startswith("sw#quality#"):
        val = data.split("#")[2]
        if val == "submit":
            if not wiz.get("qualities"):
                return await query.answer("Please select at least one quality.", show_alert=True)
            if wiz.get("mode") == "edit":
                return await query.message.edit_text(
                    _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                    reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                    parse_mode=enums.ParseMode.HTML
                )
            # Create mode: Commit to database!
            from database.series_db import create_series, search_series
            series_id = await create_series({
                "name": wiz["name"],
                "year": wiz.get("year", ""),
                "genre": wiz.get("genre", ""),
                "rating": wiz.get("rating", ""),
                "poster": wiz.get("poster", ""),
                "description": wiz.get("description", ""),
                "languages": wiz.get("languages", []),
                "seasons": wiz.get("seasons", []),
                "qualities": wiz.get("qualities", []),
                "created_by": uid
            })
            logger.info(f"[SERIES SEARCH VERIFY] name={wiz['name']} series_id={series_id}")
            try:
                from database.series_db import schedule_delayed_filter_announcement
                await schedule_delayed_filter_announcement(filter_type="series", filter_id=str(series_id), delay=5)
            except Exception as ae:
                logger.warning(f"[MANUAL SERIES CREATE ANNOUNCEMENT ERROR] {ae}")
            clear_wizard_session(uid)
            temp.SERIES_WIZARD.pop(uid, None)
            return await query.message.edit_text(
                f"✅ <b>Series Filter Created Successfully!</b>\n\n📺 <b>{html.escape(wiz['name'])}</b>\n\n<i>ID: <code>{series_id}</code></i>",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📁 Add Files / Batch", callback_data=f"sw#menu#batch#{series_id}")]]),
                parse_mode=enums.ParseMode.HTML
            )
        elif val == "back":
            if wiz.get("mode") == "edit":
                return await query.message.edit_text(
                    _series_card(wiz) + "\n\n⚙️ <b>Edit Series Configuration</b>\nChoose an option to edit:",
                    reply_markup=_config_menu_keyboard(wiz.get("series_id"), wiz.get("from_viewseries", True)),
                    parse_mode=enums.ParseMode.HTML
                )
            wiz["state"] = S_SEASONS
            set_wizard_session(uid, workflow="SERIES_WIZARD", state=S_SEASONS, data=wiz, chat_id=chat_id)
            return await query.message.edit_text(
                _series_card(wiz) + "\n\n📅 <b>Select Available Seasons:</b>",
                reply_markup=_season_keyboard(MAX_SEASONS, wiz.get("seasons", []), show_skip=True),
                parse_mode=enums.ParseMode.HTML
            )
        else:
            quals = wiz.setdefault("qualities", [])
            if val in quals:
                quals.remove(val)
            else:
                quals.append(val)
            return await query.message.edit_reply_markup(reply_markup=_quality_keyboard(quals, show_custom=(wiz.get("mode") != "edit")))


# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 
# ─── AUTO MOVIE CALLBACK HANDLER (am_) ───────────────────────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ 

@Client.on_callback_query(filters.regex(r"^(am_|amb_)"), group=-15)
async def auto_movie_callbacks(client: Client, query: CallbackQuery):
    try:
        await query.answer()
    except Exception:
        pass

    uid = query.from_user.id
    if not _is_admin(uid):
        return await query.answer("❌ Not authorized", show_alert=True)

    data = query.data

    if data.startswith("am_save:"):
        session_id = data.split(":")[1]
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid)
        if not movie_data:
            return await query.answer("⚠️ Session expired. Please scan again.", show_alert=True)

        logger.info("[AUTO MOVIE] FILTER SAVE")
        from database.series_db import scan_movie_batch_by_name_year, create_super_movie, search_super_movies, get_super_movie

        # Strict gate: Re-verify that actual matching files exist in DB
        logger.info("[AUTO MOVIE] FILTER VERIFY")
        scan_check = await scan_movie_batch_by_name_year(
            title=movie_data["title"],
            year=movie_data.get("year"),
            imdb_id=movie_data.get("imdb_id"),
            tmdb_id=movie_data.get("tmdb_id"),
            original_language=movie_data.get("original_language"),
        )
        matching_files = scan_check.get("matching_files", [])
        if not matching_files:
            return await query.answer("❌ No matching movie files available in database to create this filter.", show_alert=True)

        file_ids = [f["file_id"] for f in matching_files if f.get("file_id")]
        if not file_ids:
            return await query.answer("❌ No matching movie files available in database to create this filter.", show_alert=True)

        movie_id = await create_super_movie({
            "title": movie_data["title"],
            "year": movie_data.get("year", "N/A"),
            "genre": movie_data.get("genre", "N/A"),
            "rating": movie_data.get("rating", ""),
            "poster": movie_data.get("poster", ""),
            "posters": movie_data.get("posters") or ([movie_data.get("poster")] if movie_data.get("poster") else []),
            "description": movie_data.get("description", ""),
            "languages": list(movie_data.get("grouped", {}).keys()),
            "qualities": list({q for l in movie_data.get("grouped", {}).values() for q in l.keys()}),
            "file_ids": file_ids,
            "imdb_id": movie_data.get("imdb_id"),
            "tmdb_id": movie_data.get("tmdb_id"),
            "original_language": movie_data.get("original_language", ""),
            "created_by": uid,
            "status": "active"
        })

        logger.info(
            f"[AUTO MOVIE FILTER CREATE]\n"
            f"movie_id={movie_id}\n"
            f"files={len(file_ids)}"
        )
        verify_check = await search_super_movies(movie_data["title"])
        if verify_check:
            logger.info(f"[AUTO MOVIE FILTER VERIFY] result=SUCCESS movie_id={movie_id}")
        else:
            logger.error(f"[AUTO MOVIE FILTER VERIFY] result=FAILED movie_id={movie_id}")

        clear_wizard_session(uid)
        movie_data["movie_id"] = str(movie_id)
        temp.AUTO_MOVIE[session_id] = movie_data
        temp.AUTO_MOVIE.pop(uid, None)

        try:
            from database.series_db import schedule_delayed_filter_announcement
            await schedule_delayed_filter_announcement(filter_type="movie", filter_id=str(movie_id), delay=5)
        except Exception as ae:
            logger.warning(f"[AUTO MOVIE ANNOUNCEMENT ERROR] {ae}")

        title_esc = html.escape(str(movie_data.get('title', '')))
        year_esc = html.escape(str(movie_data.get('year', '')))
        tot_files = len(file_ids)

        return await query.message.edit_text(
            f"✅ <b>Super Movie Filter Saved Successfully!</b>\n\n"
            f"🎬 <b>{title_esc} ({year_esc})</b>\n\n"
            f"📁 <b>Linked Files:</b> {tot_files}\n"
            f"<i>Super Movie Filter ID: <code>{movie_id}</code></i>",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔎 Search Movie", callback_data=f"amb_search:{movie_id}")],
                [InlineKeyboardButton("📦 Batch Add Files", callback_data=f"am_batch:{session_id}")],
                [InlineKeyboardButton("🏠 Close", callback_data="amb_close")]
            ]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("am_cs:"):
        session_id = data.split(":")[1]
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid)
        if not movie_data:
            return await query.answer("⚠️ Session expired. Please scan again.", show_alert=True)

        logger.info("[AUTO MOVIE COMING SOON] FILTER SAVE")
        from database.series_db import create_super_movie, search_super_movies

        movie_id = await create_super_movie({
            "title": movie_data["title"],
            "year": movie_data.get("year", "N/A"),
            "genre": movie_data.get("genre", "N/A"),
            "rating": movie_data.get("rating", ""),
            "poster": movie_data.get("poster", ""),
            "posters": movie_data.get("posters") or ([movie_data.get("poster")] if movie_data.get("poster") else []),
            "description": movie_data.get("description", ""),
            "languages": list(movie_data.get("grouped", {}).keys()),
            "qualities": list({q for l in movie_data.get("grouped", {}).values() for q in l.keys()}),
            "file_ids": [],
            "imdb_id": movie_data.get("imdb_id"),
            "tmdb_id": movie_data.get("tmdb_id"),
            "original_language": movie_data.get("original_language", ""),
            "created_by": uid,
            "status": "coming_soon",
            "coming_soon": True
        })

        logger.info(
            f"[AUTO MOVIE COMING SOON FILTER CREATE]\n"
            f"movie_id={movie_id}\n"
            f"coming_soon=True"
        )
        verify_check = await search_super_movies(movie_data["title"])
        if verify_check:
            logger.info(f"[AUTO MOVIE COMING SOON FILTER VERIFY] result=SUCCESS movie_id={movie_id}")
        else:
            logger.error(f"[AUTO MOVIE COMING SOON FILTER VERIFY] result=FAILED movie_id={movie_id}")

        clear_wizard_session(uid)
        temp.AUTO_MOVIE.pop(uid, None)
        temp.AUTO_MOVIE.pop(session_id, None)

        title_esc = html.escape(str(movie_data.get('title', '')))
        year_esc = html.escape(str(movie_data.get('year', '')))

        return await query.message.edit_text(
            f"⏳ <b>Coming Soon Movie Filter Saved!</b>\n\n"
            f"🎬 <b>{title_esc} ({year_esc})</b>\n\n"
            f"<i>This filter is saved as <b>Coming Soon</b>. It will show metadata & poster with 'Coming soon!' button, and will automatically activate once files are added.</i>\n\n"
            f"<i>Super Movie Filter ID: <code>{movie_id}</code></i>",
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("am_scan:"):
        session_id = data.split(":")[1]
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid)
        if not movie_data:
            return await query.answer("⚠️ Session expired.", show_alert=True)
        return await run_auto_movie_scan(client, query.message.chat.id, query.message, session_id, movie_data)

    elif data.startswith("am_cancel:"):
        session_id = data.split(":")[1]
        clear_wizard_session(uid)
        temp.AUTO_MOVIE.pop(uid, None)
        temp.AUTO_MOVIE.pop(session_id, None)
        return await query.message.edit_text("❌ <b>Auto Movie Add cancelled.</b>", parse_mode=enums.ParseMode.HTML)

    elif data.startswith("am_qual:"):
        parts = data.split(":")
        session_id = parts[1]
        lang = parts[2]
        qual = parts[3]
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid)
        if not movie_data:
            return await query.answer("⚠️ Session expired.", show_alert=True)
        files = movie_data.get("grouped", {}).get(lang, {}).get(qual, [])
        return await query.message.edit_text(
            _build_auto_movie_file_text(movie_data, lang, qual),
            reply_markup=_build_auto_movie_file_keyboard(session_id, lang, qual, files, page=0),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("am_back:"):
        session_id = data.split(":")[1]
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid)
        if not movie_data:
            return await query.answer("⚠️ Session expired.", show_alert=True)
        return await query.message.edit_text(
            _build_auto_movie_lang_text(movie_data),
            reply_markup=_build_auto_movie_lang_keyboard(session_id, movie_data),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("am_batch:"):
        session_id = data.split(":")[1]
        movie_data = temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid) or {}
        if not movie_data:
            b_prev = temp.AUTO_MOVIE_BATCH.get(uid)
            if b_prev and b_prev.get("session_id") == session_id:
                movie_data = b_prev
        if not movie_data:
            return await query.answer("⚠️ Session expired.", show_alert=True)

        logger.info("[AUTO MOVIE BATCH] START AUTO-DETECT MODE")
        movie_id = movie_data.get("movie_id")
        bdata = {
            "movie_id": str(movie_id) if movie_id else None,
            "title": movie_data.get("title", "Movie"),
            "year": movie_data.get("year", "N/A"),
            "poster": movie_data.get("poster", ""),
            "posters": movie_data.get("posters", []),
            "rating": movie_data.get("rating", ""),
            "genre": movie_data.get("genre", "N/A"),
            "description": movie_data.get("description", ""),
            "imdb_id": movie_data.get("imdb_id"),
            "tmdb_id": movie_data.get("tmdb_id"),
            "original_language": movie_data.get("original_language", ""),
            "user_id": uid,
            "session_id": session_id,
            "mode": "auto",
            "state": AUTO_MOVIE_BATCH_WAIT,
            "files_added": 0,
            "duplicates": 0
        }
        temp.AUTO_MOVIE_BATCH[uid] = bdata
        set_wizard_session(uid, workflow="SUPER_MOVIE_BATCH", state=AUTO_MOVIE_BATCH_WAIT, data=bdata, chat_id=query.message.chat.id)

        prompt_files = (
            f"📦 <b>Batch Add Movie Files (Auto-Detect)</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(str(bdata.get('title', 'Movie')))}</code> ({html.escape(str(bdata.get('year', '')) )})\n\n"
            f"✨ <b>Language &amp; Quality</b> will be automatically detected from every file (even if the filename spelling differs).\n\n"
            "👉 <b>How to map/add files:</b>\n"
            "1. Send: <code>/sbatch &lt;first_link&gt; &lt;last_link&gt;</code>\n"
            "2. Or paste the first &amp; last database channel links directly\n"
            "3. Or send: <code>/slink &lt;message_link&gt;</code>\n"
            "4. Or forward video/document files directly here"
        )
        btns = [
            [InlineKeyboardButton("🎛 Manual Lang/Quality", callback_data=f"amb_manual:{session_id}")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"amb_cancel:{session_id}")]
        ]
        return await query.message.edit_text(
            prompt_files,
            reply_markup=InlineKeyboardMarkup(btns),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("amb_manual:"):
        session_id = data.split(":")[1]
        bdata = temp.AUTO_MOVIE_BATCH.get(uid) or temp.AUTO_MOVIE.get(session_id) or temp.AUTO_MOVIE.get(uid) or {}
        if not bdata:
            return await query.answer("⚠️ Session expired.", show_alert=True)
        bdata = dict(bdata)
        bdata["mode"] = "manual"
        bdata["state"] = AUTO_MOVIE_BATCH_LANGUAGE
        bdata["session_id"] = session_id
        temp.AUTO_MOVIE_BATCH[uid] = bdata
        set_wizard_session(uid, workflow="SUPER_MOVIE_BATCH", state=AUTO_MOVIE_BATCH_LANGUAGE, data=bdata, chat_id=query.message.chat.id)

        lang_btns = [
            [InlineKeyboardButton("Malayalam", callback_data=f"amb_lang:{session_id}:Malayalam"), InlineKeyboardButton("Tamil", callback_data=f"amb_lang:{session_id}:Tamil")],
            [InlineKeyboardButton("Hindi", callback_data=f"amb_lang:{session_id}:Hindi"), InlineKeyboardButton("Telugu", callback_data=f"amb_lang:{session_id}:Telugu")],
            [InlineKeyboardButton("Kannada", callback_data=f"amb_lang:{session_id}:Kannada"), InlineKeyboardButton("English", callback_data=f"amb_lang:{session_id}:English")],
            [InlineKeyboardButton("Dual Audio", callback_data=f"amb_lang:{session_id}:Dual Audio"), InlineKeyboardButton("Multi Audio", callback_data=f"amb_lang:{session_id}:Multi Audio")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"amb_cancel:{session_id}")]
        ]
        return await query.message.edit_text(
            f"📦 <b>Batch Add Files (Manual)</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(str(bdata.get('title', 'Movie')))}</code> ({bdata.get('year', '')})\n\n"
            "🌐 <b>Step 1: Select Language:</b>",
            reply_markup=InlineKeyboardMarkup(lang_btns),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("amb_lang:"):
        parts = data.split(":")
        session_id = parts[1]
        lang = parts[2]
        bdata = temp.AUTO_MOVIE_BATCH.get(uid) or {}
        bdata["language"] = lang
        bdata["state"] = "AUTO_MOVIE_BATCH_QUALITY"
        set_wizard_session(uid, workflow="SUPER_MOVIE_BATCH", state="AUTO_MOVIE_BATCH_QUALITY", data=bdata, chat_id=query.message.chat.id)
        temp.AUTO_MOVIE_BATCH[uid] = bdata
        logger.info(f"[AUTO MOVIE BATCH] LANGUAGE {lang}")

        qual_btns = [
            [InlineKeyboardButton("360p", callback_data=f"amb_qual:{session_id}:{lang}:360p"), InlineKeyboardButton("480p", callback_data=f"amb_qual:{session_id}:{lang}:480p")],
            [InlineKeyboardButton("540p", callback_data=f"amb_qual:{session_id}:{lang}:540p"), InlineKeyboardButton("720p", callback_data=f"amb_qual:{session_id}:{lang}:720p")],
            [InlineKeyboardButton("1080p", callback_data=f"amb_qual:{session_id}:{lang}:1080p"), InlineKeyboardButton("2160p", callback_data=f"amb_qual:{session_id}:{lang}:2160p")],
            [InlineKeyboardButton("WEB-DL", callback_data=f"amb_qual:{session_id}:{lang}:WEB-DL"), InlineKeyboardButton("BluRay", callback_data=f"amb_qual:{session_id}:{lang}:BluRay")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"amb_cancel:{session_id}")]
        ]
        return await query.message.edit_text(
            f"📦 <b>Batch Add Files</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(bdata.get('title', 'Movie'))}</code> ({bdata.get('year', '')})\n"
            f"🌐 <b>Language:</b> <code>{lang}</code>\n\n"
            "⚡ <b>Step 2: Select Quality:</b>",
            reply_markup=InlineKeyboardMarkup(qual_btns),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("amb_qual:"):
        parts = data.split(":")
        session_id = parts[1]
        lang = parts[2]
        qual = parts[3]
        bdata = temp.AUTO_MOVIE_BATCH.get(uid) or {}
        bdata["quality"] = qual
        bdata["state"] = "AUTO_MOVIE_BATCH_WAIT"
        set_wizard_session(uid, workflow="SUPER_MOVIE_BATCH", state="AUTO_MOVIE_BATCH_WAIT", data=bdata, chat_id=query.message.chat.id)
        temp.AUTO_MOVIE_BATCH[uid] = bdata
        logger.info(f"[AUTO MOVIE BATCH] QUALITY {qual}")

        summary_text = (
            "📋 <b>Batch Add Confirmation</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(bdata.get('title', 'Movie'))}</code> ({bdata.get('year', '')})\n"
            f"🌐 <b>Language:</b> <code>{lang}</code>\n"
            f"⚡ <b>Quality:</b> <code>{qual}</code>\n\n"
            "Click <b>Submit</b> to proceed to adding files."
        )
        submit_btns = [
            [InlineKeyboardButton("✅ Submit", callback_data=f"amb_submit:{session_id}")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"amb_cancel:{session_id}")]
        ]
        return await query.message.edit_text(summary_text, reply_markup=InlineKeyboardMarkup(submit_btns), parse_mode=enums.ParseMode.HTML)

    elif data.startswith("amb_submit:"):
        session_id = data.split(":")[1]
        bdata = temp.AUTO_MOVIE_BATCH.get(uid) or {}
        bdata["state"] = "AUTO_MOVIE_BATCH_WAIT"
        set_wizard_session(uid, workflow="SUPER_MOVIE_BATCH", state="AUTO_MOVIE_BATCH_WAIT", data=bdata, chat_id=query.message.chat.id)
        temp.AUTO_MOVIE_BATCH[uid] = bdata

        prompt_files = (
            f"📥 <b>Send Movie Files</b>\n\n"
            f"🎬 <b>Movie:</b> <code>{html.escape(bdata.get('title', 'Movie'))}</code> ({bdata.get('year', '')})\n"
            f"🌐 <b>Language:</b> <code>{bdata.get('language')}</code>\n"
            f"⚡ <b>Quality:</b> <code>{bdata.get('quality')}</code>\n\n"
            "👉 <b>How to add files:</b>\n"
            "1. <b>Forward</b> video/document files directly here.\n"
            "2. Or send: <code>/sbatch &lt;from_link&gt; &lt;to_link&gt;</code>\n"
            "3. Or send: <code>/slink &lt;message_link&gt;</code>"
        )
        return await query.message.edit_text(
            prompt_files,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=f"amb_cancel:{session_id}")]]),
            parse_mode=enums.ParseMode.HTML
        )

    elif data.startswith("amb_cancel:"):
        session_id = data.split(":")[1]
        clear_wizard_session(uid)
        temp.AUTO_MOVIE_BATCH.pop(uid, None)
        return await query.message.edit_text("❌ <b>Batch Add Files cancelled.</b>", parse_mode=enums.ParseMode.HTML)

    elif data.startswith("amb_search:"):
        movie_id = data.split(":")[1]
        from database.series_db import get_super_movie
        movie = await get_super_movie(movie_id)
        if not movie:
            return await query.answer("Movie not found in database.", show_alert=True)
        return await render_super_movie_direct(client, query.message, movie, user_id=uid)

    elif data == "amb_close":
        try:
            await query.message.delete()
        except Exception:
            pass


# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  
# ─── USER SEARCH ROUTERS (Super Movie & Series Search) ───────────────────────
# ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═ ═  

def build_coming_soon_keyboard(filter_type: str, filter_id: str, key: str) -> InlineKeyboardMarkup:
    """
    Builds the single full-width Coming Soon callback button for movie/series filters.
    Button text: [ 𝘾𝙤𝙢𝙞𝙣𝙜 𝙨𝙤𝙤𝙣! ]
    Callback: cs#{filter_type}#{filter_id}#{key}
    """
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("𝘾𝙤𝙢𝙞𝙣𝙜 𝙨𝙤𝙤𝙣!", callback_data=f"cs#{filter_type}#{filter_id}#{key}")
    ]])


@Client.on_callback_query(filters.regex(r"^cs#"), group=-15)
async def coming_soon_callback(client: Client, query: CallbackQuery):
    """
    Handles user clicks on Coming Soon buttons:
    - Verifies ownership / access
    - If files were added in the background, transitions/renders the normal filter UI
    - Otherwise shows Telegram alert: "File only get after OTT release"
    """
    parts = query.data.split("#")
    filter_type = parts[1] if len(parts) > 1 else ""
    filter_id = parts[2] if len(parts) > 2 else ""
    from utils import extract_query_chat_msg
    q_cid, q_mid = extract_query_chat_msg(query, parts[3] if len(parts) > 3 else None)
    key = parts[3] if len(parts) > 3 else f"{q_cid}-{q_mid}"

    from plugins.pm_filter import is_button_owner
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg or "this is not your button 😊", show_alert=True)

    uid = query.from_user.id
    logger.info(f"[COMING SOON ALERT] type={filter_type} filter_id={filter_id} user_id={uid}")

    # Check if files have been added since
    if filter_type == "movie":
        from database.series_db import get_super_movie, is_filter_coming_soon
        movie = await get_super_movie(filter_id)
        if movie and not is_filter_coming_soon(movie) and movie.get("file_ids"):
            logger.info(f"[COMING SOON REFRESH] movie {filter_id} now has files, rendering normal UI")
            await query.answer("Files are now available! Loading...", show_alert=False)
            return await render_super_movie_direct(client, query.message, movie, reply_msg=query.message, user_id=uid)
    elif filter_type == "series":
        from database.series_db import get_series, list_series_languages, is_filter_coming_soon
        series = await get_series(filter_id)
        if series and not is_filter_coming_soon(series):
            langs = await list_series_languages(filter_id)
            if langs:
                logger.info(f"[COMING SOON REFRESH] series {filter_id} now has files, rendering normal UI")
                await query.answer("Episodes are now available! Loading...", show_alert=False)
                return await render_series_direct(client, query.message, series, reply_msg=query.message, user_id=uid)

    return await query.answer("File only get after OTT release", show_alert=True)


def _eff_msg_id(m) -> int:
    """Return effective message ID, preferring Kurigram's ephemeral_message_id when id == 0."""
    if not m:
        return 0
    return int(getattr(m, "ephemeral_message_id", None) or getattr(m, "id", None) or 0)


async def _deliver_super_card_message(
    client: Client,
    message: Message | None,
    reply_msg: Message | None,
    chat_id: int,
    req_msg_id: int | None,
    real_user_id: int | None,
    posters_to_try: list,
    caption_text: str,
    markup: InlineKeyboardMarkup,
    apply_styles: bool = True
):
    """
    Send or edit a Super Filter card (Movie/Series/Suggestion), automatically routing through
    Telegram Ephemeral Messages ('Only visible to you') when Group Ephemeral Mode is active.
    Returns the sent/edited Message (or synthetic Message), or None on failure.
    """
    from utils import (
        schedule_filter_message_delete,
        is_ephemeral_message,
        should_use_group_ephemeral,
        send_ephemeral_group_message,
        edit_ephemeral_group_message
    )

    if reply_msg:
        r_cid = getattr(getattr(reply_msg, "chat", None), "id", None) or chat_id
        r_ep_mid = getattr(reply_msg, "ephemeral_message_id", None)
        r_mid = _eff_msg_id(reply_msg)
        if r_cid and r_mid and (r_ep_mid or is_ephemeral_message(r_cid, r_mid)):
            recv_u = getattr(getattr(reply_msg, "receiver_user", None), "id", None) or real_user_id
            p_cand = posters_to_try[0] if posters_to_try else None
            edited_ok = await edit_ephemeral_group_message(
                client=client,
                chat_id=r_cid,
                message_id=r_mid,
                receiver_user_id=recv_u,
                caption=caption_text,
                photo=p_cand,
                reply_markup=markup
            )
            if edited_ok:
                return reply_msg

        try:
            edited = False
            has_photo = bool(getattr(reply_msg, "photo", None))
            if posters_to_try and has_photo:
                for p_cand in posters_to_try:
                    try:
                        await reply_msg.edit_media(
                            media=InputMediaPhoto(media=p_cand, caption=caption_text, parse_mode=enums.ParseMode.HTML),
                            reply_markup=markup
                        )
                        edited = True
                        break
                    except Exception as me:
                        logger.warning(f"[EDIT MEDIA FAILED for {p_cand}] {me}")
            if not edited and posters_to_try and not has_photo:
                try:
                    await reply_msg.delete()
                except Exception:
                    pass
                reply_msg = None
            elif not edited:
                if has_photo or getattr(reply_msg, "caption", None):
                    try:
                        await reply_msg.edit_caption(caption=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                        edited = True
                    except Exception as ce:
                        logger.warning(f"[EDIT CAPTION FALLBACK FAILED] {ce}")
                else:
                    try:
                        await reply_msg.edit_text(text=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                        edited = True
                    except Exception as te:
                        logger.warning(f"[EDIT TEXT FALLBACK FAILED] {te}")
            if edited:
                schedule_filter_message_delete(client, reply_msg.chat.id, reply_msg.id, 180 if reply_msg.chat.id < 0 else 600)
                if apply_styles:
                    asyncio.create_task(apply_pm_styled_reply_markup(client, reply_msg.chat.id, reply_msg.id, markup))
                return reply_msg
        except Exception as e:
            logger.warning(f"[REPLY_MSG SUPER CARD EDIT ERROR] {e}")

    # Ephemeral Group Mode: Only the sender sees the bot reply in groups
    if await should_use_group_ephemeral(chat_id, real_user_id):
        ephem_msg = await send_ephemeral_group_message(
            client=client,
            chat_id=chat_id,
            receiver_user_id=real_user_id,
            photo=posters_to_try if posters_to_try else None,
            caption=caption_text,
            text=caption_text,
            reply_markup=markup,
            reply_to_message_id=req_msg_id
        )
        if ephem_msg:
            return ephem_msg

    # Standard photo delivery
    if posters_to_try:
        sent_p = None
        for p_cand in posters_to_try:
            try:
                if message and getattr(message, "reply_photo", None):
                    try:
                        sent_p = await message.reply_photo(
                            photo=p_cand,
                            caption=caption_text,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                    except Exception:
                        sent_p = None
                if not sent_p:
                    sent_p = await client.send_photo(
                        chat_id=chat_id,
                        photo=p_cand,
                        caption=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML,
                        reply_to_message_id=req_msg_id
                    )
                if sent_p:
                    break
            except Exception as pe:
                logger.warning(f"[SUPER CARD PHOTO ERROR for {p_cand}] {pe}")
        if sent_p:
            schedule_filter_message_delete(client, sent_p.chat.id, sent_p.id, 180 if sent_p.chat.id < 0 else 600)
            if apply_styles:
                asyncio.create_task(apply_pm_styled_reply_markup(client, sent_p.chat.id, sent_p.id, markup))
            return sent_p

    # Text fallback
    sent_t = await (message.reply_text(
        text=caption_text,
        reply_markup=markup,
        parse_mode=enums.ParseMode.HTML
    ) if message else client.send_message(
        chat_id=chat_id,
        text=caption_text,
        reply_markup=markup,
        parse_mode=enums.ParseMode.HTML,
        reply_to_message_id=req_msg_id
    ))
    if sent_t:
        schedule_filter_message_delete(client, sent_t.chat.id, sent_t.id, 180 if sent_t.chat.id < 0 else 600)
        if apply_styles:
            asyncio.create_task(apply_pm_styled_reply_markup(client, sent_t.chat.id, sent_t.id, markup))
    return sent_t


async def render_super_movie_direct(client: Client, message: Message, movie: dict, reply_msg: Message = None, user_id: int = None, target_chat_id: int = None, fallback_photo_id: str = None) -> bool:
    """Renders the language selection UI for a specific Super Movie Filter."""
    from database.ia_filterdb import get_bulk_file_details
    from database.series_db import is_filter_coming_soon
    from plugins.pm_filter import group_movie_files, is_subtitle_file, build_movie_language_keyboard, BUTTON_OWNERS, format_movie_metadata_caption
    from utils import schedule_filter_message_delete

    movie_id = str(movie["_id"])
    file_ids = movie.get("file_ids", [])

    chat_id = target_chat_id or (message.chat.id if message and message.chat else (reply_msg.chat.id if reply_msg and reply_msg.chat else 0))
    msg_id = _eff_msg_id(message) if message else _eff_msg_id(reply_msg)
    key = f"{chat_id}-{msg_id}"

    bot_id = getattr(temp, "ME", None)
    real_user_id = user_id
    if not real_user_id or (bot_id and real_user_id == bot_id):
        if message and message.from_user and (not bot_id or message.from_user.id != bot_id):
            real_user_id = message.from_user.id
        elif message and message.reply_to_message and message.reply_to_message.from_user:
            real_user_id = message.reply_to_message.from_user.id
        elif reply_msg and reply_msg.reply_to_message and reply_msg.reply_to_message.from_user:
            real_user_id = reply_msg.reply_to_message.from_user.id
        elif reply_msg and reply_msg.from_user and (not bot_id or reply_msg.from_user.id != bot_id):
            real_user_id = reply_msg.from_user.id
        elif chat_id > 0:
            real_user_id = chat_id

    BUTTON_OWNERS[key] = real_user_id
    if reply_msg and reply_msg.chat and _eff_msg_id(reply_msg):
        BUTTON_OWNERS[f"{reply_msg.chat.id}-{_eff_msg_id(reply_msg)}"] = real_user_id
    if message and message.chat and _eff_msg_id(message):
        BUTTON_OWNERS[f"{message.chat.id}-{_eff_msg_id(message)}"] = real_user_id

    req_msg_id = _eff_msg_id(message) if message else (_eff_msg_id(reply_msg.reply_to_message) if (reply_msg and reply_msg.reply_to_message) else (_eff_msg_id(reply_msg) if reply_msg else None))

    title = movie.get("title", "")
    import time
    if real_user_id:
        temp.LAST_SEARCH_CONTEXT[real_user_id] = {"type": "movie", "id": str(movie_id), "title": title, "time": time.time()}
    if chat_id:
        temp.LAST_SEARCH_CONTEXT[chat_id] = {"type": "movie", "id": str(movie_id), "title": title, "time": time.time()}

    from utils import get_random_filter_poster, get_poster
    posters_to_try = []
    if isinstance(movie.get("posters"), list) and movie.get("posters"):
        valid_p = [str(p).strip() for p in movie["posters"] if p and str(p).strip() and str(p).strip().upper() != "N/A"]
        if valid_p:
            import random
            shuffled_p = list(valid_p)
            random.shuffle(shuffled_p)
            posters_to_try.extend(shuffled_p)
    single_p = str(movie.get("poster") or "").strip()
    if single_p and single_p.upper() != "N/A" and single_p not in posters_to_try:
        posters_to_try.append(single_p)

    if not posters_to_try:
        try:
            m_info = await asyncio.wait_for(get_poster(title), timeout=1.5)
            if m_info and m_info.get("poster") and str(m_info["poster"]).upper() != "N/A":
                dyn_p = str(m_info["poster"]).strip()
                posters_to_try.append(dyn_p)
                movie["poster"] = dyn_p
                from database.series_db import super_movies_col
                from bson import ObjectId
                if ObjectId.is_valid(movie_id):
                    await super_movies_col.update_one({"_id": ObjectId(movie_id)}, {"$set": {"poster": dyn_p, "posters": [dyn_p]}})
        except Exception as pe:
            logger.debug(f"[MOVIE DYNAMIC POSTER FETCH ERROR] {pe}")

    try:
        from database.series_db import get_series_thumbnail
        st = await get_series_thumbnail()
        if st and str(st).strip() and str(st).strip() not in posters_to_try:
            posters_to_try.append(str(st).strip())
    except Exception:
        pass

    if fallback_photo_id and str(fallback_photo_id).strip() not in posters_to_try:
        posters_to_try.append(str(fallback_photo_id).strip())

    try:
        from info import DEFAULT_POSTER, PICS
        if DEFAULT_POSTER and DEFAULT_POSTER not in posters_to_try:
            posters_to_try.append(DEFAULT_POSTER)
        if PICS and isinstance(PICS, list):
            for pic in PICS:
                if pic and pic not in posters_to_try:
                    posters_to_try.append(pic)
    except Exception:
        pass

    fallback_catbox = "https://files.catbox.moe/zck4ym.jpg"
    if fallback_catbox not in posters_to_try:
        posters_to_try.append(fallback_catbox)

    # Coming Soon Check
    if is_filter_coming_soon(movie) or (movie.get("coming_soon") and not file_ids):
        logger.info(f"[COMING SOON SEARCH] rendering super movie coming soon UI title={title} id={movie_id}")
        caption_text = format_movie_metadata_caption(movie, page_type="coming_soon")
        markup = build_coming_soon_keyboard("movie", movie_id, key)
        sent_cs = await _deliver_super_card_message(
            client=client, message=message, reply_msg=reply_msg,
            chat_id=chat_id, req_msg_id=req_msg_id, real_user_id=real_user_id,
            posters_to_try=posters_to_try, caption_text=caption_text, markup=markup, apply_styles=False
        )
        if sent_cs:
            sent_cs_id = _eff_msg_id(sent_cs)
            BUTTON_OWNERS[f"{sent_cs.chat.id}-{sent_cs_id}"] = real_user_id
            BUTTON_OWNERS[key] = real_user_id
        return True

    from plugins.pm_filter import get_movie_subtitle_files
    subtitle_files = await get_movie_subtitle_files(movie)
    has_subtitles = len(subtitle_files) > 0

    if not file_ids and not has_subtitles:
        logger.info(f"[SUPER MOVIE SEARCH] matched_filter_but_no_files title={movie.get('title')} id={movie_id}")
        return False

    file_map = await get_bulk_file_details(file_ids) if file_ids else {}
    file_docs = [file_map[fid] for fid in file_ids if fid in file_map]

    grouped = group_movie_files(file_docs, movie_doc=movie)
    if not grouped and not has_subtitles:
        return False


    temp.MOVIE_STATE[key] = {
        "movie_id": movie_id,
        "title": movie.get("title", ""),
        "name": movie.get("name", ""),
        "year": str(movie.get("year", "")),
        "rating": str(movie.get("rating", "")),
        "genre": movie.get("genre", "") or movie.get("genres", ""),
        "genres": movie.get("genres", "") or movie.get("genre", ""),
        "poster": movie.get("poster", "") or single_p,
        "posters": movie.get("posters", []),
        "description": movie.get("description", ""),
        "grouped": grouped,
        "subtitle_files": subtitle_files,
        "all_files": file_docs,
        "chat_id": chat_id,
        "user_id": real_user_id,
        "languages": movie.get("languages", []),
        "qualities": movie.get("qualities", [])
    }
    if reply_msg and reply_msg.chat and _eff_msg_id(reply_msg):
        temp.MOVIE_STATE[f"{reply_msg.chat.id}-{_eff_msg_id(reply_msg)}"] = temp.MOVIE_STATE[key]

    caption_text = format_movie_metadata_caption(movie, grouped_data=grouped, page_type="lang")
    markup = build_movie_language_keyboard(key, grouped, has_subtitles=has_subtitles)

    sent_m = await _deliver_super_card_message(
        client=client, message=message, reply_msg=reply_msg,
        chat_id=chat_id, req_msg_id=req_msg_id, real_user_id=real_user_id,
        posters_to_try=posters_to_try, caption_text=caption_text, markup=markup, apply_styles=True
    )
    if sent_m:
        sent_m_id = _eff_msg_id(sent_m)
        BUTTON_OWNERS[f"{sent_m.chat.id}-{sent_m_id}"] = real_user_id
        BUTTON_OWNERS[key] = real_user_id
        temp.MOVIE_STATE[f"{sent_m.chat.id}-{sent_m_id}"] = temp.MOVIE_STATE[key]
    return bool(sent_m)


async def render_series_direct(client: Client, message: Message, series_doc: dict, reply_msg: Message = None, user_id: int = None, target_chat_id: int = None, fallback_photo_id: str = None) -> bool:
    """Renders the language selection UI for a specific Series Filter."""
    from database.series_db import list_series_languages, is_filter_coming_soon
    from plugins.pm_filter import BUTTON_OWNERS, format_series_metadata_caption
    from utils import schedule_filter_message_delete

    series_id = str(series_doc["_id"])
    name = series_doc.get("name", "")
    from utils import get_random_filter_poster, get_poster
    posters_to_try = []
    if isinstance(series_doc.get("posters"), list) and series_doc.get("posters"):
        valid_p = [str(p).strip() for p in series_doc["posters"] if p and str(p).strip() and str(p).strip().upper() != "N/A"]
        if valid_p:
            import random
            shuffled_p = list(valid_p)
            random.shuffle(shuffled_p)
            posters_to_try.extend(shuffled_p)
    single_p = str(series_doc.get("poster") or "").strip()
    if single_p and single_p.upper() != "N/A" and single_p not in posters_to_try:
        posters_to_try.append(single_p)

    if not posters_to_try:
        try:
            s_info = await asyncio.wait_for(get_poster(name), timeout=1.5)
            if s_info and s_info.get("poster") and str(s_info["poster"]).upper() != "N/A":
                dyn_p = str(s_info["poster"]).strip()
                posters_to_try.append(dyn_p)
                series_doc["poster"] = dyn_p
                from database.series_db import series_col
                from bson import ObjectId
                if ObjectId.is_valid(series_id):
                    await series_col.update_one({"_id": ObjectId(series_id)}, {"$set": {"poster": dyn_p, "posters": [dyn_p]}})
        except Exception as pe:
            logger.debug(f"[SERIES DYNAMIC POSTER FETCH ERROR] {pe}")

    try:
        from database.series_db import get_series_thumbnail
        st = await get_series_thumbnail()
        if st and str(st).strip() and str(st).strip() not in posters_to_try:
            posters_to_try.append(str(st).strip())
    except Exception:
        pass

    if fallback_photo_id and str(fallback_photo_id).strip() not in posters_to_try:
        posters_to_try.append(str(fallback_photo_id).strip())

    try:
        from info import DEFAULT_POSTER, PICS
        if DEFAULT_POSTER and DEFAULT_POSTER not in posters_to_try:
            posters_to_try.append(DEFAULT_POSTER)
        if PICS and isinstance(PICS, list):
            for pic in PICS:
                if pic and pic not in posters_to_try:
                    posters_to_try.append(pic)
    except Exception:
        pass

    fallback_catbox = "https://files.catbox.moe/zck4ym.jpg"
    if fallback_catbox not in posters_to_try:
        posters_to_try.append(fallback_catbox)

    from database.series_db import list_series_languages
    from utils import normalize_language_name
    db_langs = await list_series_languages(series_id)
    langs = db_langs if db_langs else series_doc.get("languages", [])
    if not langs:
        orig = series_doc.get("original_language")
        langs = [normalize_language_name(orig) or orig] if orig else ["English"]

    if target_chat_id:
        chat_id = target_chat_id
        msg_id = _eff_msg_id(reply_msg) if reply_msg else _eff_msg_id(message)
    elif reply_msg and reply_msg.chat:
        chat_id = reply_msg.chat.id
        msg_id = _eff_msg_id(reply_msg)
    elif message and message.chat:
        chat_id = message.chat.id
        msg_id = _eff_msg_id(message)
    else:
        chat_id = 0
        msg_id = 0
    key = f"{chat_id}-{msg_id}"

    real_user_id = user_id
    if not real_user_id:
        if message and message.from_user and not message.from_user.is_bot:
            real_user_id = message.from_user.id
        elif message and message.reply_to_message and message.reply_to_message.from_user:
            real_user_id = message.reply_to_message.from_user.id
        elif reply_msg and reply_msg.reply_to_message and reply_msg.reply_to_message.from_user:
            real_user_id = reply_msg.reply_to_message.from_user.id
        elif reply_msg and reply_msg.from_user and not reply_msg.from_user.is_bot:
            real_user_id = reply_msg.from_user.id
        elif chat_id > 0:
            real_user_id = chat_id

    BUTTON_OWNERS[key] = real_user_id
    if message and message.chat and _eff_msg_id(message):
        BUTTON_OWNERS[f"{message.chat.id}-{_eff_msg_id(message)}"] = real_user_id
    if reply_msg and reply_msg.chat and _eff_msg_id(reply_msg):
        BUTTON_OWNERS[f"{reply_msg.chat.id}-{_eff_msg_id(reply_msg)}"] = real_user_id
    logger.info(f"[SERIES OWNER REGISTER] key={key} owner={real_user_id}")

    req_msg_id = _eff_msg_id(message) if message else (_eff_msg_id(reply_msg.reply_to_message) if (reply_msg and reply_msg.reply_to_message) else (_eff_msg_id(reply_msg) if reply_msg else None))

    import time
    if real_user_id:
        temp.LAST_SEARCH_CONTEXT[real_user_id] = {"type": "series", "id": str(series_id), "title": name, "time": time.time()}
    if chat_id:
        temp.LAST_SEARCH_CONTEXT[chat_id] = {"type": "series", "id": str(series_id), "title": name, "time": time.time()}

    # Coming Soon Check
    if is_filter_coming_soon(series_doc) or (series_doc.get("coming_soon") and not langs):
        logger.info(f"[COMING SOON SEARCH] rendering series coming soon UI name={name} id={series_id}")
        caption_text = format_series_metadata_caption(series_doc, page_type="coming_soon")
        markup = build_coming_soon_keyboard("series", series_id, key)
        sent_cs = await _deliver_super_card_message(
            client=client, message=message, reply_msg=reply_msg,
            chat_id=chat_id, req_msg_id=req_msg_id, real_user_id=real_user_id,
            posters_to_try=posters_to_try, caption_text=caption_text, markup=markup, apply_styles=False
        )
        if sent_cs:
            sent_cs_id = _eff_msg_id(sent_cs)
            BUTTON_OWNERS[f"{sent_cs.chat.id}-{sent_cs_id}"] = real_user_id
            BUTTON_OWNERS[key] = real_user_id
            logger.info(f"[SERIES OWNER REGISTER] key={sent_cs.chat.id}-{sent_cs_id} owner={real_user_id}")
        return True

    buttons = []
    preferred_order = ["Malayalam", "Tamil", "Hindi", "Telugu", "Kannada", "English", "Dual Audio", "Multi Audio"]
    langs_sorted = sorted(langs, key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))
    for i in range(0, len(langs_sorted), 2):
        row = []
        for l in langs_sorted[i:i+2]:
            text, style, icon_id = format_super_language_button(l)
            row.append(make_styled_button(text, callback_data=f"ser_lang#{series_id}#{l}", style=style, icon_custom_emoji_id=icon_id))
        buttons.append(row)

    caption_text = format_series_metadata_caption(series_doc, page_type="lang")
    markup = InlineKeyboardMarkup(buttons)

    sent_s = await _deliver_super_card_message(
        client=client, message=message, reply_msg=reply_msg,
        chat_id=chat_id, req_msg_id=req_msg_id, real_user_id=real_user_id,
        posters_to_try=posters_to_try, caption_text=caption_text, markup=markup, apply_styles=True
    )
    if sent_s:
        sent_s_id = _eff_msg_id(sent_s)
        BUTTON_OWNERS[f"{sent_s.chat.id}-{sent_s_id}"] = real_user_id
        BUTTON_OWNERS[key] = real_user_id
        if not hasattr(temp, "SERIES_STATE") or not isinstance(temp.SERIES_STATE, dict):
            temp.SERIES_STATE = {}
        if key in temp.SERIES_STATE:
            temp.SERIES_STATE[f"{sent_s.chat.id}-{sent_s_id}"] = temp.SERIES_STATE[key]
        logger.info(f"[SERIES OWNER REGISTER] key={sent_s.chat.id}-{sent_s_id} owner={real_user_id}")
    return bool(sent_s)


async def is_super_filter_query(query_text: str) -> bool:
    """
    Checks if query_text matches any valid Super Movie or Super Series in database.
    """
    q = str(query_text or "").strip()
    if not q:
        return False
    from database.series_db import search_super_movies, search_series
    from utils import strip_search_technical_suffixes
    clean_q = clean_series_title(q)
    super_movies, series_list = await asyncio.gather(
        search_super_movies(q),
        search_series(clean_q)
    )
    valid_movies = [m for m in super_movies if m.get("file_ids") or m.get("coming_soon") or m.get("status") == "coming_soon"]
    if (len(valid_movies) + len(series_list)) == 0:
        stripped_q = strip_search_technical_suffixes(q)
        if stripped_q and stripped_q.lower() != q.lower() and len(stripped_q) >= 2:
            super_movies, series_list = await asyncio.gather(
                search_super_movies(stripped_q),
                search_series(clean_series_title(stripped_q))
            )
            valid_movies = [m for m in super_movies if m.get("file_ids") or m.get("coming_soon") or m.get("status") == "coming_soon"]
    return (len(valid_movies) + len(series_list)) > 0


async def process_unified_filter_search(client: Client, message: Message, query_text: str, reply_msg: Message = None) -> bool:
    """
    Unified filter search for SUPER MOVIES and SUPER SERIES ONLY.
    - If 1 Super filter matches: opens that filter directly.
    - If multiple Super filters match: presents unified suggestion list with buttons.
    - If 0 Super filters match: returns False (allows Normal filter to handle).
    """
    q = str(query_text or "").strip()
    if not q:
        return False

    from database.series_db import search_super_movies, search_series, get_series_thumbnail
    from utils import schedule_filter_message_delete, strip_search_technical_suffixes

    clean_q = clean_series_title(q)
    super_movies, series_list = await asyncio.gather(
        search_super_movies(q),
        search_series(clean_q)
    )

    # Filter out super movies with 0 files (unless marked Coming Soon)
    valid_movies = [m for m in super_movies if m.get("file_ids") or m.get("coming_soon") or m.get("status") == "coming_soon"]
    valid_series = series_list

    # Retry Super Filter without trailing technical tags (e.g. "Marco 1080p mkv" -> "Marco")
    if (len(valid_movies) + len(valid_series)) == 0:
        stripped_q = strip_search_technical_suffixes(q)
        if stripped_q and stripped_q.lower() != q.lower() and len(stripped_q) >= 2:
            super_movies2, series_list2 = await asyncio.gather(
                search_super_movies(stripped_q),
                search_series(clean_series_title(stripped_q))
            )
            valid_movies = [m for m in super_movies2 if m.get("file_ids") or m.get("coming_soon") or m.get("status") == "coming_soon"]
            valid_series = series_list2

    total_matches = len(valid_movies) + len(valid_series)

    logger.info(
        f"[SUPER FILTER SEARCH]\n"
        f"query={q}\n"
        f"super_movies={len(valid_movies)}\n"
        f"series={len(valid_series)}\n"
        f"total={total_matches}"
    )

    if total_matches == 0:
        return False

    # Check if exact year was specified in query
    has_year = bool(re.search(r"\b(19\d\d|20\d\d)\b", q))
    if total_matches == 1 or (has_year and not reply_msg and total_matches > 0):
        if valid_movies:
            return await render_super_movie_direct(client, message, valid_movies[0], reply_msg)
        elif valid_series:
            return await render_series_direct(client, message, valid_series[0], reply_msg)

    # total_matches > 1: Show Unified Suggestion List
    from plugins.pm_filter import BUTTON_OWNERS
    if reply_msg and reply_msg.chat:
        chat_id = reply_msg.chat.id
        msg_id = _eff_msg_id(reply_msg)
    elif message and message.chat:
        chat_id = message.chat.id
        msg_id = _eff_msg_id(message)
    else:
        chat_id = 0
        msg_id = 0
    key = f"{chat_id}-{msg_id}"

    real_user_id = None
    if message and message.from_user and not message.from_user.is_bot:
        real_user_id = message.from_user.id
    elif message and message.reply_to_message and message.reply_to_message.from_user:
        real_user_id = message.reply_to_message.from_user.id
    elif reply_msg and reply_msg.reply_to_message and reply_msg.reply_to_message.from_user:
        real_user_id = reply_msg.reply_to_message.from_user.id
    elif reply_msg and reply_msg.from_user and not reply_msg.from_user.is_bot:
        real_user_id = reply_msg.from_user.id
    elif chat_id > 0:
        real_user_id = chat_id

    BUTTON_OWNERS[key] = real_user_id

    rows = []
    for m in valid_movies:
        title = m.get("title", "")
        year = str(m.get("year", "")).strip()
        year_str = f" ({year})" if year and year != "N/A" else ""
        btn_text = f"🎬 {title}{year_str}"
        rows.append([InlineKeyboardButton(btn_text, callback_data=f"sug_mov#{str(m['_id'])}#{key}")])

    for s in valid_series:
        name = s.get("name", "")
        year = str(s.get("year", "")).strip()
        year_str = f" ({year})" if year and year != "N/A" else ""
        btn_text = f"📺 {name}{year_str}"
        rows.append([InlineKeyboardButton(btn_text, callback_data=f"sug_ser#{str(s['_id'])}#{key}")])

    markup = InlineKeyboardMarkup(rows)
    caption_text = "<b>Choose the series/movie you want to view</b>"

    thumb = await get_series_thumbnail()
    if not thumb:
        if valid_movies and valid_movies[0].get("poster") and str(valid_movies[0].get("poster")).startswith("http"):
            thumb = valid_movies[0].get("poster")
        elif valid_series and valid_series[0].get("poster") and str(valid_series[0].get("poster")).startswith("http"):
            thumb = valid_series[0].get("poster")
        else:
            from info import DEFAULT_POSTER
            thumb = DEFAULT_POSTER or "https://files.catbox.moe/zck4ym.jpg"

    req_msg_id = message.id if message else (reply_msg.reply_to_message.id if (reply_msg and reply_msg.reply_to_message) else (reply_msg.id if reply_msg else None))
    sent_sug = await _deliver_super_card_message(
        client=client, message=message, reply_msg=reply_msg,
        chat_id=chat_id, req_msg_id=req_msg_id, real_user_id=real_user_id,
        posters_to_try=[thumb] if thumb else [], caption_text=caption_text, markup=markup, apply_styles=False
    )
    if sent_sug:
        sent_sug_id = _eff_msg_id(sent_sug)
        BUTTON_OWNERS[f"{sent_sug.chat.id}-{sent_sug_id}"] = real_user_id
        BUTTON_OWNERS[key] = real_user_id
    return bool(sent_sug)


@Client.on_callback_query(filters.regex(r"^sug_mov#"), group=-15)
async def cb_sug_movie(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    if len(parts) < 2:
        return
    movie_id = parts[1]
    from utils import extract_query_chat_msg
    chat_id, msg_id = extract_query_chat_msg(query, parts[2] if len(parts) > 2 else None)
    key = parts[2] if len(parts) > 2 else f"{chat_id}-{msg_id}"
    from plugins.pm_filter import is_button_owner
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg or "this is not your button 😊", show_alert=True)

    try:
        await query.answer()
    except Exception:
        pass
    from database.series_db import get_super_movie
    movie = await get_super_movie(movie_id)
    if not movie:
        return await query.answer("❌ Movie not found.", show_alert=True)

    target_user_id = query.from_user.id
    fallback_p = query.message.photo.file_id if query.message and getattr(query.message, "photo", None) else None
    await render_super_movie_direct(client, None, movie, reply_msg=query.message, user_id=target_user_id, target_chat_id=chat_id, fallback_photo_id=fallback_p)


@Client.on_callback_query(filters.regex(r"^sug_ser#"), group=-15)
async def cb_sug_series(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    if len(parts) < 2:
        return
    series_id = parts[1]
    from utils import extract_query_chat_msg
    chat_id, msg_id = extract_query_chat_msg(query, parts[2] if len(parts) > 2 else None)
    key = parts[2] if len(parts) > 2 else f"{chat_id}-{msg_id}"
    from plugins.pm_filter import is_button_owner
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg or "this is not your button 😊", show_alert=True)

    try:
        await query.answer()
    except Exception:
        pass
    from database.series_db import get_series, get_series_by_key
    series_doc = await get_series(series_id)
    if not series_doc:
        series_doc = await get_series_by_key(series_id)
    if not series_doc:
        return await query.answer("❌ Series not found.", show_alert=True)

    target_user_id = query.from_user.id
    fallback_p = query.message.photo.file_id if query.message and getattr(query.message, "photo", None) else None
    await render_series_direct(client, None, series_doc, reply_msg=query.message, user_id=target_user_id, target_chat_id=chat_id, fallback_photo_id=fallback_p)


async def process_super_movie_search(client: Client, message: Message, query_text: str, reply_msg: Message = None) -> bool:
    """Backward-compatible alias for process_unified_filter_search."""
    return await process_unified_filter_search(client, message, query_text, reply_msg)


async def process_series_search(client: Client, message: Message, query_text: str, reply_msg: Message = None) -> bool:
    """Backward-compatible alias for process_unified_filter_search."""
    return await process_unified_filter_search(client, message, query_text, reply_msg)


async def process_series_deeplink(client: Client, message: Message, series_key: str) -> bool:
    """
    Handles /start series_{series_id/series_key} deep link in PM.
    Directly renders the Super Filter Series UI (language selection -> season -> quality -> files).
    """
    from database.series_db import get_series, get_series_by_key, series_col
    from bson import ObjectId

    series_doc = await get_series(series_key)
    if not series_doc:
        series_doc = await get_series_by_key(series_key)
    if not series_doc and ObjectId.is_valid(str(series_key).strip()):
        try:
            doc = await series_col.find_one({"_id": ObjectId(str(series_key).strip()), "status": {"$ne": "deleted"}})
            if doc:
                series_doc = doc
        except Exception:
            pass
    if not series_doc or series_doc.get("status") == "deleted":
        await message.reply_text("<b>❌ Requested series filter was not found or has been removed.</b>")
        return False
    u_id = message.from_user.id if message.from_user else (message.chat.id if message.chat else 0)
    return await render_series_direct(client, message, series_doc, user_id=u_id)


async def process_movie_deeplink(client: Client, message: Message, movie_key: str) -> bool:
    """
    Handles /start movie_{movie_id} deep link in PM.
    Directly renders the Super Filter Movie UI (language selection -> quality -> files).
    """
    from database.series_db import get_super_movie, super_movies_col
    from bson import ObjectId

    movie_doc = await get_super_movie(movie_key)
    if not movie_doc and ObjectId.is_valid(str(movie_key).strip()):
        try:
            doc = await super_movies_col.find_one({"_id": ObjectId(str(movie_key).strip()), "status": {"$ne": "deleted"}})
            if doc:
                movie_doc = doc
        except Exception:
            pass
    if not movie_doc or movie_doc.get("status") == "deleted":
        await message.reply_text("<b>❌ Requested movie filter was not found or has been removed.</b>")
        return False
    u_id = message.from_user.id if message.from_user else (message.chat.id if message.chat else 0)
    return await render_super_movie_direct(client, message, movie_doc, user_id=u_id)


# ─── SERIES FILTER NAVIGATION CALLBACKS (Language -> Season (if multiple) -> Quality -> Delivery) ───

async def _edit_series_callback_card(client: Client, query: CallbackQuery, chat_id: int, msg_id: int, cap: str, markup: InlineKeyboardMarkup):
    """Edit a Super Series navigation card cleanly whether it is ephemeral or standard."""
    from utils import is_ephemeral_message, edit_ephemeral_group_message, schedule_filter_message_delete
    if is_ephemeral_message(chat_id, msg_id) or getattr(query.message, "ephemeral_message_id", None):
        await edit_ephemeral_group_message(
            client=client,
            chat_id=chat_id,
            message_id=msg_id,
            receiver_user_id=getattr(getattr(query.message, "receiver_user", None), "id", None) or query.from_user.id,
            caption=cap,
            reply_markup=markup
        )
        return
    try:
        if query.message.photo or query.message.caption:
            await query.message.edit_caption(caption=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        else:
            await query.message.edit_text(text=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        asyncio.create_task(apply_pm_styled_reply_markup(client, chat_id, msg_id, markup))
    except MessageNotModified:
        pass
    schedule_filter_message_delete(client, chat_id, msg_id, 600)


@Client.on_callback_query(filters.regex(r"^ser_lang#"), group=-20)
async def ser_lang_callback(client: Client, query: CallbackQuery):
    """Step 1: Language selected -> If multiple seasons, show Seasons; if single season, show Qualities."""
    logger.info(f"[SERIES CALLBACK RECEIVED] data={query.data!r} user={query.from_user.id}")
    parts = query.data.split("#")
    if len(parts) < 3:
        return await query.answer("⚠️ Invalid Series button.", show_alert=True)
    series_id = parts[1]
    lang = parts[2]
    from utils import extract_query_chat_msg
    q_cid, q_mid = extract_query_chat_msg(query, parts[3] if len(parts) > 3 else None)
    key = parts[3] if len(parts) > 3 else f"{q_cid}-{q_mid}"
    
    logger.info(f"[SERIES CALLBACK PARSED] action=language series_id={series_id} language={lang} season=None quality=None key={key}")

    from plugins.pm_filter import is_button_owner
    is_owner, err_msg = is_button_owner(query, key)
    logger.info(f"[SERIES CALLBACK OWNER] key={key} user={query.from_user.id} allowed={is_owner}")
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)

    from database.series_db import get_series, get_series_by_key, list_series_seasons, list_season_qualities, sfiles_col, _sid_query, _num_query
    from plugins.pm_filter import format_series_metadata_caption
    series = await get_series(series_id)
    if not series:
        series = await get_series_by_key(series_id)
    if not series:
        return await query.answer("⚠️ Series not found in database.", show_alert=True)

    name = series.get("name", "Series")

    seasons = await list_series_seasons(series_id, lang)
    if not seasons:
        seasons = series.get("seasons", [1])
        if isinstance(seasons, int):
            seasons = list(range(1, seasons + 1))
        elif not isinstance(seasons, list):
            seasons = [1]

    seasons_sorted = sorted([int(s) for s in seasons if str(s).isdigit()])
    if not seasons_sorted:
        seasons_sorted = [1]

    # Always show Season selection buttons (even if single season)
    buttons = []
    for i in range(0, len(seasons_sorted), 2):
        row = []
        for s in seasons_sorted[i:i+2]:
            text, style, icon_id = format_super_season_button(s)
            row.append(make_styled_button(text, callback_data=f"ser_season#{series_id}#{lang}#{s}", style=style, icon_custom_emoji_id=icon_id))
        buttons.append(row)

    buttons.append([
        make_styled_button(to_series_font("Language"), callback_data=f"ser_back#{series_id}#{lang}", style="success")
    ])

    cap = format_series_metadata_caption(series, selected_lang=lang, page_type="season")

    logger.info(f"[SERIES CALLBACK RENDER] action=language buttons={len(buttons)}")
    markup = InlineKeyboardMarkup(buttons)
    await _edit_series_callback_card(client, query, q_cid, q_mid, cap, markup)
    await query.answer()


@Client.on_callback_query(filters.regex(r"^ser_season#"), group=-20)
async def ser_season_callback(client: Client, query: CallbackQuery):
    """Step 2: Season selected -> Display Qualities."""
    logger.info(f"[SERIES CALLBACK RECEIVED] data={query.data!r} user={query.from_user.id}")
    parts = query.data.split("#")
    if len(parts) < 4:
        return await query.answer("⚠️ Invalid Series button.", show_alert=True)
    series_id = parts[1]
    lang = parts[2]
    season_str = parts[3]
    from utils import extract_query_chat_msg
    q_cid, q_mid = extract_query_chat_msg(query, parts[4] if len(parts) > 4 else None)
    key = parts[4] if len(parts) > 4 else f"{q_cid}-{q_mid}"
    season = int(season_str) if season_str.isdigit() else 1

    logger.info(f"[SERIES CALLBACK PARSED] action=season series_id={series_id} language={lang} season={season} quality=None key={key}")

    from plugins.pm_filter import is_button_owner, format_series_metadata_caption
    is_owner, err_msg = is_button_owner(query, key)
    logger.info(f"[SERIES CALLBACK OWNER] key={key} user={query.from_user.id} allowed={is_owner}")
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)

    from database.series_db import get_series, get_series_by_key, list_season_qualities, sfiles_col, _sid_query, _num_query
    series = await get_series(series_id)
    if not series:
        series = await get_series_by_key(series_id)
    if not series:
        return await query.answer("⚠️ Series not found in database.", show_alert=True)

    qual_vals = await sfiles_col.distinct("quality", {
        "series_id": _sid_query(series_id),
        "language": lang,
        "season": _num_query(season)
    })
    qualities = [q for q in qual_vals if q]
    if not qualities:
        qualities = await list_season_qualities(series_id, lang, season)
    if not qualities:
        qualities = series.get("qualities") or ["480p", "720p", "1080p"]

    buttons = []
    for i in range(0, len(qualities), 2):
        row = []
        for q in qualities[i:i+2]:
            text, style, icon_id = format_super_quality_button(q)
            row.append(make_styled_button(text, callback_data=f"ser_qual#{series_id}#{lang}#{season}#{q}", style=style, icon_custom_emoji_id=icon_id))
        buttons.append(row)

    buttons.append([
        make_styled_button(to_series_font("Season"), callback_data=f"ser_lang#{series_id}#{lang}", style="primary"),
        make_styled_button(to_series_font("Language"), callback_data=f"ser_back#{series_id}#{lang}", style="success")
    ])

    cap = format_series_metadata_caption(series, selected_lang=lang, selected_season=season, page_type="qual")
    logger.info(f"[SERIES CALLBACK RENDER] action=season buttons={len(buttons)}")
    markup = InlineKeyboardMarkup(buttons)
    await _edit_series_callback_card(client, query, q_cid, q_mid, cap, markup)
    await query.answer()


@Client.on_callback_query(filters.regex(r"^ser_qual#"), group=-20)
async def ser_qual_callback(client: Client, query: CallbackQuery):
    """Step 3: Quality clicked -> Directly triggers delivery of all episode files for this Season & Quality."""
    logger.info(f"[SERIES CALLBACK RECEIVED] data={query.data!r} user={query.from_user.id}")
    parts = query.data.split("#")
    if len(parts) < 5:
        return await query.answer("⚠️ Invalid Series button.", show_alert=True)
    series_id = parts[1]
    lang = parts[2]
    season_str = parts[3]
    qual = parts[4]
    from utils import extract_query_chat_msg
    q_cid, q_mid = extract_query_chat_msg(query, parts[5] if len(parts) > 5 else None)
    key = parts[5] if len(parts) > 5 else f"{q_cid}-{q_mid}"
    season = int(season_str) if season_str.isdigit() else 1

    logger.info(f"[SERIES CALLBACK PARSED] action=quality series_id={series_id} language={lang} season={season} quality={qual} key={key}")

    from plugins.pm_filter import is_button_owner
    is_owner, err_msg = is_button_owner(query, key)
    logger.info(f"[SERIES CALLBACK OWNER] key={key} user={query.from_user.id} allowed={is_owner}")
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)

    from database.series_db import get_series, get_series_by_key, sfiles_col, _sid_query, _num_query, save_temp_request
    series = await get_series(series_id)
    if not series:
        series = await get_series_by_key(series_id)
    if not series:
        return await query.answer("⚠️ Series not found in database.", show_alert=True)

    title = series.get("name", "Series")
    real_sid = str(series.get("_id", series_id))
    sid_candidates = [str(series_id), real_sid, real_sid[-8:], str(series_id)[-8:]]
    try:
        from bson import ObjectId
        if ObjectId.is_valid(real_sid):
            sid_candidates.append(ObjectId(real_sid))
        if ObjectId.is_valid(series_id):
            sid_candidates.append(ObjectId(series_id))
    except Exception:
        pass
    if series.get("series_key"):
        sid_candidates.append(series.get("series_key"))
    if series.get("normalized_name"):
        sid_candidates.append(series.get("normalized_name"))
    if series.get("name"):
        sid_candidates.append(series.get("name"))
        from database.series_db import clean_series_title
        sid_candidates.append(clean_series_title(series.get("name")))
    sid_filter = {"$in": list(set(sid_candidates))}

    import re
    qual_pattern = re.compile(rf"{re.escape(str(qual))}", re.IGNORECASE) if qual else None
    lang_pattern = re.compile(rf"^{re.escape(str(lang))}$", re.IGNORECASE) if lang else None

    # Step 1: Specific language, season, and quality
    q_cond = {"series_id": sid_filter, "season": _num_query(season)}
    if lang_pattern:
        q_cond["language"] = lang_pattern
    if qual_pattern:
        q_cond["quality"] = qual_pattern

    files = await sfiles_col.find(q_cond).sort("episode", 1).to_list(length=300)

    # Step 2: Match any language for this season and quality
    if not files and qual_pattern:
        files = await sfiles_col.find({
            "series_id": sid_filter,
            "season": _num_query(season),
            "quality": qual_pattern
        }).sort("episode", 1).to_list(length=300)

    # Step 3: Match this season (any quality, any language)
    if not files:
        files = await sfiles_col.find({
            "series_id": sid_filter,
            "season": _num_query(season)
        }).sort("episode", 1).to_list(length=300)

    # Step 4: Match any files for this series in sfiles_col
    if not files:
        files = await sfiles_col.find({
            "series_id": sid_filter
        }).sort("episode", 1).to_list(length=300)

    # Step 5: Dynamic discovery from ia_filterdb if sfiles_col has no files!
    if not files:
        logger.info(f"[SERIES DYNAMIC SYNC TRIGGERED] series={title} season={season} qual={qual}")
        try:
            from plugins.series import scan_sdatabase_for_series
            from database.series_db import add_series_file, series_col
            s_orig_lang = series.get("original_language")
            if not s_orig_lang and series.get("languages"):
                s_orig_lang = series.get("languages")[0]
            scan_res = await scan_sdatabase_for_series(
                chat_id=q_cid,
                title=title,
                season=season,
                series_id=real_sid,
                client=client,
                original_language=s_orig_lang,
                year=series.get("year")
            )
            discovered = scan_res.get("all_matching_files") or scan_res.get("valid_new_files") or []
            if discovered:
                new_quals = set()
                new_seasons = set()
                new_langs = set()
                for df in discovered:
                    try:
                        df_lang = df.get("language") or lang or s_orig_lang or "Malayalam"
                        df_qual = df.get("quality", qual or "720p")
                        df_season = int(df.get("season", season))
                        df_ep = int(df.get("episode", -1)) if df.get("episode") is not None else -1
                        await add_series_file({
                            "series_id": real_sid,
                            "language": df_lang,
                            "season": df_season,
                            "episode": df_ep,
                            "quality": df_qual,
                            "chat_id": df.get("chat_id") or q_cid,
                            "file_id": df.get("file_id"),
                            "file_name": df.get("file_name"),
                            "file_size": df.get("file_size", 0)
                        })
                        if df_lang:
                            new_langs.add(df_lang)
                        if df_qual and df_qual != "Unknown":
                            new_quals.add(df_qual)
                        if df_season:
                            new_seasons.add(df_season)
                    except Exception as fe:
                        logger.debug(f"[SERIES DYNAMIC FILE INSERT ERROR] {fe}")

                up_fields = {}
                if new_langs:
                    up_fields.setdefault("$addToSet", {})["languages"] = {"$each": list(new_langs)}
                if new_quals:
                    up_fields.setdefault("$addToSet", {})["qualities"] = {"$each": list(new_quals)}
                if new_seasons:
                    up_fields.setdefault("$addToSet", {})["seasons"] = {"$each": list(new_seasons)}
                if up_fields:
                    try:
                        from bson import ObjectId
                        if ObjectId.is_valid(real_sid):
                            await series_col.update_one({"_id": ObjectId(real_sid)}, up_fields)
                    except Exception:
                        pass

                files = await sfiles_col.find({
                    "series_id": sid_filter,
                    "season": _num_query(season)
                }).sort("episode", 1).to_list(length=300)

                if files and qual:
                    qual_matched = [f for f in files if qual.lower() in str(f.get("quality", "")).lower()]
                    if qual_matched:
                        files = qual_matched
        except Exception as scan_err:
            logger.error(f"[SERIES SCAN DATABASE ERROR] {scan_err}", exc_info=True)

    # Step 6: Direct candidate search fallback
    if not files:
        try:
            from plugins.series import get_movie_candidates, parse_series_filename
            from database.series_db import add_series_file
            from utils import is_video_file, is_subtitle_file
            clean_t = clean_series_title(title)
            direct_cands = await get_movie_candidates(q_cid, clean_t, limit=200)
            for c_doc in direct_cands:
                if not is_video_file(c_doc) or is_subtitle_file(c_doc):
                    continue
                fn = c_doc.get("file_name", "")
                cap_txt = c_doc.get("caption", "") or ""
                p_info = parse_series_filename(fn, clean_t, target_season=season, caption=cap_txt)
                if p_info.get("status") == "matched" or (p_info.get("season") == season and p_info.get("episode") is not None):
                    ep_num = p_info.get("episode", -1)
                    q_found = p_info.get("quality") or "720p"
                    l_found = p_info.get("language") or lang or "Malayalam"
                    doc_rec = {
                        "series_id": real_sid,
                        "language": l_found,
                        "season": season,
                        "episode": ep_num,
                        "quality": q_found,
                        "chat_id": c_doc.get("chat_id") or q_cid,
                        "file_id": c_doc.get("file_id"),
                        "file_name": fn,
                        "file_size": c_doc.get("file_size", 0)
                    }
                    try:
                        await add_series_file(doc_rec)
                    except Exception:
                        pass
                    files.append(doc_rec)
            if files:
                files = sorted(files, key=lambda x: int(x.get("episode", 0)))
                if qual:
                    qm = [f for f in files if qual.lower() in str(f.get("quality", "")).lower()]
                    if qm:
                        files = qm
        except Exception as cand_err:
            logger.error(f"[SERIES DIRECT CAND SEARCH ERROR] {cand_err}", exc_info=True)

    if not files:
        return await query.answer("⚠️ No episode files found for this quality.", show_alert=True)

    logger.info(f"[SERIES QUALITY DELIVERY]\ntitle={title}\nlang={lang}\nseason={season}\nqual={qual}\nfiles={len(files)}")

    import uuid, time
    req_key = str(uuid.uuid4())[:8]
    req_data = {
        "request_key": req_key,
        "user": query.from_user.id,
        "user_id": query.from_user.id,
        "type": "series",
        "series_id": real_sid,
        "series_title": title,
        "title": title,
        "language": lang,
        "season": season,
        "quality": qual,
        "files": files,
        "delivery_status": "pending",
        "created_at": time.time()
    }
    if not hasattr(temp, "SERIES_STATE"):
        temp.SERIES_STATE = {}
    temp.SERIES_STATE[req_key] = req_data
    if not hasattr(temp, "GETALL"):
        temp.GETALL = {}
    temp.GETALL[req_key] = req_data
    try:
        await save_temp_request(req_key, req_data)
    except Exception:
        pass

    # Channel Ephemeral Delivery Mode: send directly to configured channel (-1005641380494), visible only to requester
    from database.series_db import is_channel_ephemeral_delivery
    if await is_channel_ephemeral_delivery():
        from utils import trigger_channel_ephemeral_delivery
        await trigger_channel_ephemeral_delivery(
            client=client,
            query=query,
            user_id=query.from_user.id,
            files=files,
            filter_type="series",
            title=title,
            year=str(series.get("year", "N/A")),
            language=lang,
            quality=qual,
            season=season,
            poster=series.get("poster"),
            metadata=series,
        )
        return

    # Group Ephemeral Delivery: deliver all episode files directly inside the group visible ONLY to the sender
    from utils import should_use_group_ephemeral, send_ephemeral_fsub_prompt, deliver_super_files_ephemeral_in_group, is_delivery_in_progress, set_delivery_in_progress
    if await should_use_group_ephemeral(q_cid, query.from_user.id, q_mid):
        req_data["group_chat_id"] = q_cid
        fsub_ok = await send_ephemeral_fsub_prompt(client, q_cid, query.from_user.id, req_key, callback_query_id=query.id)
        if not fsub_ok:
            try:
                await query.answer("📢 Please join the channel first!", show_alert=True)
            except Exception:
                pass
            return
        if is_delivery_in_progress(query.from_user.id):
            return await query.answer("⏳ Please wait! Previous files are still sending...", show_alert=True)
        set_delivery_in_progress(query.from_user.id, True)
        try:
            await query.answer("📥 Sending episodes privately here...")
        except Exception:
            pass
        try:
            await deliver_super_files_ephemeral_in_group(
                client=client,
                chat_id=q_cid,
                user_id=query.from_user.id,
                files=files,
                filter_type="series",
                title=title,
                language=lang,
                quality=qual,
                season=season,
                sdoc=series,
                callback_query_id=query.id
            )
        finally:
            set_delivery_in_progress(query.from_user.id, False)
        return

    # Always link announcement download buttons to Child/Delivery Bot (never GDBOT)
    try:
        from utils import get_delivery_bot_username
        bot_username = get_delivery_bot_username()
    except Exception:
        bot_username = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    start_url = f"https://t.me/{bot_username}?start=all_{req_key}"

    # If in private chat, deliver files directly without converting to link button or sending bot /start message
    if query.message.chat.type == enums.ChatType.PRIVATE:
        from utils import is_delivery_in_progress, set_delivery_in_progress
        if is_delivery_in_progress(query.from_user.id):
            return await query.answer("⏳ Please wait! Previous files are still sending...", show_alert=True)
        set_delivery_in_progress(query.from_user.id, True)

        try:
            await query.answer()
        except Exception:
            pass

        from plugins.commands import process_series_start
        try:
            await process_series_start(client, query.from_user.id, req_key, message=query.message)
        finally:
            set_delivery_in_progress(query.from_user.id, False)
        return

    try:
        return await query.answer(url=start_url)
    except Exception as e:
        logger.warning(f"[SERIES QUALITY ROUTING] query.answer(url=start_url) failed: {e}. Replying with fallback button.")
        fb_msg = await query.message.reply_text(
            f"📩 Open bot to get <b>{title} Season {season}</b> ({qual}) files:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📂 Open Bot", url=start_url)]
            ])
        )
        from utils import schedule_filter_message_delete
        if fb_msg:
            schedule_filter_message_delete(client, fb_msg.chat.id, fb_msg.id, 180)
        return


@Client.on_callback_query(filters.regex(r"^ser_back#"), group=-20)
async def ser_back_callback(client: Client, query: CallbackQuery):
    """Return to Language selection screen."""
    logger.info(f"[SERIES CALLBACK RECEIVED] data={query.data!r} user={query.from_user.id}")
    parts = query.data.split("#")
    if len(parts) < 2:
        return await query.answer("⚠️ Invalid Series button.", show_alert=True)
    series_id = parts[1]
    from utils import extract_query_chat_msg
    raw_k = parts[3] if len(parts) > 3 else (parts[2] if (len(parts) > 2 and "-" in parts[2]) else None)
    q_cid, q_mid = extract_query_chat_msg(query, raw_k)
    key = raw_k or f"{q_cid}-{q_mid}"

    logger.info(f"[SERIES CALLBACK PARSED] action=back series_id={series_id} language=None season=None quality=None key={key}")

    from plugins.pm_filter import is_button_owner
    is_owner, err_msg = is_button_owner(query, key)
    logger.info(f"[SERIES CALLBACK OWNER] key={key} user={query.from_user.id} allowed={is_owner}")
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)

    from database.series_db import get_series, get_series_by_key
    series = await get_series(series_id)
    if not series:
        series = await get_series_by_key(series_id)
    if not series:
        return await query.answer("⚠️ Series not found in database.", show_alert=True)

    logger.info(f"[SERIES CALLBACK RENDER] action=back")
    await render_series_direct(client, query.message, series, reply_msg=query.message, user_id=query.from_user.id, target_chat_id=q_cid)
    await query.answer()


async def deliver_series_request(client, req_key, user_id, query=None, timing=None):
    from utils import get_size, temp, schedule_filter_message_delete
    from database.series_db import get_temp_request
    from plugins.series import _extract_episode_number
    import logging

    log = logging.getLogger(__name__)
    req = temp.SERIES_STATE.get(req_key) if hasattr(temp, "SERIES_STATE") else None
    if not req:
        req = temp.GETALL.get(req_key) if hasattr(temp, "GETALL") else None
    if not req:
        req = await get_temp_request(req_key)
    if not req:
        log.warning(f"[SERIES DELIVERY] Request expired or not found for req_key={req_key}")
        if query:
            await query.answer("⚠️ Request expired. Please search again.", show_alert=True)
        return

    files = req.get("files", [])
    title = req.get("series_title") or req.get("title") or "Series"
    lang = req.get("language")
    season = req.get("season")
    ep = req.get("episode")
    qual = req.get("quality")

    if not files:
        from database.series_db import sfiles_col, _sid_query, _num_query
        import re
        sid_val = req.get("series_id") or req.get("full_id") or req.get("sid")
        if sid_val and season:
            q_cond = {"series_id": _sid_query(sid_val), "season": _num_query(season)}
            if lang:
                q_cond["language"] = re.compile(rf"^{re.escape(str(lang))}$", re.IGNORECASE)
            if qual:
                q_cond["quality"] = re.compile(rf"{re.escape(str(qual))}", re.IGNORECASE)
            files = await sfiles_col.find(q_cond).sort("episode", 1).to_list(length=300)
            if not files and qual:
                all_s_files = await sfiles_col.find({"series_id": _sid_query(sid_val), "season": _num_query(season)}).sort("episode", 1).to_list(length=300)
                if all_s_files:
                    files = [f for f in all_s_files if qual.lower() in str(f.get("quality", "")).lower()]

    if not files:
        log.warning(f"[SERIES DELIVERY] No files found for req_key={req_key}")
        if query:
            await query.answer("⚠️ No files found for this request.", show_alert=True)
        return

    # Helper for sorting files strictly by numerical episode order
    def _ep_sort_key(f):
        e = f.get("episode")
        if isinstance(e, int) and e > 0:
            return (e, f.get("file_name", ""))
        try:
            if e is not None and str(e).strip().lstrip("-").isdigit() and int(str(e).strip()) > 0:
                return (int(str(e).strip()), f.get("file_name", ""))
        except Exception:
            pass
        fn = f.get("file_name", "")
        extracted = _extract_episode_number(fn)
        if extracted is not None and extracted > 0:
            return (extracted, fn)
        return (99999, fn)

    sorted_files = sorted(files, key=_ep_sort_key)

    # Ensure series markers and context on all file documents
    for f in sorted_files:
        f["is_series"] = True
        if not f.get("language"):
            f["language"] = lang
        if not f.get("quality"):
            f["quality"] = qual
        if not f.get("season"):
            f["season"] = season
        if not f.get("series_title"):
            f["series_title"] = title

    from plugins.commands import send_series_files_to_user
    await send_series_files_to_user(
        client=client,
        user_id=user_id,
        files=sorted_files,
        query=query
    )


_GROUP_ADMIN_CACHE: dict[tuple[int, int], tuple[bool, float]] = {}


async def _is_group_admin_or_owner(client: Client, chat_id: int, user_id: int) -> bool:
    """Cached check (5 min TTL) for whether `user_id` is an admin/owner in `chat_id`."""
    if _is_admin(user_id):
        return True
    now = time.time()
    ck = (int(chat_id), int(user_id))
    cached = _GROUP_ADMIN_CACHE.get(ck)
    if cached and (now - cached[1]) < 300:
        return cached[0]
    is_adm = False
    try:
        member = await client.get_chat_member(int(chat_id), int(user_id))
        status = getattr(member, "status", None)
        is_adm = status in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)
    except Exception:
        is_adm = False
    if len(_GROUP_ADMIN_CACHE) > 5000:
        _GROUP_ADMIN_CACHE.clear()
    _GROUP_ADMIN_CACHE[ck] = (is_adm, now)
    return is_adm


@Client.on_message(filters.group & filters.incoming, group=-50)
async def group_reply_guard_handler(client: Client, message: Message):
    """
    Option 4 (No Mute): Prevent non-admin members from replying to other members' messages
    in groups (blocks scam/DM replies to movie requests without muting anyone).
    """
    if not message or not message.chat or message.chat.id >= 0:
        return
    if getattr(message, "sender_chat", None):
        return
    if not message.from_user or getattr(message.from_user, "is_bot", False):
        return

    rep_msg = getattr(message, "reply_to_message", None)
    if not rep_msg:
        return

    # Allow normal Forum Topic posts (which reply to the topic creation service message)
    if getattr(rep_msg, "forum_topic_created", None) or getattr(rep_msg, "service", False):
        return
    top_id = getattr(message, "reply_to_top_message_id", None) or getattr(message, "message_thread_id", None)
    rep_id = getattr(message, "reply_to_message_id", None) or getattr(rep_msg, "id", None)
    if top_id and rep_id and int(rep_id) == int(top_id):
        return

    rep_from = getattr(rep_msg, "from_user", None)
    if not rep_from or getattr(rep_from, "is_bot", False):
        return

    sender_id = int(message.from_user.id)
    if int(rep_from.id) == sender_id:
        return

    from database.series_db import is_group_reply_guard
    if not await is_group_reply_guard():
        return

    if await _is_group_admin_or_owner(client, message.chat.id, sender_id):
        return

    # Delete ONLY the unauthorized reply (NO MUTE) and send a short ephemeral notice
    try:
        await message.delete()
        logger.info(f"[REPLY GUARD] Deleted member reply chat={message.chat.id} sender={sender_id} target={rep_from.id}")
    except Exception as de:
        logger.debug(f"[REPLY GUARD DELETE SKIPPED] chat={message.chat.id} err={de}")

    try:
        from utils import send_ephemeral_group_message, schedule_ephemeral_message_delete
        warn_msg = await send_ephemeral_group_message(
            client=client,
            chat_id=message.chat.id,
            receiver_user_id=sender_id,
            text=(
                "🛡 <b>Reply Not Allowed</b>\n\n"
                "⚠️ ഗ്രൂപ്പിൽ മറ്റുള്ളവരുടെ മെസ്സേജുകൾക്ക് Reply ഇടാൻ അനുവാദമില്ല.\n"
                "<i>Replying to other members' messages is disabled in this group.</i>"
            )
        )
        if warn_msg and getattr(warn_msg, "id", None):
            schedule_ephemeral_message_delete(client, message.chat.id, warn_msg.id, sender_id, delay=10)
    except Exception:
        pass

    message.stop_propagation()




