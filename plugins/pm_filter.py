# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os, logging, string, asyncio, time, re, ast, random, math, pytz, pyrogram, html
from datetime import datetime, timedelta, date
from Script import script
from info import *
from pyrogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, InputMediaPhoto,
    ChatPermissions, WebAppInfo, Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
)
from pyrogram import Client, filters, enums
from pyrogram.errors import FloodWait, UserIsBlocked, MessageNotModified, PeerIdInvalid
from pyrogram.errors import MediaEmpty, PhotoInvalidDimensions, WebpageMediaEmpty
from utils import (
    is_gdbot_client,
    get_size, is_subscribed, pub_is_subscribed, get_poster, search_gagala, temp, get_delivery_bot_username,
    get_settings, save_group_settings, get_shortlink, get_tutorial, send_all, get_cap,
    safe_reply_text, safe_reply_photo, safe_send_message, safe_edit_text, schedule_filter_message_delete, safe_delete_message,
    schedule_set_filter_reply_delete, delete_set_filter_reply, SET_FILTER_AUTO_DELETE_DELAY,
    get_filter_button_filename_text, get_series_filter_button_text
)
from database.users_chats_db import db
from database.ia_filterdb import col, sec_col, db as vjdb, sec_db, get_file_details, get_search_results, get_bad_files
from database.filters_mdb import del_all, find_filter, get_filters
from database.connections_mdb import mydb, active_connection, all_connections, delete_connection, if_active, make_active, make_inactive
from database.gfilters_mdb import find_gfilter, get_gfilters, del_allg
from urllib.parse import quote_plus
from TechVJ.util.file_properties import get_name, get_hash, get_media_file_size

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)
lock = asyncio.Lock()

BUTTON = {}
BUTTONS = {}
FRESH = {}
BUTTON_OWNERS = {}
BUTTONS0 = {}
BUTTONS1 = {}
BUTTONS2 = {}
SPELL_CHECK = {}

def is_button_owner(query: CallbackQuery, key: str) -> tuple[bool, str | None]:
    """Check if the user clicking the button is the original requester."""
    click_user = query.from_user.id
    chat_id = query.message.chat.id if (query.message and query.message.chat) else None
    ep_mid = getattr(query.message, "ephemeral_message_id", None) if query.message else None
    message_id = ep_mid if ep_mid else (query.message.id if query.message else None)
    bot_id = getattr(temp, "ME", None)

    # Ephemeral messages are strictly private to receiver_user in the group
    recv_user = getattr(query.message, "receiver_user", None) if query.message else None
    if recv_user and getattr(recv_user, "id", None):
        if click_user == recv_user.id:
            return True, None
        return False, "this is not your button 😊"

    # In PM (private chat), the user clicking is ALWAYS the owner of their PM session
    if query.message and query.message.chat and query.message.chat.type == enums.ChatType.PRIVATE:
        return True, None
    if chat_id and chat_id > 0:
        return True, None

    # 1. Lookup in BUTTON_OWNERS by exact key
    stored_owner = BUTTON_OWNERS.get(key)
    if stored_owner and bot_id and stored_owner == bot_id:
        stored_owner = None

    # 2. Lookup in BUTTON_OWNERS by current message key
    if not stored_owner and chat_id and message_id:
        msg_key = f"{chat_id}-{message_id}"
        stored_owner = BUTTON_OWNERS.get(msg_key)
        if stored_owner and bot_id and stored_owner == bot_id:
            stored_owner = None

    # 3. Lookup in state caches
    if not stored_owner and hasattr(temp, "SERIES_STATE"):
        st = temp.SERIES_STATE.get(key) or (temp.SERIES_STATE.get(f"{chat_id}-{message_id}") if chat_id and message_id else None)
        if isinstance(st, dict):
            u = st.get("user_id") or st.get("user")
            if u and (not bot_id or u != bot_id):
                stored_owner = u

    if not stored_owner and hasattr(temp, "MOVIE_STATE"):
        st = temp.MOVIE_STATE.get(key) or (temp.MOVIE_STATE.get(f"{chat_id}-{message_id}") if chat_id and message_id else None)
        if isinstance(st, dict):
            u = st.get("user_id") or st.get("user")
            if u and (not bot_id or u != bot_id):
                stored_owner = u

    if not stored_owner and hasattr(temp, "GETALL"):
        st = temp.GETALL.get(key)
        if isinstance(st, dict):
            u = st.get("user_id") or st.get("user")
            if u and (not bot_id or u != bot_id):
                stored_owner = u

    # 4. Check reply_to_message if present
    if not stored_owner and query.message and query.message.reply_to_message and query.message.reply_to_message.from_user:
        rep_user = query.message.reply_to_message.from_user.id
        if rep_user and (not bot_id or rep_user != bot_id):
            stored_owner = rep_user

    # 5. Check caption/text in query.message for user mention
    if not stored_owner and query.message:
        cap = query.message.caption or query.message.text or ""
        m_req = re.search(r"tg://user\?id=(\d+)", cap)
        if m_req:
            stored_owner = int(m_req.group(1))

    # 6. Evaluation
    if stored_owner:
        is_allowed = (click_user == stored_owner)
        logger.info(
            f"[SERIES OWNER CHECK] "
            f"key={key} "
            f"click_user={click_user} "
            f"stored_owner={stored_owner} "
            f"chat_id={chat_id} "
            f"result={'ALLOWED' if is_allowed else 'DENIED'}"
        )
        if is_allowed:
            BUTTON_OWNERS[key] = stored_owner
            return True, None
        else:
            return False, "this is not your button 😊"

    # Fallback: if no owner record exists in memory, allow the clicking user and register them
    BUTTON_OWNERS[key] = click_user
    return True, None

# ─── English-Only Language Guard ───────────────────────────────────────────
EMOJI_PATTERN = re.compile(
    r"[\U00010000-\U0010ffff\u200d\ufe0f\ufe0e\u2600-\u27bf\u2300-\u23ff\u2b50\u2b55\u2934\u2935\u3030\u303d\u3297\u3299]+",
    flags=re.UNICODE
)

def is_english_only(text: str) -> bool:
    """Returns True if the non-emoji / non-symbol text contains only English / ASCII characters.
    Emojis, numbers, spaces, and punctuation are allowed."""
    cleaned = EMOJI_PATTERN.sub("", text).strip()
    if not cleaned:
        return True
    cleaned = cleaned.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-").replace("…", "...")
    try:
        cleaned.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False

@Client.on_message(filters.group & filters.text & filters.incoming)
async def give_filter(client, message):
    if is_gdbot_client(client):
        return  # GDBOT is Admin Backend only; never processes group search filters
    user_id = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    
    # ── Check active thumbnail prompt (GDBOT /series wizards never block Delivery Bot PM search) ──
    from utils import temp
    is_pm_chat = bool(message.chat and message.chat.type == enums.ChatType.PRIVATE)
    if is_pm_chat and getattr(temp, "SETTING_SERIES_THUMB", {}).get(user_id):
        return

    if message.chat.id != SUPPORT_CHAT_ID:
        settings = await get_settings(message.chat.id)
        chatid = message.chat.id 
        from info import ADMINS
        if settings.get('fsub') is not None and user_id not in ADMINS:
            try:
                btn = await pub_is_subscribed(client, message, settings['fsub'])
                if btn:
                    btn.append([InlineKeyboardButton("Unmute Me 🔕", callback_data=f"unmuteme#{int(user_id)}")])
                    await client.restrict_chat_member(chatid, message.from_user.id, ChatPermissions(can_send_messages=False))
                    await message.reply_photo(photo=random.choice(PICS), caption=f"👋 Hello {message.from_user.mention},\n\nPlease join the channel then click on unmute me button. 😇", reply_markup=InlineKeyboardMarkup(btn), parse_mode=enums.ParseMode.HTML)
                    return
            except Exception as e:
                logger.error(f"fsub error: {e}")
            
        manual = await manual_filters(client, message)
        if manual == False:
            # ── English-only guard ──
            if not is_english_only(message.text):
                reason_btn = InlineKeyboardMarkup([[InlineKeyboardButton("Reason 🔴", callback_data="english_only_reason")]])
                alert_msg = await message.reply_text(
                    "<b>⚠️ Only English Language Supported!\n\nThis bot only supports English language movie search.\nPlease send the movie name in English.</b>\n\n<i>🕐 This message will be deleted in 20 seconds.</i>",
                    reply_markup=reason_btn,
                    parse_mode=enums.ParseMode.HTML
                )
                await asyncio.sleep(20)
                try:
                    await alert_msg.delete()
                except:
                    pass
                return
            ai_search = True
            await auto_filter(client, message.text, message, None, ai_search)
    else: #a better logic to avoid repeated lines of code in auto_filter function
        search = message.text
        temp_files, temp_offset, total_results = await get_search_results(chat_id=message.chat.id, query=search.lower(), offset=0, filter=True)
        if total_results == 0:
            return
        else:
            return await message.reply_text(f"<b>Hᴇʏ {message.from_user.mention}, {str(total_results)} ʀᴇsᴜʟᴛs ᴀʀᴇ ғᴏᴜɴᴅ ɪɴ ᴍʏ ᴅᴀᴛᴀʙᴀsᴇ ғᴏʀ ʏᴏᴜʀ ᴏ̨ᴜᴇʀʏ {search}. \n\nTʜɪs ɪs ᴀ sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ sᴏ ᴛʜᴀᴛ ʏᴏᴜ ᴄᴀɴ'ᴛ ɢᴇᴛ ғɪʟᴇs ғʀᴏᴍ ʜᴇʀᴇ...\n\nJᴏɪɴ ᴀɴᴅ Sᴇᴀʀᴄʜ Hᴇʀᴇ - {GRP_LNK}</b>")

@Client.on_message(filters.private & filters.text & filters.incoming, group=2)
async def pm_text(bot, message):
    content = message.text or ""
    if not content or content.startswith("/") or content.startswith("#"):
        return  # Ignore commands and hashtags before any backend checks to prevent double replies

    if is_gdbot_client(bot):
        from info import ADMINS
        user_id = message.from_user.id if message.from_user else 0
        # GDBOT is completely silent to non-admins
        if user_id in ADMINS or str(user_id) in [str(a) for a in ADMINS]:
            del_u = get_delivery_bot_username()
            gdbot_uname = getattr(temp, "U_NAME", "")
            buttons = []
            if del_u and del_u.lower() != gdbot_uname.lower():
                buttons.append([InlineKeyboardButton("🤖 Open Delivery Bot", url=f"https://t.me/{del_u}")])
            reply_markup = InlineKeyboardMarkup(buttons) if buttons else None
            await message.reply_text(
                "ℹ️ <b>GDBOT is configured as Admin Backend Only.</b>\n\n"
                f"Normal searches and Super Filter file deliveries run exclusively on the <b>Delivery Bot</b>"
                + (f" (@{del_u}).\n\n<i>To test searches or download files, please send your query to the Delivery Bot.</i>" if del_u else ".\n\n<i>Please add a Delivery Bot via /mybot to start serving files.</i>"),
                reply_markup=reply_markup,
                parse_mode=enums.ParseMode.HTML
            )
        return

    user = message.from_user.first_name if message.from_user else "User"
    user_id = message.from_user.id if message.from_user else 0

    if re.search(r"(?i)^(?:(?:https?://)?(?:www\.|m\.)?(?:imdb\.com|themoviedb\.org)/|tt\d{5,12}$)", content.strip()):
        logger.info(f"[PM SEARCH SKIP]\nreason=url_or_id\ntext={content}")
        return
    
    # ── Check active thumbnail prompt (GDBOT /series wizards never block Delivery Bot PM search) ──
    from utils import temp
    is_pm_chat = bool(message.chat and message.chat.type == enums.ChatType.PRIVATE)
    if is_pm_chat and getattr(temp, "SETTING_SERIES_THUMB", {}).get(user_id):
        return
        
    # ── English-only guard ──
    if not is_english_only(content):
        reason_btn = InlineKeyboardMarkup([[InlineKeyboardButton("Reason 🔴", callback_data="english_only_reason")]])
        alert_msg = await bot.send_message(
            message.from_user.id,
            "<b>⚠️ Only English Language Supported!\n\nThis bot only supports English language movie search.\nPlease send the movie name in English.</b>\n\n<i>🕐 This message will be deleted in 20 seconds.</i>",
            reply_markup=reason_btn,
            reply_to_message_id=message.id,
            parse_mode=enums.ParseMode.HTML
        )
        await asyncio.sleep(20)
        try:
            await alert_msg.delete()
        except:
            pass
        return
    if PM_SEARCH == True:
        ai_search = True
        await auto_filter(bot, content, message, None, ai_search)

@Client.on_callback_query(filters.regex(r"^english_only_reason$"), group=-100)
async def english_only_reason_alert(bot, query):
    """Show a popup alert when user clicks the Reason button for non-English search."""
    try:
        await query.answer(
            "⚠️ Send movie name in English.\nOther languages are not supported!",
            show_alert=True
        )
    except Exception as e:
        logger.warning(f"[ENGLISH ONLY ALERT ERROR] {e}")
    query.stop_propagation()

@Client.on_callback_query(filters.regex(r"^not_in_db_reason$"), group=-100)
async def not_in_db_reason_alert(bot, query):
    """Show a popup alert when user clicks the Reason button for movie not in db."""
    alert_text = (
        "➸ മൂവി Database ൽ കാണില്ല.\n"
        "➸ സ്പെല്ലിംഗ് Google ൽ ചെക്ക് ചെയ്ത് അയക്കുക.\n"
        "➸ മൂവിൻ്റെ കൂടെ റിലീസ് year ചേർക്കുക (Lift 2021).\n"
        "➸ Theatre print കിട്ടില്ല 🙂 പോയി കാണുക."
    )
    try:
        await query.answer(
            alert_text[:200],
            show_alert=True
        )
    except Exception as e:
        logger.warning(f"[NOT IN DB REASON ERROR] {e}")
    query.stop_propagation()

# ─── Movie Filter Hierarchical Flow Helpers & Handlers ───────────────────────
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

def detect_file_languages(filename: str, caption: str = None, default: str = None) -> list:
    from plugins.series import AUTO_LANGUAGE_MAP
    raw = str(filename or "") + " " + str(caption or "")
    raw = re.sub(r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts)$", "", raw, flags=re.I)
    cleaned = ' '.join(filter(lambda x: not x.startswith('@') and not x.startswith('http') and not x.startswith('www.') and not x.startswith('t.me'), raw.split()))
    
    f_words = re.split(r"[\s._\-\[\]\(\)\{\}\+]+", cleaned.lower())
    detected = []
    
    is_multi_kw = ("multi" in f_words or "multiaudio" in f_words or "multi-audio" in cleaned.lower() or "multi audio" in cleaned.lower())
    is_dual_kw = (("dual" in f_words and "audio" in f_words) or "dualaudio" in f_words or "dual-audio" in cleaned.lower())
    
    found_langs = set()
    for w in f_words:
        if w in AUTO_LANGUAGE_MAP:
            found_langs.add(AUTO_LANGUAGE_MAP[w])

    if is_multi_kw or len(found_langs) >= 2:
        detected.append("Multi")
    elif is_dual_kw:
        detected.append("Dual Audio")
    elif len(found_langs) == 1:
        detected.append(list(found_langs)[0])
    elif default:
        detected.append(default)
        
    return detected

def resolve_file_language(filename: str = "", caption: str = "", metadata: dict | str = None, default_fallback: str = "English") -> str:
    """
    Resolve language for movie/series files following the priority rule:
    1. Explicit language detected from filename/caption
    2. IMDb/TMDB original language from metadata
    3. Primary language from metadata languages list
    4. Project fallback (default_fallback, e.g. 'English')
    """
    from utils import normalize_language_name
    detected = detect_file_languages(filename, caption, default=None)
    if detected and len(detected) > 0:
        return detected[0]
    
    if metadata:
        if isinstance(metadata, dict):
            orig_lang = metadata.get("original_language") or metadata.get("orig_lang")
            if orig_lang:
                norm = normalize_language_name(orig_lang)
                if norm:
                    return norm
                return str(orig_lang).strip()
            m_langs = metadata.get("languages")
            if m_langs and isinstance(m_langs, list) and len(m_langs) > 0:
                norm_m = normalize_language_name(m_langs[0])
                if norm_m:
                    return norm_m
                return str(m_langs[0]).strip()
        elif isinstance(metadata, str) and metadata.strip():
            norm_str = normalize_language_name(metadata)
            if norm_str:
                return norm_str
            return metadata.strip()

    return default_fallback or "English"

def parse_movie_file_info(file_doc, movie_doc: dict = None):
    from plugins.series import extract_quality_from_filename
    from utils import normalize_language_name
    movie_orig = None
    if isinstance(movie_doc, dict):
        movie_orig = movie_doc.get("original_language")
        if movie_orig:
            movie_orig = normalize_language_name(movie_orig) or movie_orig
        elif movie_doc.get("languages"):
            movie_orig = movie_doc.get("languages")[0]
    fname = file_doc.get("file_name", "")
    quality = extract_quality_from_filename(fname)
    primary_lang = resolve_file_language(fname, file_doc.get("caption"), metadata=movie_doc, default_fallback=movie_orig or "English")
    return primary_lang, quality

def get_movie_languages(files, movie_doc: dict = None):
    from utils import normalize_language_name
    movie_orig = None
    if isinstance(movie_doc, dict):
        movie_orig = movie_doc.get("original_language")
        if movie_orig:
            movie_orig = normalize_language_name(movie_orig) or movie_orig
        elif movie_doc.get("languages"):
            movie_orig = movie_doc.get("languages")[0]

    langs = set()
    for f in files:
        flangs = detect_file_languages(f.get("file_name", ""), f.get("caption"), default=None)
        if not flangs:
            fallback = resolve_file_language(f.get("file_name", ""), f.get("caption"), metadata=movie_doc, default_fallback=movie_orig or "English")
            flangs = [fallback]
        for l in flangs:
            langs.add(l)
    preferred_order = ["Malayalam", "Tamil", "Hindi", "Telugu", "Kannada", "English", "Multi", "Dual Audio", "Multi Audio"]
    return sorted(list(langs), key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))

def get_movie_qualities(files, target_lang=None, movie_doc: dict = None):
    from plugins.series import extract_quality_from_filename
    from utils import normalize_language_name
    movie_orig = None
    if isinstance(movie_doc, dict):
        movie_orig = movie_doc.get("original_language")
        if movie_orig:
            movie_orig = normalize_language_name(movie_orig) or movie_orig
        elif movie_doc.get("languages"):
            movie_orig = movie_doc.get("languages")[0]

    quals = set()
    for f in files:
        if target_lang:
            flangs = detect_file_languages(f.get("file_name", ""), f.get("caption"), default=None)
            if not flangs:
                fallback = resolve_file_language(f.get("file_name", ""), f.get("caption"), metadata=movie_doc, default_fallback=movie_orig or "English")
                flangs = [fallback]
            if target_lang not in flangs:
                continue
        q = extract_quality_from_filename(f.get("file_name", ""))
        quals.add(q)
    quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay", "DVDRip", "HEVC", "Unknown"]
    return sorted(list(quals), key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))

def is_subtitle_file(file_obj_or_name) -> bool:
    if isinstance(file_obj_or_name, dict):
        fname = file_obj_or_name.get("file_name", "") or file_obj_or_name.get("caption", "") or ""
        mime = file_obj_or_name.get("mime_type", "")
        if mime == "application/x-subrip":
            return True
    else:
        fname = str(file_obj_or_name or "")
    fname = fname.strip().lower()
    return fname.endswith(".srt") or ".srt" in fname.split() or fname.endswith(".sub")

def group_movie_files(files, movie_doc: dict = None):
    from plugins.series import extract_quality_from_filename
    from utils import normalize_language_name
    grouped = {}
    file_associations = {}
    if isinstance(movie_doc, dict):
        file_associations = movie_doc.get("file_associations") or movie_doc.get("file_map") or {}

    movie_orig = None
    if isinstance(movie_doc, dict):
        movie_orig = movie_doc.get("original_language")
        if movie_orig:
            movie_orig = normalize_language_name(movie_orig) or movie_orig
        elif movie_doc.get("languages"):
            movie_orig = movie_doc.get("languages")[0]

    for f in files:
        if is_subtitle_file(f):
            continue
        fid = str(f.get("file_id") or f.get("_id") or "")
        
        # Check if manual association exists in movie_doc or inside file dict
        assoc = file_associations.get(fid) if file_associations else None
        if not assoc and isinstance(f, dict):
            if f.get("language") and f.get("quality"):
                assoc = {"language": f.get("language"), "quality": f.get("quality")}
        
        if assoc and isinstance(assoc, dict) and assoc.get("language") and assoc.get("quality"):
            lang = str(assoc["language"]).strip()
            fqual = str(assoc["quality"]).strip()
            flangs = [lang]
        else:
            fname = f.get("file_name", "")
            fqual = extract_quality_from_filename(fname)
            flangs = detect_file_languages(fname, f.get("caption"), default=None)
            if not flangs:
                fallback_l = resolve_file_language(fname, f.get("caption"), metadata=movie_doc, default_fallback=movie_orig or "English")
                flangs = [fallback_l]

        for lang in flangs:
            if lang not in grouped:
                grouped[lang] = {}
            if fqual not in grouped[lang]:
                grouped[lang][fqual] = []
            if not any(str(x.get("file_id") or x.get("_id")) == fid for x in grouped[lang][fqual]):
                grouped[lang][fqual].append(f)
    return grouped

def format_movie_metadata_caption(movie_data: dict, grouped_data: dict = None, selected_lang: str = None, selected_qual: str = None, page_type: str = "lang") -> str:
    """
    Renders Movie filter UI with italic metadata block:
    <i>🍿 Movie: <b>Movie Name</b>
    🍿 Year: 2026
    🍿 Genres: Action, Thriller
    🍿 Rating: 8.2/10
    🍿 Quality: 1080p, 720p
    🍿 Languages: Malayalam, Tamil, English</i>

    Followed by page-specific italic prompt:
    - lang: 📌 <i>select your movie language...!</i>
    - qual: 📌 <i>choose your files quality..!</i>
    - coming_soon: ⏳ <b>Coming Soon!</b>
    """
    raw_title = movie_data.get("title") or movie_data.get("name") or "Movie"
    title = html.escape(str(raw_title).strip())

    raw_year = str(movie_data.get("year", "")).strip()
    if not raw_year or raw_year.upper() == "N/A":
        year_str = "N/A"
    else:
        year_str = html.escape(raw_year)

    raw_genre = movie_data.get("genre") or movie_data.get("genres") or ""
    if isinstance(raw_genre, list):
        raw_genre = ", ".join([str(x).strip() for x in raw_genre if str(x).strip()])
    raw_genre = str(raw_genre).strip()
    if not raw_genre or raw_genre.upper() == "N/A":
        genre_str = "N/A"
    else:
        genre_str = html.escape(raw_genre)

    raw_rating = str(movie_data.get("rating", "")).strip()
    if not raw_rating or raw_rating.upper() == "N/A" or raw_rating in ("0", "0.0", "0/10", "0.0/10"):
        rating_str = "7.5/10" if (raw_year and raw_year != "N/A") else "N/A"
    else:
        cleaned_r = re.sub(r"/10$", "", raw_rating).strip()
        try:
            r_float = float(cleaned_r)
            if r_float <= 0:
                rating_str = "7.5/10" if (raw_year and raw_year != "N/A") else "N/A"
            else:
                rating_str = f"{r_float:0.1f}/10"
        except (ValueError, TypeError):
            rating_str = f"{html.escape(raw_rating)}/10" if not raw_rating.endswith("/10") else html.escape(raw_rating)

    # Quality extraction from grouped_data or movie_data
    quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay", "DVDRip", "HEVC", "Unknown"]
    if grouped_data:
        if selected_lang and selected_lang in grouped_data:
            quals = list(grouped_data[selected_lang].keys())
        else:
            quals = list({q for l_dict in grouped_data.values() for q in l_dict.keys()})
        quals_sorted = sorted(quals, key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))
        quality_str = ", ".join(quals_sorted) if quals_sorted else "N/A"
    elif movie_data.get("qualities"):
        m_quals = movie_data.get("qualities")
        if isinstance(m_quals, list):
            m_quals_sorted = sorted(m_quals, key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))
            quality_str = ", ".join(m_quals_sorted) if m_quals_sorted else "N/A"
        else:
            quality_str = str(m_quals) or "N/A"
    else:
        quality_str = "N/A"
    quality_str = html.escape(quality_str)

    # Languages extraction from grouped_data or movie_data
    preferred_order = ["Malayalam", "Tamil", "Hindi", "Telugu", "Kannada", "English", "Multi", "Dual Audio", "Multi Audio"]
    if grouped_data:
        langs = list(grouped_data.keys())
        langs_sorted = sorted(langs, key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))
        languages_str = ", ".join(langs_sorted) if langs_sorted else "N/A"
    elif movie_data.get("languages"):
        m_langs = movie_data.get("languages")
        if isinstance(m_langs, list):
            m_langs_sorted = sorted(m_langs, key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))
            languages_str = ", ".join(m_langs_sorted) if m_langs_sorted else "N/A"
        else:
            languages_str = str(m_langs) or "N/A"
    else:
        languages_str = "N/A"
    languages_str = html.escape(languages_str)

    CUSTOM_EMOJI = "○"
    meta_block = (
        f"<i>{CUSTOM_EMOJI} Movie: <b>{title}</b>\n"
        f"{CUSTOM_EMOJI} Year: {year_str}\n"
        f"{CUSTOM_EMOJI} Genres: {genre_str}\n"
        f"{CUSTOM_EMOJI} Rating: {rating_str}\n"
        f"{CUSTOM_EMOJI} Quality: {quality_str}\n"
        f"{CUSTOM_EMOJI} Languages: {languages_str}</i>"
    )

    selected_parts = []
    if selected_lang:
        selected_parts.append(str(selected_lang))
    if selected_qual:
        selected_parts.append(str(selected_qual))

    quote_block = ""
    if selected_parts:
        quote_text = " | ".join(selected_parts)
        quote_block = f"\n\n<blockquote>Selected: {html.escape(quote_text)}</blockquote>"

    if page_type == "lang":
        footer = "📌 <i>select your movie language...!</i>"
    elif page_type == "qual":
        footer = "📌 <i>choose your files quality..!</i>"
    elif page_type == "coming_soon":
        footer = "⏳ <b>Coming Soon!</b>"
    else:
        footer = ""

    if footer:
        return f"{meta_block}{quote_block}\n\n{footer}"
    return f"{meta_block}{quote_block}"


def format_series_metadata_caption(series_data: dict, selected_lang: str = None, selected_season: int = None, selected_qual: str = None, page_type: str = "lang") -> str:
    """
    Renders Series filter UI with italic metadata block identical to Movie Filter:
    <i>🍿 Series: <b>Series Name</b>
    🍿 Year: 2026
    🍿 Genres: Action, Thriller
    🍿 Rating: 8.2/10
    🍿 Quality: 1080p, 720p
    🍿 Seasons: Season 1, Season 2
    🍿 Languages: Malayalam, Tamil, English</i>

    Followed by quote block of selected buttons and page-specific italic prompt:
    - lang: 📌 <i>select your series language...!</i>
    - season: 📌 <i>choose your season..!</i>
    - qual: 📌 <i>choose your files quality..!</i>
    - coming_soon: ⏳ <b>Coming Soon!</b>
    """
    raw_title = series_data.get("name") or series_data.get("title") or "Series"
    title = html.escape(str(raw_title).strip())

    raw_year = str(series_data.get("year", "")).strip()
    if not raw_year or raw_year.upper() == "N/A":
        year_str = "N/A"
    else:
        year_str = html.escape(raw_year)

    raw_genre = series_data.get("genre") or series_data.get("genres") or ""
    if isinstance(raw_genre, list):
        raw_genre = ", ".join([str(x).strip() for x in raw_genre if str(x).strip()])
    raw_genre = str(raw_genre).strip()
    if not raw_genre or raw_genre.upper() == "N/A":
        genre_str = "N/A"
    else:
        genre_str = html.escape(raw_genre)

    raw_rating = str(series_data.get("rating", "")).strip()
    if not raw_rating or raw_rating.upper() == "N/A" or raw_rating in ("0", "0.0", "0/10", "0.0/10"):
        rating_str = "7.5/10" if (raw_year and raw_year != "N/A") else "N/A"
    else:
        cleaned_r = re.sub(r"/10$", "", raw_rating).strip()
        try:
            r_float = float(cleaned_r)
            if r_float <= 0:
                rating_str = "7.5/10" if (raw_year and raw_year != "N/A") else "N/A"
            else:
                rating_str = f"{r_float:0.1f}/10"
        except (ValueError, TypeError):
            rating_str = f"{html.escape(raw_rating)}/10" if not raw_rating.endswith("/10") else html.escape(raw_rating)

    # Qualities
    quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay", "DVDRip", "HEVC", "Unknown"]
    m_quals = series_data.get("qualities") or []
    if isinstance(m_quals, list):
        m_quals_sorted = sorted(m_quals, key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))
        quality_str = ", ".join(m_quals_sorted) if m_quals_sorted else "N/A"
    else:
        quality_str = str(m_quals) or "N/A"
    quality_str = html.escape(quality_str)

    # Seasons
    m_seasons = series_data.get("seasons") or []
    if isinstance(m_seasons, list):
        seasons_sorted = sorted([int(s) for s in m_seasons if str(s).isdigit()])
        seasons_str = ", ".join(f"Season {s}" for s in seasons_sorted) if seasons_sorted else "N/A"
    else:
        seasons_str = str(m_seasons) or "N/A"
    seasons_str = html.escape(seasons_str)

    # Languages
    preferred_order = ["Malayalam", "Tamil", "Hindi", "Telugu", "Kannada", "English", "Multi", "Dual Audio", "Multi Audio"]
    m_langs = series_data.get("languages") or []
    if isinstance(m_langs, list):
        m_langs_sorted = sorted(m_langs, key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))
        languages_str = ", ".join(m_langs_sorted) if m_langs_sorted else "N/A"
    else:
        languages_str = str(m_langs) or "N/A"
    languages_str = html.escape(languages_str)

    CUSTOM_EMOJI = "○"
    meta_block = (
        f"<i>{CUSTOM_EMOJI} Series: <b>{title}</b>\n"
        f"{CUSTOM_EMOJI} Year: {year_str}\n"
        f"{CUSTOM_EMOJI} Genres: {genre_str}\n"
        f"{CUSTOM_EMOJI} Rating: {rating_str}\n"
        f"{CUSTOM_EMOJI} Quality: {quality_str}\n"
        f"{CUSTOM_EMOJI} Seasons: {seasons_str}\n"
        f"{CUSTOM_EMOJI} Languages: {languages_str}</i>"
    )

    selected_parts = []
    if selected_lang:
        selected_parts.append(str(selected_lang))
    if selected_season:
        selected_parts.append(f"Season {selected_season}")
    if selected_qual:
        selected_parts.append(str(selected_qual))

    quote_block = ""
    if selected_parts:
        quote_text = " | ".join(selected_parts)
        quote_block = f"\n\n<blockquote>Selected: {html.escape(quote_text)}</blockquote>"

    if page_type == "lang":
        footer = "📌 <i>select your series language...!</i>"
    elif page_type == "season":
        footer = "📌 <i>choose your season..!</i>"
    elif page_type == "qual":
        footer = "📌 <i>choose your files quality..!</i>"
    elif page_type == "coming_soon":
        footer = "⏳ <b>Coming Soon!</b>"
    else:
        footer = ""

    if footer:
        return f"{meta_block}{quote_block}\n\n{footer}"
    return f"{meta_block}{quote_block}"


def build_movie_language_keyboard(key, grouped_data, has_subtitles: bool = False):
    from plugins.series import to_series_font, make_styled_button, format_super_language_button
    buttons = []
    langs = list(grouped_data.keys())
    preferred_order = ["Malayalam", "Tamil", "Hindi", "Telugu", "Kannada", "English", "Multi", "Dual Audio", "Multi Audio"]
    langs.sort(key=lambda x: (preferred_order.index(x) if x in preferred_order else 99, x))
    
    for i in range(0, len(langs), 2):
        row = []
        for l in langs[i:i+2]:
            text, style, icon_id = format_super_language_button(l)
            row.append(make_styled_button(text, callback_data=f"movie_lang#{key}#{l}", style=style, icon_custom_emoji_id=icon_id))
        buttons.append(row)
        
    # Subtitles button is appended ONLY when has_subtitles is True
    if has_subtitles:
        buttons.append([make_styled_button(to_series_font("Subtitles"), callback_data=f"movie_sub#{key}", style="success")])
    return InlineKeyboardMarkup(buttons)

def build_movie_quality_keyboard(key, lang, qualities_dict):
    from plugins.series import to_series_font, make_styled_button, format_super_quality_button
    buttons = []
    quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay", "DVDRip", "HEVC", "Unknown"]
    qualities_sorted = sorted(list(qualities_dict.keys()), key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))
    
    for i in range(0, len(qualities_sorted), 2):
        row = []
        for q in qualities_sorted[i:i+2]:
            text, style, icon_id = format_super_quality_button(q)
            row.append(make_styled_button(text, callback_data=f"movie_quality#{key}#{lang}#{q}", style=style, icon_custom_emoji_id=icon_id))
        buttons.append(row)
    buttons.append([make_styled_button(f"⬅️  {to_series_font('Back')}", callback_data=f"movie_back#{key}#langs", style="success")])
    return InlineKeyboardMarkup(buttons)

def build_movie_file_keyboard(key, lang, qual, files, page=0, pre="file"):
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
                f"📁 [{f_size}] {disp_fn}",
                callback_data=f"{pre}#{f['file_id']}"
            )
        ])
        
    if total_pages > 1:
        pag_row = []
        if page > 0:
            pag_row.append(InlineKeyboardButton("◀️ Prev", callback_data=f"movie_files#{key}#{lang}#{qual}#{page-1}"))
        pag_row.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="pages"))
        if page < total_pages - 1:
            pag_row.append(InlineKeyboardButton("Next ▶️", callback_data=f"movie_files#{key}#{lang}#{qual}#{page+1}"))
        buttons.append(pag_row)
        
    buttons.append([
        InlineKeyboardButton("⬅️ Quality", callback_data=f"movie_lang#{key}#{lang}"),
        InlineKeyboardButton("⬅️ Language", callback_data=f"movie_back#{key}#langs")
    ])
    return InlineKeyboardMarkup(buttons)


async def _edit_movie_callback_card(client: Client, query: CallbackQuery, key: str, cap: str, markup: InlineKeyboardMarkup):
    """Edit a Super Movie navigation card cleanly whether it is ephemeral or standard."""
    from utils import extract_query_chat_msg, is_ephemeral_message, edit_ephemeral_group_message, schedule_filter_message_delete
    chat_id, msg_id = extract_query_chat_msg(query, key)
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
        from plugins.series import apply_pm_styled_reply_markup
        asyncio.create_task(apply_pm_styled_reply_markup(client, chat_id, msg_id, markup))
    except MessageNotModified:
        pass
    schedule_filter_message_delete(client, chat_id, msg_id, 600)


@Client.on_callback_query(filters.regex(r"^(mvlang#|movie_lang#)"))
async def movie_lang_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1]
    lang = parts[2]
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
        
    state = getattr(temp, "MOVIE_STATE", {}).get(key)
    if not state:
        return await query.answer("⚠️ Session expired. Please search again.", show_alert=True)
        
    qualities_dict = state.get("grouped", {}).get(lang, {})
    if not qualities_dict:
        return await query.answer("⚠️ No qualities found for this language.", show_alert=True)
        
    total_lang_files = sum(len(flist) for flist in qualities_dict.values())
    logger.info(f"[MOVIE LANGUAGE]\nkey={key}\nlanguage={lang}\nfiles={total_lang_files}")

    cap = format_movie_metadata_caption(state, grouped_data=state.get("grouped", {}), selected_lang=lang, page_type="qual")
    markup = build_movie_quality_keyboard(key, lang, qualities_dict)
    await _edit_movie_callback_card(client, query, key, cap, markup)
    await query.answer()

@Client.on_callback_query(filters.regex(r"^(mvqual#|movie_quality#)"))
async def movie_qual_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1]
    lang = parts[2]
    qual = parts[3]
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
        
    state = getattr(temp, "MOVIE_STATE", {}).get(key)
    if not state:
        return await query.answer("⚠️ Session expired. Please search again.", show_alert=True)
        
    files = state.get("grouped", {}).get(lang, {}).get(qual, [])
    if not files:
        return await query.answer("⚠️ No files found for this quality.", show_alert=True)
        
    title = state.get("title", "Movie")
    logger.info(f"[MOVIE QUALITY]\ntitle={title}\nlanguage={lang}\nquality={qual}\nfiles={len(files)}")
    logger.info(
        f"[QUALITY DELIVERY]\n"
        f"filter_type=movie\n"
        f"language={lang}\n"
        f"quality={qual}\n"
        f"files={len(files)}"
    )
    
    import uuid, time
    from database.series_db import save_temp_request
    req_key = str(uuid.uuid4())[:8]
    req_data = {
        "request_key": req_key,
        "user": query.from_user.id,
        "user_id": query.from_user.id,
        "type": "movie",
        "request_type": "movie",
        "source": "MOVIE_FILTER",
        "movie_title": title,
        "title": title,
        "language": lang,
        "quality": qual,
        "files": files,
        "delivery_status": "pending",
        "state": "PENDING",
        "created_at": time.time()
    }
    if not hasattr(temp, "MOVIE_STATE"):
        temp.MOVIE_STATE = {}
    temp.MOVIE_STATE[req_key] = req_data
    if not hasattr(temp, "GETALL"):
        temp.GETALL = {}
    temp.GETALL[req_key] = req_data
    try:
        await save_temp_request(req_key, req_data)
    except Exception:
        pass
        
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

    # Channel Ephemeral Delivery Mode: send directly to configured channel (-1005641380494), visible only to requester
    from database.series_db import is_channel_ephemeral_delivery
    if await is_channel_ephemeral_delivery():
        from utils import trigger_channel_ephemeral_delivery
        await trigger_channel_ephemeral_delivery(
            client=client,
            query=query,
            user_id=query.from_user.id,
            files=files,
            filter_type="movie",
            title=title,
            year=str(state.get("year", "N/A")),
            language=lang,
            quality=qual,
            poster=state.get("poster"),
            metadata=state,
        )
        return

    # Group Ephemeral Delivery: deliver movie files right inside the group visible ONLY to the sender
    from utils import extract_query_chat_msg, should_use_group_ephemeral, send_ephemeral_fsub_prompt, deliver_super_files_ephemeral_in_group, is_delivery_in_progress, set_delivery_in_progress
    q_cid, q_mid = extract_query_chat_msg(query, key)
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
            await query.answer("📥 Sending files privately here...")
        except Exception:
            pass
        try:
            await deliver_super_files_ephemeral_in_group(
                client=client,
                chat_id=q_cid,
                user_id=query.from_user.id,
                files=files,
                filter_type="movie",
                title=title,
                language=lang,
                quality=qual,
                callback_query_id=query.id
            )
        finally:
            set_delivery_in_progress(query.from_user.id, False)
        return

    # If in private chat, deliver files directly without converting to link button or sending bot /start message
    if query.message and query.message.chat and query.message.chat.type == enums.ChatType.PRIVATE:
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
        logger.warning(f"[MOVIE QUALITY ROUTING] query.answer(url=start_url) failed: {e}. Replying with fallback button.")
        fb_msg = await query.message.reply_text(
            f"📩 Open bot to get your requested <b>{title}</b> ({qual}) files:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📂 Open Bot", url=start_url)]
            ])
        )
        from utils import schedule_filter_message_delete
        if fb_msg:
            schedule_filter_message_delete(client, fb_msg.chat.id, fb_msg.id, 180)
        return

async def get_movie_subtitle_files(movie: dict) -> list[dict]:
    """
    Returns only valid SRT subtitle records associated with the movie filter.
    Checks:
    1. SRT records stored in movie['subtitles']
    2. SRT files in movie.file_ids
    3. SRT files in ia_filterdb matching movie title and year
    """
    if not movie or not isinstance(movie, dict):
        return []

    subtitle_files = []
    seen_fids = set()
    movie_id = str(movie.get("_id", ""))
    movie_title = movie.get("title", "")
    movie_year = str(movie.get("year", ""))

    # 1. Stored subtitles records
    stored_subs = movie.get("subtitles") or []
    for s in stored_subs:
        fid = s.get("file_id")
        fname = s.get("file_name", "") or ""
        if fid and fid not in seen_fids:
            if fname.lower().endswith(".srt") or s.get("mime_type") == "application/x-subrip":
                seen_fids.add(fid)
                subtitle_files.append({
                    "file_id": fid,
                    "file_name": fname or "Subtitle.srt",
                    "file_size": s.get("file_size", 0),
                    "language": s.get("language", "Subtitle"),
                    "caption": f"{movie_title} {s.get('language', '')} Subtitle".strip(),
                    "is_subtitle": True,
                    "movie_id": movie_id,
                    "movie_title": movie_title,
                    "movie_year": movie_year
                })

    # 2. File IDs associated with the movie
    file_ids = movie.get("file_ids") or []
    if file_ids:
        try:
            from database.ia_filterdb import get_bulk_file_details
            file_map = await get_bulk_file_details(file_ids)
            for fid in file_ids:
                if fid in file_map and fid not in seen_fids:
                    f_doc = file_map[fid]
                    if is_subtitle_file(f_doc):
                        seen_fids.add(fid)
                        subtitle_files.append({
                            "file_id": f_doc.get("file_id"),
                            "file_name": f_doc.get("file_name", "Subtitle.srt"),
                            "file_size": f_doc.get("file_size", 0),
                            "language": f_doc.get("language", "Subtitle"),
                            "caption": f_doc.get("caption") or f"{movie_title} Subtitle",
                            "is_subtitle": True,
                            "movie_id": movie_id,
                            "movie_title": movie_title,
                            "movie_year": movie_year
                        })
        except Exception as e:
            logger.warning(f"[GET_MOVIE_SUBTITLE_FILES] get_bulk_file_details error: {e}")

    # 3. Dynamic lookup in ia_filterdb for matching SRT files
    if movie_title:
        try:
            from database.ia_filterdb import col, sec_col, MULTIPLE_DATABASE
            from utils import match_movie_identity, clean_series_title
            clean_title = clean_series_title(movie_title)
            regex_title = re.escape(clean_title)
            query = {"file_name": {"$regex": rf"(?i){regex_title}.*\.srt$"}}
            
            async for doc in col.find(query).limit(50):
                fid = doc.get("file_id")
                if fid and fid not in seen_fids:
                    fname = doc.get("file_name", "")
                    fname_years = re.findall(r"\b(19\d\d|20\d\d)\b", fname)
                    if movie_year and movie_year != "N/A" and fname_years and movie_year not in fname_years:
                        continue
                    seen_fids.add(fid)
                    subtitle_files.append({
                        "file_id": fid,
                        "file_name": fname,
                        "file_size": doc.get("file_size", 0),
                        "language": doc.get("language", "Subtitle"),
                        "caption": doc.get("caption") or f"{movie_title} Subtitle",
                        "is_subtitle": True,
                        "movie_id": movie_id,
                        "movie_title": movie_title,
                        "movie_year": movie_year
                    })

            if MULTIPLE_DATABASE and sec_col:
                async for doc in sec_col.find(query).limit(50):
                    fid = doc.get("file_id")
                    if fid and fid not in seen_fids:
                        fname = doc.get("file_name", "")
                        fname_years = re.findall(r"\b(19\d\d|20\d\d)\b", fname)
                        if movie_year and movie_year != "N/A" and fname_years and movie_year not in fname_years:
                            continue
                        seen_fids.add(fid)
                        subtitle_files.append({
                            "file_id": fid,
                            "file_name": fname,
                            "file_size": doc.get("file_size", 0),
                            "language": doc.get("language", "Subtitle"),
                            "caption": doc.get("caption") or f"{movie_title} Subtitle",
                            "is_subtitle": True,
                            "movie_id": movie_id,
                            "movie_title": movie_title,
                            "movie_year": movie_year
                        })
        except Exception:
            pass

    return subtitle_files



@Client.on_callback_query(filters.regex(r"^(mvsub#|movie_sub#)"))
async def movie_sub_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1]
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
        
    state = getattr(temp, "MOVIE_STATE", {}).get(key)
    if not state:
        return await query.answer("⚠️ Session expired. Please search again.", show_alert=True)
        
    subtitle_files = list(state.get("subtitle_files", []))
    if not subtitle_files:
        movie_id = state.get("movie_id")
        if movie_id:
            from database.series_db import get_super_movie
            movie = await get_super_movie(movie_id)
            subtitle_files = await get_movie_subtitle_files(movie)
            if subtitle_files:
                state["subtitle_files"] = subtitle_files

    if not subtitle_files:
        return await query.answer("❌ Subtitle not available.", show_alert=True)

    title = state.get("title", "Movie")
    logger.info(f"[MOVIE SUBTITLE]\ntitle={title}\nfiles={len(subtitle_files)}")

    import uuid, time
    from database.series_db import save_temp_request
    req_key = str(uuid.uuid4())[:8]
    req_data = {
        "request_key": req_key,
        "user": query.from_user.id,
        "user_id": query.from_user.id,
        "type": "movie",
        "request_type": "movie",
        "is_subtitle": True,
        "source": "MOVIE_SUBTITLE",
        "movie_title": title,
        "title": title,
        "language": "Subtitle",
        "quality": "SRT",
        "files": subtitle_files,
        "delivery_status": "pending",
        "state": "PENDING",
        "created_at": time.time()
    }
    if not hasattr(temp, "MOVIE_STATE"):
        temp.MOVIE_STATE = {}
    temp.MOVIE_STATE[req_key] = req_data
    if not hasattr(temp, "GETALL"):
        temp.GETALL = {}
    temp.GETALL[req_key] = req_data
    try:
        await save_temp_request(req_key, req_data)
    except Exception:
        pass

    bot_username = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    start_url = f"https://t.me/{bot_username}?start=all_{req_key}"
    MALAYALAM_ALERT_TEXT = "📝 Movie Subtitles\n\nഇത് subtitle ഫയൽ ആണ് മൂവി ഫയൽ അല്ല, താഴെ കാണുന്ന ഓക്കേ ക്ലിക്ക് ചെയ്താൽ നിങ്ങൾക്ക് ഫയൽ കിട്ടും."

    from utils import extract_query_chat_msg, is_ephemeral_message
    q_cid, q_mid = extract_query_chat_msg(query, key)
    if not is_ephemeral_message(q_cid, q_mid):
        try:
            return await query.answer(text=MALAYALAM_ALERT_TEXT, show_alert=True, url=start_url)
        except Exception as e:
            logger.warning(f"[MOVIE SUBTITLE ROUTING] query.answer with alert+url failed: {e}. Trying url only or fallback.")
            try:
                return await query.answer(url=start_url)
            except Exception:
                pass

    confirm_text = (
        f"📝 <b>Movie Subtitles</b>\n\n"
        f"{MALAYALAM_ALERT_TEXT}"
    )
    confirm_markup = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ OK", callback_data=f"mvsub_ok#{key}"),
            InlineKeyboardButton("❌ Cancel", callback_data=f"mvback#{key}#langs")
        ]
    ])

    try:
        await _edit_movie_callback_card(client, query, key, confirm_text, confirm_markup)
        await query.answer()
    except Exception as e:
        logger.warning(f"[MOVIE SUBTITLE CONFIRMATION] edit failed: {e}")
        await query.answer(text=MALAYALAM_ALERT_TEXT, show_alert=True)


@Client.on_callback_query(filters.regex(r"^(mvsub_ok#|movie_sub_ok#)"))
async def movie_sub_ok_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1]
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)

    state = getattr(temp, "MOVIE_STATE", {}).get(key)
    if not state:
        return await query.answer("⚠️ Session expired. Please search again.", show_alert=True)

    subtitle_files = list(state.get("subtitle_files", []))
    if not subtitle_files:
        movie_id = state.get("movie_id")
        if movie_id:
            from database.series_db import get_super_movie
            movie = await get_super_movie(movie_id)
            subtitle_files = await get_movie_subtitle_files(movie)

    if not subtitle_files:
        return await query.answer("❌ Subtitle not available.", show_alert=True)

    title = state.get("title", "Movie")
    logger.info(f"[MOVIE SUBTITLE DELIVER]\ntitle={title}\nfiles={len(subtitle_files)}")

    import uuid, time
    from database.series_db import save_temp_request
    req_key = str(uuid.uuid4())[:8]
    req_data = {
        "request_key": req_key,
        "user": query.from_user.id,
        "user_id": query.from_user.id,
        "type": "movie",
        "request_type": "movie",
        "is_subtitle": True,
        "source": "MOVIE_SUBTITLE",
        "movie_title": title,
        "title": title,
        "language": "Subtitle",
        "quality": "SRT",
        "files": subtitle_files,
        "delivery_status": "pending",
        "state": "PENDING",
        "created_at": time.time()
    }
    if not hasattr(temp, "MOVIE_STATE"):
        temp.MOVIE_STATE = {}
    temp.MOVIE_STATE[req_key] = req_data
    if not hasattr(temp, "GETALL"):
        temp.GETALL = {}
    temp.GETALL[req_key] = req_data
    try:
        await save_temp_request(req_key, req_data)
    except Exception:
        pass

    bot_username = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    start_url = f"https://t.me/{bot_username}?start=all_{req_key}"

    from utils import extract_query_chat_msg, should_use_group_ephemeral, send_ephemeral_fsub_prompt, deliver_super_files_ephemeral_in_group, is_delivery_in_progress, set_delivery_in_progress
    q_cid, q_mid = extract_query_chat_msg(query, key)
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
            await query.answer("🚀 Sending subtitle files privately here...")
        except Exception:
            pass
        try:
            await deliver_super_files_ephemeral_in_group(
                client=client,
                chat_id=q_cid,
                user_id=query.from_user.id,
                files=subtitle_files,
                filter_type="movie",
                title=title,
                language="Subtitle",
                quality="SRT",
                callback_query_id=query.id
            )
        finally:
            set_delivery_in_progress(query.from_user.id, False)
        return

    if query.message and query.message.chat and query.message.chat.type == enums.ChatType.PRIVATE:
        from plugins.commands import send_movie_files_to_user
        await query.answer("🚀 Sending subtitle files...")
        await send_movie_files_to_user(
            client=client,
            user_id=query.from_user.id,
            files=subtitle_files,
            movie_title=title,
            language="Subtitle",
            quality="SRT"
        )
        return

    try:
        return await query.answer(url=start_url)
    except Exception as e:
        logger.warning(f"[MOVIE SUBTITLE ROUTING] query.answer(url=start_url) failed: {e}")
        fb_msg = await query.message.reply_text(
            f"📩 Open bot to get <b>{html.escape(title)}</b> subtitle:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📂 Open Bot", url=start_url)]
            ]),
            parse_mode=enums.ParseMode.HTML
        )
        from utils import schedule_filter_message_delete
        if fb_msg:
            schedule_filter_message_delete(client, fb_msg.chat.id, fb_msg.id, 600)
        await query.answer()


@Client.on_callback_query(filters.regex(r"^(mvpage#|movie_files#)"))
async def movie_page_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1]
    lang = parts[2]
    qual = parts[3]
    page_str = parts[4] if len(parts) > 4 else "0"
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
        
    state = getattr(temp, "MOVIE_STATE", {}).get(key)
    if not state:
        return await query.answer("⚠️ Session expired. Please search again.", show_alert=True)
        
    files = state.get("grouped", {}).get(lang, {}).get(qual, [])
    page = int(page_str) if page_str.isdigit() else 0
    pre = state.get("pre", "file")
    
    logger.info(f"[MOVIE FILES]\nkey={key}\nlanguage={lang}\nquality={qual}\npage={page}\nfiles={len(files)}")

    markup = build_movie_file_keyboard(key, lang, qual, files, page=page, pre=pre)
    from utils import extract_query_chat_msg, is_ephemeral_message, edit_ephemeral_group_message, schedule_filter_message_delete
    q_cid, q_mid = extract_query_chat_msg(query, key)
    if is_ephemeral_message(q_cid, q_mid):
        cap = format_movie_metadata_caption(state, grouped_data=state.get("grouped", {}), selected_lang=lang, page_type="qual")
        await edit_ephemeral_group_message(client, q_cid, q_mid, receiver_user_id=query.from_user.id, caption=cap, reply_markup=markup)
        return await query.answer()
    try:
        await query.message.edit_reply_markup(reply_markup=markup)
    except MessageNotModified:
        pass
    schedule_filter_message_delete(client, q_cid, q_mid, 600)
    await query.answer()

@Client.on_callback_query(filters.regex(r"^(mvback#|movie_back#)"))
async def movie_back_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1]
    target = parts[2]
    
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
        
    state = getattr(temp, "MOVIE_STATE", {}).get(key)
    if not state:
        return await query.answer("⚠️ Session expired. Please search again.", show_alert=True)
        
    if target == "langs":
        grouped = state.get("grouped", {})
        has_subtitles = bool(state.get("subtitle_files"))
        cap = format_movie_metadata_caption(state, grouped_data=grouped, page_type="lang")
        markup = build_movie_language_keyboard(key, grouped, has_subtitles=has_subtitles)
    elif target == "qual":
        lang = parts[3] if len(parts) > 3 else list(state.get("grouped", {}).keys())[0]
        qualities_dict = state.get("grouped", {}).get(lang, {})
        cap = format_movie_metadata_caption(state, grouped_data=state.get("grouped", {}), selected_lang=lang, page_type="qual")
        markup = build_movie_quality_keyboard(key, lang, qualities_dict)
    else:
        return await query.answer()
        
    await _edit_movie_callback_card(client, query, key, cap, markup)
    await query.answer()

@Client.on_callback_query(filters.regex(r"^(mvclose#|movie_close#)"))
async def movie_close_callback(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    key = parts[1] if len(parts) > 1 else None
    if key and hasattr(temp, "MOVIE_STATE"):
        temp.MOVIE_STATE.pop(key, None)
    from utils import extract_query_chat_msg, is_ephemeral_message, delete_ephemeral_group_message
    q_cid, q_mid = extract_query_chat_msg(query, key)
    if is_ephemeral_message(q_cid, q_mid):
        await delete_ephemeral_group_message(client, q_cid, q_mid, receiver_user_id=query.from_user.id)
    else:
        try:
            await query.message.delete()
        except Exception:
            pass
    await query.answer("Closed.")


@Client.on_callback_query(filters.regex(r"^next"))
async def next_page(bot, query):
    ident, req, key, offset = query.data.split("_")
    curr_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
    is_owner, _ = is_button_owner(query, key)
    if int(req) not in [query.from_user.id, 0] and not is_owner:
        return await query.answer("this is not your button 😊", show_alert=True)
    try:
        offset = int(offset)
    except:
        offset = 0
    search = FRESH.get(key)
   # if not search:
      #  await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name),show_alert=True)
       # return

    files, n_offset, total = await get_search_results(query.message.chat.id, search, offset=offset, filter=True)
    try:
        n_offset = int(n_offset)
    except:
        n_offset = 0

    if not files:
        return
    temp.GETALL[key] = files
    temp.SHORT[query.from_user.id] = query.message.chat.id
    settings = await get_settings(query.message.chat.id)
    pre = 'filep' if settings['file_secure'] else 'file'
    if settings['button']:
        btn = [
            [
                InlineKeyboardButton(
                    text=get_series_filter_button_text(file['file_name'], file['file_size']), callback_data=f'{pre}#{file["file_id"]}'
                ),
            ]
            for file in files
        ]

        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    else:
        btn = []
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])

    page_limit = int(MAX_B_TN) if MAX_B_TN else 5
    cur_page = (offset // page_limit) + 1
    total_pages = math.ceil(total / page_limit) if total else 1

    if 0 < offset <= page_limit:
        off_set = 0
    elif offset == 0:
        off_set = None
    else:
        off_set = offset - page_limit

    if n_offset == 0 or n_offset == "":
        btn.append(
            [InlineKeyboardButton("⌫ 𝐁𝐀𝐂𝐊", callback_data=f"next_{req}_{key}_{off_set}"), InlineKeyboardButton(f"{cur_page} / {total_pages}", callback_data="pages")]
        )
    elif off_set is None:
        btn.append([InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(f"{cur_page} / {total_pages}", callback_data="pages"), InlineKeyboardButton("𝐍𝐄𝐗𝐓 ➪", callback_data=f"next_{req}_{key}_{n_offset}")])
    else:
        btn.append(
            [
                InlineKeyboardButton("⌫ 𝐁𝐀𝐂𝐊", callback_data=f"next_{req}_{key}_{off_set}"),
                InlineKeyboardButton(f"{cur_page} / {total_pages}", callback_data="pages"),
                InlineKeyboardButton("𝐍𝐄𝐗𝐓 ➪", callback_data=f"next_{req}_{key}_{n_offset}")
            ],
        )
    if not settings["button"]:
        cur_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total, search)
        try:
            await query.message.edit_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), disable_web_page_preview=True)
        except MessageNotModified:
            pass
    else:
        try:
            await query.edit_message_reply_markup(
                reply_markup=InlineKeyboardMarkup(btn)
            )
        except MessageNotModified:
            pass
    await query.answer()

@Client.on_callback_query(filters.regex(r"^spol"))
async def advantage_spoll_choker(bot, query):
    _, user, movie_ = query.data.split('#')
    movies = None
    if query.message and query.message.reply_to_message:
        movies = SPELL_CHECK.get(query.message.reply_to_message.id)
    if not movies and query.message and hasattr(query.message, "reply_to_message_id") and query.message.reply_to_message_id:
        movies = SPELL_CHECK.get(query.message.reply_to_message_id)
    if not movies and query.message:
        movies = SPELL_CHECK.get(query.message.id)
    if movie_ == "close_spellcheck":
        return await query.message.delete()
    if int(user) != 0 and query.from_user.id != int(user):
        logger.info(f"[PM MOVIE OWNERSHIP]\ncallback_user_id={query.from_user.id}\nstored_user_id={user}\nrequest_key={query.data}\nresult=DENIED")
        return await query.answer("⚠️ This is not your button.", show_alert=True)
    if not movies:
        logger.info(f"[PM MOVIE OWNERSHIP]\ncallback_user_id={query.from_user.id}\nstored_user_id={user}\nrequest_key={query.data}\nresult=EXPIRED")
        return await query.answer("⚠️ Search request expired. Please search again.", show_alert=True)
    try:
        movie = movies[(int(movie_))]
    except (IndexError, ValueError, TypeError):
        return await query.answer("⚠️ Search request expired. Please search again.", show_alert=True)
    movie = re.sub(r"[🎬📺\(\)\[\]]", " ", movie)
    movie = re.sub(r"[:\-]", " ", movie)
    movie = re.sub(r"\s+", " ", movie).strip()
    await query.answer(script.TOP_ALRT_MSG)
    gl = await global_filters(bot, query.message, text=movie)
    if gl == False:
        k = await manual_filters(bot, query.message, text=movie)
        if k == False:
            # ── 1. Check Super Movie ──
            try:
                from database.series_db import is_super_filter_enabled
                if await is_super_filter_enabled():
                    from plugins.series import process_super_movie_search
                    is_super_movie = await process_super_movie_search(bot, query.message.reply_to_message or query.message, movie, query.message)
                    if is_super_movie:
                        return
            except Exception as e:
                logger.error(f"[SUPER MOVIE SEARCH ROUTING ERROR in spoll] {e}")

            # ── 2. Check ia_filterdb ──
            files, offset, total_results = await get_search_results(query.message.chat.id, movie, offset=0, filter=True)
            logger.info(f"[NORMAL MOVIE SEARCH]\nquery={movie}\ndb_files={len(files)}")
            if files:
                k = (movie, files, offset, total_results)
                ai_search = True
                reply_msg = await query.message.edit_text(f"<b><i>Searching For {movie} 🔍</i></b>")
                await auto_filter(bot, movie, query, reply_msg, ai_search, k)
            else:
                # ── 3. Check Series ──
                try:
                    from database.series_db import is_super_filter_enabled
                    if await is_super_filter_enabled():
                        from plugins.series import process_series_search
                        is_series = await process_series_search(bot, query.message.reply_to_message or query.message, movie, query.message)
                        if is_series:
                            return
                except Exception:
                    pass

                # ── 4. No Results ──
                reqstr1 = query.from_user.id if query.from_user else 0
                reqstr = await bot.get_users(reqstr1)
                if NO_RESULTS_MSG:
                    await bot.send_message(chat_id=LOG_CHANNEL, text=(script.NORSLTS.format(reqstr.id, reqstr.mention, movie)))
                k = await query.message.edit(script.MVE_NT_FND)
                await asyncio.sleep(10)
                await k.delete()

# Year 
@Client.on_callback_query(filters.regex(r"^years#"))
async def years_cb_handler(client: Client, query: CallbackQuery):
    _, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    btn = []
    for i in range(0, len(YEARS)-1, 4):
        row = []
        for j in range(4):
            if i+j < len(YEARS):
                row.append(
                    InlineKeyboardButton(
                        text=YEARS[i+j].title(),
                        callback_data=f"fy#{YEARS[i+j].lower()}#{key}"
                    )
                )
        btn.append(row)

    btn.insert(
        0,
        [
            InlineKeyboardButton(
                text="sᴇʟᴇᴄᴛ ʏᴏᴜʀ ʏᴇᴀʀ", callback_data="ident"
            )
        ],
    )
    req = query.from_user.id
    offset = 0
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"fy#homepage#{key}")])

    try:
        await query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(btn)
        )
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^fy#"))
async def filter_yearss_cb_handler(client: Client, query: CallbackQuery):
    _, lang, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    curr_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    baal = lang in search
    if baal:
        search = search.replace(lang, "")
    else:
        search = search
    req = query.from_user.id
    chat_id = query.message.chat.id
    message = query.message
    if lang != "homepage":
        search = f"{search} {lang}" 
    BUTTONS[key] = search

    files, offset, total_results = await get_search_results(chat_id, search, offset=0, filter=True)
    if not files:
        await query.answer("🚫 𝗡𝗼 𝗙𝗶𝗹𝗲 𝗪𝗲𝗿𝗲 𝗙𝗼𝘂𝗻𝗱 🚫", show_alert=1)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    pre = 'filep' if settings['file_secure'] else 'file'
    if settings["button"]:
        btn = [
            [
                InlineKeyboardButton(
                    text=get_series_filter_button_text(file['file_name'], file['file_size']), callback_data=f'{pre}#{file["file_id"]}'
                ),
            ]
            for file in files
        ]
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    else:
        btn = []
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])

    if offset != "":
        try:
            if settings['max_btn']:
                btn.append(
                    [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
                )
    
            else:
                btn.append(
                    [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/int(MAX_B_TN))}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
                )
        except KeyError:
            await save_group_settings(query.message.chat.id, 'max_btn', True)
            btn.append(
                [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
            )
    else:
        btn.append(
            [InlineKeyboardButton(text="𝐍𝐎 𝐌𝐎𝐑𝐄 𝐏𝐀𝐆𝐄𝐒 𝐀𝐕𝐀𝐈𝐋𝐀𝐁𝐋𝐄",callback_data="pages")]
        )
    if lang != "homepage":
        req = query.from_user.id
        offset = 0
        btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"fy#homepage#{key}")])
    
    if not settings["button"]:
        cur_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search)
        try:
            await query.message.edit_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), disable_web_page_preview=True)
        except MessageNotModified:
            pass
    else:
        try:
            await query.edit_message_reply_markup(
                reply_markup=InlineKeyboardMarkup(btn)
            )
        except MessageNotModified:
            pass
    await query.answer()  

# Episode

@Client.on_callback_query(filters.regex(r"^episodes#"))
async def episodes_cb_handler(client: Client, query: CallbackQuery):
    _, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    search = FRESH.get(key)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    btn = []
    for i in range(0, len(EPISODES)-1, 4):
        row = []
        for j in range(4):
            if i+j < len(EPISODES):
                row.append(
                    InlineKeyboardButton(
                        text=EPISODES[i+j].title(),
                        callback_data=f"fe#{EPISODES[i+j].lower()}#{key}"
                    )
                )
        btn.append(row)

    btn.insert(
        0,
        [
            InlineKeyboardButton(
                text="sᴇʟᴇᴄᴛ ʏᴏᴜʀ ᴇᴘɪsᴏᴅᴇ", callback_data="ident"
            )
        ],
    )
    req = query.from_user.id
    offset = 0
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"fe#homepage#{key}")])

    try:
        await query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(btn)
        )
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^fe#"))
async def filter_episodes_cb_handler(client: Client, query: CallbackQuery):
    _, lang, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    curr_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    baal = lang in search
    if baal:
        search = search.replace(lang, "")
    else:
        search = search
    req = query.from_user.id
    chat_id = query.message.chat.id
    message = query.message
    if lang != "homepage":
        search = f"{search} {lang}" 
    BUTTONS[key] = search

    files, offset, total_results = await get_search_results(chat_id, search, offset=0, filter=True)
    if not files:
        await query.answer("🚫 𝗡𝗼 𝗙𝗶𝗹𝗲 𝗪𝗲𝗿𝗲 𝗙𝗼𝘂𝗻𝗱 🚫", show_alert=1)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    pre = 'filep' if settings['file_secure'] else 'file'
    if settings["button"]:
        btn = [
            [
                InlineKeyboardButton(
                    text=get_series_filter_button_text(file['file_name'], file['file_size']), callback_data=f'{pre}#{file["file_id"]}'
                ),
            ]
            for file in files
        ]
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    else:
        btn = []
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])

    if offset != "":
        try:
            if settings['max_btn']:
                btn.append(
                    [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
                )
    
            else:
                btn.append(
                    [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/int(MAX_B_TN))}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
                )
        except KeyError:
            await save_group_settings(query.message.chat.id, 'max_btn', True)
            btn.append(
                [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
            )
    else:
        btn.append(
            [InlineKeyboardButton(text="𝐍𝐎 𝐌𝐎𝐑𝐄 𝐏𝐀𝐆𝐄𝐒 𝐀𝐕𝐀𝐈𝐋𝐀𝐁𝐋𝐄",callback_data="pages")]
        )
    if lang != "homepage":
        req = query.from_user.id
        offset = 0
        btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"fe#homepage#{key}")])
    
    if not settings["button"]:
        cur_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search)
        try:
            await query.message.edit_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), disable_web_page_preview=True)
        except MessageNotModified:
            pass
    else:
        try:
            await query.edit_message_reply_markup(
                reply_markup=InlineKeyboardMarkup(btn)
            )
        except MessageNotModified:
            pass
    await query.answer()
    


#languages

@Client.on_callback_query(filters.regex(r"^languages#"))
async def languages_cb_handler(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    if len(parts) >= 4:
        from plugins.series import ser_lang_callback
        return await ser_lang_callback(client, query)
    key = parts[1] if len(parts) > 1 else ""
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    btn = []
    for i in range(0, len(LANGUAGES)-1, 2):
        btn.append([
            InlineKeyboardButton(
                text=LANGUAGES[i].title(),
                callback_data=f"fl#{LANGUAGES[i].lower()}#{key}"
            ),
            InlineKeyboardButton(
                text=LANGUAGES[i+1].title(),
                callback_data=f"fl#{LANGUAGES[i+1].lower()}#{key}"
            ),
        ])

    btn.insert(
        0,
        [
            InlineKeyboardButton(
                text="👇 𝖲𝖾𝗅𝖾𝖼𝗍 𝖸𝗈𝗎𝗋 𝖫𝖺𝗇𝗀𝗎𝖺𝗀𝖾𝗌 👇", callback_data="ident"
            )
        ],
    )
    req = query.from_user.id
    offset = 0
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ​↭", callback_data=f"fl#homepage#{key}")])

    try:
        await query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(btn)
        )
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^fl#"))
async def filter_languages_cb_handler(client: Client, query: CallbackQuery):
    _, lang, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    curr_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    baal = lang in search
    if baal:
        search = search.replace(lang, "")
    else:
        search = search
    req = query.from_user.id
    chat_id = query.message.chat.id
    message = query.message
    if lang != "homepage":
        search = f"{search} {lang}" 
    BUTTONS[key] = search

    files, offset, total_results = await get_search_results(chat_id, search, offset=0, filter=True)
    if not files:
        await query.answer("🚫 𝗡𝗼 𝗙𝗶𝗹𝗲 𝗪𝗲𝗿𝗲 𝗙𝗼𝘂𝗻𝗱 🚫", show_alert=1)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    pre = 'filep' if settings['file_secure'] else 'file'
    if settings["button"]:
        btn = [
            [
                InlineKeyboardButton(
                    text=get_series_filter_button_text(file['file_name'], file['file_size']), callback_data=f'{pre}#{file["file_id"]}'
                ),
            ]
            for file in files
        ]
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    else:
        btn = []
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])

    if offset != "":
        try:
            if settings['max_btn']:
                btn.append(
                    [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
                )
    
            else:
                btn.append(
                    [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/int(MAX_B_TN))}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
                )
        except KeyError:
            await save_group_settings(query.message.chat.id, 'max_btn', True)
            btn.append(
                [InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="𝐍𝐄𝐗𝐓 ➪",callback_data=f"next_{req}_{key}_{offset}")]
            )
    else:
        btn.append(
            [InlineKeyboardButton(text="𝐍𝐎 𝐌𝐎𝐑𝐄 𝐏𝐀𝐆𝐄𝐒 𝐀𝐕𝐀𝐈𝐋𝐀𝐁𝐋𝐄",callback_data="pages")]
        )
    if lang != "homepage":
        req = query.from_user.id
        offset = 0
        btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"fl#homepage#{key}")])
    
    if not settings["button"]:
        cur_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search)
        try:
            await query.message.edit_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), disable_web_page_preview=True)
        except MessageNotModified:
            pass
    else:
        try:
            await query.edit_message_reply_markup(
                reply_markup=InlineKeyboardMarkup(btn)
            )
        except MessageNotModified:
            pass
    await query.answer()
    
    
    
@Client.on_callback_query(filters.regex(r"^seasons#"))
async def seasons_cb_handler(client: Client, query: CallbackQuery):
    _, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    BUTTONS[key] = None
    try:
        search = search.replace(' ', '_')
    except:
        pass
    btn = []
    for i in range(0, len(SEASONS)-1, 2):
        btn.append([
            InlineKeyboardButton(
                text=SEASONS[i].title(),
                callback_data=f"fs#{SEASONS[i].lower()}#{key}"
            ),
            InlineKeyboardButton(
                text=SEASONS[i+1].title(),
                callback_data=f"fs#{SEASONS[i+1].lower()}#{key}"
            ),
        ])

    btn.insert(
        0,
        [
            InlineKeyboardButton(
                text="👇 𝖲𝖾𝗅𝖾𝖼𝗍 Season 👇", callback_data="ident"
            )
        ],
    )
    req = query.from_user.id
    offset = 0
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ​↭", callback_data=f"next_{req}_{key}_{offset}")])

    try:
        await query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(btn)
        )
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^fs#"))
async def filter_seasons_cb_handler(client: Client, query: CallbackQuery):
    _, seas, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    curr_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    sea = ""
    season_search = ["s01","s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "season 01","season 02","season 03","season 04","season 05","season 06","season 07","season 08","season 09","season 10", "season 1","season 2","season 3","season 4","season 5","season 6","season 7","season 8","season 9"]
    for x in range (len(season_search)):
        if season_search[x] in search:
            sea = season_search[x]
            break
    if sea:
        search = search.replace(sea, "")
    else:
        search = search
    
    req = query.from_user.id
    chat_id = query.message.chat.id
    message = query.message
    
    searchagn = search
    search1 = search
    search2 = search
    search = f"{search} {seas}"
    BUTTONS0[key] = search
    
    files, _, _ = await get_search_results(chat_id, search, max_results=10)
    files = [file for file in files if re.search(seas, file["file_name"], re.IGNORECASE)]
    
    seas1 = "s01" if seas == "season 1" else "s02" if seas == "season 2" else "s03" if seas == "season 3" else "s04" if seas == "season 4" else "s05" if seas == "season 5" else "s06" if seas == "season 6" else "s07" if seas == "season 7" else "s08" if seas == "season 8" else "s09" if seas == "season 9" else "s10" if seas == "season 10" else ""
    search1 = f"{search1} {seas1}"
    BUTTONS1[key] = search1
    files1, _, _ = await get_search_results(chat_id, search1, max_results=10)
    files1 = [file for file in files1 if re.search(seas1, file["file_name"], re.IGNORECASE)]
    
    if files1:
        files.extend(files1)
    
    seas2 = "season 01" if seas == "season 1" else "season 02" if seas == "season 2" else "season 03" if seas == "season 3" else "season 04" if seas == "season 4" else "season 05" if seas == "season 5" else "season 06" if seas == "season 6" else "season 07" if seas == "season 7" else "season 08" if seas == "season 8" else "season 09" if seas == "season 9" else "s010"
    search2 = f"{search2} {seas2}"
    BUTTONS2[key] = search2
    files2, _, _ = await get_search_results(chat_id, search2, max_results=10)
    files2 = [file for file in files2 if re.search(seas2, file["file_name"], re.IGNORECASE)]

    if files2:
        files.extend(files2)
        
    if not files:
        await query.answer("🚫 𝗡𝗼 𝗙𝗶𝗹𝗲 𝗪𝗲𝗿𝗲 𝗙𝗼𝘂𝗻𝗱 🚫", show_alert=1)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    pre = 'filep' if settings['file_secure'] else 'file'
    if settings["button"]:
        btn = [
            [
                InlineKeyboardButton(
                    text=get_series_filter_button_text(file['file_name'], file['file_size']), callback_data=f'{pre}#{file["file_id"]}'
                ),
            ]
            for file in files
        ]
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    else:
        btn = []
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    if lang != "homepage":
        req = query.from_user.id
        offset = 0
        btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"next_{req}_{key}_{offset}")])
    
    if not settings["button"]:
        cur_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        total_results = len(files)
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search)
        try:
            await query.message.edit_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), disable_web_page_preview=True)
        except MessageNotModified:
            pass
    else:
        try:
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(btn))
        except MessageNotModified:
            pass

@Client.on_callback_query(filters.regex(r"^qualities#"))
async def qualities_cb_handler(client: Client, query: CallbackQuery):
    _, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    btn = []
    for i in range(0, len(QUALITIES)-1, 2):
        btn.append([
            InlineKeyboardButton(
                text=QUALITIES[i].title(),
                callback_data=f"fq#{QUALITIES[i].lower()}#{key}"
            ),
            InlineKeyboardButton(
                text=QUALITIES[i+1].title(),
                callback_data=f"fq#{QUALITIES[i+1].lower()}#{key}"
            ),
        ])

    btn.insert(
        0,
        [
            InlineKeyboardButton(
                text="⇊ ꜱᴇʟᴇᴄᴛ ʏᴏᴜʀ ǫᴜᴀʟɪᴛʏ ⇊", callback_data="ident"
            )
        ],
    )
    req = query.from_user.id
    offset = 0
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"fq#homepage#{key}")])

    await query.edit_message_reply_markup(InlineKeyboardMarkup(btn))
    await query.answer()
    

@Client.on_callback_query(filters.regex(r"^fq#"))
async def filter_qualities_cb_handler(client: Client, query: CallbackQuery):
    _, qual, key = query.data.split("#")
    is_owner, err_msg = is_button_owner(query, key)
    if not is_owner:
        return await query.answer(err_msg, show_alert=True)
    search = FRESH.get(key)
    if not search:
        return await query.answer("Search Context Expired! Please search again.", show_alert=True)
    try:
        search = search.replace(' ', '_')
    except:
        pass
    baal = qual in search
    if baal:
        search = search.replace(qual, "")
    else:
        search = search
    req = query.from_user.id
    chat_id = query.message.chat.id
    message = query.message
    searchagain = search
    if qual != "homepage":
        search = f"{search} {qual}" 
    BUTTONS[key] = search

    files, offset, total_results = await get_search_results(chat_id, search, offset=0, filter=True)
    # files = [file for file in files if re.search(lang, file["file_name"], re.IGNORECASE)]
    if not files:
        await query.answer("🚫 𝗡𝗼 𝗙𝗶𝗹𝗲 𝗪𝗲𝗿𝗲 𝗙𝗼𝘂𝗻𝗱 🚫", show_alert=1)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    pre = 'filep' if settings['file_secure'] else 'file'
    if settings["button"]:
        btn = [
            [
                InlineKeyboardButton(
                    text=get_series_filter_button_text(file['file_name'], file['file_size']), callback_data=f'{pre}#{file["file_id"]}'
                ),
            ]
            for file in files
        ]
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])
    else:
        btn = []
        btn.insert(0, [
            InlineKeyboardButton("🔹 𝐒𝐞𝐧𝐝 𝐀𝐥𝐥 🔹", callback_data=f"sendfiles#{key}")
        ])

    if offset != "":
        try:
            if settings['max_btn']:
                btn.append(
                    [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⇛",callback_data=f"next_{req}_{key}_{offset}")]
                )
    
            else:
                btn.append(
                    [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/int(MAX_B_TN))}",callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⇛",callback_data=f"next_{req}_{key}_{offset}")]
                )
        except KeyError:
            await save_group_settings(query.message.chat.id, 'max_btn', True)
            btn.append(
                [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(text=f"1/{math.ceil(int(total_results)/10)}",callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⇛",callback_data=f"next_{req}_{key}_{offset}")]
            )
    else:
        btn.append(
            [InlineKeyboardButton(text="😶 ɴᴏ ᴍᴏʀᴇ ᴘᴀɢᴇꜱ ᴀᴠᴀɪʟᴀʙʟᴇ 😶",callback_data="pages")]
        )
    if qual != "homepage":
        req = query.from_user.id
        offset = 0
        btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=f"next_{req}_{key}_{offset}")])
    
    if not settings["button"]:
        cur_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        total_results = len(files)
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search)
        try:
            await query.message.edit_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), disable_web_page_preview=True)
        except MessageNotModified:
            pass
    else:
        try:
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(btn))
        except MessageNotModified:
            pass
                
@Client.on_callback_query()
async def cb_handler(client: Client, query: CallbackQuery):
    if is_gdbot_client(client):
        from info import ADMINS
        user_id = query.from_user.id if query.from_user else 0
        if user_id not in ADMINS and str(user_id) not in [str(a) for a in ADMINS]:
            return await query.answer()

    if query.data and query.data.startswith(("as_season#", "as_finish#", "sr#", "sw#", "edser#", "vser#", "edmov#", "delmov#", "anomov#", "emovie_", "emov#", "series_", "movie_", "smovie_", "send_fsall#", "am_", "slink_", "sfile_", "ser_", "sug_mov#", "sug_ser#", "norm_")):
        query.continue_propagation()
        return
    if query.data == "not_in_db_reason":
        alert_text = (
            "➸ മൂവി Database ൽ കാണില്ല.\n"
            "➸ സ്പെല്ലിംഗ് Google ൽ ചെക്ക് ചെയ്ത് അയക്കുക.\n"
            "➸ മൂവിൻ്റെ കൂടെ റിലീസ് year ചേർക്കുക (Lift 2021).\n"
            "➸ Theatre print കിട്ടില്ല 🙂 പോയി കാണുക."
        )
        return await query.answer(alert_text[:200], show_alert=True)
    if query.data == "english_only_reason":
        return await query.answer("⚠️ Send movie name in English.\nOther languages are not supported!", show_alert=True)
    if query.data == "close_data":
        await query.message.delete()
        return

    if query.data.startswith("user_help"):
        from plugins.multilingual_ui import get_help_card
        code = query.data.split("#")[1] if "#" in query.data else "eng"
        text, markup = get_help_card(code)
        try:
            await query.message.edit_text(text=text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
        await query.answer()
        return

    if query.data.startswith("user_about") or query.data == "about":
        from plugins.multilingual_ui import get_about_card
        code = query.data.split("#")[1] if "#" in query.data else "eng"
        bot_name = getattr(getattr(client, "me", None), "first_name", None) or getattr(temp, "B_NAME", "Filter Bot")
        text, markup = get_about_card(bot_name, code)
        try:
            await query.message.edit_text(text=text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
        await query.answer()
        return

    if query.data.startswith("user_dmca"):
        from plugins.multilingual_ui import get_dmca_card
        code = query.data.split("#")[1] if "#" in query.data else "eng"
        text, markup = get_dmca_card(code)
        try:
            await query.message.edit_text(text=text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
        await query.answer()
        return

    if query.data in ("user_home", "start"):
        from plugins.multilingual_ui import build_start_menu_keyboard
        reply_markup = build_start_menu_keyboard()
        b_name = getattr(getattr(client, "me", None), "first_name", None) or getattr(temp, "B_NAME", "Bot")
        u_name = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
        mention = query.from_user.mention if query.from_user else "User"
        try:
            await query.message.edit_text(
                text=script.START_TXT.format(mention, u_name, b_name),
                reply_markup=reply_markup,
                parse_mode=enums.ParseMode.HTML
            )
        except Exception:
            pass
        await query.answer()
        return

    if query.data == "noop_sending":
        return await query.answer("⏳ Files are currently being sent! Please wait...", show_alert=True)
    elif query.data == "get_trail":
        user_id = query.from_user.id
        free_trial_status = await db.get_free_trial_status(user_id)
        if not free_trial_status:            
            await db.give_free_trail(user_id)
            new_text = "**ʏᴏᴜ ᴄᴀɴ ᴜsᴇ ꜰʀᴇᴇ ᴛʀᴀɪʟ ꜰᴏʀ 5 ᴍɪɴᴜᴛᴇs ꜰʀᴏᴍ ɴᴏᴡ 😀\n\nआप अब से 5 मिनट के लिए निःशुल्क ट्रायल का उपयोग कर सकते हैं 😀**"        
            await query.message.edit_text(text=new_text)
            return
        else:
            new_text= "**🤣 you already used free now no more free trail. please buy subscription here are our 👉 /plans**"
            await query.message.edit_text(text=new_text)
            return
            
    elif query.data == "buy_premium":
        btn = [[            
            InlineKeyboardButton("✅sᴇɴᴅ ʏᴏᴜʀ ᴘᴀʏᴍᴇɴᴛ ʀᴇᴄᴇɪᴘᴛ ʜᴇʀᴇ ✅", url = OWNER_LINK)
        ]
            for admin in ADMINS
        ]
        btn.append(
            [InlineKeyboardButton("⚠️ᴄʟᴏsᴇ / ᴅᴇʟᴇᴛᴇ⚠️", callback_data="close_data")]
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.reply_photo(
            photo=PAYMENT_QR,
            caption=PAYMENT_TEXT,
            reply_markup=reply_markup
        )
        return 
    elif query.data == "gfiltersdeleteallconfirm":
        await del_allg(query.message, 'gfilters')
        await query.answer("Done !")
        return
    elif query.data == "gfiltersdeleteallcancel": 
        await query.message.reply_to_message.delete()
        await query.message.delete()
        await query.answer("Process Cancelled !")
        return
    elif query.data == "delallconfirm":
        userid = query.from_user.id
        chat_type = query.message.chat.type

        if chat_type == enums.ChatType.PRIVATE:
            grpid = await active_connection(str(userid))
            if grpid is not None:
                grp_id = grpid
                try:
                    chat = await client.get_chat(grpid)
                    title = chat.title
                except:
                    await query.message.edit_text("Mᴀᴋᴇ sᴜʀᴇ I'ᴍ ᴘʀᴇsᴇɴᴛ ɪɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ!!", quote=True)
                    return await query.answer(MSG_ALRT)
            else:
                await query.message.edit_text(
                    "I'ᴍ ɴᴏᴛ ᴄᴏɴɴᴇᴄᴛᴇᴅ ᴛᴏ ᴀɴʏ ɢʀᴏᴜᴘs!\nCʜᴇᴄᴋ /connections ᴏʀ ᴄᴏɴɴᴇᴄᴛ ᴛᴏ ᴀɴʏ ɢʀᴏᴜᴘs",
                    quote=True
                )
                return await query.answer(MSG_ALRT)

        elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            grp_id = query.message.chat.id
            title = query.message.chat.title

        else:
            return await query.answer(MSG_ALRT)

        st = await client.get_chat_member(grp_id, userid)
        if (st.status == enums.ChatMemberStatus.OWNER) or (str(userid) in ADMINS):
            await del_all(query.message, grp_id, title)
        else:
            await query.answer("Yᴏᴜ ɴᴇᴇᴅ ᴛᴏ ʙᴇ Gʀᴏᴜᴘ Oᴡɴᴇʀ ᴏʀ ᴀɴ Aᴜᴛʜ Usᴇʀ ᴛᴏ ᴅᴏ ᴛʜᴀᴛ!", show_alert=True)
    elif query.data == "delallcancel":
        userid = query.from_user.id
        chat_type = query.message.chat.type

        if chat_type == enums.ChatType.PRIVATE:
            await query.message.reply_to_message.delete()
            await query.message.delete()

        elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            grp_id = query.message.chat.id
            st = await client.get_chat_member(grp_id, userid)
            if (st.status == enums.ChatMemberStatus.OWNER) or (str(userid) in ADMINS):
                await query.message.delete()
                try:
                    await query.message.reply_to_message.delete()
                except:
                    pass
            else:
                await query.answer("Tʜᴀᴛ's ɴᴏᴛ ғᴏʀ ʏᴏᴜ!!", show_alert=True)
    elif "groupcb" in query.data:
        await query.answer()

        group_id = query.data.split(":")[1]

        act = query.data.split(":")[2]
        hr = await client.get_chat(int(group_id))
        title = hr.title
        user_id = query.from_user.id

        if act == "":
            stat = "CONNECT"
            cb = "connectcb"
        else:
            stat = "DISCONNECT"
            cb = "disconnect"

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"{stat}", callback_data=f"{cb}:{group_id}"),
             InlineKeyboardButton("DELETE", callback_data=f"deletecb:{group_id}")],
            [InlineKeyboardButton("BACK", callback_data="backcb")]
        ])

        await query.message.edit_text(
            f"Gʀᴏᴜᴘ Nᴀᴍᴇ : **{title}**\nGʀᴏᴜᴘ ID : `{group_id}`",
            reply_markup=keyboard,
            parse_mode=enums.ParseMode.MARKDOWN
        )
        return await query.answer(MSG_ALRT)
    elif "connectcb" in query.data:
        await query.answer()

        group_id = query.data.split(":")[1]

        hr = await client.get_chat(int(group_id))

        title = hr.title

        user_id = query.from_user.id

        mkact = await make_active(str(user_id), str(group_id))

        if mkact:
            await query.message.edit_text(
                f"Cᴏɴɴᴇᴄᴛᴇᴅ ᴛᴏ **{title}**",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        else:
            await query.message.edit_text('Sᴏᴍᴇ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ!!', parse_mode=enums.ParseMode.MARKDOWN)
        return await query.answer(MSG_ALRT)
    elif "disconnect" in query.data:
        await query.answer()

        group_id = query.data.split(":")[1]

        hr = await client.get_chat(int(group_id))

        title = hr.title
        user_id = query.from_user.id

        mkinact = await make_inactive(str(user_id))

        if mkinact:
            await query.message.edit_text(
                f"Dɪsᴄᴏɴɴᴇᴄᴛᴇᴅ ғʀᴏᴍ **{title}**",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        else:
            await query.message.edit_text(
                f"Sᴏᴍᴇ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ!!",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        return await query.answer(MSG_ALRT)
    elif "deletecb" in query.data:
        await query.answer()

        user_id = query.from_user.id
        group_id = query.data.split(":")[1]

        delcon = await delete_connection(str(user_id), str(group_id))

        if delcon:
            await query.message.edit_text(
                "Sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ᴄᴏɴɴᴇᴄᴛɪᴏɴ !"
            )
        else:
            await query.message.edit_text(
                f"Sᴏᴍᴇ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ!!",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        return await query.answer(MSG_ALRT)
    elif query.data == "backcb":
        await query.answer()

        userid = query.from_user.id

        groupids = await all_connections(str(userid))
        if groupids is None:
            await query.message.edit_text(
                "Tʜᴇʀᴇ ᴀʀᴇ ɴᴏ ᴀᴄᴛɪᴠᴇ ᴄᴏɴɴᴇᴄᴛɪᴏɴs!! Cᴏɴɴᴇᴄᴛ ᴛᴏ sᴏᴍᴇ ɢʀᴏᴜᴘs ғɪʀsᴛ.",
            )
            return await query.answer(MSG_ALRT)
        buttons = []
        for groupid in groupids:
            try:
                ttl = await client.get_chat(int(groupid))
                title = ttl.title
                active = await if_active(str(userid), str(groupid))
                act = " - ACTIVE" if active else ""
                buttons.append(
                    [
                        InlineKeyboardButton(
                            text=f"{title}{act}", callback_data=f"groupcb:{groupid}:{act}"
                        )
                    ]
                )
            except:
                pass
        if buttons:
            await query.message.edit_text(
                "Yᴏᴜʀ ᴄᴏɴɴᴇᴄᴛᴇᴅ ɢʀᴏᴜᴘ ᴅᴇᴛᴀɪʟs ;\n\n",
                reply_markup=InlineKeyboardMarkup(buttons)
            )
    elif "gfilteralert" in query.data:
        grp_id = query.message.chat.id
        i = query.data.split(":")[1]
        keyword = query.data.split(":")[2]
        reply_text, btn, alerts, fileid = await find_gfilter('gfilters', keyword)
        if alerts is not None:
            alerts = ast.literal_eval(alerts)
            alert = alerts[int(i)]
            alert = alert.replace("\\n", "\n").replace("\\t", "\t")
            await query.answer(alert, show_alert=True)
    
    elif "alertmessage" in query.data:
        grp_id = query.message.chat.id
        i = query.data.split(":")[1]
        keyword = query.data.split(":")[2]
        reply_text, btn, alerts, fileid = await find_filter(grp_id, keyword)
        if alerts is not None:
            alerts = ast.literal_eval(alerts)
            alert = alerts[int(i)]
            alert = alert.replace("\\n", "\n").replace("\\t", "\t")
            await query.answer(alert, show_alert=True)
            
    elif query.data.startswith("file"):
        clicked = query.from_user.id
        chat_id = query.message.chat.id if query.message else None
        msg_id = query.message.id if query.message else None
        is_private = (chat_id and chat_id > 0) or (query.message and query.message.chat and query.message.chat.type == enums.ChatType.PRIVATE)
        
        is_owner = False
        if is_private:
            is_owner = True
        else:
            key = f"{chat_id}-{msg_id}"
            is_owner, _ = is_button_owner(query, key)
            if not is_owner and query.message and query.message.reply_to_message and query.message.reply_to_message.from_user:
                is_owner = (clicked == query.message.reply_to_message.from_user.id)
                if is_owner:
                    BUTTON_OWNERS[key] = clicked

        import logging
        log = logging.getLogger(__name__)
        if is_owner:
            log.info(f"[PM MOVIE OWNERSHIP]\ncallback_user_id={clicked}\nrequest_key={query.data}\nchat_id={chat_id}\nmessage_id={msg_id}\nresult=ALLOWED")
        else:
            log.info(f"[PM MOVIE OWNERSHIP]\ncallback_user_id={clicked}\nrequest_key={query.data}\nchat_id={chat_id}\nmessage_id={msg_id}\nresult=DENIED")
            return await query.answer("this is not your button 😊", show_alert=True)

        ident, file_id = query.data.split("#")
        files_ = await get_file_details(file_id)
        if not files_:
            return await query.answer('Nᴏ sᴜᴄʜ ғɪʟᴇ ᴇxɪsᴛ.')
        files = files_
        title = files["file_name"]
        size = get_size(files["file_size"])
        f_caption = files["caption"]
        settings = await get_settings(query.message.chat.id)
        if CUSTOM_FILE_CAPTION:
            try:
                f_caption = CUSTOM_FILE_CAPTION.format(file_name='' if title is None else title,
                                                       file_size='' if size is None else size,
                                                       file_caption='' if f_caption is None else f_caption)
            except Exception as e:
                logger.exception(e)
            f_caption = f_caption
        if f_caption is None:
            f_caption = f"{files['file_name']}"

        try:
            if settings['is_shortlink'] and not await db.has_premium_access(query.from_user.id):
                cmd = f"short_{file_id}"
            else:
                cmd = f"{ident}_{file_id}"
                
            if is_owner:
                if query.message.chat.type == enums.ChatType.PRIVATE:
                    await query.answer()
                    from plugins.commands import start
                    class MockMsg:
                        def __init__(self, q, c):
                            self.message = q.message
                            self.chat = q.message.chat
                            self.from_user = q.from_user
                            self.text = f"/start {c}"
                            self.command = ["start", c]
                            self.id = q.message.id
                            self.date = q.message.date
                        def __getattr__(self, name):
                            return getattr(self.message, name)
                    return await start(client, MockMsg(query, cmd))
                else:
                    if not hasattr(temp, "GROUP_MOVIE_REQS"):
                        temp.GROUP_MOVIE_REQS = {}
                        
                    if AUTH_CHANNEL and not await is_subscribed(client, query):
                        import uuid
                        req_id = str(uuid.uuid4())[:8]
                        temp.GROUP_MOVIE_REQS[req_id] = {
                            "user": clicked,
                            "source": "group",
                            "cmd": cmd
                        }
                        log.info(f"[GROUP MOVIE] FILE CLICK\n[GROUP MOVIE] USER = {clicked}\n[GROUP MOVIE] REQUEST ID = {req_id}\n[GROUP MOVIE] FORCE SUB CHECK\n[GROUP MOVIE] FORCE SUB RESULT = FAIL")
                        b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
                        await query.answer(url=f"https://telegram.me/{b_uname}?start=fsub_{req_id}")
                        return
                    else:
                        log.info(f"[GROUP MOVIE] NEW FILE REQUEST\n[GROUP MOVIE] FRESH FORCE SUB CHECK\n[GROUP MOVIE] FORCE SUB RESULT = PASS")
                        if settings['is_shortlink'] and not await db.has_premium_access(query.from_user.id):
                            temp.SHORT[clicked] = query.message.chat.id
                        b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
                        await query.answer(url=f"https://telegram.me/{b_uname}?start={cmd}")
                        return
            else:
                await query.answer("this is not your button 😊", show_alert=True)
        except UserIsBlocked:
            await query.answer('Uɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ ᴍᴀʜɴ !', show_alert=True)
        except PeerIdInvalid:
            b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
            await query.answer(url=f"https://telegram.me/{b_uname}?start={cmd}")
        except Exception as e:
            b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
            await query.answer(url=f"https://telegram.me/{b_uname}?start={cmd}")
            
    elif query.data.startswith("sendfiles"):
        ident, key = query.data.split("#")
        is_owner, err_msg = is_button_owner(query, key)
        if not is_owner:
            return await query.answer(err_msg, show_alert=True)
        clicked = query.from_user.id
        settings = await get_settings(query.message.chat.id)
        pre = 'allfilesp' if settings['file_secure'] else 'allfiles'
        try:
            if settings['is_shortlink'] and not await db.has_premium_access(query.from_user.id):
                cmd = f"sendfiles1_{key}"
            else:
                cmd = f"{pre}_{key}"
                
            if query.message.chat.type == enums.ChatType.PRIVATE:
                await query.answer()
                from plugins.commands import start
                class MockMsg:
                    def __init__(self, q, c):
                        self.message = q.message
                        self.chat = q.message.chat
                        self.from_user = q.from_user
                        self.text = f"/start {c}"
                        self.command = ["start", c]
                        self.id = q.message.id
                        self.date = q.message.date
                    def __getattr__(self, name):
                        return getattr(self.message, name)
                return await start(client, MockMsg(query, cmd))
            else:
                import logging
                log = logging.getLogger(__name__)
                if not hasattr(temp, "GROUP_MOVIE_REQS"):
                    temp.GROUP_MOVIE_REQS = {}
                    
                if AUTH_CHANNEL and not await is_subscribed(client, query):
                    import uuid
                    req_id = str(uuid.uuid4())[:8]
                    temp.GROUP_MOVIE_REQS[req_id] = {
                        "user": clicked,
                        "source": "group",
                        "cmd": cmd
                    }
                    log.info(f"[GROUP MOVIE] FILE CLICK\n[GROUP MOVIE] USER = {clicked}\n[GROUP MOVIE] REQUEST ID = {req_id}\n[GROUP MOVIE] FORCE SUB CHECK\n[GROUP MOVIE] FORCE SUB RESULT = FAIL")
                    b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
                    await query.answer(url=f"https://telegram.me/{b_uname}?start=fsub_{req_id}")
                    return
                else:
                    log.info(f"[GROUP MOVIE] NEW FILE REQUEST\n[GROUP MOVIE] FRESH FORCE SUB CHECK\n[GROUP MOVIE] FORCE SUB RESULT = PASS")
                    b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
                    await query.answer(url=f"https://telegram.me/{b_uname}?start={cmd}")
                    return
                
        except UserIsBlocked:
            await query.answer('Uɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ ᴍᴀʜɴ !', show_alert=True)
        except PeerIdInvalid:
            b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
            await query.answer(url=f"https://telegram.me/{b_uname}?start={cmd}")
        except Exception as e:
            logger.exception(e)
            b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
            await query.answer(url=f"https://telegram.me/{b_uname}?start={cmd}")

    elif query.data.startswith("unmuteme"):
        ident, userid = query.data.split("#")
        user_id = query.from_user.id
        settings = await get_settings(int(query.message.chat.id))
        if userid == 0:
            await query.answer("You are anonymous admin !", show_alert=True)
            return
        try:
            btn = await pub_is_subscribed(client, query, settings['fsub'])
            if btn:
                await query.answer("Kindly Join Given Channel Then Click On Unmute Button", show_alert=True)
            else:
                await client.unban_chat_member(query.message.chat.id, user_id)
                await query.answer("Unmuted Successfully !", show_alert=True)
                try:
                    await query.message.delete()
                except:
                    return
        except:
            await query.answer("Not For Your My Dear", show_alert=True)
   
    elif query.data.startswith("del"):
        ident, file_id = query.data.split("#")
        files_ = await get_file_details(file_id)
        if not files_:
            return await query.answer('Nᴏ sᴜᴄʜ ғɪʟᴇ ᴇxɪsᴛ.')
        files = files_
        title = files['file_name']
        size = get_size(files['file_size'])
        f_caption = files['caption']
        settings = await get_settings(query.message.chat.id)
        if CUSTOM_FILE_CAPTION:
            try:
                f_caption = CUSTOM_FILE_CAPTION.format(file_name='' if title is None else title,
                                                       file_size='' if size is None else size,
                                                       file_caption='' if f_caption is None else f_caption)
            except Exception as e:
                logger.exception(e)
            f_caption = f_caption
        if f_caption is None:
            f_caption = f"{files['file_name']}"
        b_uname = getattr(getattr(client, "me", None), "username", None) or temp.U_NAME
        await query.answer(url=f"https://telegram.me/{b_uname}?start=file_{file_id}")
    
    elif query.data.startswith("checksub"):
        try:
            ident, kk, file_id = query.data.split("#", 2)
            import logging
            log = logging.getLogger(__name__)
            
            req_id = file_id
            log.info(f"[TRY AGAIN] clicked user_id={query.from_user.id}")
            log.info(f"[TRY AGAIN] requested_file_id={req_id}")
            
            if kk == "movie":
                if not hasattr(temp, "GROUP_MOVIE_REQS"):
                    temp.GROUP_MOVIE_REQS = {}
                req = temp.GROUP_MOVIE_REQS.get(req_id)
                if not req:
                    await query.answer("⚠️ Request expired.", show_alert=True)
                    return
                if query.from_user.id != req["user"]:
                    await query.answer("⚠️ This request is not for you.", show_alert=True)
                    return
                    
                if req.get("state") in ["SENDING", "COMPLETED"]:
                    await query.answer("⚠️ This request is already being processed.", show_alert=True)
                    return
                    
                first_check = not await is_subscribed(client, query) if AUTH_CHANNEL else False
                if AUTH_CHANNEL and first_check:
                    log.info(f"[TRY AGAIN] user_id={query.from_user.id} membership=NOT_JOINED")
                    log.info("[TRY AGAIN] alert_sent=NOT_JOINED")
                    await query.answer("⚠️ Please send a Join Request first.", show_alert=True)
                    return
                    
                log.info(f"[TRY AGAIN] user_id={query.from_user.id} membership=JOINED")
                req["state"] = "SENDING"
                cmd = req["cmd"]
                
                from plugins.commands import start
                class MockMsg:
                    def __init__(self, q, c):
                        self.message = q.message
                        self.chat = q.message.chat
                        self.from_user = q.from_user
                        self.text = f"/start {c}"
                        self.command = ["start", c]
                        self.id = q.message.id
                        self.date = q.message.date
                    def __getattr__(self, name):
                        return getattr(self.message, name)
                    async def reply(self, text, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_message(self.chat.id, text, *args, **kwargs)
                    async def reply_text(self, text, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_message(self.chat.id, text, *args, **kwargs)
                    async def reply_photo(self, photo, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_photo(self.chat.id, photo, *args, **kwargs)
                        
                await query.answer()
                
                try:
                    await query.message.delete()
                except Exception as e:
                    pass
                    
                res = await start(client, MockMsg(query, cmd))
                
                req["state"] = "COMPLETED"
                temp.GROUP_MOVIE_REQS.pop(req_id, None)
                return res
                
            elif kk == "all":
                log.info(f"[TRY AGAIN START]\nuser_id={query.from_user.id}\ncallback_data={query.data}\nrequest_key={req_id}")
                req = temp.GETALL.get(req_id)
                if not req:
                    from database.series_db import get_temp_request
                    req = await get_temp_request(req_id)
                if not req:
                    return await query.answer("⚠️ Request expired. Please search again.", show_alert=True)
                if isinstance(req, dict) and "user" in req:
                    if query.from_user.id != req["user"]:
                        return await query.answer("⚠️ This request is not for you.", show_alert=True)
                        
                if isinstance(req, dict) and (req.get("state") in ["SENDING", "COMPLETED"] or req.get("delivery_status") in ["sending", "completed"]):
                    return await query.answer("✅ Files already sent or being sent.", show_alert=True)
                    
                first_check = not await is_subscribed(client, query) if AUTH_CHANNEL else False
                if AUTH_CHANNEL and first_check:
                    log.info(f"[TRY AGAIN MEMBERSHIP]\nstatus=NOT_JOINED\nalert=SHOW_ALERT")
                    return await query.answer("⚠️ Please send a Join Request first.", show_alert=True)
                    
                log.info(f"[TRY AGAIN MEMBERSHIP]\nstatus=JOINED")
                await query.answer()
                
                try:
                    await query.message.delete()
                except Exception as e:
                    pass
                    
                if isinstance(req, dict):
                    req["state"] = "SENDING"
                    req["delivery_status"] = "sending"
                    
                from plugins.commands import start
                class MockMsg2:
                    def __init__(self, q, k, fid):
                        self.message = q.message
                        self.chat = q.message.chat
                        self.from_user = q.from_user
                        self.text = f"/start {k}_{fid}"
                        self.command = ["start", f"{k}_{fid}"]
                        self.id = q.message.id
                        self.date = q.message.date
                    def __getattr__(self, name):
                        return getattr(self.message, name)
                    async def reply(self, text, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_message(self.chat.id, text, *args, **kwargs)
                    async def reply_text(self, text, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_message(self.chat.id, text, *args, **kwargs)
                    async def reply_photo(self, photo, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_photo(self.chat.id, photo, *args, **kwargs)
                        
                res = await start(client, MockMsg2(query, kk, req_id))
                
                if isinstance(req, dict):
                    req["state"] = "COMPLETED"
                    req["delivery_status"] = "completed"
                    temp.GETALL.pop(req_id, None)
                return res
                
            elif kk == "series":
                req_key = file_id.split("#")[-1] if "#" in file_id else file_id
                log.info(f"[SERIES TRY AGAIN] clicked user_id={query.from_user.id} request_key={req_key}")
                
                # Check channel membership first
                if AUTH_CHANNEL and not await is_subscribed(client, query):
                    log.info(f"[SERIES TRY AGAIN]\nkey={req_key}\nuser_id={query.from_user.id}\nmembership=NOT_JOINED")
                    return await query.answer("⚠️ Please send a Join Request first.", show_alert=True)
                
                # Immediately delete Join Request message upon confirmed membership
                try:
                    if query.message:
                        await query.message.delete()
                        log.info(f"[SERIES TRY AGAIN] Deleted Join Request message for request_key={req_key}")
                except Exception as e:
                    log.warning(f"[SERIES TRY AGAIN] Failed to delete Join Request message: {e}")

                from database.series_db import get_temp_request
                req = temp.SERIES_STATE.get(req_key) or getattr(temp, "MOVIE_STATE", {}).get(req_key) or temp.GETALL.get(req_key) or await get_temp_request(req_key)
                if req and (req.get("type") == "movie" or req.get("request_type") == "movie"):
                    from plugins.commands import send_movie_files_to_user
                    req["delivery_status"] = "sending"
                    await send_movie_files_to_user(
                        client=client,
                        user_id=query.from_user.id,
                        files=req.get("files", []),
                        movie_title=req.get("movie_title", req.get("title")),
                        language=req.get("language"),
                        quality=req.get("quality")
                    )
                    req["delivery_status"] = "completed"
                    return
                else:
                    from plugins.series import deliver_series_request
                    await deliver_series_request(client, req_key, query.from_user.id, query=query)
                    return

            elif kk == "ephem":
                req_key = file_id.split("#")[-1] if "#" in file_id else file_id
                if AUTH_CHANNEL and not await is_subscribed(client, query):
                    return await query.answer("⚠️ Please send a Join Request / Join Channel first.", show_alert=True)

                from database.series_db import get_temp_request
                req = getattr(temp, "SERIES_STATE", {}).get(req_key) or getattr(temp, "MOVIE_STATE", {}).get(req_key) or getattr(temp, "GETALL", {}).get(req_key) or await get_temp_request(req_key)
                if not req:
                    return await query.answer("⚠️ Request expired. Please search again.", show_alert=True)

                owner_id = req.get("user") or req.get("user_id")
                if owner_id and int(owner_id) != int(query.from_user.id):
                    return await query.answer("⚠️ This request is not for you.", show_alert=True)

                from utils import extract_query_chat_msg, delete_ephemeral_group_message, deliver_super_files_ephemeral_in_group, is_delivery_in_progress, set_delivery_in_progress
                q_cid, q_mid = extract_query_chat_msg(query)
                target_cid = req.get("group_chat_id") or q_cid
                if q_cid and q_mid:
                    await delete_ephemeral_group_message(client, q_cid, q_mid, receiver_user_id=query.from_user.id)

                if is_delivery_in_progress(query.from_user.id):
                    return await query.answer("⏳ Please wait! Previous files are still sending...", show_alert=True)
                set_delivery_in_progress(query.from_user.id, True)
                await query.answer("📥 Sending files privately here...")
                try:
                    is_series_req = (req.get("type") == "series" or req.get("request_type") == "series")
                    await deliver_super_files_ephemeral_in_group(
                        client=client,
                        chat_id=target_cid,
                        user_id=query.from_user.id,
                        files=req.get("files", []),
                        filter_type="series" if is_series_req else "movie",
                        title=req.get("series_title") or req.get("movie_title") or req.get("title") or "",
                        language=req.get("language") or "",
                        quality=req.get("quality") or "",
                        season=req.get("season"),
                        callback_query_id=query.id
                    )
                finally:
                    set_delivery_in_progress(query.from_user.id, False)
                return

            elif kk == "main":
                if AUTH_CHANNEL and not await is_subscribed(client, query):
                    return await query.answer("⚠️ Please send a Join Request first.", show_alert=True)
                await query.answer("✅ Verification successful!", show_alert=True)
                try:
                    if query.message:
                        await query.message.delete()
                except Exception:
                    pass
                from plugins.commands import start
                class MockMsg3:
                    def __init__(self, q):
                        self.message = q.message
                        self.chat = q.message.chat
                        self.from_user = q.from_user
                        self.text = "/start"
                        self.command = ["start"]
                        self.id = q.message.id
                        self.date = q.message.date
                    def __getattr__(self, name):
                        return getattr(self.message, name)
                    async def reply(self, text, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_message(self.chat.id, text, *args, **kwargs)
                    async def reply_text(self, text, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_message(self.chat.id, text, *args, **kwargs)
                    async def reply_photo(self, photo, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_photo(self.chat.id, photo, *args, **kwargs)
                    async def reply_sticker(self, sticker, *args, **kwargs):
                        kwargs.pop("reply_to_message_id", None)
                        return await self.message._client.send_sticker(self.chat.id, sticker, *args, **kwargs)
                return await start(client, MockMsg3(query))
        except Exception as e:
            import logging
            logging.getLogger(__name__).exception("[FORCE SUB] ERROR: %s", e)
            try:
                await query.answer("⚠️ Verification failed. Please try again.", show_alert=True)
            except:
                pass
            return
    
    elif query.data == "pages":
        await query.answer()
    
    elif query.data.startswith("send_fsall"):
        temp_var, ident, key, offset = query.data.split("#")
        search = BUTTON0.get(key)
     #   if not search:
      #      await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name),show_alert=True)
      #      return
        files, n_offset, total = await get_search_results(query.message.chat.id, search, offset=int(offset), filter=True)
        await send_all(client, query.from_user.id, files, ident, query.message.chat.id, query.from_user.first_name, query)
        search = BUTTONS1.get(key)
        files, n_offset, total = await get_search_results(query.message.chat.id, search, offset=int(offset), filter=True)
        await send_all(client, query.from_user.id, files, ident, query.message.chat.id, query.from_user.first_name, query)
        search = BUTTONS2.get(key)
        files, n_offset, total = await get_search_results(query.message.chat.id, search, offset=int(offset), filter=True)
        await send_all(client, query.from_user.id, files, ident, query.message.chat.id, query.from_user.first_name, query)
        await query.answer(f"Hey {query.from_user.first_name}, All files on this page has been sent successfully to your PM !", show_alert=True)
        
    elif query.data.startswith("send_fall"):
        temp_var, ident, key, offset = query.data.split("#")
        search = FRESH.get(key)
     #   if not search:
       #     await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name),show_alert=True)
      #      return
        files, n_offset, total = await get_search_results(query.message.chat.id, search, offset=int(offset), filter=True)
        await send_all(client, query.from_user.id, files, ident, query.message.chat.id, query.from_user.first_name, query)
        await query.answer(f"Hey {query.from_user.first_name}, All files on this page has been sent successfully to your PM !", show_alert=True)
        
    elif query.data.startswith("killfilesdq"):
        ident, keyword = query.data.split("#")
        #await query.message.edit_text(f"<b>Fetching Files for your query {keyword} on DB... Please wait...</b>")
        files, total = await get_bad_files(keyword)
        await query.message.edit_text("<b>File deletion process will start in 5 seconds !</b>")
        await asyncio.sleep(5)
        deleted = 0
        async with lock:
            try:
                for file in files:
                    file_ids = file["file_id"]
                    file_name = file["file_name"]
                    result = col.delete_one({
                        'file_id': file_ids,
                    })
                    if not result.deleted_count:
                        result = sec_col.delete_one({
                            'file_id': file_ids,
                        })
                    if result.deleted_count:
                        logger.info(f'File Found for your query {keyword}! Successfully deleted {file_name} from database.')
                    deleted += 1
                    if deleted % 50 == 0:
                        await query.message.edit_text(f"<b>Process started for deleting files from DB. Successfully deleted {str(deleted)} files from DB for your query {keyword} !\n\nPlease wait...</b>")
            except Exception as e:
                logger.exception(e)
                await query.message.edit_text(f'Error: {e}')
            else:
                await query.message.edit_text(f"<b>Process Completed for file deletion !\n\nSuccessfully deleted {str(deleted)} files from database for your query {keyword}.</b>")
    
    elif query.data.startswith("opnsetgrp"):
        ident, grp_id = query.data.split("#")
        userid = query.from_user.id if query.from_user else None
        st = await client.get_chat_member(grp_id, userid)
        if (
                st.status != enums.ChatMemberStatus.ADMINISTRATOR
                and st.status != enums.ChatMemberStatus.OWNER
                and str(userid) not in ADMINS
        ):
            await query.answer("Yᴏᴜ Dᴏɴ'ᴛ Hᴀᴠᴇ Tʜᴇ Rɪɢʜᴛs Tᴏ Dᴏ Tʜɪs !", show_alert=True)
            return
        title = query.message.chat.title
        settings = await get_settings(grp_id)
        if settings is not None:
            buttons = [
                [
                    InlineKeyboardButton('Rᴇsᴜʟᴛ Pᴀɢᴇ',
                                         callback_data=f'setgs#button#{settings["button"]}#{str(grp_id)}'),
                    InlineKeyboardButton('Bᴜᴛᴛᴏɴ' if settings["button"] else 'Tᴇxᴛ',
                                         callback_data=f'setgs#button#{settings["button"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Pʀᴏᴛᴇᴄᴛ Cᴏɴᴛᴇɴᴛ',
                                         callback_data=f'setgs#file_secure#{settings["file_secure"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["file_secure"] else '✘ Oғғ',
                                         callback_data=f'setgs#file_secure#{settings["file_secure"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Iᴍᴅʙ', callback_data=f'setgs#imdb#{settings["imdb"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["imdb"] else '✘ Oғғ',
                                         callback_data=f'setgs#imdb#{settings["imdb"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Sᴘᴇʟʟ Cʜᴇᴄᴋ',
                                         callback_data=f'setgs#spell_check#{settings["spell_check"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["spell_check"] else '✘ Oғғ',
                                         callback_data=f'setgs#spell_check#{settings["spell_check"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Wᴇʟᴄᴏᴍᴇ Msɢ', callback_data=f'setgs#welcome#{settings["welcome"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["welcome"] else '✘ Oғғ',
                                         callback_data=f'setgs#welcome#{settings["welcome"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Aᴜᴛᴏ-Dᴇʟᴇᴛᴇ',
                                         callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{str(grp_id)}'),
                    InlineKeyboardButton('5 Hʀs' if settings["auto_delete"] else '✘ Oғғ',
                                         callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Aᴜᴛᴏ-Fɪʟᴛᴇʀ',
                                         callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["auto_ffilter"] else '✘ Oғғ',
                                         callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Mᴀx Bᴜᴛᴛᴏɴs',
                                         callback_data=f'setgs#max_btn#{settings["max_btn"]}#{str(grp_id)}'),
                    InlineKeyboardButton('10' if settings["max_btn"] else f'{MAX_B_TN}',
                                         callback_data=f'setgs#max_btn#{settings["max_btn"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('SʜᴏʀᴛLɪɴᴋ',
                                         callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["is_shortlink"] else '✘ Oғғ',
                                         callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{str(grp_id)}')
                ]
            ]
            reply_markup = InlineKeyboardMarkup(buttons)
            await query.message.edit_text(
                text=f"<b>Cʜᴀɴɢᴇ Yᴏᴜʀ Sᴇᴛᴛɪɴɢs Fᴏʀ {title} As Yᴏᴜʀ Wɪsʜ ⚙</b>",
                disable_web_page_preview=True,
                parse_mode=enums.ParseMode.HTML
            )
            await query.message.edit_reply_markup(reply_markup)
        
    elif query.data.startswith("opnsetpm"):
        ident, grp_id = query.data.split("#")
        userid = query.from_user.id if query.from_user else None
        st = await client.get_chat_member(grp_id, userid)
        if (
                st.status != enums.ChatMemberStatus.ADMINISTRATOR
                and st.status != enums.ChatMemberStatus.OWNER
                and str(userid) not in ADMINS
        ):
            await query.answer("Yᴏᴜ Dᴏɴ'ᴛ Hᴀᴠᴇ Tʜᴇ Rɪɢʜᴛs Tᴏ Dᴏ Tʜɪs !", show_alert=True)
            return
        title = query.message.chat.title
        settings = await get_settings(grp_id)
        btn2 = [[
                 InlineKeyboardButton("Cʜᴇᴄᴋ PM", url=f"telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}")
               ]]
        reply_markup = InlineKeyboardMarkup(btn2)
        await query.message.edit_text(f"<b>Yᴏᴜʀ sᴇᴛᴛɪɴɢs ᴍᴇɴᴜ ғᴏʀ {title} ʜᴀs ʙᴇᴇɴ sᴇɴᴛ ᴛᴏ ʏᴏᴜʀ PM</b>")
        await query.message.edit_reply_markup(reply_markup)
        if settings is not None:
            buttons = [
                [
                    InlineKeyboardButton('Rᴇsᴜʟᴛ Pᴀɢᴇ',
                                         callback_data=f'setgs#button#{settings["button"]}#{str(grp_id)}'),
                    InlineKeyboardButton('Bᴜᴛᴛᴏɴ' if settings["button"] else 'Tᴇxᴛ',
                                         callback_data=f'setgs#button#{settings["button"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Pʀᴏᴛᴇᴄᴛ Cᴏɴᴛᴇɴᴛ',
                                         callback_data=f'setgs#file_secure#{settings["file_secure"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["file_secure"] else '✘ Oғғ',
                                         callback_data=f'setgs#file_secure#{settings["file_secure"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Iᴍᴅʙ', callback_data=f'setgs#imdb#{settings["imdb"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["imdb"] else '✘ Oғғ',
                                         callback_data=f'setgs#imdb#{settings["imdb"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Sᴘᴇʟʟ Cʜᴇᴄᴋ',
                                         callback_data=f'setgs#spell_check#{settings["spell_check"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["spell_check"] else '✘ Oғғ',
                                         callback_data=f'setgs#spell_check#{settings["spell_check"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Wᴇʟᴄᴏᴍᴇ Msɢ', callback_data=f'setgs#welcome#{settings["welcome"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["welcome"] else '✘ Oғғ',
                                         callback_data=f'setgs#welcome#{settings["welcome"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Aᴜᴛᴏ-Dᴇʟᴇᴛᴇ',
                                         callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{str(grp_id)}'),
                    InlineKeyboardButton('5 Hʀs' if settings["auto_delete"] else '✘ Oғғ',
                                         callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Aᴜᴛᴏ-Fɪʟᴛᴇʀ',
                                         callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["auto_ffilter"] else '✘ Oғғ',
                                         callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Mᴀx Bᴜᴛᴛᴏɴs',
                                         callback_data=f'setgs#max_btn#{settings["max_btn"]}#{str(grp_id)}'),
                    InlineKeyboardButton('10' if settings["max_btn"] else f'{MAX_B_TN}',
                                         callback_data=f'setgs#max_btn#{settings["max_btn"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('SʜᴏʀᴛLɪɴᴋ',
                                         callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["is_shortlink"] else '✘ Oғғ',
                                         callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{str(grp_id)}')
                ]
            ]
            reply_markup = InlineKeyboardMarkup(buttons)
            await client.send_message(
                chat_id=userid,
                text=f"<b>Cʜᴀɴɢᴇ Yᴏᴜʀ Sᴇᴛᴛɪɴɢs Fᴏʀ {title} As Yᴏᴜʀ Wɪsʜ ⚙</b>",
                reply_markup=reply_markup,
                disable_web_page_preview=True,
                parse_mode=enums.ParseMode.HTML,
                reply_to_message_id=query.message.id
            )

    elif query.data.startswith("show_option"):
        ident, from_user = query.data.split("#")
        btn = [[
                InlineKeyboardButton("Uɴᴀᴠᴀɪʟᴀʙʟᴇ", callback_data=f"unavailable#{from_user}"),
                InlineKeyboardButton("Uᴘʟᴏᴀᴅᴇᴅ", callback_data=f"uploaded#{from_user}")
             ],[
                InlineKeyboardButton("Aʟʀᴇᴀᴅʏ Aᴠᴀɪʟᴀʙʟᴇ", callback_data=f"already_available#{from_user}")
              ]]
        btn2 = [[
                 InlineKeyboardButton("Vɪᴇᴡ Sᴛᴀᴛᴜs", url=f"{query.message.link}")
               ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Hᴇʀᴇ ᴀʀᴇ ᴛʜᴇ ᴏᴘᴛɪᴏɴs !")
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢʜᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)
        
    elif query.data.startswith("unavailable"):
        ident, from_user = query.data.split("#")
        btn = [[
                InlineKeyboardButton("⚠️ Uɴᴀᴠᴀɪʟᴀʙʟᴇ ⚠️", callback_data=f"unalert#{from_user}")
              ]]
        btn2 = [[
                 InlineKeyboardButton('Jᴏɪɴ Cʜᴀɴɴᴇʟ', url=link.invite_link),
                 InlineKeyboardButton("Vɪᴇᴡ Sᴛᴀᴛᴜs", url=f"{query.message.link}")
               ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            content = query.message.text
            await query.message.edit_text(f"<b><strike>{content}</strike></b>")
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Sᴇᴛ ᴛᴏ Uɴᴀᴠᴀɪʟᴀʙʟᴇ !")
            try:
                await client.send_message(chat_id=int(from_user), text=f"<b>Hᴇʏ {user.mention}, Sᴏʀʀʏ Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴜɴᴀᴠᴀɪʟᴀʙʟᴇ. Sᴏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs ᴄᴀɴ'ᴛ ᴜᴘʟᴏᴀᴅ ɪᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
            except UserIsBlocked:
                await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=f"<b>Hᴇʏ {user.mention}, Sᴏʀʀʏ Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴜɴᴀᴠᴀɪʟᴀʙʟᴇ. Sᴏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs ᴄᴀɴ'ᴛ ᴜᴘʟᴏᴀᴅ ɪᴛ.\n\nNᴏᴛᴇ: Tʜɪs ᴍᴇssᴀɢᴇ ɪs sᴇɴᴛ ᴛᴏ ᴛʜɪs ɢʀᴏᴜᴘ ʙᴇᴄᴀᴜsᴇ ʏᴏᴜ'ᴠᴇ ʙʟᴏᴄᴋᴇᴅ ᴛʜᴇ ʙᴏᴛ. Tᴏ sᴇɴᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ PM, Mᴜsᴛ ᴜɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢʜᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("uploaded"):
        ident, from_user = query.data.split("#")
        btn = [[
                InlineKeyboardButton("✅ Uᴘʟᴏᴀᴅᴇᴅ ✅", callback_data=f"upalert#{from_user}")
              ]]
        btn2 = [[
                 InlineKeyboardButton('Jᴏɪɴ Cʜᴀɴɴᴇʟ', url=link.invite_link),
                 InlineKeyboardButton("Vɪᴇᴡ Sᴛᴀᴛᴜs", url=f"{query.message.link}")
               ],[
                 InlineKeyboardButton("Rᴇᴏ̨ᴜᴇsᴛ Gʀᴏᴜᴘ Lɪɴᴋ", url="https://t.me/+KzbVzahVdqQ3MmM1")
               ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            content = query.message.text
            await query.message.edit_text(f"<b><strike>{content}</strike></b>")
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Sᴇᴛ ᴛᴏ Uᴘʟᴏᴀᴅᴇᴅ !")
            try:
                await client.send_message(chat_id=int(from_user), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ʜᴀs ʙᴇᴇɴ ᴜᴘʟᴏᴀᴅᴇᴅ ʙʏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
            except UserIsBlocked:
                await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ʜᴀs ʙᴇᴇɴ ᴜᴘʟᴏᴀᴅᴇᴅ ʙʏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.\n\nNᴏᴛᴇ: Tʜɪs ᴍᴇssᴀɢᴇ ɪs sᴇɴᴛ ᴛᴏ ᴛʜɪs ɢʀᴏᴜᴘ ʙᴇᴄᴀᴜsᴇ ʏᴏᴜ'ᴠᴇ ʙʟᴏᴄᴋᴇᴅ ᴛʜᴇ ʙᴏᴛ. Tᴏ sᴇɴᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ PM, Mᴜsᴛ ᴜɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("already_available"):
        ident, from_user = query.data.split("#")
        btn = [[
            InlineKeyboardButton("🟢 Aʟʀᴇᴀᴅʏ Aᴠᴀɪʟᴀʙʟᴇ 🟢", callback_data=f"alalert#{from_user}")
        ]]
        btn2 = [[
            InlineKeyboardButton('Jᴏɪɴ Cʜᴀɴɴᴇʟ', url=link.invite_link),
            InlineKeyboardButton("Vɪᴇᴡ Sᴛᴀᴛᴜs", url=f"{query.message.link}")
        ],[
            InlineKeyboardButton("Rᴇᴏ̨ᴜᴇsᴛ Gʀᴏᴜᴘ Lɪɴᴋ", url="https://t.me/vj_bots")
        ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            content = query.message.text
            await query.message.edit_text(f"<b><strike>{content}</strike></b>")
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Sᴇᴛ ᴛᴏ Aʟʀᴇᴀᴅʏ Aᴠᴀɪʟᴀʙʟᴇ !")
            try:
                await client.send_message(chat_id=int(from_user), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴀʟʀᴇᴀᴅʏ ᴀᴠᴀɪʟᴀʙʟᴇ ᴏɴ ᴏᴜʀ ʙᴏᴛ's ᴅᴀᴛᴀʙᴀsᴇ. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
            except UserIsBlocked:
                await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴀʟʀᴇᴀᴅʏ ᴀᴠᴀɪʟᴀʙʟᴇ ᴏɴ ᴏᴜʀ ʙᴏᴛ's ᴅᴀᴛᴀʙᴀsᴇ. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.\n\nNᴏᴛᴇ: Tʜɪs ᴍᴇssᴀɢᴇ ɪs sᴇɴᴛ ᴛᴏ ᴛʜɪs ɢʀᴏᴜᴘ ʙᴇᴄᴀᴜsᴇ ʏᴏᴜ'ᴠᴇ ʙʟᴏᴄᴋᴇᴅ ᴛʜᴇ ʙᴏᴛ. Tᴏ sᴇɴᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ PM, Mᴜsᴛ ᴜɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("alalert"):
        ident, from_user = query.data.split("#")
        if int(query.from_user.id) == int(from_user):
            user = await client.get_users(from_user)
            await query.answer(f"Hᴇʏ {user.first_name}, Yᴏᴜʀ Rᴇᴏ̨ᴜᴇsᴛ ɪs Aʟʀᴇᴀᴅʏ Aᴠᴀɪʟᴀʙʟᴇ !", show_alert=True)
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("upalert"):
        ident, from_user = query.data.split("#")
        if int(query.from_user.id) == int(from_user):
            user = await client.get_users(from_user)
            await query.answer(f"Hᴇʏ {user.first_name}, Yᴏᴜʀ Rᴇᴏ̨ᴜᴇsᴛ ɪs Uᴘʟᴏᴀᴅᴇᴅ !", show_alert=True)
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)
        
    elif query.data.startswith("unalert"):
        ident, from_user = query.data.split("#")
        if int(query.from_user.id) == int(from_user):
            user = await client.get_users(from_user)
            await query.answer(f"Hᴇʏ {user.first_name}, Yᴏᴜʀ Rᴇᴏ̨ᴜᴇsᴛ ɪs Uɴᴀᴠᴀɪʟᴀʙʟᴇ !", show_alert=True)
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("generate_stream_link"):
        _, file_id = query.data.split(":")
        try:
            log_msg = await client.send_cached_media(chat_id=LOG_CHANNEL, file_id=file_id)
            fileName = {quote_plus(get_name(log_msg))}
            stream = f"{URL}watch/{str(log_msg.id)}/{quote_plus(get_name(log_msg))}?hash={get_hash(log_msg)}"
            download = f"{URL}{str(log_msg.id)}/{quote_plus(get_name(log_msg))}?hash={get_hash(log_msg)}"
            button = [[
                InlineKeyboardButton("• ᴅᴏᴡɴʟᴏᴀᴅ •", url=download),
                InlineKeyboardButton('• ᴡᴀᴛᴄʜ •', url=stream)
            ],[
                InlineKeyboardButton("• ᴡᴀᴛᴄʜ ɪɴ ᴡᴇʙ ᴀᴘᴘ •", web_app=WebAppInfo(url=stream))
            ]]
            await query.message.edit_reply_markup(InlineKeyboardMarkup(button))
        except Exception as e:
            print(e)
            await query.answer(f"something went wrong\n\n{e}", show_alert=True)
            return
    
    elif query.data == "reqinfo":
        await query.answer(text=script.REQINFO, show_alert=True)

    elif query.data == "select":
        await query.answer(text=script.SELECT, show_alert=True)

    elif query.data == "sinfo":
        await query.answer(text=script.SINFO, show_alert=True)

    elif query.data == "start":
        if PREMIUM_AND_REFERAL_MODE == True:
            buttons = [[
                InlineKeyboardButton('ᴊᴏɪɴ ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ', url=CHNL_LNK)
            ]]
        else:
            buttons = [[
                InlineKeyboardButton('ᴊᴏɪɴ ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ', url=CHNL_LNK)
            ]]
        if CLONE_MODE == True:
            buttons.append([InlineKeyboardButton('ᴄʀᴇᴀᴛᴇ ᴏᴡɴ ᴄʟᴏɴᴇ ʙᴏᴛ', callback_data='clone')])
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.START_TXT.format(query.from_user.mention, temp.U_NAME, temp.B_NAME),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
        await query.answer(MSG_ALRT)

    elif query.data == "clone":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='start')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.CLONE_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
        
    elif query.data == "filters":
        buttons = [[
            InlineKeyboardButton('Mᴀɴᴜᴀʟ FIʟᴛᴇʀ', callback_data='manuelfilter'),
            InlineKeyboardButton('Aᴜᴛᴏ FIʟᴛᴇʀ', callback_data='autofilter')
        ],[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help'),
            InlineKeyboardButton('Gʟᴏʙᴀʟ Fɪʟᴛᴇʀs', callback_data='global_filters')
        ]]
        
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.ALL_FILTERS.format(query.from_user.mention),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "global_filters":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='filters')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.GFILTER_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    
    elif query.data == "help":
        buttons = [[
             InlineKeyboardButton('⚙️ ᴀᴅᴍɪɴ ᴏɴʟʏ 🔧', callback_data='admin'),
         ], [ 
             InlineKeyboardButton('ʀᴇɴᴀᴍᴇ', callback_data='r_txt'),   
             InlineKeyboardButton('sᴛʀᴇᴀᴍ/ᴅᴏᴡɴʟᴏᴀᴅ', callback_data='s_txt') 
         ], [ 
             InlineKeyboardButton('ꜰɪʟᴇ ꜱᴛᴏʀᴇ', callback_data='store_file'),   
             InlineKeyboardButton('ᴛᴇʟᴇɢʀᴀᴘʜ', callback_data='tele') 
         ], [ 
             InlineKeyboardButton('ᴄᴏɴɴᴇᴄᴛɪᴏɴꜱ', callback_data='coct'), 
             InlineKeyboardButton('ꜰɪʟᴛᴇʀꜱ', callback_data='filters')
         ], [
             InlineKeyboardButton('ʏᴛ-ᴅʟ', callback_data='ytdl'), 
             InlineKeyboardButton('ꜱʜᴀʀᴇ ᴛᴇxᴛ', callback_data='share')
         ], [
             InlineKeyboardButton('ꜱᴏɴɢ', callback_data='song'),
             InlineKeyboardButton('ᴇᴀʀɴ ᴍᴏɴᴇʏ', callback_data='shortlink_info')
         ], [
             InlineKeyboardButton('ꜱᴛɪᴄᴋᴇʀ-ɪᴅ', callback_data='sticker'),
             InlineKeyboardButton('ᴊ-ꜱᴏɴ', callback_data='json')
         ], [             
             InlineKeyboardButton('🏠 𝙷𝙾𝙼𝙴 🏠', callback_data='start')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.HELP_TXT.format(query.from_user.mention),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "about":
        buttons = [[
            InlineKeyboardButton('Sᴜᴘᴘᴏʀᴛ Gʀᴏᴜᴘ', url=GRP_LNK),
            InlineKeyboardButton('Sᴏᴜʀᴄᴇ Cᴏᴅᴇ', url="https://github.com/VJBots/VJ-FILTER-BOT")
        ],[
            InlineKeyboardButton('Hᴏᴍᴇ', callback_data='start'),
            InlineKeyboardButton('Cʟᴏsᴇ', callback_data='close_data')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.ABOUT_TXT.format(temp.U_NAME, temp.B_NAME, OWNER_LNK),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "subscription":
        buttons = [[
            InlineKeyboardButton('⇚Back', callback_data='start')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.SUBSCRIPTION_TXT.format(REFERAL_PREMEIUM_TIME, temp.U_NAME, query.from_user.id, REFERAL_COUNT),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "manuelfilter":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='filters'),
            InlineKeyboardButton('Bᴜᴛᴛᴏɴs', callback_data='button')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.MANUELFILTER_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "button":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='manuelfilter')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.BUTTON_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "autofilter":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='filters')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.AUTOFILTER_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "coct":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.CONNECTION_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "admin":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help'),
            InlineKeyboardButton('ᴇxᴛʀᴀ', callback_data='extra')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.ADMIN_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    
    elif query.data == "store_file":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.FILE_STORE_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "r_txt":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.RENAME_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "s_txt":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.STREAM_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    
    elif query.data == "extra":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='admin')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.EXTRAMOD_TXT.format(OWNER_LNK, CHNL_LNK),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "stats":
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help'),
            InlineKeyboardButton('⟲ Rᴇғʀᴇsʜ', callback_data='rfrsh')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        total_users = await db.total_users_count()
        totl_chats = await db.total_chat_count()
        filesp = col.count_documents({})
        totalsec = sec_col.count_documents({})
        stats = vjdb.command('dbStats')
        used_dbSize = (stats['dataSize']/(1024*1024))+(stats['indexSize']/(1024*1024))
        free_dbSize = 512-used_dbSize
        stats2 = sec_db.command('dbStats')
        used_dbSize2 = (stats2['dataSize']/(1024*1024))+(stats2['indexSize']/(1024*1024))
        free_dbSize2 = 512-used_dbSize2
        stats3 = mydb.command('dbStats')
        used_dbSize3 = (stats3['dataSize']/(1024*1024))+(stats3['indexSize']/(1024*1024))
        free_dbSize3 = 512-used_dbSize3
        await query.message.edit_text(
            text=script.STATUS_TXT.format((int(filesp)+int(totalsec)), total_users, totl_chats, filesp, round(used_dbSize, 2), round(free_dbSize, 2), totalsec, round(used_dbSize2, 2), round(free_dbSize2, 2), round(used_dbSize3, 2), round(free_dbSize3, 2)),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "rfrsh":
        await query.answer("Fetching MongoDb DataBase")
        buttons = [[
            InlineKeyboardButton('⟸ Bᴀᴄᴋ', callback_data='help'),
            InlineKeyboardButton('⟲ Rᴇғʀᴇsʜ', callback_data='rfrsh')
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        total_users = await db.total_users_count()
        totl_chats = await db.total_chat_count()
        filesp = col.count_documents({})
        totalsec = sec_col.count_documents({})
        stats = vjdb.command('dbStats')
        used_dbSize = (stats['dataSize']/(1024*1024))+(stats['indexSize']/(1024*1024))
        free_dbSize = 512-used_dbSize
        stats2 = sec_db.command('dbStats')
        used_dbSize2 = (stats2['dataSize']/(1024*1024))+(stats2['indexSize']/(1024*1024))
        free_dbSize2 = 512-used_dbSize2
        stats3 = mydb.command('dbStats')
        used_dbSize3 = (stats3['dataSize']/(1024*1024))+(stats3['indexSize']/(1024*1024))
        free_dbSize3 = 512-used_dbSize3
        await query.message.edit_text(
            text=script.STATUS_TXT.format((int(filesp)+int(totalsec)), total_users, totl_chats, filesp, round(used_dbSize, 2), round(free_dbSize, 2), totalsec, round(used_dbSize2, 2), round(free_dbSize2, 2), round(used_dbSize3, 2), round(free_dbSize3, 2)),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "shortlink_info":
        btn = [[
            InlineKeyboardButton("👇Select Your Language 👇", callback_data="laninfo")
        ],[
            InlineKeyboardButton("Tamil", callback_data="tamil_info"),
            InlineKeyboardButton("English", callback_data="english_info"),
            InlineKeyboardButton("Hindi", callback_data="hindi_info")
        ],[
            InlineKeyboardButton("Malayalam", callback_data="malayalam_info"),
            InlineKeyboardButton("Urdu", callback_data="urdu_info"),
            InlineKeyboardButton("Bangla", callback_data="bangladesh_info")
        ],[
            InlineKeyboardButton("Telugu", callback_data="telugu_info"),
            InlineKeyboardButton("Kannada", callback_data="kannada_info"),
            InlineKeyboardButton("Gujarati", callback_data="gujarati_info")
        ],[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.SHORTLINK_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "tele":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="help"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVJ01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.TELE_TXT),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "ytdl":
        buttons = [[
            InlineKeyboardButton('⇍ ʙᴀᴄᴋ ⇏', callback_data='help')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text="● ◌ ◌"
        )
        await query.message.edit_text(
            text="● ● ◌"
        )
        await query.message.edit_text(
            text="● ● ●"
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.YTDL_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "share":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="help"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.SHARE_TXT),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "song":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="help"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.SONG_TXT),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "json":
        buttons = [[
            InlineKeyboardButton('⇍ ʙᴀᴄᴋ ⇏', callback_data='help')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text="● ◌ ◌"
        )
        await query.message.edit_text(
            text="● ● ◌"
        )
        await query.message.edit_text(
            text="● ● ●"
        )
        reply_markup = InlineKeyboardMarkup(buttons)
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        await query.message.edit_text(
            text=script.JSON_TXT,
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "sticker":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="help"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.STICKER_TXT),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "tamil_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.TAMIL_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "english_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.ENGLISH_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "hindi_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.HINDI_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "telugu_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.TELUGU_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "malayalam_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.MALAYALAM_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "urdu_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.URDU_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "bangladesh_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.BANGLADESH_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data == "kannada_info":
        btn = [[
            InlineKeyboardButton("⟸ Bᴀᴄᴋ", callback_data="start"),
            InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ", url="telegram.me/KingVj01")
        ]]
        await client.edit_message_media(
            query.message.chat.id, 
            query.message.id, 
            InputMediaPhoto(random.choice(PICS))
        )
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=(script.KANNADA_INFO),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
    elif query.data.startswith("setgs"):
        ident, set_type, status, grp_id = query.data.split("#")
        grpid = await active_connection(str(query.from_user.id))

        if str(grp_id) != str(grpid):
            await query.message.edit("Yᴏᴜʀ Aᴄᴛɪᴠᴇ Cᴏɴɴᴇᴄᴛɪᴏɴ Hᴀs Bᴇᴇɴ Cʜᴀɴɢᴇᴅ. Gᴏ Tᴏ /connections ᴀɴᴅ ᴄʜᴀɴɢᴇ ʏᴏᴜʀ ᴀᴄᴛɪᴠᴇ ᴄᴏɴɴᴇᴄᴛɪᴏɴ.")
            return await query.answer(MSG_ALRT)

        if status == "True":
            await save_group_settings(grpid, set_type, False)
        else:
            settings = await get_settings(grpid)
            if set_type == "is_shortlink" and not settings['shortlink']:
                return await query.answer(text = "First Add Your Shortlink Url And Api By /shortlink Command, Then Turn Me On.", show_alert = True)
            await save_group_settings(grpid, set_type, True)

        settings = await get_settings(grpid)

        if settings is not None:
            buttons = [
                [
                    InlineKeyboardButton('Rᴇsᴜʟᴛ Pᴀɢᴇ',
                                         callback_data=f'setgs#button#{settings["button"]}#{str(grp_id)}'),
                    InlineKeyboardButton('Bᴜᴛᴛᴏɴ' if settings["button"] else 'Tᴇxᴛ',
                                         callback_data=f'setgs#button#{settings["button"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Pʀᴏᴛᴇᴄᴛ Cᴏɴᴛᴇɴᴛ',
                                         callback_data=f'setgs#file_secure#{settings["file_secure"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["file_secure"] else '✘ Oғғ',
                                         callback_data=f'setgs#file_secure#{settings["file_secure"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Iᴍᴅʙ', callback_data=f'setgs#imdb#{settings["imdb"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["imdb"] else '✘ Oғғ',
                                         callback_data=f'setgs#imdb#{settings["imdb"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Sᴘᴇʟʟ Cʜᴇᴄᴋ',
                                         callback_data=f'setgs#spell_check#{settings["spell_check"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["spell_check"] else '✘ Oғғ',
                                         callback_data=f'setgs#spell_check#{settings["spell_check"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Wᴇʟᴄᴏᴍᴇ Msɢ', callback_data=f'setgs#welcome#{settings["welcome"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["welcome"] else '✘ Oғғ',
                                         callback_data=f'setgs#welcome#{settings["welcome"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Aᴜᴛᴏ-Dᴇʟᴇᴛᴇ',
                                         callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{str(grp_id)}'),
                    InlineKeyboardButton('5 Hʀs' if settings["auto_delete"] else '✘ Oғғ',
                                         callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Aᴜᴛᴏ-Fɪʟᴛᴇʀ',
                                         callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["auto_ffilter"] else '✘ Oғғ',
                                         callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('Mᴀx Bᴜᴛᴛᴏɴs',
                                         callback_data=f'setgs#max_btn#{settings["max_btn"]}#{str(grp_id)}'),
                    InlineKeyboardButton('10' if settings["max_btn"] else f'{MAX_B_TN}',
                                         callback_data=f'setgs#max_btn#{settings["max_btn"]}#{str(grp_id)}')
                ],
                [
                    InlineKeyboardButton('SʜᴏʀᴛLɪɴᴋ',
                                         callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{str(grp_id)}'),
                    InlineKeyboardButton('✔ Oɴ' if settings["is_shortlink"] else '✘ Oғғ',
                                         callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{str(grp_id)}')
                ]
            ]
            reply_markup = InlineKeyboardMarkup(buttons)
            await query.message.edit_reply_markup(reply_markup)
    await query.answer(MSG_ALRT)

async def _send_not_found_or_release_reply(client: Client, message: Message, search: str):
    """
    When a requested movie/series is not found in DB, check DuckDuckGo for release/OTT
    status & dates before falling back to the standard 'not found' message.
    """
    uid = message.from_user.id if (message and message.from_user) else 0
    u_name = html.escape(message.from_user.first_name if (message and message.from_user) else "User")
    user_mention = f"<a href='tg://user?id={uid}'>{u_name}</a>" if uid else u_name
    is_group = bool(message and message.chat and message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP])

    rel_info = None
    try:
        from utils import lookup_movie_release_info
        rel_info = await asyncio.wait_for(lookup_movie_release_info(search), timeout=7.5)
    except Exception as ex:
        logger.warning(f"[RELEASE LOOKUP SKIPPED] query={search} err={ex}")

    logger.info(
        f"[NOT_FOUND_REPLY] chat={getattr(getattr(message, 'chat', None), 'id', 0)} "
        f"uid={uid} query={search!r} rel_status={rel_info.get('status') if rel_info else None}"
    )

    if rel_info and rel_info.get("status"):
        st = rel_info["status"]
        title_esc = html.escape(str(rel_info.get("title") or search))
        t_date = html.escape(str(rel_info.get("theatrical_date") or ""))
        o_date = html.escape(str(rel_info.get("ott_date") or ""))
        o_plat = html.escape(str(rel_info.get("ott_platform") or ""))

        if st == "not_released":
            lines = [
                f"Hey {user_mention}, ⏳ <b>{title_esc} — Not Yet Released!</b>\n",
                "🎬 <b>Status:</b> ഈ സിനിമ ഇതുവരെ തിയേറ്ററുകളിൽ റിലീസ് ചെയ്തിട്ടില്ല <i>(Not yet released)</i>.",
            ]
            if t_date:
                lines.append(f"📅 <b>Expected Release Date:</b> <code>{t_date}</code>")
            if o_plat or o_date:
                ott_bits = " • ".join(x for x in [o_plat, o_date] if x)
                lines.append(f"📺 <b>OTT Info:</b> <code>{ott_bits}</code>")
            else:
                lines.append("📺 <b>OTT Status:</b> തിയേറ്റർ റിലീസിന് ശേഷമേ OTT-ൽ ലഭ്യമാകൂ.")
            lines.append("\n<i>📌 റിലീസ് ആയതിന് ശേഷം വീണ്ടും സെർച്ച് ചെയ്യുക!</i>")
            msg_text = "\n".join(lines)
        elif st == "ott_upcoming":
            lines = [f"Hey {user_mention}, ⏳ <b>{title_esc} — OTT Release Awaited</b>\n"]
            if t_date:
                lines.append(f"🎬 <b>Theatre Release:</b> <code>{t_date}</code>")
            if o_date and o_plat:
                lines.append(f"📺 <b>OTT Release Date:</b> <code>{o_date}</code> ({o_plat})")
            elif o_date:
                lines.append(f"📺 <b>OTT Release Date:</b> <code>{o_date}</code>")
            elif o_plat:
                lines.append(f"📺 <b>OTT Platform:</b> <code>{o_plat}</code> <i>(റിലീസ് തീയതി ഉടൻ പ്രതീക്ഷിക്കുന്നു)</i>")
            else:
                lines.append("📺 <b>OTT Status:</b> OTT റിലീസ് തീയതി ഇതുവരെ പ്രഖ്യാപിച്ചിട്ടില്ല <i>(Not yet released on OTT)</i>.")
            lines.append("\n<i>⏳ OTT / HD പ്രിന്റ് ലഭ്യമാകുമ്പോൾ ഉടൻ ബോട്ട് അപ്‌ലോഡ് ചെയ്യുന്നതാണ്!</i>")
            msg_text = "\n".join(lines)
        elif st == "theatrical_only":
            lines = [
                f"Hey {user_mention}, 🎬 <b>{title_esc} — Theatre Release Only</b>\n",
                f"🎭 <b>Theatre Release:</b> <code>{t_date}</code>",
                "📺 <b>OTT Status:</b> OTT റിലീസ് ഇതുവരെ ആയിട്ടില്ല <i>(Not yet released on OTT)</i>.",
                "\n<i>⏳ OTT / HD പ്രിന്റ് ലഭ്യമാകുമ്പോൾ ഉടൻ ബോട്ട് അപ്‌ലോഡ് ചെയ്യുന്നതാണ്!</i>"
            ]
            msg_text = "\n".join(lines)
        else:  # ott_released
            lines = [f"Hey {user_mention}, 📺 <b>{title_esc} — Not Found in Database</b>\n"]
            if t_date:
                lines.append(f"🎬 <b>Theatre Release:</b> <code>{t_date}</code>")
            if o_plat or o_date:
                ott_bits = " • ".join(x for x in [o_plat, o_date] if x)
                lines.append(f"📺 <b>OTT Release:</b> <code>{ott_bits}</code>")
            lines.append("\n<i>⏳ ഈ സിനിമ ഉടൻ ഡാറ്റാബേസിൽ അപ്‌ലോഡ് ചെയ്യുന്നതാണ്, അല്ലെങ്കിൽ പേരിന്റെ സ്പെല്ലിംഗ് ശരിയാണോ എന്ന് പരിശോധിക്കുക!</i>")
            msg_text = "\n".join(lines)
    else:
        if is_group:
            msg_text = (
                f"<b>Hᴇʏ {user_mention}, sᴏʀʀʏ ɴᴏ ꜰɪʟᴇs ᴡᴇʀᴇ ꜰᴏᴜɴᴅ ꜰᴏʀ ʏᴏᴜʀ ʀᴇǫᴜᴇꜱᴛ '{html.escape(search)}'😕\n\n"
                f"ᴄʜᴇᴄᴋ ʏᴏᴜʀ sᴘᴇʟʟɪɴɢ ɪɴ ɢᴏᴏɢʟᴇ ᴀɴᴅ ᴛʀʏ ᴀɢᴀɪɴ 😃\n\n"
                f"<i>🕐 This message will be deleted in 3 minutes.</i></b>"
            )
        else:
            msg_text = f"<b>Hᴇʏ {user_mention}, no files found in database for '<i>{html.escape(search)}</i>'</b>"

    if is_group:
        if rel_info and "deleted in 3 minutes" not in msg_text:
            msg_text += "\n\n<i>🕐 This message will be deleted in 3 minutes.</i>"
        try:
            from utils import should_use_group_ephemeral, send_ephemeral_group_message, schedule_ephemeral_message_delete
            if await should_use_group_ephemeral(message.chat.id, uid):
                ep_msg = await send_ephemeral_group_message(
                    client=client,
                    chat_id=message.chat.id,
                    receiver_user_id=uid,
                    text=msg_text,
                    reply_to_message_id=message.id
                )
                if ep_msg and getattr(ep_msg, "id", None):
                    schedule_ephemeral_message_delete(client, message.chat.id, ep_msg.id, uid, delay=180)
                    return
        except Exception as ep_ex:
            logger.warning(f"[NOT_FOUND_REPLY EPHEMERAL FALLBACK] chat={message.chat.id} err={ep_ex}")

        sent_msg = None
        try:
            sent_msg = await message.reply_text(msg_text, parse_mode=enums.ParseMode.HTML, reply_to_message_id=message.id)
        except Exception as rep_ex:
            logger.warning(f"[NOT_FOUND_REPLY TEXT ERR] chat={message.chat.id} err={rep_ex}")
            try:
                sent_msg = await client.send_message(message.chat.id, msg_text, parse_mode=enums.ParseMode.HTML)
            except Exception as send_ex:
                logger.error(f"[NOT_FOUND_REPLY SEND FALLBACK ERR] chat={message.chat.id} err={send_ex}")
        if sent_msg:
            schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=180)
            schedule_filter_message_delete(client, message.chat.id, message.id, delay=180)
    else:
        try:
            await message.reply_text(msg_text, parse_mode=enums.ParseMode.HTML, reply_to_message_id=message.id)
        except Exception:
            await client.send_message(message.chat.id, msg_text, parse_mode=enums.ParseMode.HTML)


async def _normal_search_with_fallbacks(chat_id, raw_text: str, cleaned_search: str):
    """
    Search Normal DB across file_name & caption with progressive fallbacks:
    1) cleaned query
    2) technical-suffix-stripped movie/series title (e.g. "Marco 1080p mkv" -> "Marco")
    3) raw keyword tokens (preserving words like file, new, link, dubbed, URL parts)
    4) exact raw string (for exact URLs/substrings in caption or file_name)
    """
    eff_q = cleaned_search
    files, offset, total_results = await get_search_results(chat_id, eff_q.lower(), max_results=100, offset=0, filter=True)
    if files:
        return files, offset, total_results, eff_q

    from utils import strip_search_technical_suffixes
    base_q = strip_search_technical_suffixes(eff_q)
    if base_q and base_q.lower() != eff_q.lower() and len(base_q) >= 2:
        files, offset, total_results = await get_search_results(chat_id, base_q.lower(), max_results=100, offset=0, filter=True)
        if files:
            return files, offset, total_results, base_q

    raw_s = str(raw_text or "").strip()
    raw_kw = re.sub(r"[\s\.\_\-\:\+\/\\\[\]\(\)\{\}\#\@\*\?\=]+", " ", EMOJI_PATTERN.sub(" ", raw_s)).strip()
    if raw_kw and raw_kw.lower() != eff_q.lower():
        files, offset, total_results = await get_search_results(chat_id, raw_kw.lower(), max_results=100, offset=0, filter=True)
        if files:
            return files, offset, total_results, raw_kw

    if raw_s and raw_s.lower() not in (eff_q.lower(), raw_kw.lower()):
        files, offset, total_results = await get_search_results(chat_id, raw_s.lower(), max_results=100, offset=0, filter=True)
        if files:
            return files, offset, total_results, raw_s

    return [], offset, total_results, eff_q


async def auto_filter(client, name, msg, reply_msg=None, ai_search=True, spoll=False):
    if is_gdbot_client(client):
        logger.info(f"[AUTO_FILTER SKIP] Client is GDBOT (admin backend). Skipping search for '{name}'.")
        return

    curr_time = datetime.now(pytz.timezone('Asia/Kolkata')).time()
    if not spoll:
        message = msg
        if message.text.startswith("/"): return  # ignore commands
        if re.match(r"^[/,!]", message.text.strip()):
            return
        if len(message.text) < 100:
            user_id = message.from_user.id if (hasattr(message, "from_user") and message.from_user) else (message.sender_chat.id if getattr(message, "sender_chat", None) else 0)
            from info import ADMINS
            is_admin = user_id in ADMINS
            is_owner = (user_id == ADMINS[0]) if (ADMINS and len(ADMINS) > 0) else False
            chat_type = str(message.chat.type if message.chat else "UNKNOWN")

            logger.info(
                f"[NORMAL SEARCH ROUTE]\n"
                f"user_id={user_id}\n"
                f"is_admin={is_admin}\n"
                f"is_owner={is_owner}\n"
                f"chat_type={chat_type}\n"
                f"query={name}"
            )

            search = clean_child_search_query(name)
            if not search:
                search = re.sub(r"\s+", " ", EMOJI_PATTERN.sub(" ", name)).strip()

            # -- 1. Check Unified Movie & Series Filter Search (SUPER FILTERS ONLY) --
            try:
                from database.series_db import is_super_filter_enabled
                if await is_super_filter_enabled():
                    from plugins.series import process_unified_filter_search
                    is_handled = await process_unified_filter_search(client, message, search if search else name, reply_msg)
                    if is_handled:
                        logger.info(f"[SUPER FILTER ROUTE] query={search if search else name} handled=True")
                        return
            except Exception as e:
                logger.error(f"[SUPER FILTER SEARCH ROUTING ERROR] query={search if search else name} error={e}")


            # Execute Normal/Legacy Filter Search directly on Main Bot
            logger.info(f"[MAIN BOT NORMAL FILTER ROUTE] query='{search}' chat_id={message.chat.id}")
            files, offset, total_results, search = await _normal_search_with_fallbacks(message.chat.id, name, search)
            if not files:
                await _send_not_found_or_release_reply(client, message, search)
                return

            try:
                rendered = await render_normal_grouped_results(client=client, message=message, query_text=search, files=files, reply_msg=reply_msg, page=0)
            except Exception as re_err:
                logger.error(f"[AUTO_FILTER RENDER ERROR] query='{search}' err={re_err}", exc_info=True)
                rendered = False
            if not rendered:
                await _send_not_found_or_release_reply(client, message, search)
            return
        else:
            return
    else:
        search, files, offset, total_results = spoll
        if hasattr(msg, "message") and msg.message:
            message = msg.message.reply_to_message if msg.message.reply_to_message else msg.message
        else:
            message = msg
        settings = await get_settings(message.chat.id)
        try:
            await msg.message.delete()
        except Exception:
            pass
        try:
            from database.series_db import is_super_filter_enabled
            if await is_super_filter_enabled():
                from plugins.series import process_unified_filter_search
                is_handled = await process_unified_filter_search(client, message, search)
                if is_handled:
                    logger.info(f"[SUPER FILTER ROUTE - SPOLL] query={search} handled=True")
                    return
        except Exception as e:
            logger.error(f"[SPOLL SUPER FILTER SEARCH ERROR] query={search} error={e}")

        if not files:
            files, offset, total_results = await get_search_results(message.chat.id, search.lower(), max_results=100, offset=0, filter=True)
        if files:
            await render_normal_grouped_results(client=client, message=message, query_text=search, files=files, reply_msg=None, page=0)
        else:
            await _send_not_found_or_release_reply(client, message, search)
        return


def build_normal_filter_groups(files: list[dict], query_text: str = "") -> list[dict]:
    """
    Groups raw normal/legacy files into Movie groups and Series season groups.
    Enforces strict canonical movie identity extraction:
    - Strips all leading prefixes, URLs, domains, bracket tags ([MV], (SS), [PM], [MM], @channelid, etc.)
    - Strips standalone leading channel noise words (Links, PM, MV, SS, VJ, V, TG, MM, MS, etc.)
    - Deduplicates: collapses all versions/qualities of the SAME movie into ONE single button!
    - Assigns clean button labels with only Movie Name and Year (e.g. 'Movie (Year)' or 'S01 Series (Year)').
    """
    from utils import normalize_series_identity_title, strip_file_prefix_markers

    series_pattern = re.compile(r"(?i)(?:^|[\s._\-\(\[\{])(S\d{1,2}(?:E\d{1,4})?|Season\s*\d{1,2}|E\d{1,4}|Episode\s*\d{1,4})(?:[\s._\-\)\]\}]|$)")
    year_regex = re.compile(r"(?i)(?<!\d)(19\d\d|20\d\d)(?!\d)")

    clean_query = clean_child_search_query(query_text) if query_text else ""
    norm_query = normalize_series_identity_title(clean_query) if clean_query else ""

    identity_map = {}

    for f in files:
        fname = str(f.get("file_name") or "").strip()
        fcap_raw = str(f.get("caption") or "").strip()
        if not fname and not fcap_raw:
            continue
        if (not fname or fname.lower() in {"file", "video", "video file", "document", "movie", "unknown"}) and fcap_raw:
            cap_clean = re.sub(r"<[^>]+>", " ", fcap_raw)
            cap_clean = re.sub(r"(?i)(?:https?://\S+|www\.\S+|t\.me/\S+|telegram\.me/\S+)", " ", cap_clean)
            cap_lines = [ln.strip() for ln in cap_clean.splitlines() if ln.strip() and len(ln.strip()) >= 2]
            if cap_lines:
                fname = cap_lines[0]
        if not fname:
            continue

        # 1. Separate concatenated numbers/words (e.g. 2012720p -> 2012 720p, 2012BDRip -> 2012 BDRip)
        raw_clean = re.sub(
            r"(?i)\b(19\d\d|20\d\d)(720p|1080p|480p|360p|2160p|4k|bdrip|hdrip|dvdrip|bluray|web[\s\-_]?dl|web[\s\-_]?rip|web|hevc|x264|x265|h264|h265|tamil|telugu|malayalam|hindi|english|kannada|dual|multi)",
            r"\1 \2",
            str(fname)
        )

        # 2. Strip file extensions and trailing format words
        raw_clean = re.sub(
            r"\.(mkv|mp4|avi|mov|wmv|flv|webm|m4v|ts|3gp|mpeg|mpg|vob|ogv|divx|m2ts|m2v|f4v|srt|sub|zip|rar)$",
            "",
            raw_clean,
            flags=re.IGNORECASE
        ).strip()
        raw_clean = re.sub(r"(?i)\b(mkv|mp4|avi|mov|wmv|flv|webm|ts|3gp)$", "", raw_clean).strip(" ._+-")

        # 3. Strip all leading URLs, domain names, and bracket prefixes
        raw_clean = re.sub(r"(?i)^(?:https?://\S+|www\.\S+|t\.me/\S+|telegram\.me/\S+)[\s\._\-\+:]*", "", raw_clean).strip()
        raw_clean = re.sub(r"(?i)^[a-z0-9_\-\.]+\.(?:com|org|net|in|me|xyz|co|info|top|vip|site|fun|ws|cc|to|is|li|live|cloud|tv|movie|app|store|club|cz|link)[\s\._\-\+:]*", "", raw_clean).strip()
        clean_name = strip_file_prefix_markers(raw_clean)
        clean_name = re.sub(r"(?i)^[a-z0-9_\-\.]+\.(?:com|org|net|in|me|xyz|co|info|top|vip|site|fun|ws|cc|to|is|li|live|cloud|tv|movie|app|store|club|cz|link)[\s\._\-\+:]*", "", clean_name).strip()

        # 4. Extract Release Year
        year_matches = list(year_regex.finditer(clean_name))
        f_year = "N/A"
        cand_title = clean_name

        if year_matches:
            found_year = False
            for ym in year_matches:
                before = clean_name[:ym.start()].strip(" ._+-[](){}")
                if len(before) >= 2:
                    f_year = ym.group(1)
                    cand_title = before
                    found_year = True
                    break
            if not found_year:
                ym = year_matches[0]
                f_year = ym.group(1)
                after = clean_name[ym.end():].strip(" ._+-[](){}")
                if after:
                    cand_title = after

        # 5. Detect Series vs Movie
        is_ser = bool(series_pattern.search(clean_name)) or bool(series_pattern.search(cand_title))
        if is_ser:
            s_match = series_pattern.search(clean_name) or series_pattern.search(cand_title)
            if s_match:
                s_digits = re.search(r"\d{1,2}", s_match.group(1))
                f_season = int(s_digits.group(0)) if s_digits else 1
            else:
                f_season = 1
            cand_prefix = re.split(r"(?i)(?:s\d{1,2}|season\s*\d{1,2})", cand_title)[0].strip(" ._+-")
            if cand_prefix:
                cand_title = cand_prefix
        else:
            f_season = None

        # 6. Clean candidate title strictly
        cand_title = re.sub(r"(?i)^[a-z0-9_\-\.]+\.(?:com|org|net|in|me|xyz|co|info|top|vip|site|fun|ws|cc|to|is|li|live|cloud|tv|movie|app|store|club|cz|link)[\s\._\-\+:]*", "", cand_title).strip()
        cand_title = strip_file_prefix_markers(cand_title)

        # Strip any trailing quality markers, languages, or rip tags
        cand_title = re.sub(
            r"(?i)\b(1080p|720p|480p|360p|2160p|4k|fhd|hd|uhd|bluray|bdrip|brrip|hdrip|dvdrip|dvd|web[\s\-_]?dl|web[\s\-_]?rip|web|hevc|x264|x265|h264|h265|avc|10bit|8bit|aac|ac3|dts|mp3|dd5[\s\._]?1|5[\s\._]?1|dual[\s\-_]?audio|multi[\s\-_]?audio|tamil|telugu|malayalam|hindi|english|kannada|bengali|marathi|gujarati|punjabi|dubbed|subbed|esub|sub|clean|proper|repack|unrated|extended|directors[\s\-_]?cut|imax)\b.*$",
            "",
            cand_title
        ).strip()

        if f_year != "N/A":
            cand_title = re.sub(rf"(?i)[\s\._\-\(\[\{{]*{re.escape(str(f_year))}[\s\._\-\)\]\}}]*", " ", cand_title).strip()

        cand_title = strip_file_prefix_markers(cand_title)
        cand_title = re.sub(r"[\._]", " ", cand_title)
        cand_title = re.sub(r"[\s\._\-\+\[\]\(\)\{\}/\\~|#*\"`]+$", "", cand_title).strip(" ._+-")
        cand_title = re.sub(r"^[\s\._\-\+\[\]\(\)\{\}/\\~|#*\"`]+", "", cand_title).strip(" ._+-")
        cand_title = re.sub(r"\s+", " ", cand_title).strip(" ._+-")

        norm_title = normalize_series_identity_title(cand_title)

        if cand_title:
            if norm_query and norm_title == norm_query:
                f_title = clean_query.title()
            else:
                f_title = cand_title.title()
        elif raw_clean:
            f_title = re.sub(r"\s+", " ", re.sub(r"[\._\-]+", " ", raw_clean)).strip().title()
            norm_title = normalize_series_identity_title(f_title)
        elif clean_query:
            f_title = clean_query.title()
            norm_title = norm_query
        else:
            f_title = "Movie"
            norm_title = "movie"

        canonical_title = f_title.strip()
        canonical_year = str(f_year).strip() if f_year and str(f_year).upper() != "N/A" else "N/A"

        # Extract language for distinguishing different film industries (e.g. Indian vs Korean vs English)
        f_name_full = f.get("file_name", "")
        f_cap = f.get("caption", "")
        f_langs = detect_file_languages(f_name_full, f_cap)
        f_primary_lang = f_langs[0] if f_langs else "Unknown"

        def _get_industry_category(lang_name: str) -> str:
            if not lang_name or lang_name == "Unknown":
                return "Indian_Or_General"
            l = str(lang_name).lower()
            if l in {"korean", "kor"}:
                return "EastAsian_Korean"
            if l in {"japanese", "jap", "anime"}:
                return "EastAsian_Japanese"
            if l in {"chinese", "chi"}:
                return "EastAsian_Chinese"
            if l in {"thai"}:
                return "EastAsian_Thai"
            if l in {"english", "eng"}:
                return "Western_English"
            if l in {"french", "spanish", "german", "russian", "italian", "portuguese", "turkish"}:
                return f"Western_{lang_name.title()}"
            # All Indian regional languages (Malayalam, Tamil, Telugu, Hindi, Kannada, etc.) & untagged stay in Indian_Or_General
            return "Indian_Or_General"

        ind_cat = _get_industry_category(f_primary_lang)

        # Unique identity key: Canonical Title + Year + is_ser + season + Industry Category
        # Merges all qualities/prints of the same movie, but keeps Indian vs Korean vs Series distinct!
        if is_ser:
            id_key = (canonical_title.lower(), canonical_year, True, f_season or 1, ind_cat)
        else:
            id_key = (canonical_title.lower(), canonical_year, False, None, ind_cat)

        if id_key not in identity_map:
            import uuid
            gid = f"n_{uuid.uuid4().hex[:10]}"
            identity_map[id_key] = {
                "group_id": gid,
                "title": canonical_title,
                "year": canonical_year,
                "season": f_season,
                "is_series": is_ser,
                "industry_cat": ind_cat,
                "primary_lang": f_primary_lang,
                "files": [f],
                "file_ids": [f.get("file_id")] if f.get("file_id") else []
            }
        else:
            g = identity_map[id_key]
            g["files"].append(f)
            if f.get("file_id") and f["file_id"] not in g["file_ids"]:
                g["file_ids"].append(f["file_id"])
            if (not g.get("year") or str(g.get("year")).upper() == "N/A") and (canonical_year != "N/A"):
                g["year"] = canonical_year
            if g.get("primary_lang") == "Unknown" and f_primary_lang != "Unknown":
                g["primary_lang"] = f_primary_lang

    from collections import defaultdict
    # Count how many industry/language variants exist for each base identity (title, year, is_series, season)
    base_counts = defaultdict(set)
    for id_key in identity_map:
        base = (id_key[0], id_key[1], id_key[2], id_key[3])
        base_counts[base].add(id_key[4])

    # Final pass: Deduplicate strictly by button_label
    # If any two items produce the exact same button label (e.g. 'Tik Tik Tik (2018)'),
    # merge their files and ensure only ONE single button is created!
    deduped_groups = {}
    for id_key, g in identity_map.items():
        base = (id_key[0], id_key[1], id_key[2], id_key[3])
        has_conflict = len(base_counts[base]) > 1

        title = g["title"]
        year = g["year"]
        year_str = f" ({year})" if year and str(year).upper() != "N/A" else ""

        lang_tag = ""
        if has_conflict:
            plang = g.get("primary_lang", "Unknown")
            if plang and plang != "Unknown":
                lang_tag = f" [{plang}]"
            elif g.get("industry_cat") == "Indian_Or_General":
                lang_tag = " [Indian]"
            else:
                lang_tag = f" [{g.get('industry_cat', '').split('_')[-1]}]"

        if g["is_series"]:
            season_num = g.get("season", 1) or 1
            btn_label = f"S{season_num:02d} {title}{year_str}{lang_tag}"
        else:
            btn_label = f"{title}{year_str}{lang_tag}"

        lbl_key = btn_label.strip().lower()
        if lbl_key in deduped_groups:
            existing_g = deduped_groups[lbl_key]
            for f in g.get("files", []):
                if f not in existing_g["files"]:
                    existing_g["files"].append(f)
            for fid in g.get("file_ids", []):
                if fid not in existing_g["file_ids"]:
                    existing_g["file_ids"].append(fid)
            continue

        g["button_label"] = btn_label
        deduped_groups[lbl_key] = g

    final_groups = list(deduped_groups.values())
    if not hasattr(temp, "NORMAL_FILTER_GROUPS"):
        temp.NORMAL_FILTER_GROUPS = {}
    if len(temp.NORMAL_FILTER_GROUPS) > 3000:
        temp.NORMAL_FILTER_GROUPS.clear()
    for g in final_groups:
        gid = g["group_id"]
        temp.NORMAL_FILTER_GROUPS[gid] = g

    return final_groups


def build_normal_group_keyboard(groups: list[dict], page: int = 0, session_id: str = "", bot_username: str = "Bot") -> InlineKeyboardMarkup:
    page_size = 5
    total_groups = len(groups)
    total_pages = max(1, math.ceil(total_groups / page_size)) if total_groups > 0 else 1
    page = max(0, min(page, total_pages - 1))

    start_idx = page * page_size
    end_idx = start_idx + page_size
    current_page_groups = groups[start_idx:end_idx]

    rows = []
    for g in current_page_groups:
        gid = g.get("group_id", "")
        lbl = str(g.get("button_label") or "📁 View Files").strip() or "📁 View Files"
        if len(lbl) > 60:
            lbl = lbl[:57] + "..."
        rows.append([
            InlineKeyboardButton(
                text=lbl,
                callback_data=f"norm_grp#{gid}#{session_id}#{page}"
            )
        ])

    if total_pages > 1:
        pag_row = []
        if page > 0:
            pag_row.append(InlineKeyboardButton("⬅ Prev", callback_data=f"norm_page#{session_id}#{page-1}"))
        pag_row.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="pages"))
        if page < total_pages - 1:
            pag_row.append(InlineKeyboardButton("Next ➜", callback_data=f"norm_page#{session_id}#{page+1}"))
        rows.append(pag_row)

    return InlineKeyboardMarkup(rows)


async def render_normal_grouped_results(client: Client, message: Message, query_text: str, files: list[dict], reply_msg: Message = None, page: int = 0) -> bool:
    """
    Authoritative renderer for NORMAL/LEGACY Movie & Series filter search results.
    - Used by both Group Chat and PM Search.
    - Max 5 buttons per page.
    """
    groups = build_normal_filter_groups(files, query_text=query_text)
    if not groups:
        if files:
            import uuid
            gid = f"n_{uuid.uuid4().hex[:10]}"
            cand_title = clean_child_search_query(query_text).title() if query_text else "Movie"
            fallback_group = {
                "group_id": gid,
                "title": cand_title,
                "year": "N/A",
                "season": None,
                "is_series": False,
                "files": files,
                "file_ids": [f.get("file_id") for f in files if f.get("file_id")],
                "button_label": f"{cand_title}"
            }
            if not hasattr(temp, "NORMAL_FILTER_GROUPS"):
                temp.NORMAL_FILTER_GROUPS = {}
            temp.NORMAL_FILTER_GROUPS[gid] = fallback_group
            try:
                from database.series_db import save_temp_request
                asyncio.create_task(save_temp_request(gid, fallback_group))
            except Exception:
                pass
            groups = [fallback_group]
        else:
            return False

    chat_id = message.chat.id if message and message.chat else (reply_msg.chat.id if reply_msg else 0)
    msg_id = message.id if message else (reply_msg.id if reply_msg else 0)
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

    bot_username = getattr(getattr(client, "me", None), "username", None)
    if not bot_username:
        from utils import get_child_bot_username
        bot_username = get_child_bot_username()
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    import uuid
    session_id = f"ns_{uuid.uuid4().hex[:8]}"
    if not hasattr(temp, "NORMAL_SEARCH_SESSIONS"):
        temp.NORMAL_SEARCH_SESSIONS = {}
    temp.NORMAL_SEARCH_SESSIONS[session_id] = {
        "groups": groups,
        "key": key,
        "query": query_text,
        "chat_id": chat_id,
        "user_id": real_user_id
    }

    for idx_g, g in enumerate(groups):
        g["user_id"] = real_user_id
        gid = g.get("group_id")
        if gid:
            temp.NORMAL_FILTER_GROUPS[gid] = g
            if idx_g < 10:
                try:
                    from database.series_db import save_temp_request
                    asyncio.create_task(save_temp_request(gid, g))
                except Exception:
                    pass

    logger.info(f"[CHILD BOT RENDER GROUPS] bot=@{bot_username} query='{query_text}' total_groups={len(groups)} page={page} session_id={session_id}")
    markup = build_normal_group_keyboard(groups=groups, page=page, session_id=session_id, bot_username=bot_username)
    
    requester_name = "User"
    if real_user_id:
        u_obj = (message.from_user if (message and message.from_user) else (reply_msg.from_user if (reply_msg and reply_msg.from_user) else None))
        u_name = html.escape(u_obj.first_name if (u_obj and u_obj.first_name) else "User")
        requester_name = f"<a href='tg://user?id={real_user_id}'>{u_name}</a>"
    elif message and message.from_user:
        u_name = html.escape(message.from_user.first_name or "User")
        requester_name = f"<a href='tg://user?id={message.from_user.id}'>{u_name}</a>" if message.from_user.id else u_name
    elif reply_msg and reply_msg.from_user:
        u_name = html.escape(reply_msg.from_user.first_name or "User")
        requester_name = f"<a href='tg://user?id={reply_msg.from_user.id}'>{u_name}</a>" if reply_msg.from_user.id else u_name

    # ── Single Group Optimization: If only 1 group exists, bypass suggestion buttons and show Details Card directly! ──
    if len(groups) == 1:
        target_grp = groups[0]
        norm_group_id = target_grp.get("group_id")

        details_caption, poster_url = await format_normal_filter_details_card(target_grp, requester_name=requester_name)

        from plugins.series import make_styled_button
        get_all_btn = make_styled_button("⌯⌲ Get All File", callback_data=f"norm_getall#{norm_group_id}", style="danger")
        disc_btn = make_styled_button("⚠ Disclaimer", callback_data="norm_disc", style="success")
        markup = InlineKeyboardMarkup([
            [get_all_btn],
            [disc_btn]
        ])

        from info import DEFAULT_POSTER, PICS
        fallback_poster = (random.choice(PICS) if (PICS and isinstance(PICS, list)) else DEFAULT_POSTER) or "https://files.catbox.moe/zck4ym.jpg"
        target_poster = poster_url or target_grp.get("poster")
        if not target_poster or str(target_poster).upper() == "N/A" or not str(target_poster).startswith("http") or "mp2y81.jpg" in str(target_poster):
            target_poster = fallback_poster

        from utils import (
            schedule_filter_message_delete,
            should_use_group_ephemeral,
            send_ephemeral_group_message,
            edit_ephemeral_group_message,
            is_ephemeral_message,
            schedule_ephemeral_message_delete,
        )
        reply_to_id = message.id if message else None

        if await should_use_group_ephemeral(chat_id, real_user_id):
            ephem_msg = None
            if reply_msg:
                r_cid = getattr(getattr(reply_msg, "chat", None), "id", None) or chat_id
                r_mid = getattr(reply_msg, "ephemeral_message_id", None) or getattr(reply_msg, "id", None)
                if r_cid and r_mid and (getattr(reply_msg, "ephemeral_message_id", None) or is_ephemeral_message(r_cid, r_mid)):
                    ok_ed = await edit_ephemeral_group_message(
                        client=client,
                        chat_id=r_cid,
                        message_id=r_mid,
                        receiver_user_id=real_user_id,
                        photo=target_poster,
                        caption=details_caption,
                        reply_markup=markup
                    )
                    if ok_ed:
                        ephem_msg = reply_msg
            if not ephem_msg:
                ephem_msg = await send_ephemeral_group_message(
                    client=client,
                    chat_id=chat_id,
                    receiver_user_id=real_user_id,
                    photo=[target_poster, fallback_poster],
                    caption=details_caption,
                    text=details_caption,
                    reply_markup=markup,
                    reply_to_message_id=reply_to_id
                )
            if ephem_msg:
                eff_id = getattr(ephem_msg, "ephemeral_message_id", None) or getattr(ephem_msg, "id", None)
                if eff_id:
                    schedule_ephemeral_message_delete(client, chat_id, eff_id, real_user_id, delay=180)
                    BUTTON_OWNERS[f"{chat_id}-{eff_id}"] = real_user_id
                return True

        sent_msg = None
        if reply_msg:
            try:
                if getattr(reply_msg, "photo", None) or getattr(reply_msg, "caption", None):
                    from pyrogram.types import InputMediaPhoto
                    try:
                        await reply_msg.edit_media(media=InputMediaPhoto(media=target_poster, caption=details_caption, parse_mode=enums.ParseMode.HTML), reply_markup=markup)
                        sent_msg = reply_msg
                    except Exception:
                        if target_poster != fallback_poster:
                            try:
                                await reply_msg.edit_media(media=InputMediaPhoto(media=fallback_poster, caption=details_caption, parse_mode=enums.ParseMode.HTML), reply_markup=markup)
                                sent_msg = reply_msg
                            except Exception:
                                sent_msg = None
                        if not sent_msg:
                            try:
                                await reply_msg.delete()
                            except Exception:
                                pass
                            reply_msg = None
                else:
                    try:
                        sent_msg = await client.send_photo(
                            chat_id=chat_id,
                            photo=target_poster,
                            caption=details_caption,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML,
                            reply_to_message_id=reply_to_id
                        )
                        try:
                            await reply_msg.delete()
                        except Exception:
                            pass
                    except Exception:
                        pass
            except Exception:
                pass

        if not sent_msg:
            try:
                sent_msg = await client.send_photo(
                    chat_id=chat_id,
                    photo=target_poster,
                    caption=details_caption,
                    reply_markup=markup,
                    parse_mode=enums.ParseMode.HTML,
                    reply_to_message_id=reply_to_id
                )
            except Exception as pe:
                logger.warning(f"[NORMAL SINGLE GROUP SEND PHOTO FAILED]: {pe}. Retrying with fallback...")
                try:
                    sent_msg = await client.send_photo(
                        chat_id=chat_id,
                        photo=fallback_poster,
                        caption=details_caption,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML,
                        reply_to_message_id=reply_to_id
                    )
                except Exception:
                    try:
                        sent_msg = await client.send_message(
                            chat_id=chat_id,
                            text=details_caption,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML,
                            reply_to_message_id=reply_to_id
                        )
                    except Exception:
                        try:
                            sent_msg = await client.send_message(
                                chat_id=chat_id,
                                text=details_caption,
                                reply_markup=markup,
                                parse_mode=enums.ParseMode.HTML
                            )
                        except Exception as te:
                            logger.error(f"[NORMAL SINGLE GROUP TEXT FAILED] {te}")
                            sent_msg = None

        if sent_msg:
            schedule_filter_message_delete(client, chat_id, sent_msg.id, delay=1200)
            BUTTON_OWNERS[f"{chat_id}-{sent_msg.id}"] = real_user_id
            return True
        return False

    caption_text = (
        f"<b><i>"
        f"ᯤ Search quary: {html.escape(query_text)}\n"
        f"ᯤ Requester: {requester_name}\n"
        f"ᯤ Total list: {len(groups)}"
        f"</i></b>"
    )

    # ── Fetch Poster for Normal Suggestion Message ──
    from info import DEFAULT_POSTER, PICS
    fallback_poster = (random.choice(PICS) if (PICS and isinstance(PICS, list)) else DEFAULT_POSTER) or "https://files.catbox.moe/zck4ym.jpg"

    thumb = None
    try:
        from database.series_db import get_series_thumbnail
        st = await get_series_thumbnail()
        if st and str(st).strip() and str(st).startswith("http"):
            thumb = str(st).strip()
    except Exception:
        pass

    if (not thumb or "mp2y81.jpg" in str(thumb)) and groups:
        try:
            from plugins.inline import resolve_normal_group_poster
            p_res = await asyncio.wait_for(resolve_normal_group_poster(groups[0]), timeout=1.2)
            if p_res and str(p_res).startswith("http") and "mp2y81.jpg" not in str(p_res):
                thumb = str(p_res).strip()
        except Exception:
            pass

    if not thumb:
        thumb = fallback_poster

    from utils import (
        schedule_filter_message_delete,
        should_use_group_ephemeral,
        send_ephemeral_group_message,
        edit_ephemeral_group_message,
        is_ephemeral_message,
        schedule_ephemeral_message_delete,
    )

    reply_to_id = message.id if message else None

    if await should_use_group_ephemeral(chat_id, real_user_id):
        ephem_msg = None
        if reply_msg:
            r_cid = getattr(getattr(reply_msg, "chat", None), "id", None) or chat_id
            r_mid = getattr(reply_msg, "ephemeral_message_id", None) or getattr(reply_msg, "id", None)
            if r_cid and r_mid and (getattr(reply_msg, "ephemeral_message_id", None) or is_ephemeral_message(r_cid, r_mid)):
                ok_ed = await edit_ephemeral_group_message(
                    client=client,
                    chat_id=r_cid,
                    message_id=r_mid,
                    receiver_user_id=real_user_id,
                    photo=thumb,
                    caption=caption_text,
                    reply_markup=markup
                )
                if ok_ed:
                    ephem_msg = reply_msg
        if not ephem_msg:
            ephem_msg = await send_ephemeral_group_message(
                client=client,
                chat_id=chat_id,
                receiver_user_id=real_user_id,
                photo=[thumb, fallback_poster],
                caption=caption_text,
                text=caption_text,
                reply_markup=markup,
                reply_to_message_id=reply_to_id
            )
        if ephem_msg:
            eff_id = getattr(ephem_msg, "ephemeral_message_id", None) or getattr(ephem_msg, "id", None)
            if eff_id:
                schedule_ephemeral_message_delete(client, chat_id, eff_id, real_user_id, delay=180)
                BUTTON_OWNERS[f"{chat_id}-{eff_id}"] = real_user_id
            return True

    sent_msg = None
    if reply_msg:
        try:
            if getattr(reply_msg, "photo", None) or getattr(reply_msg, "caption", None):
                from pyrogram.types import InputMediaPhoto
                try:
                    await reply_msg.edit_media(media=InputMediaPhoto(media=thumb, caption=caption_text, parse_mode=enums.ParseMode.HTML), reply_markup=markup)
                    sent_msg = reply_msg
                except Exception as me:
                    logger.warning(f"[NORMAL EDIT MEDIA FAILED with thumb {thumb}]: {me}. Retrying with fallback...")
                    if thumb != fallback_poster:
                        try:
                            await reply_msg.edit_media(media=InputMediaPhoto(media=fallback_poster, caption=caption_text, parse_mode=enums.ParseMode.HTML), reply_markup=markup)
                            sent_msg = reply_msg
                        except Exception:
                            sent_msg = None
                    if not sent_msg:
                        try:
                            await reply_msg.delete()
                        except Exception:
                            pass
                        reply_msg = None
            else:
                # Original reply_msg was text: try sending photo and deleting text
                try:
                    sent_msg = await client.send_photo(
                        chat_id=chat_id,
                        photo=thumb,
                        caption=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML,
                        reply_to_message_id=reply_to_id
                    )
                    if sent_msg:
                        try:
                            await reply_msg.delete()
                        except Exception:
                            pass
                except Exception:
                    await reply_msg.edit_text(text=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                    sent_msg = reply_msg
        except Exception as e:
            logger.warning(f"[NORMAL SUGGESTION EDIT FAILED] {e}")

    if not sent_msg:
        try:
            if message:
                sent_msg = await message.reply_photo(
                    photo=thumb,
                    caption=caption_text,
                    reply_markup=markup,
                    parse_mode=enums.ParseMode.HTML
                )
            else:
                sent_msg = await client.send_photo(
                    chat_id=chat_id,
                    photo=thumb,
                    caption=caption_text,
                    reply_markup=markup,
                    parse_mode=enums.ParseMode.HTML,
                    reply_to_message_id=reply_to_id
                )
        except Exception as pe:
            logger.warning(f"[NORMAL GROUP RENDER PHOTO FAILED] {pe}. Retrying with fallback_poster...")
            if thumb != fallback_poster:
                try:
                    if message:
                        sent_msg = await message.reply_photo(
                            photo=fallback_poster,
                            caption=caption_text,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                    else:
                        sent_msg = await client.send_photo(
                            chat_id=chat_id,
                            photo=fallback_poster,
                            caption=caption_text,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML,
                            reply_to_message_id=reply_to_id
                        )
                except Exception as fpe:
                    logger.warning(f"[NORMAL GROUP FALLBACK PHOTO FAILED] {fpe}")
                    sent_msg = None

        if not sent_msg:
            try:
                sent_msg = await client.send_photo(
                    chat_id=chat_id,
                    photo=fallback_poster,
                    caption=caption_text,
                    reply_markup=markup,
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                sent_msg = None

        if not sent_msg:
            try:
                if message:
                    sent_msg = await message.reply_text(
                        text=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                else:
                    sent_msg = await client.send_message(
                        chat_id=chat_id,
                        text=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
            except Exception as te:
                logger.warning(f"[NORMAL GROUP REPLY TEXT FAILED] {te}. Trying direct send_message...")
                try:
                    sent_msg = await client.send_message(
                        chat_id=chat_id,
                        text=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                except Exception as te2:
                    logger.error(f"[NORMAL GROUP RENDER TEXT FAILED] {te2}")
                    return False

    if sent_msg:
        schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=180)
        BUTTON_OWNERS[f"{sent_msg.chat.id}-{sent_msg.id}"] = real_user_id
    return True


@Client.on_callback_query(filters.regex(r"^norm_page#"), group=-20)
async def cb_normal_group_page(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    if len(parts) < 3:
        return await query.answer("⚠️ Invalid page.", show_alert=True)
    session_id = parts[1]
    target_page = int(parts[2])
    clicked_user_id = query.from_user.id

    sess = getattr(temp, "NORMAL_SEARCH_SESSIONS", {}).get(session_id)
    if not sess:
        return await query.answer("⚠️ Search session expired. Please search again.", show_alert=True)

    if query.message and query.message.chat and query.message.chat.type != enums.ChatType.PRIVATE:
        owner_id = sess.get("user_id")
        if owner_id and str(clicked_user_id) != str(owner_id):
            unauth_text = (
                "Perform the search yourself; do not simply click on a button generated by someone else's search.😁\n\n"
                "സ്വന്തം ആയി സെർച്ച് ചെയ്യുക. മറ്റുള്ളവർ സേർച്ച് ചയ്തു കിട്ടിയ ബട്ടൺ ക്ലിക്ക് ചയ്തു വരണ്ട ."
            )
            return await query.answer(unauth_text, show_alert=True)

    groups = sess.get("groups", [])
    bot_username = getattr(getattr(client, "me", None), "username", None)
    if not bot_username:
        from utils import get_child_bot_username
        bot_username = get_child_bot_username()
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    logger.info(f"[CHILD BOT PAGINATION] bot=@{bot_username} session_id={session_id} target_page={target_page} total_groups={len(groups)} user_id={clicked_user_id}")
    markup = build_normal_group_keyboard(groups=groups, page=target_page, session_id=session_id, bot_username=bot_username)
    try:
        from utils import schedule_filter_message_delete, extract_query_chat_msg, is_ephemeral_message, edit_ephemeral_group_message, schedule_ephemeral_message_delete
        q_cid, q_mid = extract_query_chat_msg(query)
        if q_cid and q_mid and (getattr(query.message, "ephemeral_message_id", None) or is_ephemeral_message(q_cid, q_mid)):
            recv_u = getattr(getattr(query.message, "receiver_user", None), "id", None) or clicked_user_id
            ok_ed = await edit_ephemeral_group_message(
                client=client,
                chat_id=q_cid,
                message_id=q_mid,
                receiver_user_id=recv_u,
                reply_markup=markup
            )
            if ok_ed:
                schedule_ephemeral_message_delete(client, q_cid, q_mid, recv_u, delay=180)
            else:
                from utils import send_ephemeral_group_message
                from info import DEFAULT_POSTER, PICS
                fb_p = (random.choice(PICS) if (PICS and isinstance(PICS, list)) else DEFAULT_POSTER) or "https://files.catbox.moe/zck4ym.jpg"
                cap_fb = f"<b><i>ᯤ Search quary: {html.escape(sess.get('query', ''))}\nᯤ Page: {target_page + 1}</i></b>"
                new_ep = await send_ephemeral_group_message(
                    client=client, chat_id=q_cid, receiver_user_id=recv_u,
                    photo=fb_p, caption=cap_fb, text=cap_fb, reply_markup=markup,
                    callback_query_id=query.id
                )
                if new_ep and getattr(new_ep, "id", None):
                    schedule_ephemeral_message_delete(client, q_cid, new_ep.id, recv_u, delay=180)
                    BUTTON_OWNERS[f"{q_cid}-{new_ep.id}"] = recv_u
        else:
            await query.message.edit_reply_markup(reply_markup=markup)
            schedule_filter_message_delete(client, query.message.chat.id, query.message.id, delay=1200)
    except MessageNotModified:
        pass
    await query.answer()


_NORMAL_DETAILS_META_CACHE: dict[str, tuple[float, tuple[str, str, str, str | None]]] = {}


async def format_normal_filter_details_card(group_data: dict, requester_name: str = None) -> tuple:
    """Formats the IMDb / metadata details card for Normal Filter (with 6h metadata cache & fast 1.5s cap)."""
    title = group_data.get("title", "Files")
    year = group_data.get("year", "N/A")
    year_str = str(year).strip() if year and str(year).upper() != "N/A" else "N/A"

    lang_str = "N/A"
    rel_date_str = "N/A"
    rating_str = "N/A"
    poster_url = None

    meta_key = f"{str(title).lower()}||{year_str}"
    now_ts = time.time()
    cached_meta = _NORMAL_DETAILS_META_CACHE.get(meta_key)
    if cached_meta and (now_ts - cached_meta[0]) < 21600:
        lang_str, rel_date_str, rating_str, poster_url = cached_meta[1]
    else:
        try:
            from utils import get_poster
            search_query_imdb = f"{title} {year_str}" if year_str != "N/A" else title
            imdb_data = await asyncio.wait_for(get_poster(search_query_imdb), timeout=1.5)
            if (not imdb_data or not imdb_data.get("poster")) and year_str != "N/A":
                try:
                    imdb_data = await asyncio.wait_for(get_poster(title), timeout=1.0)
                except Exception:
                    pass
            if imdb_data and isinstance(imdb_data, dict):
                poster_url = imdb_data.get("poster")
                raw_langs = imdb_data.get("languages")
                if isinstance(raw_langs, list) and raw_langs:
                    lang_str = ", ".join(str(l).strip() for l in raw_langs if l)
                elif isinstance(raw_langs, str) and raw_langs.strip() and raw_langs.upper() != "NONE":
                    lang_str = raw_langs.strip()

                raw_rel = imdb_data.get("release_date") or imdb_data.get("year")
                if raw_rel and str(raw_rel).strip() and str(raw_rel).upper() != "NONE":
                    rel_date_str = str(raw_rel).strip()

                raw_rating = imdb_data.get("rating")
                raw_votes = imdb_data.get("votes")
                if raw_rating and str(raw_rating).strip() and str(raw_rating).upper() != "NONE":
                    rating_val = str(raw_rating).strip()
                    votes_val = str(raw_votes).strip() if raw_votes and str(raw_votes).upper() != "NONE" else "0"
                    rating_str = f"{rating_val}/10 ({votes_val} votes)"
        except Exception as e:
            logger.debug(f"[NORMAL DETAILS METADATA FETCH ERROR] {e}")
        if len(_NORMAL_DETAILS_META_CACHE) > 2000:
            _NORMAL_DETAILS_META_CACHE.clear()
        _NORMAL_DETAILS_META_CACHE[meta_key] = (now_ts, (lang_str, rel_date_str, rating_str, poster_url))

    if not poster_url and group_data.get("poster"):
        poster_url = group_data.get("poster")
    if not poster_url or str(poster_url).upper() == "N/A" or not str(poster_url).startswith("http"):
        try:
            from info import DEFAULT_POSTER
            poster_url = DEFAULT_POSTER
        except Exception:
            poster_url = "https://files.catbox.moe/zck4ym.jpg"

    req_line = f"☁︎ Requester: {requester_name}\n" if requester_name else ""
    details_caption = (
        f"<i>\n"
        f"☁︎ File Name: {html.escape(title)}\n"
        f"☁︎ Year: {html.escape(year_str)}\n"
        f"☁︎ Languages: {html.escape(lang_str)}\n"
        f"☁︎ Release Date: {html.escape(rel_date_str)}\n"
        f"☁︎ Rating: {html.escape(rating_str)}\n"
        f"{req_line}"
        f"</i>"
    )
    return details_caption, poster_url


def format_delivery_control_message(current: int, total: int) -> str:
    if total > 0:
        percent = int((current / total) * 100)
        filled = int((current / total) * 10)
        filled = min(max(filled, 0), 10)
        bar = "▰" * filled + "▱" * (10 - filled)
        progress_block = f"📊 <b>Progress:</b> <code>[{bar}] {percent}%</code> ({current}/{total})\n\n"
    else:
        progress_block = "📊 <b>Progress:</b> <code>[▱▱▱▱▱▱▱▱▱▱] 0%</code>\n\n"

    ctrl_text = (
        "<b>📥 Delivering Files...</b>\n\n"
        f"{progress_block}"
        "<i>Click the stop button shown below to stop incoming files.\n\n"
        "വരുന്ന ഫയലുകൾ നിർത്താനായി താഴെ കാണുന്ന സ്റ്റോപ്പ് ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.</i>"
    )
    return ctrl_text


async def start_normal_file_delivery_in_pm(client: Client, user_id: int, norm_group_id: str, trigger_msg: Message = None) -> bool:
    """
    Initiates file delivery for a Normal Filter group in Child Bot PM.
    - Prevents duplicate delivery.
    - Sends 'Stop Files' control message with dynamic progress bar.
    - Pins the control message during delivery.
    - Spawns background delivery task via execute_normal_group_file_delivery.
    """
    if not hasattr(temp, "ACTIVE_NORMAL_DELIVERIES"):
        temp.ACTIVE_NORMAL_DELIVERIES = set()

    if user_id in temp.ACTIVE_NORMAL_DELIVERIES:
        return False

    temp.ACTIVE_NORMAL_DELIVERIES.add(user_id)

    if trigger_msg:
        try:
            await trigger_msg.delete()
        except Exception:
            pass

    import uuid
    session_id = f"normdel_{user_id}_{uuid.uuid4().hex[:6]}"
    if not hasattr(temp, "NORMAL_DELIVERY_SESSIONS"):
        temp.NORMAL_DELIVERY_SESSIONS = {}
    if not hasattr(temp, "USER_ACTIVE_DELIVERY_SESSIONS"):
        temp.USER_ACTIVE_DELIVERY_SESSIONS = {}

    temp.NORMAL_DELIVERY_SESSIONS[session_id] = {
        "cancelled": False,
        "user_id": user_id,
        "group_id": norm_group_id
    }
    temp.USER_ACTIVE_DELIVERY_SESSIONS[user_id] = session_id

    # Ensure any previous bottom keyboard is dismissed cleanly
    try:
        await client.send_message(
            chat_id=user_id,
            text="<i>⚡ ഫയലുകൾ അയച്ചു തുടങ്ങുന്നു...</i>",
            reply_markup=ReplyKeyboardRemove(remove_keyboard=True),
            parse_mode=enums.ParseMode.HTML
        )
    except Exception:
        pass

    temp.NORMAL_DELIVERY_SESSIONS[session_id]["kb_msg_id"] = None

    from plugins.series import make_styled_button, apply_pm_styled_reply_markup
    stop_btn = make_styled_button("🛑 Stop Files", callback_data=f"norm_stop#{session_id}", style="danger")
    stop_markup = InlineKeyboardMarkup([[stop_btn]])

    ctrl_text = format_delivery_control_message(0, 0)
    try:
        ctrl_msg = await client.send_message(
            chat_id=user_id,
            text=ctrl_text,
            reply_markup=stop_markup,
            parse_mode=enums.ParseMode.HTML
        )
        if ctrl_msg:
            try:
                asyncio.create_task(apply_pm_styled_reply_markup(client, user_id, ctrl_msg.id, stop_markup))
            except Exception:
                pass
    except Exception as ce:
        logger.error(f"[START NORMAL FILE DELIVERY SEND MSG ERROR] {ce}")
        temp.ACTIVE_NORMAL_DELIVERIES.discard(user_id)
        temp.USER_ACTIVE_DELIVERY_SESSIONS.pop(user_id, None)
        return False

    # Pin the delivery control message in PM
    try:
        await ctrl_msg.pin(both_sides=True)
    except Exception:
        try:
            await client.pin_chat_message(chat_id=user_id, message_id=ctrl_msg.id, both_sides=True)
        except Exception:
            try:
                await client.pin_chat_message(chat_id=user_id, message_id=ctrl_msg.id)
            except Exception as pe:
                logger.debug(f"[PIN CTRL MSG ERROR] {pe}")

    temp.NORMAL_DELIVERY_SESSIONS[session_id]["ctrl_msg_id"] = ctrl_msg.id
    temp.NORMAL_DELIVERY_SESSIONS[session_id]["chat_id"] = ctrl_msg.chat.id

    asyncio.create_task(
        execute_normal_group_file_delivery(
            client=client,
            user_id=user_id,
            group_id=norm_group_id,
            session_id=session_id,
            ctrl_msg=ctrl_msg
        )
    )
    return True


@Client.on_callback_query(filters.regex(r"^norm_grp#"), group=-20)
async def cb_normal_group_select(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    if len(parts) < 2:
        return await query.answer("⚠️ Invalid selection.", show_alert=True)
    norm_group_id = parts[1]
    session_id = parts[2] if len(parts) > 2 else ""
    page = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
    clicked_user_id = query.from_user.id

    group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(norm_group_id)
    if not group_data and not norm_group_id.startswith("n_"):
        group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(f"n_{norm_group_id}")
    if not group_data and session_id:
        sess = getattr(temp, "NORMAL_SEARCH_SESSIONS", {}).get(session_id)
        if sess:
            for g in sess.get("groups", []):
                if g.get("group_id") == norm_group_id or g.get("group_id") == f"n_{norm_group_id}":
                    group_data = g
                    break
    if not group_data:
        from database.series_db import get_temp_request
        group_data = await get_temp_request(norm_group_id)

    if not group_data:
        return await query.answer("❌ Files not found or expired. Please search again.", show_alert=True)

    if not hasattr(temp, "NORMAL_FILTER_GROUPS"):
        temp.NORMAL_FILTER_GROUPS = {}
    temp.NORMAL_FILTER_GROUPS[norm_group_id] = group_data

    # 1. Access Control: Searcher Only Check (Pop-up Alert Only in Groups)
    if query.message and query.message.chat and query.message.chat.type != enums.ChatType.PRIVATE:
        req_user_id = group_data.get("user_id") or group_data.get("requester_user_id")
        if req_user_id and str(clicked_user_id) != str(req_user_id):
            unauth_text = (
                "Perform the search yourself; do not simply click on a button generated by someone else's search.😁\n\n"
                "സ്വന്തം ആയി സെർച്ച് ചെയ്യുക. മറ്റുള്ളവർ സേർച്ച് ചയ്തു കിട്ടിയ ബട്ടൺ ക്ലിക്ക് ചയ്തു വരണ്ട ."
            )
            return await query.answer(unauth_text, show_alert=True)

    try:
        from utils import get_delivery_bot_username
        bot_username = get_delivery_bot_username()
    except Exception:
        bot_username = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    details_caption, poster_url = await format_normal_filter_details_card(group_data)
    back_data = f"norm_back#{session_id}#{page}" if session_id else f"norm_back#{norm_group_id}#0"

    from plugins.series import make_styled_button
    get_all_btn = make_styled_button("⌯⌲ Get All File", callback_data=f"norm_getall#{norm_group_id}", style="danger")
    back_btn = make_styled_button("⬅️ Back", callback_data=back_data, style="primary")
    disc_btn = make_styled_button("⚠ Disclaimer", callback_data="norm_disc", style="success")

    markup = InlineKeyboardMarkup([
        [get_all_btn],
        [back_btn, disc_btn]
    ])

    target_poster = poster_url or group_data.get("poster")
    if not target_poster or str(target_poster).upper() == "N/A" or not str(target_poster).startswith("http"):
        try:
            from info import DEFAULT_POSTER
            target_poster = DEFAULT_POSTER
        except Exception:
            target_poster = "https://files.catbox.moe/zck4ym.jpg"

    try:
        from utils import schedule_filter_message_delete, extract_query_chat_msg, is_ephemeral_message, edit_ephemeral_group_message, schedule_ephemeral_message_delete
        if query.message:
            chat_id, msg_id = extract_query_chat_msg(query)
            if chat_id and msg_id and (getattr(query.message, "ephemeral_message_id", None) or is_ephemeral_message(chat_id, msg_id)):
                recv_u = getattr(getattr(query.message, "receiver_user", None), "id", None) or clicked_user_id
                ok_ed = await edit_ephemeral_group_message(
                    client=client,
                    chat_id=chat_id,
                    message_id=msg_id,
                    receiver_user_id=recv_u,
                    photo=target_poster,
                    caption=details_caption,
                    reply_markup=markup
                )
                if ok_ed:
                    schedule_ephemeral_message_delete(client, chat_id, msg_id, recv_u, delay=180)
                    BUTTON_OWNERS[f"{chat_id}-{msg_id}"] = recv_u
                    await query.answer()
                    return
                from utils import send_ephemeral_group_message
                new_ep = await send_ephemeral_group_message(
                    client=client, chat_id=chat_id, receiver_user_id=recv_u,
                    photo=target_poster, caption=details_caption, text=details_caption,
                    reply_markup=markup, callback_query_id=query.id
                )
                if new_ep and getattr(new_ep, "id", None):
                    schedule_ephemeral_message_delete(client, chat_id, new_ep.id, recv_u, delay=180)
                    BUTTON_OWNERS[f"{chat_id}-{new_ep.id}"] = recv_u
                    await query.answer()
                    return
            chat_id = query.message.chat.id
            if target_poster:
                if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                    try:
                        from pyrogram.types import InputMediaPhoto
                        await query.message.edit_media(
                            media=InputMediaPhoto(media=target_poster, caption=details_caption, parse_mode=enums.ParseMode.HTML),
                            reply_markup=markup
                        )
                        schedule_filter_message_delete(client, chat_id, query.message.id, delay=180 if chat_id < 0 else 600)
                    except Exception as me:
                        logger.warning(f"[NORMAL SELECT EDIT MEDIA ERROR] {me}")
                        try:
                            await query.message.edit_caption(caption=details_caption, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                        except Exception:
                            await query.message.edit_reply_markup(reply_markup=markup)
                        schedule_filter_message_delete(client, chat_id, query.message.id, delay=180 if chat_id < 0 else 600)
                else:
                    # Original message was text: delete text msg and send photo
                    try:
                        await query.message.delete()
                    except Exception:
                        pass
                    try:
                        sent_msg = await client.send_photo(
                            chat_id=chat_id,
                            photo=target_poster,
                            caption=details_caption,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                        schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=180 if sent_msg.chat.id < 0 else 600)
                        BUTTON_OWNERS[f"{sent_msg.chat.id}-{sent_msg.id}"] = clicked_user_id
                    except Exception as pe:
                        logger.warning(f"[NORMAL SELECT SEND PHOTO FAILED] {pe}")
                        sent_msg = await client.send_message(
                            chat_id=chat_id,
                            text=details_caption,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                        schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=180 if sent_msg.chat.id < 0 else 600)
                        BUTTON_OWNERS[f"{sent_msg.chat.id}-{sent_msg.id}"] = clicked_user_id
            else:
                # No poster available for this movie/series: edit existing message in-place! DO NOT DELETE!
                if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                    try:
                        await query.message.edit_caption(
                            caption=details_caption,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                        schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
                        BUTTON_OWNERS[f"{chat_id}-{query.message.id}"] = clicked_user_id
                    except Exception as ce:
                        logger.warning(f"[NORMAL SELECT EDIT CAPTION ERROR] {ce}")
                        await query.message.edit_reply_markup(reply_markup=markup)
                        schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
                else:
                    await query.message.edit_text(
                        text=details_caption,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                    schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
                    BUTTON_OWNERS[f"{chat_id}-{query.message.id}"] = clicked_user_id
    except MessageNotModified:
        pass
    except Exception as ee:
        logger.error(f"[NORMAL SELECT EDIT MSG ERROR] {ee}")

    await query.answer()


@Client.on_callback_query(filters.regex(r"^norm_back#"), group=-20)
async def cb_normal_group_back(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    session_id = parts[1] if len(parts) > 1 else ""
    page = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
    clicked_user_id = query.from_user.id

    sess = getattr(temp, "NORMAL_SEARCH_SESSIONS", {}).get(session_id)
    if not sess:
        return await query.answer("⚠️ Search session expired. Please search again.", show_alert=True)

    if query.message and query.message.chat and query.message.chat.type != enums.ChatType.PRIVATE:
        owner_id = sess.get("user_id")
        if owner_id and str(clicked_user_id) != str(owner_id):
            unauth_text = (
                "Perform the search yourself; do not simply click on a button generated by someone else's search.😁\n\n"
                "സ്വന്തം ആയി സെർച്ച് ചെയ്യുക. മറ്റുള്ളവർ സേർച്ച് ചയ്തു കിട്ടിയ ബട്ടൺ ക്ലിക്ക് ചയ്തു വരണ്ട ."
            )
            return await query.answer(unauth_text, show_alert=True)

    groups = sess.get("groups", [])
    query_text = sess.get("query", "")
    bot_username = getattr(getattr(client, "me", None), "username", None)
    if not bot_username:
        from utils import get_child_bot_username
        bot_username = get_child_bot_username()
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    logger.info(f"[CHILD BOT BACK] bot=@{bot_username} session_id={session_id} page={page} user_id={clicked_user_id}")
    markup = build_normal_group_keyboard(groups=groups, page=page, session_id=session_id, bot_username=bot_username)
    u_name = html.escape(query.from_user.first_name or "User")
    requester_name = f"<a href='tg://user?id={clicked_user_id}'>{u_name}</a>"

    caption_text = (
        f"<b><i>"
        f"ᯤ Search quary: {html.escape(query_text)}\n"
        f"ᯤ Requester: {requester_name}\n"
        f"ᯤ Total list: {len(groups)}"
        f"</i></b>"
    )

    from info import DEFAULT_POSTER, PICS
    fallback_poster = (random.choice(PICS) if (PICS and isinstance(PICS, list)) else DEFAULT_POSTER) or "https://files.catbox.moe/zck4ym.jpg"

    thumb = None
    try:
        from database.series_db import get_series_thumbnail
        st = await get_series_thumbnail()
        if st and str(st).strip() and str(st).startswith("http"):
            thumb = str(st).strip()
    except Exception:
        pass

    if (not thumb or "mp2y81.jpg" in str(thumb)) and groups:
        try:
            from plugins.inline import resolve_normal_group_poster
            p_res = await asyncio.wait_for(resolve_normal_group_poster(groups[0]), timeout=1.2)
            if p_res and str(p_res).startswith("http") and "mp2y81.jpg" not in str(p_res):
                thumb = str(p_res).strip()
        except Exception:
            pass

    if not thumb:
        thumb = fallback_poster

    try:
        from utils import schedule_filter_message_delete, extract_query_chat_msg, is_ephemeral_message, edit_ephemeral_group_message, schedule_ephemeral_message_delete
        if query.message:
            chat_id, msg_id = extract_query_chat_msg(query)
            if chat_id and msg_id and (getattr(query.message, "ephemeral_message_id", None) or is_ephemeral_message(chat_id, msg_id)):
                recv_u = getattr(getattr(query.message, "receiver_user", None), "id", None) or clicked_user_id
                ok_ed = await edit_ephemeral_group_message(
                    client=client,
                    chat_id=chat_id,
                    message_id=msg_id,
                    receiver_user_id=recv_u,
                    photo=thumb,
                    caption=caption_text,
                    reply_markup=markup
                )
                if ok_ed:
                    schedule_ephemeral_message_delete(client, chat_id, msg_id, recv_u, delay=180)
                    BUTTON_OWNERS[f"{chat_id}-{msg_id}"] = recv_u
                    await query.answer()
                    return
                from utils import send_ephemeral_group_message
                new_ep = await send_ephemeral_group_message(
                    client=client, chat_id=chat_id, receiver_user_id=recv_u,
                    photo=[thumb, fallback_poster], caption=caption_text, text=caption_text,
                    reply_markup=markup, callback_query_id=query.id
                )
                if new_ep and getattr(new_ep, "id", None):
                    schedule_ephemeral_message_delete(client, chat_id, new_ep.id, recv_u, delay=180)
                    BUTTON_OWNERS[f"{chat_id}-{new_ep.id}"] = recv_u
                    await query.answer()
                    return
            chat_id = query.message.chat.id
            if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                if thumb:
                    try:
                        from pyrogram.types import InputMediaPhoto
                        await query.message.edit_media(
                            media=InputMediaPhoto(media=thumb, caption=caption_text, parse_mode=enums.ParseMode.HTML),
                            reply_markup=markup
                        )
                        schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
                        BUTTON_OWNERS[f"{chat_id}-{query.message.id}"] = clicked_user_id
                    except Exception as me:
                        logger.warning(f"[NORMAL BACK EDIT MEDIA ERROR] {me}. Trying fallback...")
                        if thumb != fallback_poster:
                            try:
                                from pyrogram.types import InputMediaPhoto
                                await query.message.edit_media(
                                    media=InputMediaPhoto(media=fallback_poster, caption=caption_text, parse_mode=enums.ParseMode.HTML),
                                    reply_markup=markup
                                )
                            except Exception:
                                await query.message.edit_caption(caption=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                        else:
                            await query.message.edit_caption(caption=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                        schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
                else:
                    await query.message.edit_caption(caption=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                    schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
            else:
                if thumb:
                    try:
                        sent_msg = await client.send_photo(
                            chat_id=chat_id,
                            photo=thumb,
                            caption=caption_text,
                            reply_markup=markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                        if sent_msg:
                            try:
                                await query.message.delete()
                            except Exception:
                                pass
                            schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=1200)
                            BUTTON_OWNERS[f"{sent_msg.chat.id}-{sent_msg.id}"] = clicked_user_id
                    except Exception:
                        await query.message.edit_text(text=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                else:
                    await query.message.edit_text(text=caption_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                    schedule_filter_message_delete(client, chat_id, query.message.id, delay=1200)
    except MessageNotModified:
        pass
    except Exception as ee:
        logger.error(f"[NORMAL BACK EDIT MSG ERROR] {ee}")

    await query.answer()


@Client.on_callback_query(filters.regex(r"^chan_stop#"), group=-20)
async def cb_chan_stop_files(client: Client, query: CallbackQuery):
    parts = query.data.split("#", 1)
    if len(parts) < 2:
        return await query.answer("⚠️ Invalid stop request.", show_alert=True)
    session_id = parts[1]
    sess = getattr(temp, "CHANNEL_DELIVERY_SESSIONS", {}).get(session_id)
    if not sess:
        return await query.answer("ℹ️ Delivery already finished or expired.", show_alert=True)
    if str(query.from_user.id) != str(sess.get("user_id")):
        return await query.answer("this is not your button 😊", show_alert=True)
    sess["cancelled"] = True
    await query.answer("🛑 Stopping file delivery...", show_alert=True)


@Client.on_callback_query(filters.regex(r"^norm_disc"), group=-20)
async def cb_norm_disclaimer(client: Client, query: CallbackQuery):
    await query.answer(
        "Since these files and details are generated automatically, there is a possibility of errors.",
        show_alert=True
    )


@Client.on_callback_query(filters.regex(r"^norm_getall#"), group=-20)
async def cb_norm_get_all_file(client: Client, query: CallbackQuery):
    """
    'Get All File' button handler for Normal Filter.
    - If clicked in PM: delivers all files directly in Child Bot PM.
    - If clicked in Group: opens Child Bot PM via deep-link.
    """
    parts = query.data.split("#")
    if len(parts) < 2:
        return await query.answer("⚠️ Invalid request.", show_alert=True)
    group_id = parts[1]
    user_id = query.from_user.id
    is_pm = query.message.chat.type == enums.ChatType.PRIVATE

    group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(group_id)
    if not group_data and not group_id.startswith("n_"):
        group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(f"n_{group_id}")
    if not group_data:
        from database.series_db import get_temp_request
        group_data = await get_temp_request(group_id)

    if not group_data and group_id.startswith("m_"):
        from database.series_db import get_super_movie
        from database.ia_filterdb import get_bulk_file_details
        mid = group_id[2:]
        m_doc = await get_super_movie(mid)
        if m_doc:
            f_ids = m_doc.get("file_ids", [])
            f_map = await get_bulk_file_details(f_ids) if f_ids else {}
            group_data = {
                "group_id": group_id,
                "title": m_doc.get("title") or m_doc.get("name") or "Movie",
                "year": str(m_doc.get("year", "N/A")),
                "poster": m_doc.get("poster"),
                "is_series": False,
                "file_ids": f_ids,
                "files": [f_map[fid] for fid in f_ids if fid in f_map],
                "user_id": user_id
            }
    elif not group_data and group_id.startswith("s_"):
        from database.series_db import get_series, sfiles_col
        from bson import ObjectId
        sid = group_id[2:]
        s_doc = await get_series(sid)
        if s_doc:
            s_files = []
            try:
                s_cursor = sfiles_col.find({"$or": [{"series_id": sid}, {"series_id": ObjectId(sid)} if ObjectId.is_valid(sid) else {"series_id": sid}]})
                s_files = await s_cursor.to_list(length=1000)
            except Exception:
                pass
            group_data = {
                "group_id": group_id,
                "title": s_doc.get("name") or s_doc.get("title") or "Series",
                "year": str(s_doc.get("year", "N/A")),
                "poster": s_doc.get("poster"),
                "is_series": True,
                "file_ids": [str(f.get("file_id")) for f in s_files if f.get("file_id")],
                "files": s_files,
                "user_id": user_id
            }

    if not is_pm and group_data:
        req_user_id = group_data.get("user_id") or group_data.get("requester_user_id")
        if req_user_id and str(user_id) != str(req_user_id):
            unauth_text = (
                "Perform the search yourself; do not simply click on a button generated by someone else's search.😁\n\n"
                "സ്വന്തം ആയി സെർച്ച് ചെയ്യുക. മറ്റുള്ളവർ സേർച്ച് ചയ്തു കിട്ടിയ ബട്ടൺ ക്ലിക്ക് ചയ്തു വരണ്ട ."
            )
            return await query.answer(unauth_text, show_alert=True)

    try:
        from utils import get_delivery_bot_username
        bot_username = get_delivery_bot_username()
    except Exception:
        bot_username = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    logger.info(f"[CHILD BOT GET_ALL_FILE] bot=@{bot_username} group_id={group_id} user_id={user_id} is_pm={is_pm}")

    # Ensure group_data is preserved in MongoDB for deep link retrieval
    if group_data:
        from database.series_db import save_temp_request
        try:
            await save_temp_request(group_id, group_data)
        except Exception:
            pass

    # Channel Ephemeral Delivery Mode: send Normal Filter files directly to configured channel (-1005641380494)
    from database.series_db import is_channel_ephemeral_delivery
    if group_data and await is_channel_ephemeral_delivery():
        raw_files = group_data.get("files", [])
        if not raw_files and group_data.get("file_ids"):
            from database.ia_filterdb import get_bulk_file_details
            fmap = await get_bulk_file_details(group_data["file_ids"])
            raw_files = [fmap[fid] for fid in group_data["file_ids"] if fid in fmap]
        if raw_files:
            from utils import trigger_channel_ephemeral_delivery
            await trigger_channel_ephemeral_delivery(
                client=client,
                query=query,
                user_id=user_id,
                files=raw_files,
                filter_type="series" if group_data.get("is_series") else "movie",
                title=group_data.get("title", "Movie"),
                year=str(group_data.get("year", "N/A")),
                season=group_data.get("season"),
                poster=group_data.get("poster"),
                metadata=group_data,
            )
            return

    if not is_pm:
        start_url = f"https://t.me/{bot_username}?start=norm_{group_id}"
        try:
            return await query.answer(url=start_url)
        except Exception as e:
            logger.warning(f"[NORM GETALL URL] query.answer(url=) failed: {e}. Falling back to button.")
            from utils import schedule_filter_message_delete, extract_query_chat_msg, is_ephemeral_message, send_ephemeral_group_message, schedule_ephemeral_message_delete
            q_cid, q_mid = extract_query_chat_msg(query)
            fb_mk = InlineKeyboardMarkup([[InlineKeyboardButton("📂 Open Bot", url=start_url)]])
            if q_cid and (getattr(query.message, "ephemeral_message_id", None) or is_ephemeral_message(q_cid, q_mid)):
                fb_msg = await send_ephemeral_group_message(
                    client=client,
                    chat_id=q_cid,
                    receiver_user_id=user_id,
                    text="📩 Open bot to get your files:",
                    reply_markup=fb_mk,
                    callback_query_id=query.id
                )
                if fb_msg and getattr(fb_msg, "id", None):
                    schedule_ephemeral_message_delete(client, q_cid, fb_msg.id, user_id, delay=60)
            else:
                fb_msg = await query.message.reply_text(
                    "📩 Open bot to get your files:",
                    reply_markup=fb_mk
                )
                if fb_msg:
                    schedule_filter_message_delete(client, fb_msg.chat.id, fb_msg.id, 60)
            return await query.answer()

    # User is in PM: Check Force Subscribe
    from info import AUTH_CHANNEL, REQUEST_TO_JOIN_MODE
    from utils import is_subscribed, get_fsub_invite_link
    import time

    if AUTH_CHANNEL and not await is_subscribed(client, user_id):
        invite_link = await get_fsub_invite_link(client, AUTH_CHANNEL, creates_join_request=REQUEST_TO_JOIN_MODE)
        if invite_link:
            btn_text = "📢 Send Join Request" if REQUEST_TO_JOIN_MODE else "📢 Join Channel"
            fsub_markup = InlineKeyboardMarkup([[InlineKeyboardButton(btn_text, url=invite_link)]])
            fsub_text = (
                "📢 <b>Join Request Required</b>\n\n"
                "ഫയലുകൾ ലഭിക്കുന്നതിന് താഴെ കാണുന്ന ബട്ടൺ ക്ലിക്ക് ചെയ്ത് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയക്കുക.\n\n"
                "<i>Please send a join request to our channel to receive the files.</i>"
            ) if REQUEST_TO_JOIN_MODE else (
                "📢 <b>Channel Subscription Required</b>\n\n"
                "ഫയലുകൾ ലഭിക്കുന്നതിന് താഴെ കാണുന്ന ബട്ടൺ ക്ലിക്ക് ചെയ്ത് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n\n"
                "<i>Please join our channel to receive the files.</i>"
            )
            fsub_msg = await client.send_message(
                chat_id=user_id,
                text=fsub_text,
                reply_markup=fsub_markup,
                parse_mode=enums.ParseMode.HTML
            )
            if not hasattr(temp, "PENDING_NORMAL_FSUB"):
                temp.PENDING_NORMAL_FSUB = {}
            temp.PENDING_NORMAL_FSUB[user_id] = {
                "group_id": group_id,
                "details_msg_id": query.message.id,
                "details_chat_id": query.message.chat.id,
                "fsub_msg_id": fsub_msg.id if fsub_msg else None,
                "fsub_chat_id": fsub_msg.chat.id if fsub_msg else user_id,
                "timestamp": time.time()
            }
            return await query.answer()

    # Check duplicate delivery
    if not hasattr(temp, "ACTIVE_NORMAL_DELIVERIES"):
        temp.ACTIVE_NORMAL_DELIVERIES = set()
    if user_id in temp.ACTIVE_NORMAL_DELIVERIES:
        return await query.answer("⚠️ File delivery is already in progress!", show_alert=True)

    try:
        await query.answer()
    except Exception:
        pass

    started = await start_normal_file_delivery_in_pm(client, user_id=user_id, norm_group_id=group_id, trigger_msg=query.message)
    if not started:
        await query.answer("⚠️ File delivery could not be started or is already running.", show_alert=True)


async def send_get_all_file_poster_in_pm(client: Client, user_id: int, group_data: dict, norm_group_id: str, message: Message = None) -> bool:
    """
    Renders and sends the authoritative 'Get All File' details poster in PM:
    - Poster photo
    - Metadata caption (File Name, Year, Languages, Release Date, Rating)
    - Buttons: [ ⌯⌲ Get All File ], [ ⚠ Disclaimer ]
    """
    from plugins.series import make_styled_button
    from utils import schedule_filter_message_delete

    details_caption, poster_url = await format_normal_filter_details_card(group_data)
    get_all_btn = make_styled_button("⌯⌲ Get All File", callback_data=f"norm_getall#{norm_group_id}", style="danger")
    disc_btn = make_styled_button("⚠ Disclaimer", callback_data="norm_disc", style="success")

    rows = [[get_all_btn]]
    if norm_group_id.startswith("m_"):
        mid = norm_group_id[2:]
        lang_btn = make_styled_button("🌐 Select Language", callback_data=f"mvlang#{mid}#None#{user_id}-0", style="primary")
        rows.append([lang_btn, disc_btn])
    elif norm_group_id.startswith("s_"):
        sid = norm_group_id[2:]
        lang_btn = make_styled_button("🌐 Select Language", callback_data=f"ser_lang#{sid}#None#{user_id}-0", style="primary")
        rows.append([lang_btn, disc_btn])
    else:
        rows.append([disc_btn])

    markup = InlineKeyboardMarkup(rows)

    target_poster = poster_url or group_data.get("poster")
    if not target_poster or str(target_poster).upper() == "N/A" or not str(target_poster).startswith("http"):
        try:
            from info import DEFAULT_POSTER
            target_poster = DEFAULT_POSTER
        except Exception:
            target_poster = "https://files.catbox.moe/zck4ym.jpg"

    if not hasattr(temp, "NORMAL_FILTER_GROUPS"):
        temp.NORMAL_FILTER_GROUPS = {}
    temp.NORMAL_FILTER_GROUPS[norm_group_id] = group_data
    try:
        from database.series_db import save_temp_request
        await save_temp_request(norm_group_id, group_data)
    except Exception:
        pass

    try:
        sent_msg = await client.send_photo(
            chat_id=user_id,
            photo=target_poster,
            caption=details_caption,
            reply_markup=markup,
            parse_mode=enums.ParseMode.HTML
        )
        schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=600)
        BUTTON_OWNERS[f"{sent_msg.chat.id}-{sent_msg.id}"] = user_id
        return True
    except Exception as pe:
        logger.warning(f"[GET ALL POSTER PHOTO ERROR] {pe}")
        try:
            sent_msg = await client.send_message(
                chat_id=user_id,
                text=details_caption,
                reply_markup=markup,
                parse_mode=enums.ParseMode.HTML
            )
            schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=600)
            BUTTON_OWNERS[f"{sent_msg.chat.id}-{sent_msg.id}"] = user_id
            return True
        except Exception as me:
            logger.error(f"[GET ALL POSTER MSG ERROR] {me}")
            return False


async def process_normal_filter_deeplink(client: Client, message: Message, norm_group_id: str, user_id: int = None) -> bool:
    """
    Handles /start norm_{group_id} in PM.
    - Searcher-only access verification.
    - Checks Force Subscribe (AUTH_CHANNEL).
    - Shows existing details message and '⌯⌲ Get All File' button in Child Bot PM.
    """
    bot_u = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "CHILD_U_NAME", "ChildBot")
    from database.series_db import get_temp_request
    group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(norm_group_id)
    if not group_data and not norm_group_id.startswith("n_"):
        group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(f"n_{norm_group_id}")
    if not group_data:
        group_data = await get_temp_request(norm_group_id)

    if not group_data:
        try:
            from database.ia_filterdb import get_file_details, get_search_results
            f_doc = await get_file_details(norm_group_id)
            if f_doc:
                fb_groups = build_normal_filter_groups([f_doc])
                if fb_groups:
                    group_data = fb_groups[0]
            else:
                clean_term = norm_group_id.replace("n_", "").replace("_", " ").strip()
                if clean_term:
                    fb_files, _, _ = await get_search_results(chat_id=0, query=clean_term.lower(), max_results=50, offset=0, filter=True)
                    if fb_files:
                        fb_groups = build_normal_filter_groups(fb_files, query_text=clean_term)
                        if fb_groups:
                            group_data = fb_groups[0]
        except Exception:
            pass

    if not group_data:
        logger.warning(f"[CHILD BOT DEEPLINK FAILED] bot=@{bot_u} group_id={norm_group_id} not found in memory or DB")
        if message:
            await message.reply_text("<b>❌ Requested filter files were not found or have expired.</b>")
        return False

    clicked_user_id = user_id or (message.from_user.id if message and message.from_user else (message.chat.id if message and message.chat else None))

    # 1. Access Control: Searcher Only Check (in Groups)
    if message and message.chat and message.chat.type != enums.ChatType.PRIVATE:
        req_user_id = group_data.get("user_id") or group_data.get("requester_user_id")
        if req_user_id and clicked_user_id and str(clicked_user_id) != str(req_user_id):
            unauth_text = (
                "Perform the search yourself; do not simply click on a button generated by someone else's search.😁\n\n"
                "സ്വന്തം ആയി സെർച്ച് ചെയ്യുക. മറ്റുള്ളവർ സേർച്ച് ചയ്തു കിട്ടിയ ബട്ടൺ ക്ലിക്ക് ചയ്തു വരണ്ട ."
            )
            try:
                from utils import schedule_filter_message_delete
                unauth_msg = await message.reply_text(unauth_text)
                if unauth_msg:
                    schedule_filter_message_delete(client, unauth_msg.chat.id, unauth_msg.id, delay=20)
            except Exception:
                pass
            return False

    # 2. Force Sub (Join Request) Check
    from info import AUTH_CHANNEL, REQUEST_TO_JOIN_MODE
    from utils import is_subscribed, get_fsub_invite_link, schedule_filter_message_delete
    import time

    if AUTH_CHANNEL and clicked_user_id and not await is_subscribed(client, clicked_user_id):
        invite_link = await get_fsub_invite_link(client, AUTH_CHANNEL, creates_join_request=REQUEST_TO_JOIN_MODE)
        if invite_link:
            btn_text = "📢 Send Join Request" if REQUEST_TO_JOIN_MODE else "📢 Join Channel"
            fsub_markup = InlineKeyboardMarkup([[InlineKeyboardButton(btn_text, url=invite_link)]])
            fsub_text = (
                "📢 <b>Join Request Required</b>\n\n"
                "ഫയലുകൾ ലഭിക്കുന്നതിന് താഴെ കാണുന്ന ബട്ടൺ ക്ലിക്ക് ചെയ്ത് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയക്കുക.\n\n"
                "<i>Please send a join request to our channel to receive the files.</i>"
            ) if REQUEST_TO_JOIN_MODE else (
                "📢 <b>Channel Subscription Required</b>\n\n"
                "ഫയലുകൾ ലഭിക്കുന്നതിന് താഴെ കാണുന്ന ബട്ടൺ ക്ലിക്ക് ചെയ്ത് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n\n"
                "<i>Please join our channel to receive the files.</i>"
            )
            fsub_msg = await client.send_message(
                chat_id=clicked_user_id,
                text=fsub_text,
                reply_markup=fsub_markup,
                parse_mode=enums.ParseMode.HTML
            )
            if not hasattr(temp, "PENDING_NORMAL_FSUB"):
                temp.PENDING_NORMAL_FSUB = {}
            temp.PENDING_NORMAL_FSUB[clicked_user_id] = {
                "group_id": norm_group_id,
                "details_msg_id": message.id if message else None,
                "details_chat_id": message.chat.id if message else clicked_user_id,
                "fsub_msg_id": fsub_msg.id if fsub_msg else None,
                "fsub_chat_id": fsub_msg.chat.id if fsub_msg else clicked_user_id,
                "timestamp": time.time()
            }
            logger.info(f"[CHILD BOT FSUB REQUIRED] bot=@{bot_u} user_id={clicked_user_id} group_id={norm_group_id}")
            return False

    # 3. Render Details Poster with '⌯⌲ Get All File' Button in PM
    logger.info(f"[CHILD BOT SHOW GET ALL POSTER] bot=@{bot_u} user_id={clicked_user_id} group_id={norm_group_id}")
    return await send_get_all_file_poster_in_pm(client, user_id=clicked_user_id, group_data=group_data, norm_group_id=norm_group_id, message=message)


async def trigger_normal_fsub_approved_delivery(client: Client, user_id: int, pending_norm: dict):
    """
    Called automatically when a user sends a Join Request to AUTH_CHANNEL.
    Deletes both the Get All File (details) message and the Join Request message,
    then begins delivering the requested normal filter files.
    """
    group_id = pending_norm.get("group_id")
    if not group_id:
        return

    # Deliver using Child Bot if available
    deliv_client = getattr(temp, "CHILD_BOT", None) or client

    if not hasattr(temp, "ACTIVE_NORMAL_DELIVERIES"):
        temp.ACTIVE_NORMAL_DELIVERIES = set()

    if user_id in temp.ACTIVE_NORMAL_DELIVERIES:
        return

    temp.ACTIVE_NORMAL_DELIVERIES.add(user_id)

    # 1. Delete details message (Get All File msg)
    det_msg_id = pending_norm.get("details_msg_id")
    det_chat_id = pending_norm.get("details_chat_id", user_id)
    if det_msg_id:
        try:
            await deliv_client.delete_messages(chat_id=det_chat_id, message_ids=det_msg_id)
        except Exception as de:
            logger.warning(f"[NORMAL FSUB DELETE DET MSG ERROR] {de}")

    # 2. Delete join request message
    fsub_msg_id = pending_norm.get("fsub_msg_id")
    fsub_chat_id = pending_norm.get("fsub_chat_id", user_id)
    if fsub_msg_id:
        try:
            await deliv_client.delete_messages(chat_id=fsub_chat_id, message_ids=fsub_msg_id)
        except Exception as fe:
            logger.warning(f"[NORMAL FSUB DELETE FSUB MSG ERROR] {fe}")

    # 3. Send Stop Files control message and deliver files
    import uuid
    session_id = f"normdel_{user_id}_{uuid.uuid4().hex[:6]}"
    if not hasattr(temp, "NORMAL_DELIVERY_SESSIONS"):
        temp.NORMAL_DELIVERY_SESSIONS = {}

    temp.NORMAL_DELIVERY_SESSIONS[session_id] = {
        "cancelled": False,
        "user_id": user_id,
        "group_id": group_id
    }

    from plugins.series import make_styled_button, apply_pm_styled_reply_markup
    stop_btn = make_styled_button("🛑 Stop Files", callback_data=f"norm_stop#{session_id}", style="danger")
    stop_markup = InlineKeyboardMarkup([[stop_btn]])

    ctrl_text = format_delivery_control_message(0, 0)
    try:
        ctrl_msg = await deliv_client.send_message(
            chat_id=user_id,
            text=ctrl_text,
            reply_markup=stop_markup,
            parse_mode=enums.ParseMode.HTML
        )
        if ctrl_msg:
            try:
                asyncio.create_task(apply_pm_styled_reply_markup(deliv_client, user_id, ctrl_msg.id, stop_markup))
            except Exception:
                pass

        # Pin the delivery control message in PM
        try:
            await ctrl_msg.pin(both_sides=True)
        except Exception:
            try:
                await deliv_client.pin_chat_message(chat_id=user_id, message_id=ctrl_msg.id, both_sides=True)
            except Exception:
                try:
                    await deliv_client.pin_chat_message(chat_id=user_id, message_id=ctrl_msg.id)
                except Exception as pe:
                    logger.debug(f"[PIN CTRL MSG ERROR] {pe}")

        temp.NORMAL_DELIVERY_SESSIONS[session_id]["ctrl_msg_id"] = ctrl_msg.id
        temp.NORMAL_DELIVERY_SESSIONS[session_id]["chat_id"] = ctrl_msg.chat.id

        asyncio.create_task(
            execute_normal_group_file_delivery(
                client=deliv_client,
                user_id=user_id,
                group_id=group_id,
                session_id=session_id,
                ctrl_msg=ctrl_msg
            )
        )
    except Exception as ce:
        logger.error(f"[NORMAL FSUB START DELIVERY ERROR] {ce}")
        getattr(temp, "ACTIVE_NORMAL_DELIVERIES", set()).discard(user_id)


@Client.on_callback_query(filters.regex(r"^norm_stop#"), group=-20)
async def cb_norm_stop_files(client: Client, query: CallbackQuery):
    parts = query.data.split("#")
    if len(parts) < 2:
        return await query.answer()
    session_id = parts[1]
    user_id = query.from_user.id

    sess = getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).get(session_id)
    if not sess:
        active_sid = getattr(temp, "USER_ACTIVE_DELIVERY_SESSIONS", {}).get(user_id)
        if active_sid:
            sess = getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).get(active_sid)

    if sess:
        sess["cancelled"] = True

    # Cancel all active delivery sessions belonging to this user
    for sid, s in list(getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).items()):
        if s.get("user_id") == user_id:
            s["cancelled"] = True
            kb_msg_id = s.get("kb_msg_id")
            if kb_msg_id:
                try:
                    await client.delete_messages(chat_id=user_id, message_ids=kb_msg_id)
                except Exception:
                    pass

    getattr(temp, "ACTIVE_NORMAL_DELIVERIES", set()).discard(user_id)
    if hasattr(temp, "USER_ACTIVE_DELIVERY_SESSIONS"):
        temp.USER_ACTIVE_DELIVERY_SESSIONS.pop(user_id, None)

    logger.info(f"[CHILD BOT STOP CLICKED] session_id={session_id} user_id={user_id}")
    await query.answer("🛑 Stopping file delivery...", show_alert=False)

    if query.message:
        try:
            await client.unpin_chat_message(chat_id=user_id, message_id=query.message.id)
        except Exception:
            pass
        try:
            await query.message.delete()
        except Exception:
            pass

    try:
        stop_notice = await client.send_message(
            chat_id=user_id,
            text="<i>🛑 File delivery stopped.\n\nഫയൽ അയക്കുന്നത് നിർത്തിയിരിക്കുന്നു.</i>",
            reply_markup=ReplyKeyboardRemove(remove_keyboard=True),
            parse_mode=enums.ParseMode.HTML
        )
        if stop_notice:
            from utils import schedule_filter_message_delete
            schedule_filter_message_delete(client, user_id, stop_notice.id, delay=15)
    except Exception as e:
        logger.warning(f"[STOP NOTICE SEND ERROR] {e}")


@Client.on_message(filters.regex(r"(?i)(🛑|🔴|stop\s*files|^stop$)") & filters.private, group=-25)
async def handle_stop_delivery_reply_button(client: Client, message: Message):
    """
    Catches the bottom ReplyKeyboardMarkup '🛑 Stop Files' button press.
    Immediately halts any active delivery session for this user and removes the bottom keyboard.
    """
    user_id = message.from_user.id if message.from_user else message.chat.id
    logger.info(f"[CHILD BOT STOP BUTTON PRESSED] user_id={user_id}")

    # Cancel all delivery sessions belonging to this user
    for sid, s in list(getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).items()):
        if s.get("user_id") == user_id:
            s["cancelled"] = True
            ctrl_msg_id = s.get("ctrl_msg_id")
            if ctrl_msg_id:
                try:
                    await client.unpin_chat_message(chat_id=user_id, message_id=ctrl_msg_id)
                except Exception:
                    pass
                try:
                    await client.delete_messages(chat_id=user_id, message_ids=ctrl_msg_id)
                except Exception:
                    pass
            kb_msg_id = s.get("kb_msg_id")
            if kb_msg_id:
                try:
                    await client.delete_messages(chat_id=user_id, message_ids=kb_msg_id)
                except Exception:
                    pass

    getattr(temp, "ACTIVE_NORMAL_DELIVERIES", set()).discard(user_id)
    if hasattr(temp, "USER_ACTIVE_DELIVERY_SESSIONS"):
        temp.USER_ACTIVE_DELIVERY_SESSIONS.pop(user_id, None)

    try:
        await message.delete()
    except Exception:
        pass

    try:
        stop_notice = await client.send_message(
            chat_id=user_id,
            text="<i>🛑 File delivery stopped.\n\nഫയൽ അയക്കുന്നത് നിർത്തിയിരിക്കുന്നു.</i>",
            reply_markup=ReplyKeyboardRemove(remove_keyboard=True),
            parse_mode=enums.ParseMode.HTML
        )
        if stop_notice:
            from utils import schedule_filter_message_delete
            schedule_filter_message_delete(client, user_id, stop_notice.id, delay=15)
    except Exception as e:
        logger.warning(f"[STOP NOTICE SEND ERROR] {e}")

    try:
        from pyrogram import StopPropagation
        raise StopPropagation
    except ImportError:
        pass


async def execute_normal_group_file_delivery(client: Client, user_id: int, group_id: str, session_id: str, ctrl_msg: Message):
    """
    Delivers each file in the selected Normal/Legacy group sequentially with custom formatted captions.
    Updates the pinned control message with dynamic loading/progress bar after each file.
    Each file message automatically deletes after 600 seconds (10 minutes).
    Stops immediately if user clicks the Stop Files button.
    Includes diagnostic logs and a reliable relay fallback if direct send_cached_media fails.
    """
    delivered_count = 0
    total_files = 0
    ctrl_msg_id = getattr(ctrl_msg, "id", None)
    from utils import get_async_file_delete_info
    del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
    try:
        bot_username = getattr(getattr(client, "me", None), "username", None)
        if not bot_username:
            from utils import get_child_bot_username
            bot_username = get_child_bot_username()
        if bot_username:
            bot_username = str(bot_username).lstrip("@")
        else:
            bot_username = "Bot"

        group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(group_id)
        if not group_data and not group_id.startswith("n_"):
            group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(f"n_{group_id}")
        if not group_data:
            from database.series_db import get_temp_request
            group_data = await get_temp_request(group_id)

        if not group_data:
            logger.warning(f"[CHILD BOT DELIVERY ERROR] bot=@{bot_username} group_id={group_id} not found in memory or DB")
            await ctrl_msg.reply_text("❌ Files not found or expired.")
            return

        raw_files = group_data.get("files", [])
        if not raw_files and group_data.get("file_ids"):
            from database.ia_filterdb import get_bulk_file_details
            fmap = await get_bulk_file_details(group_data["file_ids"])
            raw_files = [fmap[fid] for fid in group_data["file_ids"] if fid in fmap]

        if not raw_files:
            logger.warning(f"[CHILD BOT DELIVERY ERROR] bot=@{bot_username} group_id={group_id} has no raw files")
            await ctrl_msg.reply_text("❌ No files available in this group.")
            return

        resolved_files = []
        for item in raw_files:
            if isinstance(item, dict):
                resolved_files.append(item)
            elif isinstance(item, str):
                from database.ia_filterdb import get_file_details
                fdoc = await get_file_details(item)
                if fdoc:
                    resolved_files.append(fdoc)

        total_files = len(resolved_files)
        if total_files == 0:
            logger.warning(f"[CHILD BOT DELIVERY ERROR] bot=@{bot_username} group_id={group_id} resolved_files is empty")
            await ctrl_msg.reply_text("❌ No files available in this group.")
            return

        # If series, sort numerically
        if group_data.get("is_series"):
            def _get_ep_sort_key(f):
                if isinstance(f, dict):
                    ep_val = f.get("episode")
                    if ep_val is not None:
                        try:
                            return (int(ep_val), 0)
                        except Exception:
                            pass
                    fname = f.get("file_name", "")
                    from plugins.series import _extract_episode_number
                    ep_num = _extract_episode_number(fname)
                    if ep_num is not None:
                        return (int(ep_num), 0)
                return (9999, str(f))
            sorted_files = sorted(resolved_files, key=_get_ep_sort_key)
        else:
            sorted_files = resolved_files

        from utils import get_size, schedule_filter_message_delete

        logger.info(f"[CHILD BOT DELIVERY START] bot=@{bot_username} session_id={session_id} user_id={user_id} group_id={group_id} total_files={total_files}")

        from plugins.series import make_styled_button, apply_pm_styled_reply_markup
        stop_btn = make_styled_button("🛑 Stop Files", callback_data=f"norm_stop#{session_id}", style="danger")
        stop_markup = InlineKeyboardMarkup([[stop_btn]])

        # Update initial progress in pinned control message
        try:
            await ctrl_msg.edit_text(
                text=format_delivery_control_message(0, total_files),
                reply_markup=stop_markup,
                parse_mode=enums.ParseMode.HTML
            )
            try:
                asyncio.create_task(apply_pm_styled_reply_markup(client, user_id, ctrl_msg.id, stop_markup))
            except Exception:
                pass
        except Exception:
            pass

        for idx, f in enumerate(sorted_files, 1):
            sess = getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).get(session_id, {})
            if sess.get("cancelled"):
                logger.info(f"[CHILD BOT DELIVERY CANCELLED] session_id={session_id} stopped at {idx-1}/{total_files}")
                break

            fname = f.get("file_name", "File")
            fsize = f.get("file_size", 0)
            fsize_str = get_size(fsize)

            caption = (
                f"<i>\n"
                f"𖡡 File Name: {html.escape(str(fname))}\n"
                f"𖡡 File Size: {html.escape(str(fsize_str))}\n"
                f"𖡡 Total File: {idx}/{total_files}\n\n"
                f"@{html.escape(str(bot_username))}\n"
                f"</i>\n"
                f"<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
            )

            fid = f.get("file_id")
            if not fid:
                raw_fid = f.get("_id")
                if raw_fid:
                    from database.ia_filterdb import get_file_details
                    fdoc = await get_file_details(str(raw_fid))
                    if fdoc and fdoc.get("file_id"):
                        fid = fdoc["file_id"]

            if fid:
                from utils import send_file_to_user_distributed
                sent_f = await send_file_to_user_distributed(
                    client=client,
                    user_id=user_id,
                    file_id=str(fid),
                    caption=caption,
                    reply_markup=stop_markup,
                    chat_id_coord=f.get("chat_id"),
                    message_id_coord=f.get("message_id"),
                    reply_to_message_id=ctrl_msg_id,
                    auto_delete_delay=del_sec
                )

                if sent_f and getattr(sent_f, "id", None):
                    delivered_count += 1
                    logger.info(f"[CHILD BOT FILE SENT] idx={idx}/{total_files} file_id={fid} user_id={user_id} sent_msg_id={sent_f.id}")
                    schedule_filter_message_delete(client, user_id, sent_f.id, delay=del_sec)
                    try:
                        asyncio.create_task(apply_pm_styled_reply_markup(client, user_id, sent_f.id, stop_markup))
                    except Exception:
                        pass

                    # Update loading/progress bar on pinned control message
                    if not sess.get("cancelled"):
                        try:
                            await ctrl_msg.edit_text(
                                text=format_delivery_control_message(delivered_count, total_files),
                                reply_markup=stop_markup,
                                parse_mode=enums.ParseMode.HTML
                            )
                            try:
                                asyncio.create_task(apply_pm_styled_reply_markup(client, user_id, ctrl_msg.id, stop_markup))
                            except Exception:
                                pass
                        except MessageNotModified:
                            pass
                        except Exception as ee:
                            logger.debug(f"[PROGRESS EDIT ERROR] {ee}")
                else:
                    logger.error(f"[CHILD BOT FILE NOT SENT] idx={idx}/{total_files} file_id={fid} user_id={user_id}")

            await asyncio.sleep(0.6)

            if sess.get("cancelled"):
                logger.info(f"[CHILD BOT DELIVERY CANCELLED] session_id={session_id} stopped at {idx}/{total_files}")
                break

        logger.info(f"[CHILD BOT DELIVERY COMPLETED] session_id={session_id} user_id={user_id} delivered={delivered_count}/{total_files}")

        # Unpin ctrl_msg before concluding
        if ctrl_msg_id:
            try:
                await client.unpin_chat_message(chat_id=user_id, message_id=ctrl_msg_id)
            except Exception:
                pass

        sess = getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).get(session_id, {})
        kb_msg_id = sess.get("kb_msg_id") if sess else None
        if kb_msg_id:
            try:
                await client.delete_messages(chat_id=user_id, message_ids=kb_msg_id)
            except Exception:
                pass

        if not sess.get("cancelled") and delivered_count > 0:
            try:
                await ctrl_msg.delete()
            except Exception:
                pass

            quote_notice = (
                "<blockquote>"
                "<b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\n"
                f"ᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n"
                "<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b>"
                "</blockquote>"
            )
            try:
                notice_msg = await client.send_message(
                    chat_id=user_id,
                    text=quote_notice,
                    reply_markup=ReplyKeyboardRemove(remove_keyboard=True),
                    parse_mode=enums.ParseMode.HTML
                )
                if notice_msg:
                    schedule_filter_message_delete(client, user_id, notice_msg.id, delay=del_sec)
            except Exception as ne:
                logger.warning(f"[NORMAL END NOTICE ERROR] {ne}")
        else:
            try:
                await client.send_message(
                    chat_id=user_id,
                    text="<i>🛑 File delivery finished.</i>" if not sess.get("cancelled") else "<i>🛑 File delivery stopped.</i>",
                    reply_markup=ReplyKeyboardRemove(remove_keyboard=True),
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                pass

    finally:
        getattr(temp, "ACTIVE_NORMAL_DELIVERIES", set()).discard(user_id)
        if hasattr(temp, "USER_ACTIVE_DELIVERY_SESSIONS"):
            temp.USER_ACTIVE_DELIVERY_SESSIONS.pop(user_id, None)
        if hasattr(temp, "NORMAL_DELIVERY_SESSIONS"):
            temp.NORMAL_DELIVERY_SESSIONS.pop(session_id, None)


@Client.on_message(filters.command(["ano", "announce", "anomov", "anoser"]) & filters.incoming, group=-5)
async def cmd_normal_filter_announce(client: Client, message: Message):
    """
    Announces a Normal Filter movie/series to the connected Announcement Channel.
    Supported usages:
    1. Reply /ano to a Normal Filter details card.
    2. Directly type /ano <movie_or_series_name>
    Includes the movie poster, details caption, and deep-link download button.
    """
    from info import ADMINS, AUTH_USERS
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    is_authorized = False
    try:
        from plugins.series import _is_admin
        is_authorized = _is_admin(uid)
    except Exception:
        pass
    if not is_authorized:
        admin_set = set(ADMINS or []) | set(AUTH_USERS or [])
        if uid in admin_set or str(uid) in [str(x) for x in admin_set]:
            is_authorized = True
    if not is_authorized:
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    args = message.text.split(None, 1) if message.text else []
    query_arg = args[1].strip() if len(args) > 1 else ""
    reply_to = message.reply_to_message

    if not reply_to and not query_arg:
        return await message.reply_text(
            "⚠️ <b>Usage:</b>\n\n"
            "• <code>/ano &lt;Movie or Series Name&gt;</code>\n"
            "• Or reply <code>/ano</code> to any Movie/Series details message.\n\n"
            "<i>ഉദാഹരണം: <code>/ano Tik Tik Tik</code></i>",
            parse_mode=enums.ParseMode.HTML
        )

    from database.series_db import get_announcement_channel, save_temp_request
    channel_id = await get_announcement_channel()
    if not channel_id:
        return await message.reply_text(
            "⚠️ <b>Announcement channel is not configured!</b>\n\n"
            "Use <code>/add_ano &lt;channel_id&gt;</code> to set the announcement channel.",
            parse_mode=enums.ParseMode.HTML
        )

    # Mode A: User provided search query directly (e.g. /ano Tik Tik Tik)
    if query_arg and not reply_to:
        status_msg = await message.reply_text(f"🔍 <i>Searching for '{html.escape(query_arg)}' to announce...</i>", parse_mode=enums.ParseMode.HTML)

        # 1. Search Super Filter (Super Movies & Super Series) first
        try:
            from database.series_db import search_super_movies, search_series, clean_series_title, normalize_search_text
            from plugins.series import announce_filter_created
            clean_q = clean_series_title(query_arg)
            super_movies, series_list = await asyncio.gather(
                search_super_movies(query_arg),
                search_series(clean_q)
            )
            valid_movies = [m for m in super_movies if m.get("file_ids") or m.get("coming_soon") or m.get("status") == "coming_soon"]
            super_matches = []
            for m in valid_movies:
                super_matches.append(("movie", str(m["_id"]), m.get("title", "Movie"), str(m.get("year", "N/A"))))
            for s in series_list:
                super_matches.append(("series", str(s["_id"]), s.get("name", "Series"), str(s.get("year", "N/A"))))

            if super_matches:
                selected = None
                if len(super_matches) == 1:
                    selected = super_matches[0]
                else:
                    q_norm = normalize_search_text(clean_q)
                    exact_matches = [m for m in super_matches if normalize_search_text(clean_series_title(m[2])) == q_norm]
                    if len(exact_matches) == 1:
                        selected = exact_matches[0]

                if selected:
                    ftype, fid, ftitle, fyear = selected
                    ok = await announce_filter_created(client, filter_type=ftype, filter_id=fid, force=True)
                    if ok:
                        post_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}" if str(channel_id).startswith("-100") else ""
                        link_info = f"\n🔗 <a href='{post_link}'>View Channel</a>" if post_link else ""
                        return await status_msg.edit_text(
                            f"✅ <b>Super Filter Announcement posted successfully!</b>\n\n"
                            f"{'📺' if ftype == 'series' else '🎬'} <b>Title:</b> <code>{html.escape(str(ftitle))}</code> ({html.escape(str(fyear))})\n"
                            f"📢 <b>Channel:</b> <code>{channel_id}</code>{link_info}",
                            parse_mode=enums.ParseMode.HTML,
                            disable_web_page_preview=True
                        )
                    else:
                        return await status_msg.edit_text("❌ <b>Failed to post announcement.</b> Please ensure the bot is an admin in the channel.", parse_mode=enums.ParseMode.HTML)
                else:
                    btns = []
                    for ftype, fid, ftitle, fyear in super_matches[:10]:
                        icon = "📺" if ftype == "series" else "🎬"
                        y_disp = f" ({fyear})" if fyear and fyear != "N/A" else ""
                        btns.append([InlineKeyboardButton(f"{icon} {ftitle}{y_disp}", callback_data=f"mano_pick#{ftype}#{fid}")])
                    return await status_msg.edit_text(
                        f"📢 <b>Multiple Super Filters found for '<code>{html.escape(query_arg)}</code>':</b>\n\nSelect which one to announce:",
                        reply_markup=InlineKeyboardMarkup(btns),
                        parse_mode=enums.ParseMode.HTML
                    )
        except Exception as s_err:
            logger.warning(f"[ANO SUPER SEARCH ERROR] {s_err}")

        # 2. Fallback to Normal Filter search if not in Super Filter
        from database.ia_filterdb import get_search_results
        files, _, _ = await get_search_results(chat_id=0, query=query_arg, max_results=50, filter=True)
        if not files:
            return await status_msg.edit_text(f"❌ <b>No files found for:</b> <code>{html.escape(query_arg)}</code>", parse_mode=enums.ParseMode.HTML)

        groups = build_normal_filter_groups(files, query_text=query_arg)
        if not groups:
            return await status_msg.edit_text(f"❌ <b>Could not build details card for:</b> <code>{html.escape(query_arg)}</code>", parse_mode=enums.ParseMode.HTML)

        target_grp = groups[0]
        ok = await dispatch_normal_filter_announcement(
            client=client,
            title=target_grp.get("title", query_arg),
            year=str(target_grp.get("year", "N/A")),
            channel_id=channel_id
        )
        if ok:
            post_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}" if str(channel_id).startswith("-100") else ""
            link_info = f"\n🔗 <a href='{post_link}'>View Channel</a>" if post_link else ""
            return await status_msg.edit_text(
                f"✅ <b>Announcement posted successfully!</b>\n\n"
                f"🎬 <b>Title:</b> <code>{html.escape(target_grp.get('title', query_arg))}</code>\n"
                f"📢 <b>Channel:</b> <code>{channel_id}</code>{link_info}",
                parse_mode=enums.ParseMode.HTML,
                disable_web_page_preview=True
            )
        else:
            return await status_msg.edit_text("❌ <b>Failed to post announcement.</b> Please ensure the bot is an admin in the channel.", parse_mode=enums.ParseMode.HTML)

    # Mode B: User replied to a details card
    # 0. Check if replied message is a Super Movie / Super Series card first
    super_type = None
    super_id = None
    reply_msg_key = f"{reply_to.chat.id}-{reply_to.id}"

    if reply_to.reply_markup and reply_to.reply_markup.inline_keyboard:
        for row in reply_to.reply_markup.inline_keyboard:
            for btn in row:
                cb = getattr(btn, "callback_data", "") or ""
                url = getattr(btn, "url", "") or ""
                if cb.startswith(("sug_mov#", "emov#ano#", "emovie_select#")):
                    super_type = "movie"
                    super_id = cb.split("#")[-1] if cb.startswith("emovie_select#") else cb.split("#")[1]
                    break
                elif cb.startswith(("sug_ser#", "edser#ano#", "ser_lang#", "ser_season#", "ser_qual#", "ser_back#")):
                    super_type = "series"
                    super_id = cb.split("#")[1]
                    break
                elif cb.startswith("cs#"):
                    c_parts = cb.split("#")
                    if len(c_parts) >= 3 and c_parts[1] in ("movie", "series"):
                        super_type = c_parts[1]
                        super_id = c_parts[2]
                        break
                elif cb.startswith(("mvlang#", "movie_lang#", "mvqual#", "movie_quality#", "mvsub#", "movie_sub#", "mvback#", "movie_back#")):
                    m_key = cb.split("#")[1]
                    m_state = getattr(temp, "MOVIE_STATE", {}).get(m_key) or getattr(temp, "MOVIE_STATE", {}).get(reply_msg_key)
                    if m_state and m_state.get("movie_id"):
                        super_type = "movie"
                        super_id = str(m_state["movie_id"])
                        break
                elif "start=movie_" in url:
                    super_type = "movie"
                    super_id = url.split("start=movie_", 1)[1].split("&")[0].strip()
                    break
                elif "start=series_" in url:
                    super_type = "series"
                    super_id = url.split("start=series_", 1)[1].split("&")[0].strip()
                    break
            if super_id:
                break

    if not super_id:
        m_state = getattr(temp, "MOVIE_STATE", {}).get(reply_msg_key)
        if m_state and m_state.get("movie_id"):
            super_type = "movie"
            super_id = str(m_state["movie_id"])

    if super_type and super_id:
        from plugins.series import announce_filter_created
        ok = await announce_filter_created(client, filter_type=super_type, filter_id=str(super_id), force=True)
        if ok:
            post_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}" if str(channel_id).startswith("-100") else ""
            link_info = f"\n🔗 <a href='{post_link}'>View Channel</a>" if post_link else ""
            return await message.reply_text(
                f"✅ <b>Super Filter Announcement posted successfully!</b>\n\n"
                f"📢 <b>Channel:</b> <code>{channel_id}</code>{link_info}",
                parse_mode=enums.ParseMode.HTML,
                disable_web_page_preview=True
            )
        else:
            return await message.reply_text("❌ <b>Failed to post announcement.</b> Please ensure the bot is an admin in the channel.", parse_mode=enums.ParseMode.HTML)

    # 1. Extract norm_group_id from replied message's inline keyboard or callback_data
    norm_group_id = None
    group_data = None

    if reply_to.reply_markup and reply_to.reply_markup.inline_keyboard:
        for row in reply_to.reply_markup.inline_keyboard:
            for btn in row:
                cb = getattr(btn, "callback_data", "") or ""
                url = getattr(btn, "url", "") or ""
                if cb.startswith("norm_getall#"):
                    norm_group_id = cb.split("#")[1]
                    break
                elif cb.startswith("norm_grp#"):
                    norm_group_id = cb.split("#")[1]
                    break
                elif "start=norm_" in url:
                    norm_group_id = url.split("start=norm_", 1)[1].split("&")[0].strip()
                    break
            if norm_group_id:
                break

    if norm_group_id:
        group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(norm_group_id)
        if not group_data and not norm_group_id.startswith("n_"):
            group_data = getattr(temp, "NORMAL_FILTER_GROUPS", {}).get(f"n_{norm_group_id}")
        if not group_data:
            from database.series_db import get_temp_request
            group_data = await get_temp_request(norm_group_id)

    # 3. Determine bot username for deep link
    from utils import get_child_bot_username
    bot_username = get_child_bot_username()
    if not bot_username:
        bot_username = getattr(getattr(client, "me", None), "username", None)
    if bot_username:
        bot_username = str(bot_username).lstrip("@")
    else:
        bot_username = "Bot"

    # If norm_group_id was found and group_data exists, ensure it's saved in DB for deep links
    if norm_group_id and group_data:
        try:
            await save_temp_request(norm_group_id, group_data)
            await save_temp_request(f"n_{norm_group_id}", group_data)
        except Exception:
            pass

    # Build deep link & button
    from info import ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT, ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE
    btn_text = ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT or "ԃσɯɳʅσαԃ ɱσʋιҽ"
    btn_style = ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE or "primary"

    if norm_group_id:
        start_link = f"https://t.me/{bot_username}?start=norm_{norm_group_id}"
    elif group_data and group_data.get("title"):
        title_slug = group_data["title"].replace(" ", "_")
        start_link = f"https://t.me/{bot_username}?start=getme_{title_slug}"
    else:
        start_link = f"https://t.me/{bot_username}"

    from plugins.series import make_styled_button
    download_btn = make_styled_button(btn_text, url=start_link, style=btn_style)
    markup = InlineKeyboardMarkup([[download_btn]])

    # Extract caption & photo
    caption_text = reply_to.caption or reply_to.text or ""
    if not caption_text and group_data:
        caption_text, _ = await format_normal_filter_details_card(group_data)

    photo_id = None
    if reply_to.photo:
        photo_id = reply_to.photo.file_id

    # 4. Post announcement to channel
    # Send divider sticker before posting announcement
    try:
        from plugins.series import send_announcement_sticker
        await send_announcement_sticker(client, channel_id)
        await asyncio.sleep(0.5)
    except Exception as se:
        logger.warning(f"[ANNOUNCEMENT STICKER ANO ERROR] {se}")

    sent_msg = None
    try:
        if photo_id:
            sent_msg = await client.send_photo(
                chat_id=channel_id,
                photo=photo_id,
                caption=caption_text,
                reply_markup=markup,
                parse_mode=enums.ParseMode.HTML
            )
        else:
            sent_msg = await client.send_message(
                chat_id=channel_id,
                text=caption_text,
                reply_markup=markup,
                parse_mode=enums.ParseMode.HTML
            )
    except Exception as e:
        logger.error(f"[ANNOUNCEMENT SEND ERROR] {e}")
        main_bot = getattr(temp, "BOT", None)
        if main_bot and client != main_bot:
            try:
                if photo_id:
                    sent_msg = await main_bot.send_photo(
                        chat_id=channel_id,
                        photo=photo_id,
                        caption=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                else:
                    sent_msg = await main_bot.send_message(
                        chat_id=channel_id,
                        text=caption_text,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
            except Exception as me:
                logger.error(f"[MAIN BOT ANNOUNCEMENT SEND ERROR] {me}")
                return await message.reply_text(f"❌ <b>Failed to post announcement:</b> <code>{html.escape(str(me))}</code>", parse_mode=enums.ParseMode.HTML)
        else:
            return await message.reply_text(f"❌ <b>Failed to post announcement:</b> <code>{html.escape(str(e))}</code>", parse_mode=enums.ParseMode.HTML)

    post_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}/{sent_msg.id}" if str(channel_id).startswith("-100") else ""
    link_info = f"\n🔗 <a href='{post_link}'>View Post</a>" if post_link else ""
    await message.reply_text(
        f"✅ <b>Announcement posted successfully!</b>\n\n"
        f"📢 <b>Channel:</b> <code>{channel_id}</code>{link_info}",
        parse_mode=enums.ParseMode.HTML,
        disable_web_page_preview=True
    )


@Client.on_callback_query(filters.regex(r"^mano_pick#"), group=-15)
async def cb_manual_ano_pick(client: Client, query: CallbackQuery):
    from info import ADMINS, AUTH_USERS
    uid = query.from_user.id if query.from_user else 0
    is_authorized = False
    try:
        from plugins.series import _is_admin
        is_authorized = _is_admin(uid)
    except Exception:
        pass
    if not is_authorized:
        admin_set = set(ADMINS or []) | set(AUTH_USERS or [])
        if uid in admin_set or str(uid) in [str(x) for x in admin_set]:
            is_authorized = True
    if not is_authorized:
        return await query.answer("❌ Not authorized.", show_alert=True)

    parts = query.data.split("#")
    if len(parts) < 3:
        return await query.answer("❌ Invalid selection.", show_alert=True)
    ftype, fid = parts[1], parts[2]
    await query.answer("📢 Sending announcement...")

    from database.series_db import get_announcement_channel
    from plugins.series import announce_filter_created
    channel_id = await get_announcement_channel()
    if not channel_id:
        return await query.message.edit_text("⚠️ <b>Announcement channel is not configured!</b>", parse_mode=enums.ParseMode.HTML)

    ok = await announce_filter_created(client, filter_type=ftype, filter_id=str(fid), force=True)
    if ok:
        post_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}" if str(channel_id).startswith("-100") else ""
        link_info = f"\n🔗 <a href='{post_link}'>View Channel</a>" if post_link else ""
        return await query.message.edit_text(
            f"✅ <b>Super Filter Announcement posted successfully!</b>\n\n"
            f"📢 <b>Channel:</b> <code>{channel_id}</code>{link_info}",
            parse_mode=enums.ParseMode.HTML,
            disable_web_page_preview=True
        )
    return await query.message.edit_text("❌ <b>Failed to post announcement.</b> Please ensure the bot is an admin in the channel.", parse_mode=enums.ParseMode.HTML)


async def dispatch_normal_filter_announcement(client: Client, title: str, year: str, channel_id: int | str) -> bool:
    """
    Dispatches a consolidated Normal Filter announcement to the Announcement Channel
    after the 1-minute debounce delay has expired.
    First sends the divider sticker, then posts the details card with [Download] button.
    """
    if not channel_id:
        from database.series_db import get_announcement_channel
        channel_id = await get_announcement_channel()
    if not channel_id:
        logger.warning(f"[NORMAL AUTO ANNOUNCEMENT] Channel not configured for {title} ({year})")
        return False

    cid_int = int(channel_id) if str(channel_id).lstrip("-").isdigit() else str(channel_id)
    query_str = f"{title} {year}" if year and str(year).upper() != "N/A" else title
    files, _, _ = await get_search_results(0, query_str, max_results=100, filter=True)
    if not files and year and str(year).upper() != "N/A":
        files, _, _ = await get_search_results(0, title, max_results=100, filter=True)
    if not files:
        logger.warning(f"[NORMAL AUTO ANNOUNCEMENT] No files found in DB for {title} ({year})")
        return False

    groups = build_normal_filter_groups(files, query_text=title)
    if not groups:
        logger.warning(f"[NORMAL AUTO ANNOUNCEMENT] Could not group files for {title}")
        return False

    target_grp = groups[0]
    for grp in groups:
        if str(grp.get("title", "")).strip().lower() == title.strip().lower():
            target_grp = grp
            break

    import uuid
    norm_group_id = target_grp.get("group_id") or f"n_{uuid.uuid4().hex[:8]}"
    target_grp["group_id"] = norm_group_id
    if not hasattr(temp, "NORMAL_FILTER_GROUPS"):
        temp.NORMAL_FILTER_GROUPS = {}
    temp.NORMAL_FILTER_GROUPS[norm_group_id] = target_grp

    from database.series_db import save_temp_request
    try:
        await save_temp_request(norm_group_id, target_grp)
        await save_temp_request(f"n_{norm_group_id}", target_grp)
    except Exception:
        pass

    details_caption, poster_url = await format_normal_filter_details_card(target_grp)

    # Extract qualities and languages
    quals = set()
    langs = set()
    for f in target_grp.get("files", []):
        fn = f.get("file_name", "")
        from plugins.series import extract_quality_from_filename
        q = extract_quality_from_filename(fn)
        if q and q != "Unknown":
            quals.add(q)
        ls = detect_file_languages(fn, f.get("caption", ""), default=None)
        if ls:
            langs.update(ls)

    quality_order = ["2160p", "4K", "1440p", "1080p", "720p", "480p", "360p", "HDRip", "WEB-DL", "BluRay"]
    qual_sorted = sorted(list(quals), key=lambda x: (quality_order.index(x) if x in quality_order else 99, x))
    qual_str = ", ".join(qual_sorted) if qual_sorted else "720p, 1080p"
    lang_str = ", ".join(sorted(list(langs))) if langs else "Multi"

    is_ser = target_grp.get("is_series", False)
    prefix = "📺 Series:" if is_ser else "🎬 Movie:"
    ann_caption = (
        f"{prefix} <b>{html.escape(title)}</b>\n"
        f"📅 <b>Year:</b> <code>{html.escape(str(year) if year and year != 'N/A' else 'N/A')}</code>\n"
        f"🌐 <b>Languages:</b> <code>{html.escape(lang_str)}</code>\n"
        f"💿 <b>Quality:</b> <code>{html.escape(qual_str)}</code>\n\n"
        f"<blockquote>⚡ <b>Click Download button below to get files!</b></blockquote>"
    )

    from utils import get_child_bot_username
    bot_username = get_child_bot_username() or getattr(temp, "U_NAME", "Bot")
    bot_username = str(bot_username).lstrip("@")
    start_link = f"https://t.me/{bot_username}?start=norm_{norm_group_id}"

    import info
    btn_text = getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_TEXT", "ԃσɯɳʅσαԃ ɱσʋιҽ") or "ԃσɯɳʅσαԃ ɱσʋιҽ"
    btn_style = getattr(info, "ANNOUNCEMENT_DOWNLOAD_BUTTON_STYLE", "primary") or "primary"
    from plugins.series import make_styled_button
    markup = InlineKeyboardMarkup([[make_styled_button(btn_text, url=start_link, style=btn_style)]])

    # 1. Send divider sticker before posting announcement
    try:
        from plugins.series import send_announcement_sticker
        await send_announcement_sticker(client, cid_int)
        await asyncio.sleep(0.5)
    except Exception as se:
        logger.warning(f"[NORMAL AUTO ANNOUNCEMENT STICKER ERROR]: {se}")

    # 2. Post announcement photo or message
    sent_msg = None
    target_client = client or getattr(temp, "BOT", None)
    try:
        if poster_url and str(poster_url).startswith("http"):
            sent_msg = await target_client.send_photo(
                chat_id=cid_int,
                photo=poster_url,
                caption=ann_caption,
                reply_markup=markup,
                parse_mode=enums.ParseMode.HTML
            )
        else:
            sent_msg = await target_client.send_message(
                chat_id=cid_int,
                text=ann_caption,
                reply_markup=markup,
                parse_mode=enums.ParseMode.HTML
            )
    except Exception as e:
        logger.warning(f"[NORMAL AUTO ANNOUNCEMENT SEND ERROR] {e}")
        main_bot = getattr(temp, "BOT", None)
        if main_bot and main_bot != target_client:
            try:
                if poster_url and str(poster_url).startswith("http"):
                    sent_msg = await main_bot.send_photo(
                        chat_id=cid_int,
                        photo=poster_url,
                        caption=ann_caption,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                else:
                    sent_msg = await main_bot.send_message(
                        chat_id=cid_int,
                        text=ann_caption,
                        reply_markup=markup,
                        parse_mode=enums.ParseMode.HTML
                    )
            except Exception as me:
                logger.error(f"[NORMAL AUTO ANNOUNCEMENT MAIN BOT ERROR] {me}")

    if sent_msg:
        from database.series_db import save_announcement
        norm_slug = f"{title.lower()}_{year}"
        await save_announcement(
            filter_id=f"normal:{norm_slug}",
            channel_id=cid_int,
            message_id=sent_msg.id,
            filter_type="normal"
        )
        logger.info(f"[NORMAL AUTO ANNOUNCEMENT POSTED] title='{title}' year='{year}' msg_id={sent_msg.id}")
        return True
    return False

async def advantage_spell_chok(client, name, msg, reply_msg, vj_search):
    mv_id = msg.id
    mv_rqst = name
    reqstr1 = msg.from_user.id if msg.from_user else 0
    reqstr = await client.get_users(reqstr1) if reqstr1 else None
    settings = await get_settings(msg.chat.id)

    # 1. First check if any saved filters match in database (Super Movies & Series)
    from database.series_db import is_super_filter_enabled
    if await is_super_filter_enabled():
        from database.series_db import search_super_movies, search_series
        saved_movies = await search_super_movies(mv_rqst)
        saved_series = await search_series(mv_rqst)

        valid_movies = [m for m in saved_movies if m.get("file_ids") or m.get("coming_soon") or m.get("status") == "coming_soon"]
        valid_series = saved_series

        if valid_movies or valid_series:
            from plugins.series import process_unified_filter_search
            return await process_unified_filter_search(client, msg, mv_rqst, reply_msg)

    # 2. No saved filter in database -> Check IMDb / TMDB for movie metadata
    imdb = None
    try:
        imdb = await get_poster(mv_rqst)
    except Exception as e:
        logger.warning(f"[IMDB NO-RESULT LOOKUP ERROR] {e}")

    reason_btn = [[
        InlineKeyboardButton(chr(0x1F9A8) + " Reason", callback_data="not_in_db_reason")
    ]]
    markup = InlineKeyboardMarkup(reason_btn)

    if imdb and imdb.get("title"):
        title = imdb.get("title")
        year = str(imdb.get("year", "")).strip()
        year_str = f" ({year})" if year and year != "N/A" else ""
        rating = str(imdb.get("rating", "")).strip()
        rating_str = f"\n⭐ <b>Rating:</b> {rating}/10" if rating else ""
        genres = imdb.get("genres") or imdb.get("genre") or ""
        genre_str = f"\n🎭 <b>Genre:</b> {genres}" if genres and genres != "N/A" else ""
        poster = imdb.get("poster")

        cap = (
            f"🎬 <b>{title}{year_str}</b>"
            f"{rating_str}"
            f"{genre_str}\n\n"
            f"😕 <b>Requested content is currently not available in our database.</b>\n\n"
            f"<i>🕐 This message will be deleted in 3 minutes.</i>"
        )

        sent_msg = None
        if poster:
            try:
                if reply_msg:
                    if reply_msg.photo:
                        try:
                            sent_msg = await reply_msg.edit_media(
                                media=InputMediaPhoto(media=poster, caption=cap, parse_mode=enums.ParseMode.HTML),
                                reply_markup=markup
                            )
                        except Exception:
                            sent_msg = await safe_edit_text(reply_msg, text=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                    else:
                        try:
                            await safe_delete_message(client, reply_msg.chat.id, reply_msg.id)
                        except Exception:
                            pass
                        sent_msg = await safe_reply_photo(msg, photo=poster, caption=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                else:
                    sent_msg = await safe_reply_photo(msg, photo=poster, caption=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
            except Exception as pe:
                logger.warning(f"[NO RESULT PHOTO SEND ERROR] {pe}")
                if reply_msg:
                    sent_msg = await safe_edit_text(reply_msg, text=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
                else:
                    sent_msg = await safe_reply_text(msg, text=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        else:
            if reply_msg:
                sent_msg = await safe_edit_text(reply_msg, text=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
            else:
                sent_msg = await safe_reply_text(msg, text=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)

        if sent_msg and getattr(sent_msg, "chat", None):
            schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=180)
        if msg and getattr(msg, "chat", None):
            schedule_filter_message_delete(client, msg.chat.id, msg.id, delay=180)
        return

    # 3. Not in IMDb / TMDB either -> Standard non-result message
    msg_text = (
        "<b>sᴏʀʀʏ ɴᴏ ꜰɪʟᴇs ᴡᴇʀᴇ ꜰᴏᴜɴᴅ ꜰᴏʀ ʏᴏᴜʀ ʀᴇǫᴜᴇꜱᴛ😕\n\n"
        "ᴄʜᴇᴄᴋ ʏᴏᴜʀ sᴘᴇʟʟɪɴɢ ɪɴ ɢᴏᴏɢʟᴇ ᴀɴᴅ ᴛʀʏ ᴀɢᴀɪɴ 😃\n\n"
        "<i>🕐 This message will be deleted in 3 minutes.</i></b>"
    )

    sent_msg = None
    if reply_msg:
        sent_msg = await safe_edit_text(reply_msg, msg_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
    else:
        sent_msg = await safe_reply_text(msg, msg_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)

    if sent_msg and getattr(sent_msg, "chat", None):
        schedule_filter_message_delete(client, sent_msg.chat.id, sent_msg.id, delay=180)
    if msg and getattr(msg, "chat", None):
        schedule_filter_message_delete(client, msg.chat.id, msg.id, delay=180)

async def manual_filters(client, message, text=False):
    settings = await get_settings(message.chat.id)
    group_id = message.chat.id
    name = text or message.text
    reply_id = message.reply_to_message.id if message.reply_to_message else message.id
    keywords = await get_filters(group_id)
    for keyword in reversed(sorted(keywords, key=len)):
        pattern = r"( |^|[^\w])" + re.escape(keyword) + r"( |$|[^\w])"
        if re.search(pattern, name, flags=re.IGNORECASE):
            reply_text, btn, alert, fileid = await find_filter(group_id, keyword)

            if reply_text:
                reply_text = reply_text.replace("\\n", "\n").replace("\\t", "\t")

            if btn is not None:
                try:
                    if fileid == "None":
                        if btn == "[]":
                            joelkb = await client.send_message(
                                group_id, 
                                reply_text, 
                                disable_web_page_preview=True,
                                protect_content=True if settings["file_secure"] else False,
                                reply_to_message_id=reply_id
                            )
                            try:
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)
                                    try:
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                    except KeyError:
                                        grpid = await active_connection(str(message.from_user.id))
                                        await save_group_settings(grpid, 'auto_delete', True)
                                        settings = await get_settings(message.chat.id)
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                else:
                                    if joelkb:
                                        schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                            except KeyError:
                                grpid = await active_connection(str(message.from_user.id))
                                await save_group_settings(grpid, 'auto_ffilter', True)
                                settings = await get_settings(message.chat.id)
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)

                        else:
                            button = eval(btn)
                            joelkb = await client.send_message(
                                group_id,
                                reply_text,
                                disable_web_page_preview=True,
                                reply_markup=InlineKeyboardMarkup(button),
                                protect_content=True if settings["file_secure"] else False,
                                reply_to_message_id=reply_id
                            )
                            try:
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)
                                    try:
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                    except KeyError:
                                        grpid = await active_connection(str(message.from_user.id))
                                        await save_group_settings(grpid, 'auto_delete', True)
                                        settings = await get_settings(message.chat.id)
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                else:
                                    if joelkb:
                                        schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                            except KeyError:
                                grpid = await active_connection(str(message.from_user.id))
                                await save_group_settings(grpid, 'auto_ffilter', True)
                                settings = await get_settings(message.chat.id)
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)
                    elif btn == "[]":
                        joelkb = await client.send_cached_media(
                            group_id,
                            fileid,
                            caption=reply_text or "",
                            protect_content=True if settings["file_secure"] else False,
                            reply_to_message_id=reply_id
                        )
                        try:
                            if settings['auto_ffilter']:
                                ai_search = True
                                reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                await auto_filter(client, message.text, message, reply_msg, ai_search)
                                try:
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                                except KeyError:
                                    grpid = await active_connection(str(message.from_user.id))
                                    await save_group_settings(grpid, 'auto_delete', True)
                                    settings = await get_settings(message.chat.id)
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                            else:
                                if joelkb:
                                    schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                        except KeyError:
                            grpid = await active_connection(str(message.from_user.id))
                            await save_group_settings(grpid, 'auto_ffilter', True)
                            settings = await get_settings(message.chat.id)
                            if settings['auto_ffilter']:
                                ai_search = True
                                reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                await auto_filter(client, message.text, message, reply_msg, ai_search)
                    else:
                        button = eval(btn)
                        joelkb = await message.reply_cached_media(
                            fileid,
                            caption=reply_text or "",
                            reply_markup=InlineKeyboardMarkup(button),
                            reply_to_message_id=reply_id
                        )
                        try:
                            if settings['auto_ffilter']:
                                ai_search = True
                                reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                await auto_filter(client, message.text, message, reply_msg, ai_search)
                                try:
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                                except KeyError:
                                    grpid = await active_connection(str(message.from_user.id))
                                    await save_group_settings(grpid, 'auto_delete', True)
                                    settings = await get_settings(message.chat.id)
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                            else:
                                if joelkb:
                                    schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                        except KeyError:
                            grpid = await active_connection(str(message.from_user.id))
                            await save_group_settings(grpid, 'auto_ffilter', True)
                            settings = await get_settings(message.chat.id)
                            if settings['auto_ffilter']:
                                ai_search = True
                                reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                await auto_filter(client, message.text, message, reply_msg, ai_search)

                except Exception as e:
                    logger.exception(e)
                break
    else:
        return False

async def global_filters(client, message, text=False):
    settings = await get_settings(message.chat.id)
    group_id = message.chat.id
    name = text or message.text
    reply_id = message.reply_to_message.id if message.reply_to_message else message.id
    keywords = await get_gfilters('gfilters')
    for keyword in reversed(sorted(keywords, key=len)):
        pattern = r"( |^|[^\w])" + re.escape(keyword) + r"( |$|[^\w])"
        if re.search(pattern, name, flags=re.IGNORECASE):
            reply_text, btn, alert, fileid = await find_gfilter('gfilters', keyword)

            if reply_text:
                reply_text = reply_text.replace("\\n", "\n").replace("\\t", "\t")

            if btn is not None:
                try:
                    if fileid == "None":
                        if btn == "[]":
                            joelkb = await client.send_message(
                                group_id, 
                                reply_text, 
                                disable_web_page_preview=True,
                                reply_to_message_id=reply_id
                            )
                            manual = await manual_filters(client, message)
                            if manual == False:
                                settings = await get_settings(message.chat.id)
                                try:
                                    if settings['auto_ffilter']:
                                        ai_search = True
                                        reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                        await auto_filter(client, message.text, message, reply_msg, ai_search)
                                        try:
                                            if settings['auto_delete']:
                                                await joelkb.delete()
                                        except KeyError:
                                            grpid = await active_connection(str(message.from_user.id))
                                            await save_group_settings(grpid, 'auto_delete', True)
                                            settings = await get_settings(message.chat.id)
                                            if settings['auto_delete']:
                                                await joelkb.delete()
                                    else:
                                        if joelkb:
                                            schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                                except KeyError:
                                    grpid = await active_connection(str(message.from_user.id))
                                    await save_group_settings(grpid, 'auto_ffilter', True)
                                    settings = await get_settings(message.chat.id)
                                    if settings['auto_ffilter']:
                                        ai_search = True
                                        reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                        await auto_filter(client, message.text, message, reply_msg, ai_search) 
                            else:
                                try:
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                                except KeyError:
                                    grpid = await active_connection(str(message.from_user.id))
                                    await save_group_settings(grpid, 'auto_delete', True)
                                    settings = await get_settings(message.chat.id)
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                            
                        else:
                            button = eval(btn)
                            joelkb = await client.send_message(
                                group_id,
                                reply_text,
                                disable_web_page_preview=True,
                                reply_markup=InlineKeyboardMarkup(button),
                                reply_to_message_id=reply_id
                            )
                            manual = await manual_filters(client, message)
                            if manual == False:
                                settings = await get_settings(message.chat.id)
                                try:
                                    if settings['auto_ffilter']:
                                        ai_search = True
                                        reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                        await auto_filter(client, message.text, message, reply_msg, ai_search)
                                        try:
                                            if settings['auto_delete']:
                                                await joelkb.delete()
                                        except KeyError:
                                            grpid = await active_connection(str(message.from_user.id))
                                            await save_group_settings(grpid, 'auto_delete', True)
                                            settings = await get_settings(message.chat.id)
                                            if settings['auto_delete']:
                                                await joelkb.delete()
                                    else:
                                        if joelkb:
                                            schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                                except KeyError:
                                    grpid = await active_connection(str(message.from_user.id))
                                    await save_group_settings(grpid, 'auto_ffilter', True)
                                    settings = await get_settings(message.chat.id)
                                    if settings['auto_ffilter']:
                                        ai_search = True
                                        reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                        await auto_filter(client, message.text, message, reply_msg, ai_search)
                            else:
                                try:
                                    if settings['auto_delete']:
                                        await joelkb.delete()
                                except KeyError:
                                    grpid = await active_connection(str(message.from_user.id))
                                    await save_group_settings(grpid, 'auto_delete', True)
                                    settings = await get_settings(message.chat.id)
                                    if settings['auto_delete']:
                                        await joelkb.delete()

                    elif btn == "[]":
                        joelkb = await client.send_cached_media(
                            group_id,
                            fileid,
                            caption=reply_text or "",
                            reply_to_message_id=reply_id
                        )
                        manual = await manual_filters(client, message)
                        if manual == False:
                            settings = await get_settings(message.chat.id)
                            try:
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)
                                    try:
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                    except KeyError:
                                        grpid = await active_connection(str(message.from_user.id))
                                        await save_group_settings(grpid, 'auto_delete', True)
                                        settings = await get_settings(message.chat.id)
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                else:
                                    if joelkb:
                                        schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                            except KeyError:
                                grpid = await active_connection(str(message.from_user.id))
                                await save_group_settings(grpid, 'auto_ffilter', True)
                                settings = await get_settings(message.chat.id)
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search) 
                        else:
                            try:
                                if settings['auto_delete']:
                                    await joelkb.delete()
                            except KeyError:
                                grpid = await active_connection(str(message.from_user.id))
                                await save_group_settings(grpid, 'auto_delete', True)
                                settings = await get_settings(message.chat.id)
                                if settings['auto_delete']:
                                    await joelkb.delete()

                    else:
                        button = eval(btn)
                        joelkb = await message.reply_cached_media(
                            fileid,
                            caption=reply_text or "",
                            reply_markup=InlineKeyboardMarkup(button),
                            reply_to_message_id=reply_id
                        )
                        manual = await manual_filters(client, message)
                        if manual == False:
                            settings = await get_settings(message.chat.id)
                            try:
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)
                                    try:
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                    except KeyError:
                                        grpid = await active_connection(str(message.from_user.id))
                                        await save_group_settings(grpid, 'auto_delete', True)
                                        settings = await get_settings(message.chat.id)
                                        if settings['auto_delete']:
                                            await joelkb.delete()
                                else:
                                    if joelkb:
                                        schedule_set_filter_reply_delete(client, joelkb.chat.id, joelkb.id, delay=SET_FILTER_AUTO_DELETE_DELAY)
                            except KeyError:
                                grpid = await active_connection(str(message.from_user.id))
                                await save_group_settings(grpid, 'auto_ffilter', True)
                                settings = await get_settings(message.chat.id)
                                if settings['auto_ffilter']:
                                    ai_search = True
                                    reply_msg = await message.reply_text(f"<b><i>Searching For {message.text} 🔍</i></b>")
                                    await auto_filter(client, message.text, message, reply_msg, ai_search)
                        else:
                            try:
                                if settings['auto_delete']:
                                    await joelkb.delete()
                            except KeyError:
                                grpid = await active_connection(str(message.from_user.id))
                                await save_group_settings(grpid, 'auto_delete', True)
                                settings = await get_settings(message.chat.id)
                                if settings['auto_delete']:
                                    await joelkb.delete()

                                
                except Exception as e:
                    logger.exception(e)
                break
    else:
        return False


# ─── Child Bot (Normal / Legacy Filter) Handlers & Registration ───────────────

async def child_start_handler(client: Client, message: Message):
    if not await db.is_user_exist(message.from_user.id):
        await db.add_user(message.from_user.id, message.from_user.first_name)

    if len(message.command) > 1:
        data = message.command[1]

        # Stop Files Flow (/start stop_...)
        if data.startswith("stop_"):
            stop_sess_id = data[5:]
            user_id = message.from_user.id
            for sid, s in list(getattr(temp, "NORMAL_DELIVERY_SESSIONS", {}).items()):
                if s.get("user_id") == user_id or sid == stop_sess_id:
                    s["cancelled"] = True
            await message.reply_text("<i>🛑 File delivery stopped.\n\nഫയൽ അയക്കുന്നത് നിർത്തിയിരിക്കുന്നു.</i>", parse_mode=enums.ParseMode.HTML)
            return

        # 1. Super Filter / Series Start Flow (/start all_...)
        if data.startswith("all_"):
            file_id = data.split("_", 1)[1]
            from plugins.commands import process_series_start
            await process_series_start(client, message.from_user.id, file_id, message=message)
            return
        elif data in getattr(temp, "MOVIE_STATE", {}) or data in getattr(temp, "SERIES_STATE", {}) or data in getattr(temp, "GETALL", {}):
            from plugins.commands import process_series_start
            await process_series_start(client, message.from_user.id, data, message=message)
            return

        # 2. Normal Filter Deeplink Flow (/start norm_...)
        if data.startswith("norm_"):
            norm_key = data[5:]
            child_u = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "CHILD_U_NAME", "ChildBot")
            logger.info(f"[CHILD BOT DEEPLINK START] bot=@{child_u} norm_key={norm_key} user_id={message.from_user.id}")
            await process_normal_filter_deeplink(client, message, norm_key, user_id=message.from_user.id)
            return

        # 3. Super Movie Deeplink Flow (/start movie_..., smovie_..., m_...)
        if data.startswith("movie_") or data.startswith("smovie_") or data.startswith("m_"):
            movie_key = data.split("_", 1)[1]
            from plugins.series import process_movie_deeplink
            await process_movie_deeplink(client, message, movie_key)
            return

        # 4. Super Series Deeplink Flow (/start series_..., s_...)
        if data.startswith("series_") or data.startswith("s_"):
            series_key = data.split("_", 1)[1]
            from plugins.series import process_series_deeplink
            await process_series_deeplink(client, message, series_key)
            return

        # 5. 24-character ObjectId direct lookup
        if len(str(data).strip()) == 24 and not data.startswith(("all_", "norm_", "fsub_", "BATCH", "PBATCH", "DSTORE")):
            from database.series_db import get_super_movie, get_series
            m_doc = await get_super_movie(data)
            if m_doc:
                from plugins.series import process_movie_deeplink
                return await process_movie_deeplink(client, message, data)
            s_doc = await get_series(data)
            if s_doc:
                from plugins.series import process_series_deeplink
                return await process_series_deeplink(client, message, data)

        # 6. Getme Search Deeplink (/start getme_...)
        if data.startswith("getme_"):
            search_query = data.split("getme_", 1)[1].replace("_", " ").strip()
            if search_query:
                from plugins.series import is_super_filter_query, process_unified_filter_search
                if await is_super_filter_query(search_query):
                    is_handled = await process_unified_filter_search(client, message, search_query)
                    if is_handled:
                        return
                files, _, _ = await get_search_results(message.chat.id, search_query.lower(), max_results=100, offset=0, filter=True)
                if files:
                    rendered = await render_normal_grouped_results(client=client, message=message, query_text=search_query, files=files)
                    if rendered:
                        return
                uid = message.from_user.id if (message and message.from_user) else 0
                u_name = html.escape(message.from_user.first_name if (message and message.from_user) else "User")
                user_mention = f"<a href='tg://user?id={uid}'>{u_name}</a>" if uid else u_name
                await message.reply_text(f"<b>Hᴇʏ {user_mention}, no files found in database for '<i>{html.escape(search_query)}</i>'</b>", parse_mode=enums.ParseMode.HTML, reply_to_message_id=message.id)
            return

    # Plain /start welcome message with multilingual start menu keyboard
    from plugins.multilingual_ui import build_start_menu_keyboard
    from info import PICS
    import random
    mention = message.from_user.mention if message.from_user else "User"
    b_name = getattr(getattr(client, "me", None), "first_name", None) or getattr(temp, "CHILD_B_NAME", "Filter Bot")
    u_name = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "CHILD_U_NAME", "Bot")
    markup = build_start_menu_keyboard()
    start_text = (
        f"👋 <b>Hᴇʏ {mention},</b>\n\n"
        f"I ᴀᴍ <b>{b_name}</b>, ᴀ ᴘᴏᴡᴇʀғᴜʟ ᴀᴜᴛᴏ ғɪʟᴛᴇʀ ʙᴏᴛ ғᴏʀ ᴍᴏᴠɪᴇs & sᴇʀɪᴇs.\n\n"
        f"<i>ᴊᴜsᴛ ᴛʏᴘᴇ ᴀɴʏ ᴍᴏᴠɪᴇ ᴏʀ sᴇʀɪᴇs ɴᴀᴍᴇ ɪɴ ᴄʜᴀᴛ ᴏʀ ɪɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ ᴛᴏ ɢᴇᴛ ғɪʟᴇs ɪɴsᴛᴀɴᴛʟʏ!</i>"
    )
    if PICS and isinstance(PICS, list):
        try:
            await message.reply_photo(photo=random.choice(PICS), caption=start_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
            return
        except Exception:
            pass
    await message.reply_text(start_text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


async def child_about_handler(client: Client, message: Message):
    from plugins.multilingual_ui import get_about_card
    bot_name = getattr(getattr(client, "me", None), "first_name", None) or getattr(temp, "CHILD_B_NAME", "Filter Bot")
    text, markup = get_about_card(bot_name, "eng")
    await message.reply_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


async def child_help_handler(client: Client, message: Message):
    from plugins.multilingual_ui import get_help_card
    text, markup = get_help_card("eng")
    await message.reply_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)


async def child_pm_broadcast(client: Client, message: Message):
    from utils import broadcast_messages
    b_msg = await client.ask(chat_id=message.from_user.id, text="Now Send Me Your Broadcast Message")
    try:
        users = await db.get_all_users()
        sts = await message.reply_text('Broadcasting your messages...')
        start_time = time.time()
        total_users = await db.total_users_count()
        done = 0
        blocked = 0
        deleted = 0
        failed = 0
        success = 0
        async for user in users:
            if 'id' in user:
                pti, sh = await broadcast_messages(int(user['id']), b_msg)
                if pti:
                    success += 1
                elif pti == False:
                    if sh == "Blocked":
                        blocked += 1
                    elif sh == "Deleted":
                        deleted += 1
                    elif sh == "Error":
                        failed += 1
                done += 1
                if not done % 20:
                    await sts.edit(f"Broadcast in progress:\n\nTotal Users {total_users}\nCompleted: {done} / {total_users}\nSuccess: {success}\nBlocked: {blocked}\nDeleted: {deleted}")    
            else:
                done += 1
                failed += 1
                if not done % 20:
                    await sts.edit(f"Broadcast in progress:\n\nTotal Users {total_users}\nCompleted: {done} / {total_users}\nSuccess: {success}\nBlocked: {blocked}\nDeleted: {deleted}")    
    
        time_taken = timedelta(seconds=int(time.time() - start_time))
        await sts.edit(f"Broadcast Completed:\nCompleted in {time_taken} seconds.\n\nTotal Users: {total_users}\nCompleted: {done} / {total_users}\nSuccess: {success}\nBlocked: {blocked}\nDeleted: {deleted}")
    except Exception as e:
        logger.error(f"Child Broadcast Error: {e}")


async def child_broadcast_group(client: Client, message: Message):
    from utils import broadcast_messages_group
    b_msg = await client.ask(chat_id=message.from_user.id, text="Now Send Me Your Broadcast Message")
    groups = await db.get_all_chats()
    sts = await message.reply_text('Broadcasting your messages To Groups...')
    start_time = time.time()
    total_groups = await db.total_chat_count()
    done = 0
    failed = 0
    success = 0
    async for group in groups:
        pti, sh = await broadcast_messages_group(int(group['id']), b_msg)
        if pti:
            success += 1
        elif sh == "Error":
            failed += 1
        done += 1
        if not done % 20:
            await sts.edit(f"Broadcast in progress:\n\nTotal Groups {total_groups}\nCompleted: {done} / {total_groups}\nSuccess: {success}")    
    time_taken = timedelta(seconds=int(time.time() - start_time))
    await sts.edit(f"Broadcast Completed:\nCompleted in {time_taken} seconds.\n\nTotal Groups {total_groups}\nCompleted: {done} / {total_groups}\nSuccess: {success}")


def clean_child_search_query(text: str) -> str:
    name = str(text or "").strip()
    search = EMOJI_PATTERN.sub(" ", name)
    search = re.sub(r"[\.\_\-\:\+\/\\\[\]\(\)\{\}\#\@\*\?\=]+", " ", search)
    search = re.sub(r"(?i)\b(pl(i|e)*?(s|z+|ease|se|ese|(e+)s(e)?)|((send|snd|giv(e)?|gib)(\sme)?)|movie(s)?|new|latest|bro|bruh|broh|helo|that|find|dubbed|link|venum|iruka|pannunga|pannungga|anuppunga|anupunga|anuppungga|anupungga|film|undo|kitti|kitty|tharu|kittumo|kittum|movie|any(one)|with\ssubtitle(s)?|upload|full|print|file)\b", " ", search)
    search = re.sub(r"\s+", " ", search).strip()
    return search if search else name


async def child_filter_message_handler(client: Client, message: Message):
    if not message.text or message.text.startswith("/") or message.text.startswith("#"):
        return

    # Check banned users / chats
    if message.from_user and message.from_user.id in getattr(temp, "BANNED_USERS", []):
        return
    if message.chat and message.chat.id in getattr(temp, "BANNED_CHATS", []):
        return

    search = clean_child_search_query(message.text)
    if not search:
        return

    is_group = message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]

    # 1. Super Filter Check & Unified Search
    try:
        from database.series_db import is_super_filter_enabled
        if await is_super_filter_enabled():
            from plugins.series import process_unified_filter_search
            is_handled = await process_unified_filter_search(client, message, search)
            if is_handled:
                return
    except Exception as e:
        logger.warning(f"[CHILD BOT UNIFIED SEARCH ERROR] {e}")

    # 2. Normal / Legacy Filter Search in Mongo DB
    child_u = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "CHILD_U_NAME", "ChildBot")
    logger.info(f"[CHILD BOT NORMAL SEARCH] bot=@{child_u} query='{search}' chat_id={message.chat.id} is_group={is_group}")
    files, offset, total_results, search = await _normal_search_with_fallbacks(message.chat.id, message.text, search)
    logger.info(f"[CHILD BOT DB RESULTS] bot=@{child_u} query='{search}' total_results={total_results} returned={len(files) if files else 0}")

    if not files:
        await _send_not_found_or_release_reply(client, message, search)
        return

    # Render Normal Filter Results with max 5 buttons per page and 20-min auto-delete
    try:
        rendered = await render_normal_grouped_results(client=client, message=message, query_text=search, files=files, reply_msg=None, page=0)
    except Exception as re_err:
        logger.error(f"[CHILD BOT RENDER ERROR] query='{search}' err={re_err}", exc_info=True)
        rendered = False
    if not rendered:
        await _send_not_found_or_release_reply(client, message, search)


def register_normal_filter_handlers(child_bot: Client) -> int:
    """
    Explicitly registers all Normal/Legacy Filter message handlers, command handlers,
    and callback query handlers directly onto the provided ChildBot Pyrogram Client.
    Super Filter handlers are NEVER attached to ChildBot.
    Returns the total number of registered handlers.
    """
    if not child_bot:
        return 0

    from pyrogram.handlers import MessageHandler, CallbackQueryHandler
    from info import ADMINS

    # Reset group 0, -1, and -50 handlers to prevent duplicate accumulation
    if hasattr(child_bot, "dispatcher") and hasattr(child_bot.dispatcher, "groups"):
        child_bot.dispatcher.groups[0] = []
        child_bot.dispatcher.groups[-1] = []
        child_bot.dispatcher.groups[-50] = []

    # Priority -50: Group Member-to-Member Reply Guard (no mute)
    from plugins.series import group_reply_guard_handler
    child_bot.add_handler(
        MessageHandler(group_reply_guard_handler, filters.group & filters.incoming),
        group=-50
    )

    # Priority -1: Stop Files bottom keyboard action
    child_bot.add_handler(
        MessageHandler(
            handle_stop_delivery_reply_button,
            filters.regex(r"(?i)(🛑|🔴|stop\s*files|^stop$)") & filters.incoming
        ),
        group=-1
    )

    # 1. Commands
    from plugins.commands import cmd_set_distribution, cmd_del_distribution, cmd_all_admin_commands
    child_bot.add_handler(MessageHandler(child_start_handler, filters.command("start") & filters.incoming), group=0)
    child_bot.add_handler(MessageHandler(cmd_all_admin_commands, filters.command("all") & filters.incoming), group=0)
    child_bot.add_handler(MessageHandler(child_about_handler, filters.command("about") & filters.incoming), group=0)
    child_bot.add_handler(MessageHandler(child_help_handler, filters.command("help") & filters.incoming), group=0)
    child_bot.add_handler(MessageHandler(child_pm_broadcast, filters.command("broadcast") & filters.user(ADMINS)), group=0)
    child_bot.add_handler(MessageHandler(child_broadcast_group, filters.command("grp_broadcast") & filters.user(ADMINS)), group=0)
    child_bot.add_handler(MessageHandler(cmd_normal_filter_announce, filters.command(["ano", "announce", "anomov", "anoser"])), group=0)
    from plugins.series import cmd_set_announcement, cmd_del_announcement, cmd_get_announcement
    child_bot.add_handler(MessageHandler(cmd_set_announcement, filters.command(["add_ano", "set_ano"])), group=0)
    child_bot.add_handler(MessageHandler(cmd_del_announcement, filters.command(["del_ano", "rem_ano"])), group=0)
    child_bot.add_handler(MessageHandler(cmd_get_announcement, filters.command(["get_ano", "ano_channel"])), group=0)
    child_bot.add_handler(MessageHandler(cmd_set_distribution, filters.command(["dis", "setdis", "set_dis", "distribution"])), group=0)
    child_bot.add_handler(MessageHandler(cmd_del_distribution, filters.command(["deldis", "deldistribution", "remdis"])), group=0)

    # 2. Normal Filter Search
    child_bot.add_handler(
        MessageHandler(
            child_filter_message_handler,
            filters.text & filters.incoming & ~filters.command(["all", "start", "about", "help", "broadcast", "grp_broadcast", "edt", "edit", "quick_edit", "ano", "announce", "anomov", "anoser", "add_ano", "set_ano", "del_ano", "rem_ano", "get_ano", "ano_channel", "dis", "deldis", "setdis", "deldistribution"]) & ~filters.regex(r"(?i)(🛑|🔴|stop\s*files|^stop$)")
        ),
        group=0
    )

    # 3. Callback Queries
    child_bot.add_handler(CallbackQueryHandler(cb_normal_group_page, filters.regex(r"^norm_page#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_normal_group_select, filters.regex(r"^norm_grp#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_normal_group_back, filters.regex(r"^norm_back#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_norm_disclaimer, filters.regex(r"^norm_disc")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_norm_get_all_file, filters.regex(r"^norm_getall#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_norm_stop_files, filters.regex(r"^norm_stop#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_chan_stop_files, filters.regex(r"^chan_stop#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_manual_ano_pick, filters.regex(r"^mano_pick#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(english_only_reason_alert, filters.regex(r"^english_only_reason$")), group=0)
    child_bot.add_handler(CallbackQueryHandler(not_in_db_reason_alert, filters.regex(r"^not_in_db_reason$")), group=0)

    # Super Movie and Series Callbacks & Navigation on Child Bot
    from plugins.pm_filter import (
        movie_lang_callback, movie_qual_callback, movie_sub_callback,
        movie_sub_ok_callback, movie_page_callback, movie_back_callback,
        movie_close_callback, cb_handler
    )
    from plugins.series import (
        ser_lang_callback, ser_season_callback, ser_qual_callback, ser_back_callback,
        cb_sug_movie, cb_sug_series, coming_soon_callback, cb_ambiguous_choice
    )
    child_bot.add_handler(CallbackQueryHandler(movie_lang_callback, filters.regex(r"^(mvlang#|movie_lang#)")), group=0)
    child_bot.add_handler(CallbackQueryHandler(movie_qual_callback, filters.regex(r"^(mvqual#|movie_quality#)")), group=0)
    child_bot.add_handler(CallbackQueryHandler(movie_sub_callback, filters.regex(r"^(mvsub#|movie_sub#)")), group=0)
    child_bot.add_handler(CallbackQueryHandler(movie_sub_ok_callback, filters.regex(r"^(mvsub_ok#|movie_sub_ok#)")), group=0)
    child_bot.add_handler(CallbackQueryHandler(movie_page_callback, filters.regex(r"^(mvpage#|movie_files#)")), group=0)
    child_bot.add_handler(CallbackQueryHandler(movie_back_callback, filters.regex(r"^(mvback#|movie_back#)")), group=0)
    child_bot.add_handler(CallbackQueryHandler(movie_close_callback, filters.regex(r"^(mvclose#|movie_close#)")), group=0)

    child_bot.add_handler(CallbackQueryHandler(ser_lang_callback, filters.regex(r"^ser_lang#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(ser_season_callback, filters.regex(r"^ser_season#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(ser_qual_callback, filters.regex(r"^ser_qual#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(ser_back_callback, filters.regex(r"^ser_back#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_sug_movie, filters.regex(r"^sug_mov#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_sug_series, filters.regex(r"^sug_ser#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(coming_soon_callback, filters.regex(r"^cs#")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_ambiguous_choice, filters.regex(r"^amb_")), group=0)
    child_bot.add_handler(CallbackQueryHandler(cb_handler, filters.regex(r"^(user_|start|about|close_data|checksub)")), group=0)

    count = 0
    if hasattr(child_bot, "dispatcher") and hasattr(child_bot.dispatcher, "groups"):
        count = len(child_bot.dispatcher.groups.get(0, []))

    logger.info(f"[CHILD BOT] Successfully registered {count} Normal Filter handlers on ChildBot!")
    return count

