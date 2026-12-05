# Don't Remove Credit @VJ_Botz
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os, string, logging, random, asyncio, time, datetime, re, sys, json, base64, html
from Script import script
from pyrogram import Client, filters, enums
from pyrogram.errors import ChatAdminRequired, FloodWait
from pyrogram.types import *
from database.ia_filterdb import col, sec_col, get_file_details, unpack_new_file_id, get_bad_files
from database.users_chats_db import db, delete_all_referal_users, get_referal_users_count, get_referal_all_users, referal_add_user
from database.join_reqs import JoinReqs
from info import CLONE_MODE, OWNER_LNK, REACTIONS, CHANNELS, REQUEST_TO_JOIN_MODE, TRY_AGAIN_BTN, ADMINS, SHORTLINK_MODE, PREMIUM_AND_REFERAL_MODE, STREAM_MODE, AUTH_CHANNEL, REFERAL_PREMEIUM_TIME, REFERAL_COUNT, PAYMENT_TEXT, PAYMENT_QR, LOG_CHANNEL, PICS, BATCH_FILE_CAPTION, CUSTOM_FILE_CAPTION, PROTECT_CONTENT, CHNL_LNK, GRP_LNK, REQST_CHANNEL, SUPPORT_CHAT, MAX_B_TN, VERIFY, SHORTLINK_API, SHORTLINK_URL, TUTORIAL, VERIFY_TUTORIAL, IS_TUTORIAL, URL
from utils import get_settings, pub_is_subscribed, get_size, is_subscribed, save_group_settings, temp, verify_user, check_token, check_verification, get_token, get_shortlink, get_tutorial, get_seconds, get_fsub_invite_link
from database.connections_mdb import active_connection
from urllib.parse import quote_plus
from TechVJ.util.file_properties import get_name, get_hash, get_media_file_size
logger = logging.getLogger(__name__)

BATCH_FILES = {}
join_db = JoinReqs



async def process_series_start(client: Client, user_id: int, req_key: str, message: Message = None):
    import utils
    from utils import temp
    import info
    import logging
    log = logging.getLogger(__name__)
    AUTH_CHANNEL = getattr(info, "AUTH_CHANNEL", None)
    
    log.info(f"[SERIES START]\naction=REQUEST_RECEIVED\nrequest_key={req_key}\nuser_id={user_id}")
    log.info(f"[SERIES START]\nrequest_key={req_key}\naction=REQUEST_RECEIVED")
    
    req = getattr(temp, "SERIES_STATE", {}).get(req_key)
    if not req:
        req = getattr(temp, "MOVIE_STATE", {}).get(req_key)
    if not req:
        req = getattr(temp, "GETALL", {}).get(req_key)
    if not req:
        from database.series_db import get_temp_request
        req = await get_temp_request(req_key)
        if req:
            temp.SERIES_STATE[req_key] = req
            temp.GETALL[req_key] = req
            if req.get("type") == "movie" or req.get("request_type") == "movie":
                if not hasattr(temp, "MOVIE_STATE"):
                    temp.MOVIE_STATE = {}
                temp.MOVIE_STATE[req_key] = req
            
    if not req and len(str(req_key).strip()) == 24:
        from database.series_db import get_super_movie, get_series
        m_cand = await get_super_movie(req_key)
        if m_cand:
            from plugins.series import process_movie_deeplink
            return await process_movie_deeplink(client, message, req_key)
        s_cand = await get_series(req_key)
        if s_cand:
            from plugins.series import process_series_deeplink
            return await process_series_deeplink(client, message, req_key)

    if not req:
        from plugins.series import to_series_font
        log.warning(f"[SERIES START]\naction=REQUEST_NOT_FOUND\nrequest_key={req_key}")
        msg_text = f"<b><i>⚠️ {to_series_font('Request expired. Please search again.')}</i></b>"
        from utils import set_delivery_in_progress
        set_delivery_in_progress(user_id, False)
        if message:
            await message.reply(msg_text)
        else:
            await client.send_message(user_id, msg_text)
        return
        
    if req.get("type") == "movie" or req.get("request_type") == "movie":
        log.info(f"[MOVIE START TRACE] Delivering movie files for req_key={req_key}")
        if AUTH_CHANNEL:
            sub = await utils.is_subscribed(client, user_id)
            if not sub:
                log.info(f"[MOVIE START]\naction=MEMBERSHIP_CHECK\nresult=NOT_JOINED\nrequest_key={req_key}")
                if not req.get("join_message_id"):
                    try:
                        invite_link = await get_fsub_invite_link(client, AUTH_CHANNEL, creates_join_request=REQUEST_TO_JOIN_MODE)
                        if invite_link:
                            btn_text = "📢 Send Join Request" if REQUEST_TO_JOIN_MODE else "📢 Join Channel"
                            text = (
                                "📢 **Channel Join Request**\n\n"
                                "ഫയലുകൾ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയയ്ക്കുക.\n\n"
                                "Request അയച്ച ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
                                "Please send a Join Request to our channel before getting the files.\n\n"
                                "After sending the request, click Try Again below."
                            ) if REQUEST_TO_JOIN_MODE else (
                                "📢 **Force Subscribe Channel**\n\n"
                                "ഫയലുകൾ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n\n"
                                "Join ചെയ്ത ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
                                "Please join our channel before getting the files.\n\n"
                                "After joining, click Try Again below."
                            )
                            btn = [
                                [InlineKeyboardButton(btn_text, url=invite_link)],
                                [InlineKeyboardButton("🔄 Try Again", callback_data=f"checksub#series#{req_key}")]
                            ]
                            join_msg = await client.send_message(
                                chat_id=user_id,
                                text=text,
                                reply_markup=InlineKeyboardMarkup(btn),
                                parse_mode=enums.ParseMode.MARKDOWN
                            )
                            req["join_message_id"] = join_msg.id
                            from database.series_db import save_temp_request
                            await save_temp_request(req_key, req)
                    except Exception as e:
                        log.error(f"Failed to create join request: {e}")
                from utils import set_delivery_in_progress
                set_delivery_in_progress(user_id, False)
                return
        
        req["delivery_status"] = "sending"
        files = req.get("files", [])
        await send_movie_files_to_user(
            client=client,
            user_id=user_id,
            files=files,
            movie_title=req.get("movie_title", req.get("title")),
            language=req.get("language"),
            quality=req.get("quality")
        )
        req["delivery_status"] = "completed"
        return

    full_id = req.get("full_id") or req.get("series_id")
    if full_id and len(str(full_id)) != 24:
        from plugins.series import _get_full_id
        full_id = await _get_full_id(str(full_id))
        if full_id:
            req["full_id"] = full_id
            req["series_id"] = full_id

    log.info(
        f"[SERIES START TRACE]\n"
        f"request_key={req_key}\n"
        f"user_id={user_id}\n"
        f"sid={req.get('sid')}\n"
        f"full_id={full_id}\n"
        f"language={req.get('language')}\n"
        f"season={req.get('season')}\n"
        f"quality={req.get('quality')}"
    )

    owner = req.get("user_id", req.get("user"))
    if owner and int(owner) != int(user_id):
        from plugins.series import to_series_font
        log.warning(f"[SERIES START]\naction=OWNERSHIP_MISMATCH\nrequest_key={req_key}\nowner={owner}\nuser_id={user_id}")
        msg_text = f"<b><i>⚠️ {to_series_font('This link is not for you!')}</i></b>"
        from utils import set_delivery_in_progress
        set_delivery_in_progress(user_id, False)
        if message:
            await message.reply(msg_text)
        else:
            await client.send_message(user_id, msg_text)
        return
        
    status = str(req.get("delivery_status", req.get("state", ""))).lower()
    if status == "sending":
        from plugins.series import to_series_font
        if message:
            await message.reply(f"⏳ {to_series_font('Files are currently being sent...')}")
        return
        
    if AUTH_CHANNEL:
        sub = await utils.is_subscribed(client, user_id)
        if not sub:
            log.info(f"[SERIES START]\naction=MEMBERSHIP_CHECK\nresult=NOT_JOINED\nrequest_key={req_key}")
            log.info(f"[SERIES START]\nmembership=NOT_JOINED")
            
            # Send exactly ONE Join Request message if not already pending
            if not req.get("join_message_id"):
                try:
                    invite_link = await get_fsub_invite_link(client, AUTH_CHANNEL, creates_join_request=REQUEST_TO_JOIN_MODE)
                    if invite_link:
                        btn_text = "📢 Send Join Request" if REQUEST_TO_JOIN_MODE else "📢 Join Channel"
                        text = (
                            "📢 **Channel Join Request**\n\n"
                            "ഫയലുകൾ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയയ്ക്കുക.\n\n"
                            "Request അയച്ച ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
                            "Please send a Join Request to our channel before getting the files.\n\n"
                            "After sending the request, click Try Again below."
                        ) if REQUEST_TO_JOIN_MODE else (
                            "📢 **Force Subscribe Channel**\n\n"
                            "ഫയലുകൾ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n\n"
                            "Join ചെയ്ത ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
                            "Please join our channel before getting the files.\n\n"
                            "After joining, click Try Again below."
                        )
                        btn = [
                            [InlineKeyboardButton(btn_text, url=invite_link)],
                            [InlineKeyboardButton("🔄 Try Again", callback_data=f"checksub#series#{req_key}")]
                        ]
                        join_msg = await client.send_message(
                            chat_id=user_id,
                            text=text,
                            reply_markup=InlineKeyboardMarkup(btn),
                            parse_mode=enums.ParseMode.MARKDOWN
                        )
                        req["join_message_id"] = join_msg.id
                        from database.series_db import save_temp_request
                        await save_temp_request(req_key, req)
                        log.info(f"[JOIN REQUEST]\nrequest_key={req_key}\naction=CREATED\nmessage_id={join_msg.id}")
                except Exception as e:
                    log.error(f"Failed to create join request: {e}")
            from utils import set_delivery_in_progress
            set_delivery_in_progress(user_id, False)
            return
        else:
            log.info(f"[SERIES START]\naction=MEMBERSHIP_CHECK\nresult=JOINED\nrequest_key={req_key}")
            log.info(f"[SERIES START]\nmembership=JOINED")
            
    from plugins.series import deliver_series_request
    import time
    timing_dict = {
        "start": time.perf_counter(),
        "received": time.perf_counter(),
        "loaded": time.perf_counter(),
        "membership": time.perf_counter()
    }
    await deliver_series_request(client, req_key, user_id, query=None, timing=timing_dict)



@Client.on_message(filters.command("start") & filters.incoming, group=-10)
async def start(client, message):
    from utils import is_gdbot_client
    # GDBOT is admin backend only: non-admins must never receive any reply from GDBOT
    if is_gdbot_client(client):
        from info import ADMINS
        user_id = message.from_user.id if message.from_user else 0
        if user_id not in ADMINS and str(user_id) not in [str(a) for a in ADMINS]:
            return

    import logging
    log = logging.getLogger(__name__)
    
    raw_parts = message.text.split() if message.text else []
    payload = raw_parts[1] if len(raw_parts) > 1 else (message.command[1] if len(message.command) > 1 else "")
    log.info(f"[START HANDLER]\npayload={payload}")
    log.info(f"[DEBUG START] Raw text: {message.text}")
    
    try:
        await message.react(emoji=random.choice(REACTIONS), big=True)
    except:
        pass
    if message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        buttons = [[
            InlineKeyboardButton('ᴊᴏɪɴ ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ', url=CHNL_LNK)
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await message.reply(script.START_TXT.format(message.from_user.mention if message.from_user else message.chat.title, getattr(getattr(client, "me", None), "username", None) or temp.U_NAME, getattr(getattr(client, "me", None), "first_name", None) or temp.B_NAME), reply_markup=reply_markup, disable_web_page_preview=True)
        await asyncio.sleep(2) # 😢 https://github.com/EvamariaTG/EvaMaria/blob/master/plugins/p_ttishow.py#L17 😬 wait a bit, before checking.
        if not await db.get_chat(message.chat.id):
            total=await client.get_chat_members_count(message.chat.id)
            await client.send_message(LOG_CHANNEL, script.LOG_TEXT_G.format(message.chat.title, message.chat.id, total, "Unknown"))       
            await db.add_chat(message.chat.id, message.chat.title)
        return 
    if not await db.is_user_exist(message.from_user.id):
        await db.add_user(message.from_user.id, message.from_user.first_name)
        await client.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(message.from_user.id, message.from_user.mention))
    if not payload:
        from plugins.multilingual_ui import build_start_menu_keyboard
        reply_markup = build_start_menu_keyboard()
        b_name = getattr(getattr(client, "me", None), "first_name", None) or getattr(temp, "B_NAME", "Bot")
        u_name = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
        mention = message.from_user.mention if message.from_user else "User"

        await message.reply_photo(
            photo=random.choice(PICS),
            caption=script.START_TXT.format(mention, u_name, b_name),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
        return
    
    data = payload

    # ── Admin deep-link handler for GDBOT (/start edt_..., edq_..., edp_..., edt, series, mybot) ──
    if data.startswith("edt") or data.startswith("edq_") or data.startswith("edp_") or data == "series" or data == "mybot":
        from info import ADMINS
        user_id = message.from_user.id if message.from_user else 0
        if user_id not in ADMINS and str(user_id) not in [str(a) for a in ADMINS]:
            return await message.reply_text("❌ <b>This action is reserved for administrators.</b>", parse_mode=enums.ParseMode.HTML)

        if data == "mybot":
            from plugins.mybot import cmd_mybot
            return await cmd_mybot(client, message)

        if data == "series":
            from plugins.series import cmd_series_menu
            return await cmd_series_menu(client, message)

        from plugins.series import cmd_quick_edit
        if data == "edt":
            return await message.reply_text(
                "🛠 <b>Super Filter Editor (GDBOT)</b>\n\n"
                "Please send: <code>/edt &lt;filter_name&gt;</code> to find and edit any movie or series filter.",
                parse_mode=enums.ParseMode.HTML
            )
        elif data.startswith("edt_"):
            target_id = data[4:]
            message.text = f"/edt {target_id}"
            return await cmd_quick_edit(client, message)
        elif data.startswith("edq_"):
            import base64
            try:
                padded = data[4:] + "=" * (-len(data[4:]) % 4)
                q_text = base64.urlsafe_b64decode(padded).decode("utf-8")
                message.text = f"/edt {q_text}"
                return await cmd_quick_edit(client, message)
            except Exception as e:
                return await message.reply_text(f"❌ Failed to decode edit query: {e}")
        elif data.startswith("edp_"):
            token = data[4:]
            q_text = getattr(temp, "PENDING_EDT", {}).get(token, "")
            if q_text:
                message.text = f"/edt {q_text}"
                return await cmd_quick_edit(client, message)
            else:
                return await message.reply_text(
                    "⚠️ <b>Edit session expired.</b>\n\nPlease send <code>/edt &lt;filter_name&gt;</code> directly here.",
                    parse_mode=enums.ParseMode.HTML
                )

    if data.startswith("fsub_"):
        req_id = data.split("_", 1)[1]
        req = temp.GROUP_MOVIE_REQS.get(req_id)
        if not req:
            return await message.reply("<b><i>Sorry, this request has expired. Please search again.</b></i>")
        if message.from_user.id != req["user"]:
            return await message.reply("<b><i>⚠️ This request is not for you!</b></i>")
            
        import logging
        logging.getLogger(__name__).info(f"[GROUP MOVIE] SHOW JOIN REQUEST")
        
        invite_link = await get_fsub_invite_link(client, AUTH_CHANNEL, creates_join_request=REQUEST_TO_JOIN_MODE)
        if not invite_link:
            await message.reply_text("Make sure Bot is admin in Forcesub channel")
            return
            
        btn_text = "📢 Send Join Request" if REQUEST_TO_JOIN_MODE else "📢 Join Channel"
        text = (
            "📢 **Channel Join Request**\n\n"
            "ഫയൽ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയയ്ക്കുക.\n\n"
            "Request അയച്ച ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
            "Please send a Join Request to our channel before getting the file.\n\n"
            "After sending the request, click Try Again below."
        ) if REQUEST_TO_JOIN_MODE else (
            "📢 **Force Subscribe Channel**\n\n"
            "ഫയൽ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n\n"
            "Join ചെയ്ത ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
            "Please join our channel before getting the file.\n\n"
            "After joining, click Try Again below."
        )
        btn = [
            [InlineKeyboardButton(btn_text, url=invite_link)],
            [InlineKeyboardButton("🔄 Try Again", callback_data=f"checksub#movie#{req_id}")]
        ]
        await client.send_message(
            chat_id=message.from_user.id,
            text=text,
            reply_markup=InlineKeyboardMarkup(btn),
            parse_mode=enums.ParseMode.MARKDOWN
        )
        return
        
    # --- SERIES & MOVIE REQUEST DEEP LINK FLOW ---
    log.info(
        f"[START DEEP LINK DISPATCH]\n"
        f"payload={data}\n"
        f"user_id={message.from_user.id if message.from_user else 0}\n"
        f"chat_type={message.chat.type}"
    )

    if data.startswith("all_"):
        file_id = data.split("_", 1)[1]
        await process_series_start(client, message.from_user.id, file_id, message=message)
        return
    elif data in getattr(temp, "MOVIE_STATE", {}) or data in getattr(temp, "SERIES_STATE", {}) or data in getattr(temp, "GETALL", {}):
        await process_series_start(client, message.from_user.id, data, message=message)
        return
    # --- END SERIES & MOVIE REQUEST DEEP LINK FLOW ---

    # --- SERIES & MOVIE DEEP LINK PM FLOW ---
    if data.startswith("getme_"):
        search_query = data.split("getme_", 1)[1].replace("_", " ").strip()
        if search_query:
            from plugins.series import is_super_filter_query, process_unified_filter_search
            if await is_super_filter_query(search_query):
                is_handled = await process_unified_filter_search(client, message, search_query)
                if is_handled:
                    return
            # Normal Filter search on Main Bot in PM
            from database.ia_filterdb import get_search_results
            from plugins.pm_filter import render_normal_grouped_results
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

    if data.startswith("norm_"):
        norm_key = data.split("_", 1)[1]
        from plugins.pm_filter import process_normal_filter_deeplink
        await process_normal_filter_deeplink(client, message, norm_key, user_id=message.from_user.id)
        return

    if data.startswith("series_") or data.startswith("s_"):
        series_key = data.split("_", 1)[1]
        from plugins.series import process_series_deeplink
        await process_series_deeplink(client, message, series_key)
        return

    if data.startswith("movie_") or data.startswith("smovie_") or data.startswith("m_"):
        movie_key = data.split("_", 1)[1]
        from plugins.series import process_movie_deeplink
        await process_movie_deeplink(client, message, movie_key)
        return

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
    # --- END SERIES & MOVIE DEEP LINK PM FLOW ---
    
    # Global Force Subscribe Check
    if AUTH_CHANNEL and (message.from_user.id not in ADMINS):
        if not await is_subscribed(client, message.from_user.id):
            invite_link = await get_fsub_invite_link(client, AUTH_CHANNEL, creates_join_request=REQUEST_TO_JOIN_MODE)

            if invite_link:
                req_cmd = data if len(message.command) > 1 else ""
                btn_text = "📢 Send Join Request" if REQUEST_TO_JOIN_MODE else "📢 Join Channel"
                text = (
                    "📢 **Channel Join Request**\n\n"
                    "ഫയൽ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിലേക്ക് Join Request അയയ്ക്കുക.\n\n"
                    "Request അയച്ച ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
                    "Please send a Join Request to our channel before getting the files.\n\n"
                    "After sending the request, click Try Again below."
                ) if REQUEST_TO_JOIN_MODE else (
                    "📢 **Force Subscribe Channel**\n\n"
                    "ഫയൽ ലഭിക്കുന്നതിന് മുമ്പ് ഞങ്ങളുടെ ചാനലിൽ Join ചെയ്യുക.\n\n"
                    "Join ചെയ്ത ശേഷം താഴെയുള്ള Try Again ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.\n\n"
                    "Please join our channel before getting the files.\n\n"
                    "After joining, click Try Again below."
                )
                btn = [
                    [InlineKeyboardButton(btn_text, url=invite_link)],
                    [InlineKeyboardButton("🔄 Try Again", callback_data=f"checksub#all#{req_cmd}" if req_cmd else f"checksub#main#0")]
                ]
                return await client.send_message(
                    chat_id=message.from_user.id,
                    text=text,
                    reply_markup=InlineKeyboardMarkup(btn),
                    parse_mode=enums.ParseMode.MARKDOWN
                )
    
    if data.split("-", 1)[0] == "VJ":
        user_id = int(data.split("-", 1)[1])
        vj = await referal_add_user(user_id, message.from_user.id)
        if vj and PREMIUM_AND_REFERAL_MODE == True:
            await message.reply(f"<b>You have joined using the referral link of user with ID {user_id}\n\nSend /start again to use the bot</b>")
            num_referrals = await get_referal_users_count(user_id)
            await client.send_message(chat_id = user_id, text = "<b>{} start the bot with your referral link\n\nTotal Referals - {}</b>".format(message.from_user.mention, num_referrals))
            if num_referrals == REFERAL_COUNT:
                time = REFERAL_PREMEIUM_TIME       
                seconds = await get_seconds(time)
                if seconds > 0:
                    expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
                    user_data = {"id": user_id, "expiry_time": expiry_time} 
                    await db.update_user(user_data)  # Use the update_user method to update or insert user data
                    await delete_all_referal_users(user_id)
                    await client.send_message(chat_id = user_id, text = "<b>You Have Successfully Completed Total Referal.\n\nYou Added In Premium For {}</b>".format(REFERAL_PREMEIUM_TIME))
                    return 
        else:
            from plugins.multilingual_ui import build_start_menu_keyboard
            reply_markup = build_start_menu_keyboard()
            b_name = getattr(getattr(client, "me", None), "first_name", None) or getattr(temp, "B_NAME", "Bot")
            u_name = getattr(getattr(client, "me", None), "username", None) or getattr(temp, "U_NAME", "Bot")
            mention = message.from_user.mention if message.from_user else "User"

            await message.reply_photo(
                photo=random.choice(PICS),
                caption=script.START_TXT.format(mention, u_name, b_name),
                reply_markup=reply_markup,
                parse_mode=enums.ParseMode.HTML
            )
            return 
    try:
        pre, file_id = data.split('_', 1)
    except:
        file_id = data
        pre = ""
    if data.split("-", 1)[0] in ["BATCH", "PBATCH"]:
        sts = await message.reply("<b>ᴘʟᴇᴀsᴇ ᴡᴀɪᴛ...</b>")
        is_pbatch = data.split("-", 1)[0] == "PBATCH"
        identifier = data.split("-", 1)[1]
        msgs = BATCH_FILES.get(identifier)
        if not msgs:
            try:
                # If identifier is an integer, it's a message ID in LOG_CHANNEL
                msg_id = int(identifier)
                post = await client.get_messages(LOG_CHANNEL, msg_id)
                if not post or not post.document:
                    await sts.edit("FAILED TO LOCATE BATCH DATA IN LOG_CHANNEL")
                    return
                file_id = post.document.file_id
            except ValueError:
                # Fallback to old raw file_id logic
                file_id = identifier

            try:
                file = await client.download_media(file_id)
                with open(file) as file_data:
                    msgs=json.loads(file_data.read())
                os.remove(file)
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"BATCH DOWNLOAD ERROR: {e}")
                await sts.edit("FAILED TO DOWNLOAD BATCH DATA")
                return await client.send_message(LOG_CHANNEL, f"UNABLE TO OPEN FILE.\n{e}")
            BATCH_FILES[identifier] = msgs

        from utils import get_async_file_delete_info
        del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()

        def batch_files_caption_builder(msg_doc, idx, total_count):
            title = msg_doc.get("title")
            size = get_size(int(msg_doc.get("size", 0)))
            f_caption = msg_doc.get("caption", "")
            if BATCH_FILE_CAPTION:
                try:
                    f_caption = BATCH_FILE_CAPTION.format(file_name='' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
                except Exception:
                    pass
            if not f_caption:
                f_caption = f"{title}" if title else ""
            f_caption += f"\n\n<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
            return f_caption

        try:
            await sts.delete()
        except Exception:
            pass

        sent_messages = await send_batch_files(
            client=client,
            chat_id=message.from_user.id,
            files=msgs,
            user_id=message.from_user.id,
            custom_caption_builder=batch_files_caption_builder
        )

        if sent_messages:
            try:
                k = await client.send_message(
                    chat_id=message.from_user.id,
                    text=f"<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\nᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b></blockquote>",
                    parse_mode=enums.ParseMode.HTML
                )
                from utils import schedule_filter_message_delete
                if k:
                    schedule_filter_message_delete(client, k.chat.id, k.id, del_sec)
            except Exception:
                pass
        return
    
    elif data.split("-", 1)[0] == "DSTORE":
        sts = await message.reply("<b>ᴘʟᴇᴀsᴇ ᴡᴀɪᴛ...</b>")
        b_string = data.split("-", 1)[1]
        decoded = (base64.urlsafe_b64decode(b_string + "=" * (-len(b_string) % 4))).decode("ascii")
        try:
            f_msg_id, l_msg_id, f_chat_id, protect = decoded.split("_", 3)
        except:
            f_msg_id, l_msg_id, f_chat_id = decoded.split("_", 2)
            protect = "/pbatch" if PROTECT_CONTENT else "batch"
        diff = int(l_msg_id) - int(f_msg_id)
        filesarr = []
        async for msg in client.iter_messages(int(f_chat_id), int(l_msg_id), int(f_msg_id)):
            if msg.media:
                media = getattr(msg, msg.media.value)
                file_type = msg.media
                file = getattr(msg, file_type.value)
                size = get_size(int(file.file_size))
                file_name = getattr(media, 'file_name', '')
                f_caption = getattr(msg, 'caption', file_name)
                if BATCH_FILE_CAPTION:
                    try:
                        f_caption=BATCH_FILE_CAPTION.format(file_name=file_name, file_size='' if size is None else size, file_caption=f_caption)
                    except:
                        f_caption = getattr(msg, 'caption', '')
                file_id = file.file_id
                if STREAM_MODE == True:
                    log_msg = await client.send_cached_media(chat_id=LOG_CHANNEL, file_id=file_id)
                    fileName = {quote_plus(get_name(log_msg))}
                    stream = f"{URL}watch/{str(log_msg.id)}/{quote_plus(get_name(log_msg))}?hash={get_hash(log_msg)}"
                    download = f"{URL}{str(log_msg.id)}/{quote_plus(get_name(log_msg))}?hash={get_hash(log_msg)}"
 
                if STREAM_MODE == True:
                    button = [[
                        InlineKeyboardButton("• ᴅᴏᴡɴʟᴏᴀᴅ •", url=download),
                        InlineKeyboardButton('• ᴡᴀᴛᴄʜ •', url=stream)
                    ],[
                        InlineKeyboardButton("• ᴡᴀᴛᴄʜ ɪɴ ᴡᴇʙ ᴀᴘᴘ •", web_app=WebAppInfo(url=stream))
                    ]]
                    reply_markup = InlineKeyboardMarkup(button)
                else:
                    reply_markup = None
                try:
                    p = await msg.copy(message.chat.id, caption="", protect_content=True if protect == "/pbatch" else False, reply_markup=reply_markup)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    p = await msg.copy(message.chat.id, caption="", protect_content=True if protect == "/pbatch" else False, reply_markup=reply_markup)
                except:
                    continue
            elif msg.empty:
                continue
            else:
                try:
                    p = await msg.copy(message.chat.id, protect_content=True if protect == "/pbatch" else False)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    p = await msg.copy(message.chat.id, protect_content=True if protect == "/pbatch" else False)
                except:
                    continue
            filesarr.append(p)
            await asyncio.sleep(1)
        await sts.delete()
        from utils import get_async_file_delete_info
        del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
        k = await client.send_message(chat_id = message.from_user.id, text=f"<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\nᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b></blockquote>")
        await asyncio.sleep(del_sec)
        for x in filesarr:
            await x.delete()
        await k.edit_text("<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>")
        return

    elif data.split("-", 1)[0] == "verify":
        userid = data.split("-", 2)[1]
        token = data.split("-", 3)[2]
        if str(message.from_user.id) != str(userid):
            return await message.reply_text(text="<b>ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ ᴏʀ ᴇxᴘɪʀᴇᴅ ʟɪɴᴋ</b>", protect_content=True)
        is_valid = await check_token(client, userid, token)
        if is_valid == True:
            text = "<b>ʜᴇʏ {} 👋,\n\nʏᴏᴜ ʜᴀᴠᴇ ᴄᴏᴍᴘʟᴇᴛᴇᴅ ᴛʜᴇ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ...\n\nɴᴏᴡ ʏᴏᴜ ʜᴀᴠᴇ ᴜɴʟɪᴍɪᴛᴇᴅ ᴀᴄᴄᴇss ᴛɪʟʟ ᴛᴏᴅᴀʏ ɴᴏᴡ ᴇɴᴊᴏʏ\n\n</b>"
            if PREMIUM_AND_REFERAL_MODE == True:
                text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴꜱ ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"           
            await message.reply_text(text=text.format(message.from_user.mention), protect_content=True)
            await verify_user(client, userid, token)
        else:
            return await message.reply_text(text="<b>ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ ᴏʀ ᴇxᴘɪʀᴇᴅ ʟɪɴᴋ</b>", protect_content=True)
            
    if data.startswith("sendfiles"):
        chat_id = int("-" + file_id.split("-")[1])
        userid = message.from_user.id if message.from_user else None
        settings = await get_settings(chat_id)
        pre = 'allfilesp' if settings['file_secure'] else 'allfiles'
        g = await get_shortlink(chat_id, f"https://telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}?start={pre}_{file_id}")
        btn = [[
            InlineKeyboardButton('ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ', url=g)
        ]]
        if settings['tutorial']:
            btn.append([InlineKeyboardButton('ʜᴏᴡ ᴛᴏ ᴅᴏᴡɴʟᴏᴀᴅ', url=await get_tutorial(chat_id))])
        text = "<b>✅ ʏᴏᴜʀ ғɪʟᴇ ʀᴇᴀᴅʏ ᴄʟɪᴄᴋ ᴏɴ ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ ʙᴜᴛᴛᴏɴ ᴛʜᴇɴ ᴏᴘᴇɴ ʟɪɴᴋ ᴛᴏ ɢᴇᴛ ғɪʟᴇ\n\n</b>"
        if PREMIUM_AND_REFERAL_MODE == True:
            text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴏᴘᴇɴɪɴɢ ʟɪɴᴋ ᴀɴᴅ ᴡᴀᴛᴄʜɪɴɢ ᴀᴅs ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
        k = await client.send_message(chat_id=message.from_user.id, text=text, reply_markup=InlineKeyboardMarkup(btn))
        await asyncio.sleep(300)
        await k.edit("<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>")
        return
        
    
    elif data.startswith("short"):
        user = message.from_user.id
        chat_id = temp.SHORT.get(user)
        settings = await get_settings(chat_id)
        pre = 'filep' if settings['file_secure'] else 'file'
        g = await get_shortlink(chat_id, f"https://telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}?start={pre}_{file_id}")
        btn = [[
            InlineKeyboardButton('ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ', url=g)
        ]]
        if settings['tutorial']:
            btn.append([InlineKeyboardButton('ʜᴏᴡ ᴛᴏ ᴅᴏᴡɴʟᴏᴀᴅ', url=await get_tutorial(chat_id))])
        text = "<b>✅ ʏᴏᴜʀ ғɪʟᴇ ʀᴇᴀᴅʏ ᴄʟɪᴄᴋ ᴏɴ ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ ʙᴜᴛᴛᴏɴ ᴛʜᴇɴ ᴏᴘᴇɴ ʟɪɴᴋ ᴛᴏ ɢᴇᴛ ғɪʟᴇ\n\n</b>"
        if PREMIUM_AND_REFERAL_MODE == True:
            text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴏᴘᴇɴɪɴɢ ʟɪɴᴋ ᴀɴᴅ ᴡᴀᴛᴄʜɪɴɢ ᴀᴅs ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
        k = await client.send_message(chat_id=user, text=text, reply_markup=InlineKeyboardMarkup(btn))
        await asyncio.sleep(1200)
        await k.edit("<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>")
        return
        
    elif data.startswith("allfiles"):
        import logging
        log = logging.getLogger(__name__)
        # Check temp.GETALL first
        files = temp.GETALL.get(file_id)

        if not files:
            log.warning(f"[ALLFILES START] GETALL NOT FOUND file_id={file_id}")
            return

        # Verification check ONCE before batch sending
        if not await db.has_premium_access(message.from_user.id):
            if not await check_verification(client, message.from_user.id) and VERIFY == True:
                btn = [[
                    InlineKeyboardButton("ᴠᴇʀɪғʏ", url=await get_token(client, message.from_user.id, f"https://telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}?start="))
                ],[
                    InlineKeyboardButton("ʜᴏᴡ ᴛᴏ ᴠᴇʀɪғʏ", url=VERIFY_TUTORIAL)
                ]]
                text = "<b>ʜᴇʏ {} 👋,\n\nʏᴏᴜ ᴀʀᴇ ɴᴏᴛ ᴠᴇʀɪғɪᴇᴅ ᴛᴏᴅᴀʏ, ᴘʟᴇᴀꜱᴇ ᴄʟɪᴄᴋ ᴏɴ ᴠᴇʀɪғʏ & ɢᴇᴛ ᴜɴʟɪᴍɪᴛᴇᴅ ᴀᴄᴄᴇꜱꜱ ғᴏʀ ᴛᴏᴅᴀʏ</b>"
                if PREMIUM_AND_REFERAL_MODE == True:
                    text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴꜱ ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
                return await message.reply_text(
                    text=text.format(message.from_user.mention),
                    protect_content=True,
                    reply_markup=InlineKeyboardMarkup(btn)
                )

        protect_content = True if (hasattr(message, "command") and len(message.command) > 1 and message.command[1].startswith("allfilesp")) else False

        # Bulk preload file details in ONE query
        file_ids_list = [f["file_id"] for f in files if isinstance(f, dict) and "file_id" in f]
        from database.ia_filterdb import get_bulk_file_details
        bulk_map = await get_bulk_file_details(file_ids_list)
        from utils import get_async_file_delete_info
        del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()

        def allfiles_caption_builder(f_doc, idx, total_count):
            title = f_doc.get("file_name")
            raw_sz = f_doc.get("file_size", 0)
            size = get_size(raw_sz) if raw_sz else "Unknown Size"
            f_caption = f_doc.get("caption", "")
            if CUSTOM_FILE_CAPTION:
                try:
                    f_caption = CUSTOM_FILE_CAPTION.format(file_name='' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
                except Exception:
                    pass
            if not f_caption:
                fname_str = f_doc.get('file_name', '')
                f_caption = f"{' '.join(filter(lambda x: not x.startswith('[') and not x.startswith('@'), fname_str.split()))}"
            f_caption += f"\n\n<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
            return f_caption

        merged_files = []
        for f in files:
            fid = f.get("file_id") if isinstance(f, dict) else f
            if fid:
                f_doc = bulk_map.get(fid, {})
                merged = {**f_doc, **(f if isinstance(f, dict) else {"file_id": fid})}
                if STREAM_MODE:
                    button = [[InlineKeyboardButton('sᴛʀᴇᴀᴍ ᴀɴᴅ ᴅᴏᴡɴʟᴏᴀᴅ', callback_data=f'generate_stream_link:{fid}')]]
                    merged["reply_markup"] = InlineKeyboardMarkup(button)
                merged_files.append(merged)

        sent_messages = await send_batch_files(
            client=client,
            chat_id=message.from_user.id,
            files=merged_files,
            user_id=message.from_user.id,
            protect_content=protect_content,
            custom_caption_builder=allfiles_caption_builder
        )

        if sent_messages:
            try:
                k = await client.send_message(
                    chat_id=message.from_user.id,
                    text=f"<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\nᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b></blockquote>",
                    parse_mode=enums.ParseMode.HTML
                )
                from utils import schedule_filter_message_delete
                if k:
                    schedule_filter_message_delete(client, k.chat.id, k.id, del_sec)
            except Exception:
                pass
        return    
        
    elif data.startswith("files"):
        user = message.from_user.id
        if temp.SHORT.get(user)==None:
            await message.reply_text(text="<b>Please Search Again in Group</b>")
        else:
            chat_id = temp.SHORT.get(user)
        settings = await get_settings(chat_id)
        pre = 'filep' if settings['file_secure'] else 'file'
        if settings['is_shortlink'] and not await db.has_premium_access(user):
            g = await get_shortlink(chat_id, f"https://telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}?start={pre}_{file_id}")
            btn = [[
                InlineKeyboardButton('ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ', url=g)
            ]]
            if settings['tutorial']:
                btn.append([InlineKeyboardButton('ʜᴏᴡ ᴛᴏ ᴅᴏᴡɴʟᴏᴀᴅ', url=await get_tutorial(chat_id))])
            text = "<b>✅ ʏᴏᴜʀ ғɪʟᴇ ʀᴇᴀᴅʏ ᴄʟɪᴄᴋ ᴏɴ ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ ʙᴜᴛᴛᴏɴ ᴛʜᴇɴ ᴏᴘᴇɴ ʟɪɴᴋ ᴛᴏ ɢᴇᴛ ғɪʟᴇ\n\n</b>"
            if PREMIUM_AND_REFERAL_MODE == True:
                text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴏᴘᴇɴɪɴɢ ʟɪɴᴋ ᴀɴᴅ ᴡᴀᴛᴄʜɪɴɢ ᴀᴅs ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
            k = await client.send_message(chat_id=message.from_user.id, text=text, reply_markup=InlineKeyboardMarkup(btn))
            await asyncio.sleep(1200)
            await k.edit("<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>")
            return
    user = message.from_user.id
    files_ = await get_file_details(file_id)           
    if not files_:
        pre, file_id = ((base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))).decode("ascii")).split("_", 1)
        try:
            if not await db.has_premium_access(message.from_user.id):
                if not await check_verification(client, message.from_user.id) and VERIFY == True:
                    btn = [[
                        InlineKeyboardButton("ᴠᴇʀɪғʏ", url=await get_token(client, message.from_user.id, f"https://telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}?start="))
                    ],[
                        InlineKeyboardButton("ʜᴏᴡ ᴛᴏ ᴠᴇʀɪғʏ", url=VERIFY_TUTORIAL)
                    ]]
                    text = "<b>ʜᴇʏ {} 👋,\n\nʏᴏᴜ ᴀʀᴇ ɴᴏᴛ ᴠᴇʀɪғɪᴇᴅ ᴛᴏᴅᴀʏ, ᴘʟᴇᴀꜱᴇ ᴄʟɪᴄᴋ ᴏɴ ᴠᴇʀɪғʏ & ɢᴇᴛ ᴜɴʟɪᴍɪᴛᴇᴅ ᴀᴄᴄᴇꜱꜱ ғᴏʀ ᴛᴏᴅᴀʏ</b>"
                    if PREMIUM_AND_REFERAL_MODE == True:
                        text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴꜱ ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
                    await message.reply_text(
                        text=text.format(message.from_user.mention),
                        protect_content=True,
                        reply_markup=InlineKeyboardMarkup(btn)
                    )
                    return
            if STREAM_MODE == True:
                button = [[InlineKeyboardButton('sᴛʀᴇᴀᴍ ᴀɴᴅ ᴅᴏᴡɴʟᴏᴀᴅ', callback_data=f'generate_stream_link:{file_id}')]]
                reply_markup=InlineKeyboardMarkup(button)
            else:
                reply_markup = None
            from utils import send_file_to_user_distributed, get_async_file_delete_info
            del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
            msg = await send_file_to_user_distributed(
                client=client,
                user_id=message.from_user.id,
                file_id=file_id,
                protect_content=True if pre == 'filep' else False,
                reply_markup=reply_markup,
                auto_delete_delay=0
            )
            filetype = msg.media
            file = getattr(msg, filetype.value)
            title = file.file_name
            size=get_size(file.file_size)
            f_caption = f"<code>{title}</code>"
            if CUSTOM_FILE_CAPTION:
                try:
                    f_caption=CUSTOM_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='')
                except:
                    return
            f_caption += f"\n\n<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
            await msg.edit_caption(caption=f_caption)
            btn = [[InlineKeyboardButton("✅ ɢᴇᴛ ғɪʟᴇ ᴀɢᴀɪɴ ✅", callback_data=f'del#{file_id}')]]
            k = await msg.reply(text=f"<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\nᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b></blockquote>")
            await asyncio.sleep(del_sec)
            await msg.delete()
            await k.edit_text("<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴀɢᴀɪɴ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴏɴ ʙᴇʟᴏᴡ ʙᴜᴛᴛᴏɴ</b>",reply_markup=InlineKeyboardMarkup(btn))
            return
        except:
            pass
        return await message.reply('No such file exist.')
    from utils import get_async_file_delete_info
    del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
    files = files_
    title = files["file_name"]
    size=get_size(files["file_size"])
    f_caption=files["caption"]
    if CUSTOM_FILE_CAPTION:
        try:
            f_caption=CUSTOM_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
        except:
            f_caption=f_caption
    if f_caption is None:
        f_caption = f"{' '.join(filter(lambda x: not x.startswith('[') and not x.startswith('@'), files['file_name'].split()))}"
    f_caption += f"\n\n<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
    if not await db.has_premium_access(message.from_user.id):
        if not await check_verification(client, message.from_user.id) and VERIFY == True:
            btn = [[
                InlineKeyboardButton("ᴠᴇʀɪғʏ", url=await get_token(client, message.from_user.id, f"https://telegram.me/{getattr(getattr(client, 'me', None), 'username', None) or temp.U_NAME}?start="))
            ],[
                InlineKeyboardButton("ʜᴏᴡ ᴛᴏ ᴠᴇʀɪғʏ", url=VERIFY_TUTORIAL)
            ]]
            text = "<b>ʜᴇʏ {} 👋,\n\nʏᴏᴜ ᴀʀᴇ ɴᴏᴛ ᴠᴇʀɪғɪᴇᴅ ᴛᴏᴅᴀʏ, ᴘʟᴇᴀꜱᴇ ᴄʟɪᴄᴋ ᴏɴ ᴠᴇʀɪғʏ & ɢᴇᴛ ᴜɴʟɪᴍɪᴛᴇᴅ ᴀᴄᴄᴇꜱꜱ ғᴏʀ ᴛᴏᴅᴀʏ</b>"
            if PREMIUM_AND_REFERAL_MODE == True:
                text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴꜱ ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
            await message.reply_text(
                text=text.format(message.from_user.mention),
                protect_content=True,
                reply_markup=InlineKeyboardMarkup(btn)
            )
            return
    if STREAM_MODE == True:
        button = [[InlineKeyboardButton('sᴛʀᴇᴀᴍ ᴀɴᴅ ᴅᴏᴡɴʟᴏᴀᴅ', callback_data=f'generate_stream_link:{file_id}')]]
        reply_markup=InlineKeyboardMarkup(button)
    else:
        reply_markup = None
    import logging
    log = logging.getLogger(__name__)
    
    msg = None
    client_bot_id = str(getattr(getattr(client, 'me', None), 'id', ''))
    actual_file_id = file_id
    if files and isinstance(files, dict):
        bot_fmap = files.get("bot_file_map", {})
        if client_bot_id and client_bot_id in bot_fmap:
            actual_file_id = bot_fmap[client_bot_id]

    try:
        log.info(f"[FILE SEND] request_id={actual_file_id}")
        from utils import send_file_to_user_distributed
        msg = await send_file_to_user_distributed(
            client=client,
            user_id=message.from_user.id,
            file_id=actual_file_id,
            caption=f_caption,
            protect_content=True if pre == 'filep' else False,
            reply_markup=reply_markup,
            chat_id_coord=files.get("chat_id") if isinstance(files, dict) else None,
            message_id_coord=files.get("message_id") if isinstance(files, dict) else None,
            auto_delete_delay=0
        )
        if msg:
            log.info(f"[FILE SEND] SUCCESS request_id={actual_file_id}")
    except Exception as e:
        log.error(f"[FILE SEND] ERROR: {e} file_id={actual_file_id}")
    if not msg:
        return await message.reply("⚠️ Error sending file. This file was indexed with a previous bot token. Please ask an admin to run <code>/remap_files</code>.")
        
    btn = [[InlineKeyboardButton("✅ ɢᴇᴛ ғɪʟᴇ ᴀɢᴀɪɴ ✅", callback_data=f'del#{file_id}')]]
    k = await msg.reply(text=f"<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\nᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b></blockquote>")
    
    async def delete_file_later():
        await asyncio.sleep(del_sec)
        try:
            await msg.delete()
        except:
            pass
        try:
            await k.edit_text("<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴀɢᴀɪɴ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴏɴ ʙᴇʟᴏᴡ ʙᴜᴛᴛᴏɴ</b>",reply_markup=InlineKeyboardMarkup(btn))
        except:
            pass
            
    asyncio.create_task(delete_file_later())
    return   


# ─── DISTRIBUTION CHANNEL COMMANDS (/dis, /deldis) ────────────────────────────

@Client.on_message(filters.command(["dis", "setdis", "set_dis", "distribution"]))
async def cmd_set_distribution(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    from plugins.series import _is_admin
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    args = message.text.split()
    from database.series_db import set_distribution_channel, get_distribution_channel

    if len(args) < 2:
        current_dis = await get_distribution_channel()
        status_txt = f"📢 <b>Current Distribution Channel:</b> <code>{current_dis}</code>\n\n" if current_dis else "ℹ️ <b>No Distribution Channel is currently configured.</b>\n\n"
        return await message.reply_text(
            f"{status_txt}"
            "⚙️ <b>How to configure Distribution Channel:</b>\n"
            "<code>/dis &lt;channel_id&gt;</code>\n\n"
            "<b>Example:</b>\n"
            "<code>/dis -1001234567890</code>\n\n"
            "🗑 <b>To remove:</b> <code>/deldis</code>\n\n"
            "<i>⚠️ Note: Both GDBOT and Child Bot must be Admins with post & delete permissions in this channel.</i>",
            parse_mode=enums.ParseMode.HTML
        )

    raw_cid = args[1].strip()
    try:
        cid = int(raw_cid)
    except ValueError:
        cid = raw_cid

    ch_title = None
    try:
        chat = await client.get_chat(cid)
        ch_title = chat.title
    except Exception as ce:
        logger.warning(f"[DISTRIBUTION] get_chat check warning for {cid}: {ce}")

    await set_distribution_channel(cid)
    logger.info(f"[DISTRIBUTION CONFIG] Channel set to {cid} by {uid}")

    title_line = f"🏷 <b>Channel Title:</b> <code>{ch_title}</code>\n" if ch_title else ""
    await message.reply_text(
        f"✅ <b>Distribution Channel Configured Successfully!</b>\n\n"
        f"{title_line}"
        f"📢 <b>Channel ID:</b> <code>{cid}</code>\n"
        f"⏱ <b>Auto-Delete Delay:</b> <code>5 minutes</code> (Active)\n\n"
        f"🛡 <i>Requested files (Normal and Super Filters) will now be sent via this channel and forwarded with channel mention, then immediately cleared from the channel to prevent copyright strikes on your bots.</i>\n\n"
        f"⚠️ <b>Important:</b> Make sure GDBOT and Child Bot are Admins in this channel with Post and Delete permissions.",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command(["deldis", "deldistribution", "remdis"]))
async def cmd_del_distribution(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    from plugins.series import _is_admin
    if not _is_admin(uid):
        return await message.reply_text("❌ <b>You are not authorized to use this command.</b>", parse_mode=enums.ParseMode.HTML)

    from database.series_db import delete_distribution_channel
    await delete_distribution_channel()
    logger.info(f"[DISTRIBUTION CONFIG] Channel deleted by {uid}")

    await message.reply_text(
        "✅ <b>Distribution channel setting removed.</b>\n\n"
        "⏱ <b>Auto-Delete Delay:</b> <code>1 minute</code> (Reverted to default)\n\n"
        "<i>Files will now be sent directly to users in PM.</i>",
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_message(filters.command('channel') & filters.user(ADMINS))
async def channel_info(bot, message):
    text = '📑 **Indexed channels/groups**\n'
    for channel in CHANNELS:
        chat = await bot.get_chat(channel)
        if chat.username:
            text += '\n@' + chat.username
        else:
            text += '\n' + chat.title or chat.first_name

    text += f'\n\n**Total:** {len(CHANNELS)}'

    if len(text) < 4096:
        await message.reply(text)
    else:
        file = 'Indexed channels.txt'
        with open(file, 'w') as f:
            f.write(text)
        await message.reply_document(file)
        os.remove(file)


@Client.on_message(filters.command('logs') & filters.user(ADMINS))
async def log_file(bot, message):
    try:
        await message.reply_document('TELEGRAM BOT.LOG')
    except Exception as e:
        await message.reply(str(e))

@Client.on_message(filters.command('delete') & filters.user(ADMINS))
async def delete(bot, message):
    reply = await bot.ask(message.from_user.id, "Now Send Me Media Which You Want to delete")
    if reply.media:
        msg = await message.reply("Processing...⏳", quote=True)
    else:
        await message.reply('Send Me Video, File Or Document.', quote=True)
        return

    for file_type in ("document", "video", "audio"):
        media = getattr(reply, file_type, None)
        if media is not None:
            break
    else:
        await msg.edit('This is not supported file format')
        return
    
    res = unpack_new_file_id(media.file_id)
    file_id = res[0] if isinstance(res, (tuple, list)) else res

    result = col.delete_one({
        'file_id': file_id,
    })
    if not result.deleted_count:
        result = sec_col.delete_one({
            'file_id': file_id,
        })
    if result.deleted_count:
        await msg.edit('File is successfully deleted from database')
    else:
        file_name = re.sub(r"(_|\-|\.|\+)", " ", str(media.file_name))
        unwanted_chars = ['[', ']', '(', ')']
        for char in unwanted_chars:
            file_name = file_name.replace(char, '')
        file_name = ' '.join(filter(lambda x: not x.startswith('@'), file_name.split()))
    
        result = col.delete_many({
            'file_name': file_name,
            'file_size': media.file_size
        })
        if not result.deleted_count:
            result = sec_col.delete_many({
                'file_name': file_name,
                'file_size': media.file_size
            })
        if result.deleted_count:
            await msg.edit('File is successfully deleted from database')
        else:
            # files indexed before https://github.com/EvamariaTG/EvaMaria/commit/f3d2a1bcb155faf44178e5d7a685a1b533e714bf#diff-86b613edf1748372103e94cacff3b578b36b698ef9c16817bb98fe9ef22fb669R39 
            # have original file name.
            result = col.delete_many({
                'file_name': media.file_name,
                'file_size': media.file_size
            })
            if not result.deleted_count:
                result = sec_col.delete_many({
                    'file_name': media.file_name,
                    'file_size': media.file_size
                })
            if result.deleted_count:
                await msg.edit('File is successfully deleted from database')
            else:
                await msg.edit('File not found in database')


@Client.on_message(filters.command(['delfiles', 'deleteall', 'delallfiles', 'delete_files', 'clearfiles']) & filters.user(ADMINS))
async def delete_all_index(bot, message):
    """
    Safe command to clear old indexed file records and file IDs.
    Preserves 100% of Super Filter definitions, titles, posters, aliases, and configurations.
    """
    from database.series_db import super_movies_col, series_col
    sm_count = await super_movies_col.count_documents({"status": {"$ne": "deleted"}})
    s_count = await series_col.count_documents({"status": {"$ne": "deleted"}})

    # Check for direct confirmation arguments: e.g. /delfiles yes or /delfiles confirm
    args = message.text.split(None, 1)
    if len(args) > 1 and args[1].lower().strip() in ["yes", "confirm", "force", "now", "true"]:
        status_msg = await message.reply_text(
            "⏳ <b>Safely clearing old indexed files and resetting file IDs...</b>\n<i>Preserving 100% of Super Filters...</i>",
            quote=True,
            parse_mode=enums.ParseMode.HTML
        )
        from database.ia_filterdb import clear_all_indexed_files
        results = await clear_all_indexed_files(clear_super_file_ids=True)
        if results.get("error"):
            return await status_msg.edit_text(
                f"❌ <b>Error clearing files:</b>\n\n<code>{results['error']}</code>",
                parse_mode=enums.ParseMode.HTML
            )
        summary_text = (
            "✅ <b>Successfully Cleared Old Indexed Files!</b>\n\n"
            "📊 <b>Deletion Summary:</b>\n"
            f"• <b>Primary Collection (<code>ia_filterdb</code>):</b> <code>{results['col_deleted']}</code> records deleted\n"
        )
        if results.get('sec_col_deleted'):
            summary_text += f"• <b>Secondary Collection:</b> <code>{results['sec_col_deleted']}</code> records deleted\n"
        summary_text += (
            f"• <b>Series Episode Files (<code>series_files</code>):</b> <code>{results['sfiles_deleted']}</code> records deleted\n\n"
            "🛡 <b>Preserved Configurations:</b>\n"
            f"• <b>Super Movie Filters:</b> <code>{results['super_movies_preserved']}</code> preserved (titles, posters, configs intact)\n"
            f"• <b>Series Filters:</b> <code>{results['series_preserved']}</code> preserved (titles, seasons, configs intact)\n"
            "• <b>MongoDB Background Indexes:</b> Preserved intact\n\n"
            "🚀 <b>Next Steps:</b>\n"
            "You can now run <code>/index</code> to reindex your storage channel.\n"
            "All newly indexed files will automatically synchronize with your existing Super Filters!"
        )
        return await status_msg.edit_text(summary_text, parse_mode=enums.ParseMode.HTML)

    confirm_text = (
        "⚠️ <b>CONFIRMATION: Safely Clear Old Indexed Files</b>\n\n"
        "This will clear old indexed file records from MongoDB so you can reindex fresh.\n\n"
        "<b>Collections Affected:</b>\n"
        "• <code>ia_filterdb</code>: Clears indexed file records (preserves indexes)\n"
        "• <code>series_files</code>: Clears old episode file references\n"
        "• <code>super_movies</code>: Clears old file ID links\n\n"
        "🛡 <b>GUARANTEED PRESERVED:</b>\n"
        f"✅ <b>{sm_count} Super Movie Filters:</b> All titles, posters, aliases, IMDb IDs, configs preserved 100%!\n"
        f"✅ <b>{s_count} Series Filters:</b> All series names, keys, posters, captions preserved 100%!\n"
        "✅ <b>Zero lost filters:</b> Newly indexed files will automatically match & sync!\n\n"
        "<b>Are you sure you want to proceed?</b>\n"
        "<i>💡 Tip: You can also send <code>/delfiles yes</code> to clear immediately without prompt.</i>"
    )

    markup = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Yes, Clear Old Files", callback_data="delfiles_confirm"),
            InlineKeyboardButton("❌ Cancel", callback_data="delfiles_cancel")
        ]
    ])
    await message.reply_text(confirm_text, reply_markup=markup, quote=True, parse_mode=enums.ParseMode.HTML)


@Client.on_callback_query(filters.regex(r'^(delfiles_confirm|autofilter_delete)$'))
async def delete_all_index_confirm(bot, query):
    if query.from_user.id not in ADMINS and str(query.from_user.id) not in [str(a) for a in ADMINS]:
        return await query.answer("⚠️ Admin only.", show_alert=True)

    await query.answer("Processing safe file clearance... ⏳")
    await query.message.edit_text("⏳ <b>Safely clearing old indexed files and resetting file IDs...</b>\n<i>Preserving all Super Filters...</i>", parse_mode=enums.ParseMode.HTML)

    from database.ia_filterdb import clear_all_indexed_files
    results = await clear_all_indexed_files(clear_super_file_ids=True)

    if results.get("error"):
        return await query.message.edit_text(
            f"❌ <b>Error clearing files:</b>\n\n<code>{results['error']}</code>",
            parse_mode=enums.ParseMode.HTML
        )

    summary_text = (
        "✅ <b>Successfully Cleared Old Indexed Files!</b>\n\n"
        "📊 <b>Deletion Summary:</b>\n"
        f"• <b>Primary Collection (<code>col</code>):</b> <code>{results['col_deleted']}</code> records deleted\n"
    )
    if results['sec_col_deleted']:
        summary_text += f"• <b>Secondary Collection (<code>sec_col</code>):</b> <code>{results['sec_col_deleted']}</code> records deleted\n"
    summary_text += (
        f"• <b>Series Episode Files (<code>series_files</code>):</b> <code>{results['sfiles_deleted']}</code> records deleted\n\n"
        "🛡 <b>Preserved Configurations:</b>\n"
        f"• <b>Super Movie Filters:</b> <code>{results['super_movies_preserved']}</code> preserved (file IDs cleared)\n"
        f"• <b>Series Filters:</b> <code>{results['series_preserved']}</code> preserved\n"
        "• <b>MongoDB Background Indexes:</b> Preserved intact\n\n"
        "🚀 <b>Next Steps:</b>\n"
        "You can now run <code>/index</code> to reindex your channel.\n"
        "All newly indexed files will automatically synchronize with your existing Super Filters!"
    )
    await query.message.edit_text(summary_text, parse_mode=enums.ParseMode.HTML)


@Client.on_callback_query(filters.regex(r'^delfiles_cancel$'))
async def delete_all_index_cancel(bot, query):
    if query.from_user.id not in ADMINS and str(query.from_user.id) not in [str(a) for a in ADMINS]:
        return await query.answer("⚠️ Admin only.", show_alert=True)
    await query.message.edit_text("🚫 <b>Operation Cancelled.</b>\n<i>No files or database records were modified.</i>", parse_mode=enums.ParseMode.HTML)


@Client.on_message(filters.command('settings'))
async def settings(client, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"You are anonymous admin. Use /connect {message.chat.id} in PM")
    chat_type = message.chat.type

    if chat_type == enums.ChatType.PRIVATE:
        grpid = await active_connection(str(userid))
        if grpid is not None:
            grp_id = grpid
            try:
                chat = await client.get_chat(grpid)
                title = chat.title
            except:
                await message.reply_text("Make sure I'm present in your group!!", quote=True)
                return
        else:
            await message.reply_text("I'm not connected to any groups!", quote=True)
            return

    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grp_id = message.chat.id
        title = message.chat.title

    else:
        return

    st = await client.get_chat_member(grp_id, userid)
    if (
            st.status != enums.ChatMemberStatus.ADMINISTRATOR
            and st.status != enums.ChatMemberStatus.OWNER
            and str(userid) not in ADMINS
    ):
        return
    
    settings = await get_settings(grp_id)

    try:
        if settings['max_btn']:
            settings = await get_settings(grp_id)
    except KeyError:
    #    await save_group_settings(grp_id, 'fsub', None)
        await save_group_settings(grp_id, 'max_btn', False)
        settings = await get_settings(grp_id)
    if 'is_shortlink' not in settings.keys():
        await save_group_settings(grp_id, 'is_shortlink', False)
    else:
        pass

    if settings is not None:
        buttons = [
            [
                InlineKeyboardButton(
                    'Rᴇsᴜʟᴛ Pᴀɢᴇ',
                    callback_data=f'setgs#button#{settings["button"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    'Bᴜᴛᴛᴏɴ' if settings["button"] else 'Tᴇxᴛ',
                    callback_data=f'setgs#button#{settings["button"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Pʀᴏᴛᴇᴄᴛ Cᴏɴᴛᴇɴᴛ',
                    callback_data=f'setgs#file_secure#{settings["file_secure"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '✔ Oɴ' if settings["file_secure"] else '✘ Oғғ',
                    callback_data=f'setgs#file_secure#{settings["file_secure"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Iᴍᴅʙ',
                    callback_data=f'setgs#imdb#{settings["imdb"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '✔ Oɴ' if settings["imdb"] else '✘ Oғғ',
                    callback_data=f'setgs#imdb#{settings["imdb"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Sᴘᴇʟʟ Cʜᴇᴄᴋ',
                    callback_data=f'setgs#spell_check#{settings["spell_check"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '✔ Oɴ' if settings["spell_check"] else '✘ Oғғ',
                    callback_data=f'setgs#spell_check#{settings["spell_check"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Wᴇʟᴄᴏᴍᴇ Msɢ',
                    callback_data=f'setgs#welcome#{settings["welcome"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '✔ Oɴ' if settings["welcome"] else '✘ Oғғ',
                    callback_data=f'setgs#welcome#{settings["welcome"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Aᴜᴛᴏ-Dᴇʟᴇᴛᴇ',
                    callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '10 Mɪɴs' if settings["auto_delete"] else '✘ Oғғ',
                    callback_data=f'setgs#auto_delete#{settings["auto_delete"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Aᴜᴛᴏ-Fɪʟᴛᴇʀ',
                    callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '✔ Oɴ' if settings["auto_ffilter"] else '✘ Oғғ',
                    callback_data=f'setgs#auto_ffilter#{settings["auto_ffilter"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'Mᴀx Bᴜᴛᴛᴏɴs',
                    callback_data=f'setgs#max_btn#{settings["max_btn"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '10' if settings["max_btn"] else f'{MAX_B_TN}',
                    callback_data=f'setgs#max_btn#{settings["max_btn"]}#{grp_id}',
                ),
            ],
            [
                InlineKeyboardButton(
                    'ShortLink',
                    callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{grp_id}',
                ),
                InlineKeyboardButton(
                    '✔ Oɴ' if settings["is_shortlink"] else '✘ Oғғ',
                    callback_data=f'setgs#is_shortlink#{settings["is_shortlink"]}#{grp_id}',
                ),
            ],
        ]
        btn = [[
            InlineKeyboardButton("Oᴘᴇɴ Hᴇʀᴇ ↓", callback_data=f"opnsetgrp#{grp_id}"),
            InlineKeyboardButton("Oᴘᴇɴ Iɴ PM ⇲", callback_data=f"opnsetpm#{grp_id}")
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        if chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            await message.reply_text(
                text="<b>Dᴏ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ᴏᴘᴇɴ sᴇᴛᴛɪɴɢs ʜᴇʀᴇ ?</b>",
                reply_markup=InlineKeyboardMarkup(btn),
                disable_web_page_preview=True,
                parse_mode=enums.ParseMode.HTML,
                reply_to_message_id=message.id
            )
        else:
            await message.reply_text(
                text=f"<b>Cʜᴀɴɢᴇ Yᴏᴜʀ Sᴇᴛᴛɪɴɢs Fᴏʀ {title} As Yᴏᴜʀ Wɪsʜ ⚙</b>",
                reply_markup=reply_markup,
                disable_web_page_preview=True,
                parse_mode=enums.ParseMode.HTML,
                reply_to_message_id=message.id
            )



@Client.on_message(filters.command('set_template'))
async def save_template(client, message):
    sts = await message.reply("Checking template")
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"You are anonymous admin. Use /connect {message.chat.id} in PM")
    chat_type = message.chat.type

    if chat_type == enums.ChatType.PRIVATE:
        grpid = await active_connection(str(userid))
        if grpid is not None:
            grp_id = grpid
            try:
                chat = await client.get_chat(grpid)
                title = chat.title
            except:
                await message.reply_text("Make sure I'm present in your group!!", quote=True)
                return
        else:
            await message.reply_text("I'm not connected to any groups!", quote=True)
            return

    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grp_id = message.chat.id
        title = message.chat.title

    else:
        return

    st = await client.get_chat_member(grp_id, userid)
    if (
            st.status != enums.ChatMemberStatus.ADMINISTRATOR
            and st.status != enums.ChatMemberStatus.OWNER
            and str(userid) not in ADMINS
    ):
        return

    if len(message.command) < 2:
        return await sts.edit("No Input!!")
    template = message.text.split(" ", 1)[1]
    await save_group_settings(grp_id, 'template', template)
    await sts.edit(f"Successfully changed template for {title} to\n\n{template}")


@Client.on_message((filters.command(["request", "Request"]) | filters.regex("#request") | filters.regex("#Request")) & filters.group)
async def requests(bot, message):
    if REQST_CHANNEL is None: return # Must add REQST_CHANNEL to use this feature
    if message.reply_to_message:
        chat_id = message.chat.id
        reporter = str(message.from_user.id)
        mention = message.from_user.mention
        success = True
        content = message.reply_to_message.text
        try:
            if REQST_CHANNEL is not None:
                btn = [[
                    InlineKeyboardButton('View Request', url=f"{message.reply_to_message.link}"),
                    InlineKeyboardButton('Show Options', callback_data=f'show_option#{reporter}')
                ]]
                reported_post = await bot.send_message(chat_id=REQST_CHANNEL, text=f"<b>𝖱𝖾𝗉𝗈𝗋𝗍𝖾𝗋 : {mention} ({reporter})\n\n𝖬𝖾𝗌𝗌𝖺𝗀𝖾 : {content}</b>", reply_markup=InlineKeyboardMarkup(btn))
                success = True
            elif len(content) >= 3:
                for admin in ADMINS:
                    btn = [[
                        InlineKeyboardButton('View Request', url=f"{message.reply_to_message.link}"),
                        InlineKeyboardButton('Show Options', callback_data=f'show_option#{reporter}')
                    ]]
                    reported_post = await bot.send_message(chat_id=admin, text=f"<b>𝖱𝖾𝗉𝗈𝗋𝗍𝖾𝗋 : {mention} ({reporter})\n\n𝖬𝖾𝗌𝗌𝖺𝗀𝖾 : {content}</b>", reply_markup=InlineKeyboardMarkup(btn))
                    success = True
            else:
                if len(content) < 3:
                    await message.reply_text("<b>You must type about your request [Minimum 3 Characters]. Requests can't be empty.</b>")
            if len(content) < 3:
                success = False
        except Exception as e:
            await message.reply_text(f"Error: {e}")
            pass
        
    elif message.text:
        chat_id = message.chat.id
        reporter = str(message.from_user.id)
        mention = message.from_user.mention
        success = True
        content = message.text
        keywords = ["#request", "/request", "#Request", "/Request"]
        for keyword in keywords:
            if keyword in content:
                content = content.replace(keyword, "")
        try:
            if REQST_CHANNEL is not None and len(content) >= 3:
                btn = [[
                    InlineKeyboardButton('View Request', url=f"{message.link}"),
                    InlineKeyboardButton('Show Options', callback_data=f'show_option#{reporter}')
                ]]
                reported_post = await bot.send_message(chat_id=REQST_CHANNEL, text=f"<b>𝖱𝖾𝗉𝗈𝗋𝗍𝖾𝗋 : {mention} ({reporter})\n\n𝖬𝖾𝗌𝗌𝖺𝗀𝖾 : {content}</b>", reply_markup=InlineKeyboardMarkup(btn))
                success = True
            elif len(content) >= 3:
                for admin in ADMINS:
                    btn = [[
                        InlineKeyboardButton('View Request', url=f"{message.link}"),
                        InlineKeyboardButton('Show Options', callback_data=f'show_option#{reporter}')
                    ]]
                    reported_post = await bot.send_message(chat_id=admin, text=f"<b>𝖱𝖾𝗉𝗈𝗋𝗍𝖾𝗋 : {mention} ({reporter})\n\n𝖬𝖾𝗌𝗌𝖺𝗀𝖾 : {content}</b>", reply_markup=InlineKeyboardMarkup(btn))
                    success = True
            else:
                if len(content) < 3:
                    await message.reply_text("<b>You must type about your request [Minimum 3 Characters]. Requests can't be empty.</b>")
            if len(content) < 3:
                success = False
        except Exception as e:
            await message.reply_text(f"Error: {e}")
            pass

    else:
        success = False
    
    if success:
        link = await bot.create_chat_invite_link(int(REQST_CHANNEL))
        btn = [[
            InlineKeyboardButton('Join Channel', url=link.invite_link),
            InlineKeyboardButton('View Request', url=f"{reported_post.link}")
        ]]
        await message.reply_text("<b>Your request has been added! Please wait for some time.\n\nJoin Channel First & View Request</b>", reply_markup=InlineKeyboardMarkup(btn))
    
@Client.on_message(filters.command("send") & filters.user(ADMINS))
async def send_msg(bot, message):
    if message.reply_to_message:
        target_id = message.text.split(" ", 1)[1]
        out = "Users Saved In DB Are:\n\n"
        success = False
        try:
            user = await bot.get_users(target_id)
            users = await db.get_all_users()
            async for usr in users:
                out += f"{usr['id']}"
                out += '\n'
            if str(user.id) in str(out):
                await message.reply_to_message.copy(int(user.id))
                success = True
            else:
                success = False
            if success:
                await message.reply_text(f"<b>Your message has been successfully send to {user.mention}.</b>")
            else:
                await message.reply_text("<b>This user didn't started this bot yet !</b>")
        except Exception as e:
            await message.reply_text(f"<b>Error: {e}</b>")
    else:
        await message.reply_text("<b>Use this command as a reply to any message using the target chat id. For eg: /send userid</b>")

@Client.on_message(filters.command("deletefiles") & filters.user(ADMINS))
async def deletemultiplefiles(bot, message):
    chat_type = message.chat.type
    if chat_type != enums.ChatType.PRIVATE:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, This command won't work in groups. It only works on my PM !</b>")
    else:
        pass
    try:
        keyword = message.text.split(" ", 1)[1]
    except:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, Give me a keyword along with the command to delete files.</b>")
    k = await bot.send_message(chat_id=message.chat.id, text=f"<b>Fetching Files for your query {keyword} on DB... Please wait...</b>")
    files, total = await get_bad_files(keyword)
    await k.delete()
    #await k.edit_text(f"<b>Found {total} files for your query {keyword} !\n\nFile deletion process will start in 5 seconds !</b>")
    #await asyncio.sleep(5)
    btn = [[
       InlineKeyboardButton("Yes, Continue !", callback_data=f"killfilesdq#{keyword}")
    ],[
       InlineKeyboardButton("No, Abort operation !", callback_data="close_data")
    ]]
    await message.reply_text(
        text=f"<b>Found {total} files for your query {keyword} !\n\nDo you want to delete?</b>",
        reply_markup=InlineKeyboardMarkup(btn),
        parse_mode=enums.ParseMode.HTML
    )

@Client.on_message(filters.command("shortlink"))
async def shortlink(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"You are anonymous admin. Turn off anonymous admin and try again this command")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, This command only works on groups !\n\n<u>Follow These Steps to Connect Shortener:</u>\n\n1. Add Me in Your Group with Full Admin Rights\n\n2. After Adding in Grp, Set your Shortener\n\nSend this command in your group\n\n—> /shortlink ""{your_shortener_website_name} {your_shortener_api}\n\n#Sample:-\n/shortlink kpslink.in CAACAgUAAxkBAAEJ4GtkyPgEzpIUC_DSmirN6eFWp4KInAACsQoAAoHSSFYub2D15dGHfy8E\n\nThat's it!!! Enjoy Earning Money 💲\n\n[[[ Trusted Earning Site - https://kpslink.in]]]\n\nIf you have any Doubts, Feel Free to Ask me - @kingvj01\n\n(Puriyala na intha contact la message pannunga - @kngvj01)</b>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    data = message.text
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return await message.reply_text("<b>You don't have access to use this command!\n\nAdd Me to Your Own Group as Admin and Try This Command\n\nFor More PM Me With This Command</b>")
    else:
        pass
    try:
        command, shortlink_url, api = data.split(" ")
    except:
        return await message.reply_text("<b>Command Incomplete :(\n\nGive me a shortener website link and api along with the command !\n\nFormat: <code>/shortlink kpslink.in e3d82cdf8f9f4783c42170b515d1c271fb1c4500</code></b>")
    reply = await message.reply_text("<b>Please Wait...</b>")
    shortlink_url = re.sub(r"https?://?", "", shortlink_url)
    shortlink_url = re.sub(r"[:/]", "", shortlink_url)
    await save_group_settings(grpid, 'shortlink', shortlink_url)
    await save_group_settings(grpid, 'shortlink_api', api)
    await save_group_settings(grpid, 'is_shortlink', True)
    await reply.edit_text(f"<b>Successfully added shortlink API for {title}.\n\nCurrent Shortlink Website: <code>{shortlink_url}</code>\nCurrent API: <code>{api}</code></b>")
    
@Client.on_message(filters.command("setshortlinkoff"))
async def offshortlink(bot, message):
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("I will Work Only in group")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return await message.reply_text("<b>You don't have access to use this command!\n\nAdd Me to Your Own Group as Admin and Try This Command\n\nFor More PM Me With This Command</b>")
    else:
        pass
    await save_group_settings(grpid, 'is_shortlink', False)
    # ENABLE_SHORTLINK = False
    return await message.reply_text("Successfully disabled shortlink")
    
@Client.on_message(filters.command("setshortlinkon"))
async def onshortlink(bot, message):
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("I will Work Only in group")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return await message.reply_text("<b>You don't have access to use this command!\n\nAdd Me to Your Own Group as Admin and Try This Command\n\nFor More PM Me With This Command</b>")
    else:
        pass
    settings = await get_settings(grpid)
    if not settings['shortlink']:
        return await message.reply_text("**First Add Your Shortlink Url And Api By /shortlink Command, Then Turn Me On.**")
    await save_group_settings(grpid, 'is_shortlink', True)
    # ENABLE_SHORTLINK = True
    return await message.reply_text("Successfully enabled shortlink")

@Client.on_message(filters.command("shortlink_info"))
async def showshortlink(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"You are anonymous admin. Turn off anonymous admin and try again this command")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, This Command Only Works in Group\n\nTry this command in your own group, if you are using me in your group</b>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    chat_id=message.chat.id
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return await message.reply_text("<b>Tʜɪs ᴄᴏᴍᴍᴀɴᴅ Wᴏʀᴋs Oɴʟʏ Fᴏʀ ᴛʜɪs Gʀᴏᴜᴘ Oᴡɴᴇʀ/Aᴅᴍɪɴ\n\nTʀʏ ᴛʜɪs ᴄᴏᴍᴍᴀɴᴅ ɪɴ ʏᴏᴜʀ Oᴡɴ Gʀᴏᴜᴘ, Iғ Yᴏᴜ Aʀᴇ Usɪɴɢ Mᴇ Iɴ Yᴏᴜʀ Gʀᴏᴜᴘ</b>")
    else:
        settings = await get_settings(chat_id) #fetching settings for group
        if 'shortlink' in settings.keys() and 'tutorial' in settings.keys():
            su = settings['shortlink']
            sa = settings['shortlink_api']
            st = settings['tutorial']
            return await message.reply_text(f"<b>Shortlink Website: <code>{su}</code>\n\nApi: <code>{sa}</code>\n\nTutorial: <code>{st}</code></b>")
        elif 'shortlink' in settings.keys() and 'tutorial' not in settings.keys():
            su = settings['shortlink']
            sa = settings['shortlink_api']
            return await message.reply_text(f"<b>Shortener Website: <code>{su}</code>\n\nApi: <code>{sa}</code>\n\nTutorial Link Not Connected\n\nYou can Connect Using /set_tutorial command</b>")
        elif 'shortlink' not in settings.keys() and 'tutorial' in settings.keys():
            st = settings['tutorial']
            return await message.reply_text(f"<b>Tutorial: <code>{st}</code>\n\nShortener Url Not Connected\n\nYou can Connect Using /shortlink command</b>")
        else:
            return await message.reply_text("Shortener url and Tutorial Link Not Connected. Check this commands, /shortlink and /set_tutorial")
        

@Client.on_message(filters.command("set_tutorial"))
async def settutorial(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"You are anonymous admin. Turn off anonymous admin and try again this command")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("This Command Work Only in group\n\nTry it in your own group")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return
    else:
        pass
    if len(message.command) == 1:
        return await message.reply("<b>Give me a tutorial link along with this command\n\nCommand Usage: /set_tutorial your tutorial link</b>")
    elif len(message.command) == 2:
        reply = await message.reply_text("<b>Please Wait...</b>")
        tutorial = message.command[1]
        await save_group_settings(grpid, 'tutorial', tutorial)
        await save_group_settings(grpid, 'is_tutorial', True)
        await reply.edit_text(f"<b>Successfully Added Tutorial\n\nHere is your tutorial link for your group {title} - <code>{tutorial}</code></b>")
    else:
        return await message.reply("<b>You entered Incorrect Format\n\nFormat: /set_tutorial your tutorial link</b>")

@Client.on_message(filters.command("remove_tutorial"))
async def removetutorial(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"You are anonymous admin. Turn off anonymous admin and try again this command")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("This Command Work Only in group\n\nTry it in your own group")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return
    else:
        pass
    reply = await message.reply_text("<b>Please Wait...</b>")
    await save_group_settings(grpid, 'tutorial', "")
    await save_group_settings(grpid, 'is_tutorial', False)
    await reply.edit_text(f"<b>Successfully Removed Your Tutorial Link!!!</b>")

@Client.on_message(filters.command("restart") & filters.user(ADMINS))
async def stop_button(bot, message):
    msg = await bot.send_message(text="**🔄 𝙿𝚁𝙾𝙲𝙴𝚂𝚂𝙴𝚂 𝚂𝚃𝙾𝙿𝙴𝙳. 𝙱𝙾𝚃 𝙸𝚂 𝚁𝙴𝚂𝚃𝙰𝚁𝚃𝙸𝙽𝙶...**", chat_id=message.chat.id)       
    import sys
    import os
    import asyncio
    await asyncio.sleep(3)
    await msg.edit("**✅️ 𝙱𝙾𝚃 𝙸𝚂 𝚁𝙴𝚂𝚃𝙰𝚁𝚃𝙴𝙳. 𝙽𝙾𝚆 𝚈𝙾𝚄 𝙲𝙰𝙽 𝚄𝚂𝙴 𝙼𝙴**")
    os.execl(sys.executable, sys.executable, *sys.argv)

@Client.on_message(filters.command("nofsub"))
async def nofsub(client, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"<b>You are anonymous admin. Turn off anonymous admin and try again this command</b>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>This Command Work Only in group\n\nTry it in your own group</b>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await client.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return
    else:
        pass
    await save_group_settings(grpid, 'fsub', None)
    await message.reply_text(f"<b>Successfully removed force subscribe from {title}.</b>")

@Client.on_message(filters.command('fsub'))
async def fsub(client, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply(f"<b>You are anonymous admin. Turn off anonymous admin and try again this command</b>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>This Command Work Only in group\n\nTry it in your own group</b>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await client.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and str(userid) not in ADMINS:
        return
    else:
        pass
    try:
        ids = message.text.split(" ", 1)[1]
        fsub_ids = [int(id) for id in ids.split()]
    except IndexError:
        return await message.reply_text("<b>Command Incomplete!\n\nAdd Multiple Channel By Seperate Space. Like: /fsub id1 id2 id3</b>")
    except ValueError:
        return await message.reply_text('<b>Make Sure Ids are Integer.</b>')        
    channels = "Channels:\n"
    for id in fsub_ids:
        try:
            chat = await client.get_chat(id)
        except Exception as e:
            await message.reply_text(f"<b>Bot is not an admin in {id} or channel is private.</b>")
            return
        channels += f"{chat.title}\n"
    await save_group_settings(grpid, 'fsub', fsub_ids)
    await message.reply_text(f"<b>Successfully added force subscribe in {title}\n\n{channels}</b>")

@Client.on_message(filters.command("add_premium"))
async def add_premium_cmd_handler(client, message):
    if PREMIUM_AND_REFERAL_MODE == False:
        return 
    user_id = message.from_user.id
    if user_id not in ADMINS:
        await message.delete()
        return
    if len(message.command) == 3:
        user_id = int(message.command[1])  # Convert the user_id to integer
        time = message.command[2]        
        seconds = await get_seconds(time)
        if seconds > 0:
            expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
            user_data = {"id": user_id, "expiry_time": expiry_time}  # Using "id" instead of "user_id"
            await db.update_user(user_data)  # Use the update_user method to update or insert user data
            await message.reply_text("Premium access added to the user.")            
            await client.send_message(
                chat_id=user_id,
                text=f"<b>ᴘʀᴇᴍɪᴜᴍ ᴀᴅᴅᴇᴅ ᴛᴏ ʏᴏᴜʀ ᴀᴄᴄᴏᴜɴᴛ ꜰᴏʀ {time} ᴇɴᴊᴏʏ 😀\n</b>",                
            )
        else:
            await message.reply_text("Invalid time format. Please use '1day for days', '1hour for hours', or '1min for minutes', or '1month for months' or '1year for year'")
    else:
        await message.reply_text("<b>Usage: /add_premium user_id time \n\nExample /add_premium 1252789 10day \n\n(e.g. for time units '1day for days', '1hour for hours', or '1min for minutes', or '1month for months' or '1year for year')</b>")
        
@Client.on_message(filters.command("remove_premium"))
async def remove_premium_cmd_handler(client, message):
    if PREMIUM_AND_REFERAL_MODE == False:
        return 
    user_id = message.from_user.id
    if user_id not in ADMINS:
        await message.delete()
        return
    if len(message.command) == 2:
        user_id = int(message.command[1])  # Convert the user_id to integer
      #  time = message.command[2]
        time = "1s"
        seconds = await get_seconds(time)
        if seconds > 0:
            expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
            user_data = {"id": user_id, "expiry_time": expiry_time}  # Using "id" instead of "user_id"
            await db.update_user(user_data)  # Use the update_user method to update or insert user data
            await message.reply_text("Premium access removed to the user.")
            await client.send_message(
                chat_id=user_id,
                text="<b>premium removed by admins \n\n Contact Admin if this is mistake \n\n 👮 Admin : {} \n</b>".format(OWNER_LNK),                
            )
        else:
            await message.reply_text("Invalid time format.'")
    else:
        await message.reply_text("Usage: /remove_premium user_id")
        
@Client.on_message(filters.command("plan"))
async def plans_cmd_handler(client, message): 
    if PREMIUM_AND_REFERAL_MODE == False:
        return 
    btn = [            
        [InlineKeyboardButton("ꜱᴇɴᴅ ᴘᴀʏᴍᴇɴᴛ ʀᴇᴄᴇɪᴘᴛ 🧾", url=OWNER_LNK)],
        [InlineKeyboardButton("⚠️ ᴄʟᴏsᴇ / ᴅᴇʟᴇᴛᴇ ⚠️", callback_data="close_data")]
    ]
    reply_markup = InlineKeyboardMarkup(btn)
    await message.reply_photo(
        photo=PAYMENT_QR,
        caption=PAYMENT_TEXT,
        reply_markup=reply_markup
    )
        
@Client.on_message(filters.command("myplan"))
async def check_plans_cmd(client, message):
    if PREMIUM_AND_REFERAL_MODE == False:
        return 
    user_id  = message.from_user.id
    if await db.has_premium_access(user_id):         
        remaining_time = await db.check_remaining_uasge(user_id)             
        expiry_time = remaining_time + datetime.datetime.now()
        await message.reply_text(f"**Your plans details are :\n\nRemaining Time : {remaining_time}\n\nExpirytime : {expiry_time}**")
    else:
        btn = [ 
            [InlineKeyboardButton("ɢᴇᴛ ғʀᴇᴇ ᴛʀᴀɪʟ ғᴏʀ 𝟻 ᴍɪɴᴜᴛᴇꜱ ☺️", callback_data="get_trail")],
            [InlineKeyboardButton("ʙᴜʏ sᴜʙsᴄʀɪᴘᴛɪᴏɴ : ʀᴇᴍᴏᴠᴇ ᴀᴅs", callback_data="buy_premium")],
            [InlineKeyboardButton("⚠️ ᴄʟᴏsᴇ / ᴅᴇʟᴇᴛᴇ ⚠️", callback_data="close_data")]
        ]
        reply_markup = InlineKeyboardMarkup(btn)
        m=await message.reply_sticker("CAACAgIAAxkBAAIBTGVjQbHuhOiboQsDm35brLGyLQ28AAJ-GgACglXYSXgCrotQHjibHgQ")         
        await message.reply_text(f"**😢 You Don't Have Any Premium Subscription.\n\n Check Out Our Premium /plan**",reply_markup=reply_markup)
        await asyncio.sleep(2)
        await m.delete()

@Client.on_message(filters.command(["totalrequests", "totalrequest", "total_requests"]) & filters.user(ADMINS))
async def total_requests(client, message):
    if join_db().isActive():
        total = await join_db().get_all_users_count()
        await message.reply_text(
            text=f"📊 **Total Join Requests in Database:** `{total}`",
            parse_mode=enums.ParseMode.MARKDOWN,
            disable_web_page_preview=True
        )
    else:
        await message.reply_text("⚠️ Join requests database is not active.")

async def execute_purge_requests(client=None) -> tuple[int, int]:
    """
    Core purge requests logic: deletes join requests from database
    and declines tracked pending join requests in AUTH_CHANNEL.
    Reused by both manual /purgerequests command and automatic scheduler.
    """
    import logging
    import asyncio
    from pyrogram.errors import FloodWait
    from utils import temp
    import info
    log = logging.getLogger(__name__)
    auth_ch = getattr(info, "AUTH_CHANNEL", None) or AUTH_CHANNEL
    log.info("[REQUEST PURGE] START")
    log.info(f"[REQUEST PURGE] CHANNEL = {auth_ch}")

    db_count = 0
    users = []
    try:
        if join_db().isActive():
            db_count = await join_db().get_all_users_count()
            users = await join_db().get_all_users()
            await join_db().delete_all_users()
    except Exception as e:
        log.error(f"[REQUEST PURGE DB ERROR] {e}")

    bot_client = client or getattr(temp, "BOT", None)
    declined_count = 0
    if auth_ch and users and bot_client:
        try:
            target_ch = int(auth_ch) if str(auth_ch).lstrip("-").isdigit() else auth_ch
        except Exception:
            target_ch = auth_ch
        for u in users:
            uid = u.get("user_id") if isinstance(u, dict) else (u if isinstance(u, (int, str)) else None)
            if not uid:
                continue
            try:
                await bot_client.decline_chat_join_request(target_ch, int(uid))
                declined_count += 1
            except FloodWait as f:
                await asyncio.sleep(f.value)
                try:
                    await bot_client.decline_chat_join_request(target_ch, int(uid))
                    declined_count += 1
                except Exception:
                    pass
            except Exception:
                pass

    log.info(f"[REQUEST PURGE]\nPurge completed: db_purged={db_count}, channel_declined={declined_count}")
    return db_count, declined_count


@Client.on_message(filters.command(["purgerequests", "purgerrequests", "purgerequest", "purge_requests", "purge_request", "delrequests", "deljoinreqs", "delallrequests"]))
async def purge_requests(client, message):
    from info import ADMINS
    user_id = message.from_user.id if message.from_user else 0
    admin_list = [int(a) for a in ADMINS if str(a).lstrip("-").isdigit()]
    if user_id not in admin_list and user_id not in ADMINS:
        return await message.reply_text("<b>⚠️ This command is only for Bot Admins!</b>", parse_mode=enums.ParseMode.HTML)

    msg = await message.reply_text("⏳ **Processing /purgerequests...**\n*Deleting join requests from database and channel...*", parse_mode=enums.ParseMode.MARKDOWN)

    try:
        db_count, declined_count = await execute_purge_requests(client)
        text = f"✅ **Purged {db_count} Requests from Database.**\n\n"
        if declined_count > 0:
            text += f"✅ **Declined {declined_count} tracked pending request(s) in Channel.**\n\n"
        else:
            text += "ℹ️ **Channel:** 0 pending requests required declining.\n\n"
        text += (
            "⚠️ **Note:** Telegram Bot API does not allow bots to bulk-purge all channel join requests at once "
            "(`HideAllChatJoinRequests` is restricted to user accounts)."
        )
        await msg.edit(text, parse_mode=enums.ParseMode.MARKDOWN)
    except Exception as e:
        logger.error(f"[PURGEREQUESTS ERROR] {e}")
        await msg.edit(f"❌ **Error during /purgerequests:** `{e}`", parse_mode=enums.ParseMode.MARKDOWN)

# ─── BATCH CONCURRENCY CONFIGURATION ──────────────────────────────────────────
BATCH_SEND_CONCURRENCY = int(os.getenv("BATCH_SEND_CONCURRENCY", "8"))


# ─── PARALLEL BATCH FILE DELIVERY ENGINE ─────────────────────────────────────
async def send_batch_files(
    client,
    chat_id,
    files,
    user_id=None,
    protect_content=False,
    reply_markup=None,
    custom_caption_builder=None
):
    """
    High-speed parallel batch file delivery engine with controlled concurrency,
    file order preservation, automatic retries, and 10-minute auto-deletion.
    """
    import asyncio
    import time
    import logging
    from utils import schedule_filter_message_delete, get_size, temp, get_async_file_delete_info
    del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
    from pyrogram.errors import FloodWait

    log = logging.getLogger(__name__)
    target_id = user_id or chat_id
    if not files:
        return []

    start_time = time.monotonic()
    total_files = len(files)

    log.info(
        f"[BATCH SEND START]\n"
        f"chat_id={target_id}\n"
        f"files={total_files}\n"
        f"concurrency={BATCH_SEND_CONCURRENCY}"
    )

    # 1. Preload database records if files is a list of file IDs or partial records needing lookup
    missing_lookup_ids = []
    for f in files:
        if isinstance(f, str):
            missing_lookup_ids.append(f)
        elif isinstance(f, dict) and (not f.get("file_name") or not f.get("file_size") or not f.get("chat_id") or not f.get("message_id")):
            fid = f.get("file_id")
            if fid:
                missing_lookup_ids.append(fid)

    preloaded_map = {}
    if missing_lookup_ids:
        try:
            from database.ia_filterdb import get_bulk_file_details
            preloaded_map = await get_bulk_file_details(missing_lookup_ids)
        except Exception as e:
            log.warning(f"[BATCH SEND] Bulk preload fallback: {e}")

    # 2. Pre-build metadata and captions for all files
    prepared_items = []
    bot_uname = temp.U_NAME if hasattr(temp, "U_NAME") and temp.U_NAME else "BotUsername"

    for idx, f in enumerate(files, 1):
        if isinstance(f, str):
            fid = f
            file_doc = preloaded_map.get(f, {"file_id": f})
        elif isinstance(f, dict):
            fid = f.get("file_id")
            if fid and fid in preloaded_map:
                file_doc = {**preloaded_map[fid], **f}
            else:
                file_doc = f
        else:
            fid = getattr(f, "file_id", None)
            file_doc = getattr(f, "__dict__", {})

        client_bot_id = str(getattr(getattr(client, 'me', None), 'id', ''))
        if client_bot_id and isinstance(file_doc, dict):
            bmap = file_doc.get("bot_file_map", {})
            if client_bot_id in bmap:
                fid = bmap[client_bot_id]

        if not fid:
            continue

        if custom_caption_builder:
            cap = custom_caption_builder(file_doc, idx, total_files)
        else:
            raw_fname = file_doc.get("file_name", "File")
            fname = html.escape(str(raw_fname).strip())
            raw_size = file_doc.get("file_size", 0)
            fsize = get_size(raw_size) if raw_size else "Unknown Size"
            raw_lang = file_doc.get("language", "Unknown")
            lang = html.escape(str(raw_lang).strip())
            raw_qual = file_doc.get("quality") or file_doc.get("resolution") or "HD"
            res_str = html.escape(str(raw_qual).strip())
            raw_codec = file_doc.get("codec") or ("H.265 10bit" if ("265" in str(raw_qual).lower() or "hevc" in str(fname).lower()) else ("H.264" if "264" in str(raw_qual).lower() else "AAC/x264"))
            codec_str = html.escape(str(raw_codec).strip())
            m_title = html.escape(str(file_doc.get("movie_title") or file_doc.get("title") or fname).strip())
            ep_title_line = ""
            if file_doc.get("is_series") or file_doc.get("episode"):
                ep_t = file_doc.get("episode_title") or (f"Episode {int(file_doc.get('episode', 1)):02d}" if str(file_doc.get('episode', '')).isdigit() else "Episode 01")
                ep_title_line = f"o Episode Title: {html.escape(str(ep_t).strip())}\n"
            cap = (
                f"o Title: {m_title}\n"
                f"o Language: {lang}\n"
                f"o Resolution: {res_str}\n"
                f"o Codec: {codec_str}\n"
                f"{ep_title_line}"
                f"o File Size: {fsize}\n\n"
                f"<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
            )

        prepared_items.append({
            "index": idx,
            "file_id": str(fid),
            "caption": cap,
            "protect": file_doc.get("protect", protect_content),
            "reply_markup": file_doc.get("reply_markup", reply_markup),
            "chat_id": file_doc.get("chat_id"),
            "message_id": file_doc.get("message_id")
        })

    if not prepared_items:
        return []

    # 3. Controlled concurrency execution
    sent_results = [None] * len(prepared_items)
    semaphore = asyncio.Semaphore(BATCH_SEND_CONCURRENCY)

    async def _send_item(idx_pos, item):
        fid = item["file_id"]
        cap = item["caption"]
        prot = item["protect"]
        rm = item["reply_markup"]
        ch_id = item.get("chat_id")
        m_id = item.get("message_id")

        log.info(
            f"[BATCH SEND ATTEMPT]\n"
            f"index={item['index']}/{total_files}\n"
            f"file_id={fid[:16]}...\n"
            f"has_coords={'yes' if (ch_id and m_id) else 'no'}"
        )

        last_error = None
        for attempt in range(3):
            try:
                from utils import send_file_to_user_distributed
                async with semaphore:
                    msg = await send_file_to_user_distributed(
                        client=client,
                        user_id=target_id,
                        file_id=fid,
                        caption=cap,
                        protect_content=prot,
                        reply_markup=rm,
                        chat_id_coord=ch_id,
                        message_id_coord=m_id,
                        auto_delete_delay=del_sec
                    )
                if msg:
                    sent_results[idx_pos] = msg
                    return msg
            except FloodWait as fw:
                log.warning(f"[BATCH SEND] FloodWait {fw.value}s on file_id={fid[:16]}...")
                await asyncio.sleep(fw.value + 1)
            except Exception as ex:
                last_error = ex
                if attempt < 2:
                    await asyncio.sleep(1.5 ** attempt)

        log.error(
            f"[BATCH SEND FAILED]\n"
            f"file_id={fid[:16]}...\n"
            f"error={last_error}\n"
            f"diagnostic=File ID belongs to previous bot token. Run /remap_files to migrate files to new bot."
        )
        return None

    for i, item in enumerate(prepared_items):
        await _send_item(i, item)
        if len(prepared_items) > 1:
            await asyncio.sleep(0.35)

    sent_messages = [m for m in sent_results if m is not None]
    failed_count = total_files - len(sent_messages)
    duration = time.monotonic() - start_time

    log.info(
        f"[BATCH SEND SUCCESS]\n"
        f"sent={len(sent_messages)}\n"
        f"failed={failed_count}\n"
        f"duration={duration:.3f}s"
    )
    log.info(
        f"[BATCH SEND COMPLETE]\n"
        f"total={total_files}\n"
        f"sent={len(sent_messages)}\n"
        f"failed={failed_count}\n"
        f"duration={duration:.3f}s"
    )

    return sent_messages


# ─── SERIES FILE DELIVERY HANDLER (WITH METADATA) ───────────────────────────
async def send_series_files_to_user(client, user_id, files, query=None):
    from utils import get_size, schedule_filter_message_delete, temp, get_async_file_delete_info
    del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
    import logging
    import asyncio
    import html

    log = logging.getLogger(__name__)
    if not files:
        return []

    def _get_episode_num(f):
        ep = f.get("episode")
        if isinstance(ep, int) and ep > 0:
            return (ep, f.get("file_name", ""))
        try:
            if ep is not None and str(ep).strip().lstrip("-").isdigit() and int(str(ep).strip()) > 0:
                return (int(str(ep).strip()), f.get("file_name", ""))
        except Exception:
            pass

        ep_idx = f.get("episode_index")
        if isinstance(ep_idx, int) and ep_idx > 0:
            return (ep_idx, f.get("file_name", ""))
        try:
            if ep_idx is not None and str(ep_idx).strip().lstrip("-").isdigit() and int(str(ep_idx).strip()) > 0:
                return (int(str(ep_idx).strip()), f.get("file_name", ""))
        except Exception:
            pass

        try:
            from plugins.series import _extract_episode_number
            fname = f.get("file_name", "")
            extracted = _extract_episode_number(fname)
            if extracted is not None and extracted > 0:
                return (extracted, fname)
        except Exception:
            pass
        return (99999, f.get("file_name", ""))

    # 1. Sort files strictly numerically by episode number (1, 2, 3... 10)
    sorted_files = sorted(files, key=_get_episode_num)

    # 2. Deduplicate exact duplicate records (same file_id)
    seen_ids = set()
    ordered_files = []
    for f in sorted_files:
        fid = f.get("file_id")
        if fid:
            if fid in seen_ids:
                continue
            seen_ids.add(fid)
        ordered_files.append(f)

    sorted_order = [_get_episode_num(f) for f in ordered_files]

    # 3. Extract common Series metadata context
    first_file = ordered_files[0] if ordered_files else {}
    is_series = any(f.get("is_series") for f in ordered_files)

    series_id = first_file.get("series_id", "")
    season = first_file.get("season", 0)
    language = first_file.get("language", "")
    quality = first_file.get("quality", "")

    # 4. Send metadata ONCE before sending files
    if is_series and language and quality:
        if str(season).isdigit():
            s_num = int(season)
            series_tag = f"#Series {s_num:02d}" if s_num > 0 else "#Series 01"
        else:
            series_tag = f"#{season}"

        lang_clean = str(language).strip().replace(" ", "_")
        lang_tag = f"#{lang_clean}" if not lang_clean.startswith("#") else lang_clean

        qual_clean = str(quality).strip().replace(" ", "_")
        qual_tag = f"#{qual_clean}" if not qual_clean.startswith("#") else qual_clean

        metadata_text = f"{series_tag}\n{lang_tag}\n{qual_tag}"

        log.info(f"[SERIES DELIVERY]\nrequest_id={first_file.get('file_id', '')}\nseries_id={series_id}\nseason={season}\nlanguage={language}\nquality={quality}\ntotal_files={len(ordered_files)}")
        log.info(f"[SERIES DELIVERY]\naction=EPISODES_SORTED\norder={sorted_order}")
        log.info(f"[SERIES DELIVERY]\naction=METADATA_SENT\nmetadata={metadata_text.replace(chr(10), ' ')}")

        try:
            meta_msg = await client.send_message(
                chat_id=user_id,
                text=metadata_text,
                protect_content=False,
            )
            if meta_msg:
                schedule_filter_message_delete(client, meta_msg.chat.id, meta_msg.id, del_sec)
        except Exception as ex:
            log.warning(f"Failed to send metadata message: {ex}")

    # Fetch series metadata to resolve tmdb_id / imdb_id
    from database.series_db import get_series
    from utils import prefetch_series_episode_titles
    from plugins.series import _extract_episode_number, _extract_season_number

    sdoc = None
    if series_id:
        try:
            sdoc = await get_series(series_id)
        except Exception:
            pass
    elif first_file.get("series_id"):
        try:
            sdoc = await get_series(first_file.get("series_id"))
        except Exception:
            pass
    elif first_file.get("series_title"):
        try:
            from database.series_db import get_series_by_name
            sdoc = await get_series_by_name(first_file.get("series_title"))
        except Exception:
            pass

    tmdb_id = (sdoc.get("tmdb_id") if sdoc else None) or first_file.get("tmdb_id")
    imdb_id = (sdoc.get("imdb_id") if sdoc else None) or first_file.get("imdb_id")
    series_name = (sdoc.get("name") if sdoc else None) or first_file.get("series_title") or first_file.get("title") or ""

    # Build pairs of (season, episode) for each file in delivery order
    file_ep_info = []
    for f in ordered_files:
        s_val = f.get("season")
        ep_val = f.get("episode")
        fname = f.get("file_name", "")
        if s_val is None or str(s_val).strip() in ("0", "None", ""):
            s_val = _extract_season_number(fname) or (season if season else 1)
        if ep_val is None or str(ep_val).strip() in ("0", "None", ""):
            ep_val = _extract_episode_number(fname) or 1
        try:
            s_int = int(s_val)
        except Exception:
            s_int = 1
        try:
            ep_int = int(ep_val)
        except Exception:
            ep_int = 1
        file_ep_info.append((s_int, ep_int))

    # Prefetch episode titles before delivery
    ep_titles_map = {}
    try:
        ep_titles_map = await prefetch_series_episode_titles(
            series_name=series_name,
            tmdb_id=tmdb_id,
            imdb_id=imdb_id,
            pairs=file_ep_info
        )
    except Exception as pfe:
        log.warning(f"[SERIES DELIVERY] Episode title prefetch error: {pfe}")

    # 5. Caption builder
    def series_caption_builder(file_doc, idx, total_eps):
        fname = file_doc.get("file_name", "Unknown File")
        if len(str(fname)) > 900:
            fname = str(fname)[:900] + "..."
        file_name = html.escape(str(fname).strip())

        raw_size = file_doc.get("file_size", 0)
        file_size = get_size(raw_size) if raw_size else "Unknown Size"

        raw_lang = file_doc.get("language", language or "Unknown")
        lang_str = html.escape(str(raw_lang).strip())

        pair = file_ep_info[idx - 1] if (0 <= idx - 1 < len(file_ep_info)) else (1, idx)
        ep_title = ep_titles_map.get(pair) or f"Episode {pair[1]:02d}"
        ep_title_escaped = html.escape(str(ep_title).strip())

        raw_qual = file_doc.get("quality") or file_doc.get("resolution") or quality or "HD"
        res_str = html.escape(str(raw_qual).strip())
        raw_codec = file_doc.get("codec")
        if not raw_codec:
            raw_codec = "H.265 10bit" if ("265" in str(raw_qual).lower() or "hevc" in str(file_name).lower()) else ("H.264" if "264" in str(raw_qual).lower() else "AAC/x264")
        codec_str = html.escape(str(raw_codec).strip())
        s_title_str = html.escape(str(series_name or file_name).strip())

        f_caption = (
            f"o Series: {s_title_str}\n"
            f"o Language: {lang_str}\n"
            f"o Resolution: {res_str}\n"
            f"o Codec: {codec_str}\n"
            f"o Episode Title: {ep_title_escaped}\n"
            f"o File Size: {file_size}\n\n"
            f"<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
        )
        return f_caption

    # 6. Deliver files concurrently with preserved order
    try:
        sent_messages = await send_batch_files(
            client=client,
            chat_id=user_id,
            files=ordered_files,
            user_id=user_id,
            custom_caption_builder=series_caption_builder
        )
    finally:
        try:
            from utils import set_delivery_in_progress
            set_delivery_in_progress(user_id, False)
        except Exception:
            pass

    log.info(f"[SERIES DELIVERY]\naction=COMPLETED\ntotal_files={len(sent_messages)}")

    # 7. Send final delete notification
    if sent_messages:
        try:
            k = await client.send_message(
                chat_id=user_id,
                text=(
                    "<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\n"
                    f"ᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>"
                    "(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n"
                    "<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜᴇsᴇ ғɪʟᴇs ᴛᴏ sᴏᴍᴇᴡʜᴇʀᴇ ᴇʟsᴇ ᴀɴᴅ sᴛᴀʀᴛ ᴅᴏᴡɴʟᴏᴀᴅɪɴɢ ᴛʜᴇʀᴇ</b></i></blockquote>"
                ),
                parse_mode=enums.ParseMode.HTML
            )
            if k:
                schedule_filter_message_delete(client, k.chat.id, k.id, del_sec)
        except Exception:
            pass

    return sent_messages


# ─── MOVIE FILE DELIVERY HANDLER (DIRECT PM DELIVERY) ────────────────────────
async def send_movie_files_to_user(client, user_id, files, query=None, movie_title=None, language=None, quality=None):
    from utils import get_size, temp, schedule_filter_message_delete, get_async_file_delete_info
    del_sec, del_caption_tag, del_min_str = await get_async_file_delete_info()
    import logging
    import asyncio

    log = logging.getLogger(__name__)
    if not files:
        return 0

    # 1. Deduplicate files (same file_id)
    seen_ids = set()
    ordered_files = []
    for f in files:
        fid = f.get("file_id")
        if fid:
            if fid in seen_ids:
                continue
            seen_ids.add(fid)
        ordered_files.append(f)

    log.info(f"[MOVIE SEND FILES]\ntitle={movie_title}\nlanguage={language}\nquality={quality}\ncount={len(ordered_files)}")

    # 2. Send metadata tag ONCE if available
    if movie_title and language and quality:
        if quality == "SRT" or language == "Subtitle":
            metadata_text = f"📝 <b>{movie_title} (Subtitles)</b>\n#Subtitles"
        else:
            lang_clean = str(language).strip().replace(" ", "_")
            lang_tag = f"#{lang_clean}" if not lang_clean.startswith("#") else lang_clean
            qual_clean = str(quality).strip().replace(" ", "_")
            qual_tag = f"#{qual_clean}" if not qual_clean.startswith("#") else qual_clean
            metadata_text = f"🎬 <b>{movie_title}</b>\n{lang_tag}\n{qual_tag}"

        try:
            meta_msg = await client.send_message(
                chat_id=user_id,
                text=metadata_text,
                parse_mode=enums.ParseMode.HTML,
                protect_content=False,
            )
            if meta_msg:
                schedule_filter_message_delete(client, meta_msg.chat.id, meta_msg.id, del_sec)
        except Exception as ex:
            log.warning(f"Failed to send movie metadata message: {ex}")

    # 3. Caption builder
    def movie_caption_builder(file_doc, idx, total_files):
        raw_fname = file_doc.get("file_name", "Movie File")
        file_name = html.escape(str(raw_fname).strip())
        raw_size = file_doc.get("file_size", 0)
        file_size = get_size(raw_size) if raw_size else "Unknown Size"
        raw_lang = language or file_doc.get("language", "Unknown")
        lang_str = html.escape(str(raw_lang).strip())

        f_caption = (
            f"<i>⇝ File Name: {file_name}\n"
            f"⇝ Size: {file_size}\n"
            f"⇝ Language: {lang_str}\n"
            f"⇝ Total: {idx}/{total_files}\n\n"
            f"❧ https://t.me/+5RSSPoQTypk3ZmE1</i>\n\n"
            f"<blockquote>⚠️ This file will be deleted in {del_caption_tag}. Forward to Saved Messages!</blockquote>"
        )
        return f_caption

    # 4. Deliver files concurrently with preserved order
    try:
        sent_messages = await send_batch_files(
            client=client,
            chat_id=user_id,
            files=ordered_files,
            user_id=user_id,
            custom_caption_builder=movie_caption_builder
        )
    finally:
        try:
            from utils import set_delivery_in_progress
            set_delivery_in_progress(user_id, False)
        except Exception:
            pass

    # 5. Send final delete notification
    if sent_messages:
        try:
            k = await client.send_message(
                chat_id=user_id,
                text=(
                    "<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\n"
                    f"ᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>{del_min_str}</u> 🫥 <i></b>"
                    "(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n"
                    "<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜᴇsᴇ ғɪʟᴇs ᴛᴏ sᴏᴍᴇᴡʜᴇʀᴇ ᴇʟsᴇ ᴀɴᴅ sᴛᴀʀᴛ ᴅᴏᴡɴʟᴏᴀᴅɪɴɢ ᴛʜᴇʀᴇ</b></i></blockquote>"
                ),
                parse_mode=enums.ParseMode.HTML
            )
            if k:
                schedule_filter_message_delete(client, k.chat.id, k.id, del_sec)
        except Exception:
            pass

    return len(sent_messages)


ADMIN_ALL_COMMANDS_TEXT = """<b>👑 <u>ALL ADMIN COMMANDS</u></b>

<b>🎬 Super Filters (Movies &amp; Series)</b>
• /series — Open Super Filter wizard &amp; panel
• /viewseries (<code>/view_series</code>, <code>/serieslist</code>) — Manage Super Series filters
• /viewmovies (<code>/view_movies</code>, <code>/movieslist</code>) — Manage Super Movie filters
• /edt (<code>/edit</code>, <code>/quick_edit</code>) — Quick edit Movie / Series filter
• /ed_series — Edit Series details &amp; settings
• /add_sub (<code>/addsub</code>) — Add subtitles to Super Movie
• /sbatch (<code>/slink</code>) — Batch link files to Super Filters
• /sync_movies (<code>/resync_movies</code>) — Sync Super Movies with DB
• /sync_series (<code>/resync_series</code>) — Sync Super Series with DB
• /sync_filters (<code>/resync_filters</code>, <code>/sync_all</code>) — Sync all Super Filters
• /thumpseries | /delthumbseries — Set / remove search poster thumbnail
• /cancel — Cancel active wizard or scan

<b>📢 Announcements, Distribution &amp; Emojis</b>
• /ano (<code>/announce</code>, <code>/anomov</code>, <code>/anoser</code>) — Manual Normal Filter announcement
• /add_ano (<code>/set_ano</code>) | /del_ano | /get_ano — Set, remove, or view announcement channel
• /dis (<code>/setdis</code>, <code>/distribution</code>) | /deldis — Set or remove Distribution channel (5m auto-delete)
• /emojiset_l | /emojiset_s | /emojiset_q — Set custom button emojis (Lang / Season / Quality)
• /get_emoji | /del_emoji — View or reset custom button emojis

<b>🤖 Delivery Bots &amp; Bot Power</b>
• /mybot (<code>/deliverybot</code>) | /addbot — Manage or add Delivery Bots
• /botoff | /boton | /botstatus — Turn Delivery Bot OFF / ON &amp; check status

<b>🗄 Database, Indexing &amp; Filters</b>
• /index | /yindex &lt;year&gt; | /setskip &lt;n&gt; — Index channel files (full or by year)
• /remap_files (<code>/migrate_token</code>) — Remap file IDs to active Delivery Bot
• /channel — List connected DB channels
• /delete | /deletefiles &lt;kw&gt; | /delfiles — Delete single, keyword-matched, or bulk DB files
• /gfilter | /gfilters | /delg | /delallg — Manage Global Filters
• /filter | /filters | /del | /delall — Manage Group Manual Filters
• /connect | /disconnect | /connections — Connect PM to group
• /link | /plink | /batch | /pbatch — Create file store / batch links
• /settings | /set_template — Group settings &amp; IMDb template
• /shortlink | /setshortlinkon | /setshortlinkoff | /shortlink_info — Group shortlink config
• /set_tutorial | /remove_tutorial | /fsub | /nofsub — Tutorial link &amp; Group FSub

<b>👥 Users, Broadcast &amp; System</b>
• /broadcast | /grp_broadcast | /send &lt;id&gt; — Broadcast to PM/groups or message a user
• /users | /chats | /invite — View user/chat lists or get chat invite
• /ban | /unban | /disable | /enable | /leave — Ban users or disable/leave chats
• /add_premium | /remove_premium — Grant or revoke premium access
• /totalrequests | /purgerequests — View or purge pending Join Requests
• /logs | /stats | /restart | /all — Logs, DB stats, restart bot, this menu"""


@Client.on_message(filters.command("all") & filters.incoming, group=-10)
async def cmd_all_admin_commands(client: Client, message: Message):
    """Admin-only command that replies with the full list of bot admin commands as text."""
    uid = message.from_user.id if message.from_user else (message.sender_chat.id if message.sender_chat else 0)
    admin_ids = {int(a) for a in ADMINS if str(a).lstrip("-").isdigit()}
    if uid not in admin_ids and uid not in ADMINS:
        if message.chat and message.chat.type == enums.ChatType.PRIVATE:
            return await message.reply_text(
                "❌ <b>Admin Only!</b>\nYou are not authorized to use this command.",
                parse_mode=enums.ParseMode.HTML
            )
        return

    return await message.reply_text(
        ADMIN_ALL_COMMANDS_TEXT,
        parse_mode=enums.ParseMode.HTML,
        disable_web_page_preview=True
    )

