import asyncio
import contextlib
import gzip
import html
import io
import json
import os
import re
import time
import traceback
from datetime import datetime, timezone
import psutil
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup, Message
import config
from database import db
from game.characters import exp_needed
from game.combat import ACTIVE_BATTLES
from game.fruits import DEVIL_FRUITS
from game.monsters import MONSTERS, register_custom_mob
from game.pets import PETS
from game.shops import SHOP_ITEMS
from game.weapons import WEAPONS
from handlers.explore import ACTIVE_DEALERS, PENDING_ENCOUNTERS
from handlers.fight import ACTIVE_PVP, PENDING_FIGHTS
from handlers.story import STORY_BATTLES
from middlewares.registration import REGISTERED_CACHE
from utils.assets_manifest import ASSETS_MANIFEST
from utils.media_cache import (
    cache_single_asset,
    delete_cached_asset,
    save_cached_file_id,
    sync_all_assets,
    upload_to_catbox,
)
from utils.ui_helpers import btn, progress_bar

router = Router()

def is_owner(uid: int) -> bool:
    return uid == config.OWNER_ID

def is_sudo(uid: int) -> bool:
    return uid in config.SUDO_IDS

async def resolve_target_id(message: Message, arg_token: str | None = None) -> int | None:
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user.id
    if arg_token:
        tok = arg_token.strip()
        if tok.isdigit():
            return int(tok)
        if tok.startswith("@"):
            async with db.pool.acquire() as conn:
                return await conn.fetchval("SELECT user_id FROM players WHERE LOWER(username) = LOWER($1)", tok[1:])
    return None

async def log_admin(bot: Bot, text: str):
    target = config.LOG_CHANNEL_ID or config.OWNER_ID
    if target:
        try:
            await bot.send_message(target, text)
        except Exception:
            pass

async def exec_ping(bot: Bot, chat_id: int):
    t0 = time.perf_counter()
    msg = await bot.send_message(chat_id, "⚡ <i>Probing Grand Line network nodes...</i>")
    tg_ms = (time.perf_counter() - t0) * 1000.0
    db_ms = await db.get_db_ping_ms()
    status = "🟢 <i>Optimal EU Link</i>" if db_ms <= 85 else "⚠️ <i>Cross-Region Lag</i>"
    await msg.edit_text(
        f"┏━━ ⚡ <b>SPEED DIAGNOSTICS</b> ━━┓\n"
        f"◈ <b>Telegram API:</b> <code>{tg_ms:.1f} ms</code>\n"
        f"◈ <b>Supabase DB:</b> <code>{db_ms:.1f} ms</code>\n"
        f"◈ <b>RAM Media Cache:</b> <code>{len(db.MEDIA_RAM_CACHE)}</code>\n"
        f"◈ <b>Link Health:</b> {status}\n┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_sys(bot: Bot, chat_id: int):
    mem = psutil.virtual_memory()
    ram_mb = psutil.Process().memory_info().rss / (1024 * 1024)
    ram_bar = progress_bar(int(ram_mb), 512, 10)
    async with db.pool.acquire() as conn:
        players = await conn.fetchval("SELECT COUNT(*) FROM players WHERE character_name != 'Banned User'")
        banned = await conn.fetchval("SELECT COUNT(*) FROM players WHERE is_banned = TRUE")
        crews = await conn.fetchval("SELECT COUNT(*) FROM crews")
    await bot.send_message(
        chat_id,
        f"┏━━ 👑 <b>WORLD ENGINE TELEMETRY</b> ━━┓\n"
        f"◈ <b>Voyagers:</b> <code>{players}</code> (Banned: <code>{banned}</code>) • <b>Crews:</b> <code>{crews}</code>\n"
        f"◈ <b>Mobs Loaded:</b> <code>{len(MONSTERS)}</code> • <b>Media Cached:</b> <code>{len(db.MEDIA_RAM_CACHE)}</code>\n"
        f"◈ <b>Arenas:</b> PvE <code>{len(ACTIVE_BATTLES)}</code> • PvP <code>{len(ACTIVE_PVP)}</code> • Story <code>{len(STORY_BATTLES)}</code>\n"
        f"◈ <b>Bot RAM:</b> [{ram_bar}] <code>{ram_mb:.1f}/512 MB</code> ({mem.percent}%)\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_users(bot: Bot, chat_id: int):
    async with db.pool.acquire() as conn:
        total = await conn.fetchval("SELECT COUNT(*) FROM players WHERE character_name != 'Banned User'")
        today_new = await conn.fetchval("SELECT COUNT(*) FROM players WHERE (created_at AT TIME ZONE 'UTC')::DATE = (NOW() AT TIME ZONE 'UTC')::DATE")
        factions = await conn.fetch("SELECT faction, COUNT(*) AS cnt FROM players WHERE is_banned = FALSE GROUP BY faction ORDER BY cnt DESC")
        top_lv = await conn.fetch("SELECT user_id, character_name, level, berries FROM players WHERE is_banned = FALSE ORDER BY level DESC, exp DESC LIMIT 5")
    fac_line = " • ".join(f"{html.escape(r['faction'].title())}: <code>{r['cnt']}</code>" for r in factions) or "None"
    top_lines = "\n".join(f"{i+1}. <b>{html.escape(r['character_name'])}</b> [<code>{r['user_id']}</code>] — Lv.<code>{r['level']}</code>" for i, r in enumerate(top_lv)) or "• None"
    await bot.send_message(
        chat_id,
        f"┏━━ 👥 <b>GRAND LINE CENSUS</b> ━━┓\n"
        f"◈ <b>Total:</b> <code>{total}</code> | <b>Today (UTC):</b> <code>+{today_new}</code>\n▸ {fac_line}\n\n{top_lines}\n┗━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_dbinfo(bot: Bot, chat_id: int):
    db_ms = await db.get_db_ping_ms()
    tables = ["players", "inventory", "player_pets", "crews", "custom_mobs", "hit_contracts", "world_seats", "media_assets", "world_news", "fsm_states", "sessions"]
    async with db.pool.acquire() as conn:
        db_size = await conn.fetchval("SELECT pg_size_pretty(pg_database_size(current_database()))")
        tbl_lines = [f"• <code>{t:<14}</code> <code>{await conn.fetchval(f'SELECT COUNT(*) FROM {t}'):>5}</code>" for t in tables]
    await bot.send_message(
        chat_id,
        f"┏━━ 🗄️ <b>SUPABASE POSTGRES</b> ━━┓\n◈ <b>Size:</b> <code>{db_size}</code> • <b>Ping:</b> <code>{db_ms:.1f} ms</code>\n\n"
        + "\n".join(tbl_lines) + "\n┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_backup(bot: Bot, chat_id: int, fallback_uid: int):
    status_msg = await bot.send_message(chat_id, "⏳ <i>Forging Supabase snapshot...</i>")
    tables = ["players", "inventory", "player_pets", "player_quests", "crews", "custom_mobs", "hit_contracts", "world_seats", "media_assets", "world_state", "world_news"]
    dump = {"exported_at_utc": datetime.now(timezone.utc).isoformat(), "tables": {}}
    async with db.pool.acquire() as conn:
        for tbl in tables:
            dump["tables"][tbl] = [dict(r) for r in await conn.fetch(f"SELECT * FROM {tbl}")]
    gz_bytes = gzip.compress(json.dumps(dump, default=str, ensure_ascii=False).encode("utf-8"))
    doc = BufferedInputFile(gz_bytes, filename=f"op_rpg_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.json.gz")
    cap = f"🗄️ <b>Supabase Backup</b> • Players: <code>{len(dump['tables']['players'])}</code> • <code>{len(gz_bytes)/1024:.1f} KB</code>"
    try:
        await bot.send_document(config.LOG_CHANNEL_ID or fallback_uid, document=doc, caption=cap)
    except Exception:
        await bot.send_document(fallback_uid, document=doc, caption=cap)
    await status_msg.edit_text(f"✅ <b>Backup Secured!</b> (<code>{len(gz_bytes)/1024:.1f} KB</code>)")

async def exec_syncassets(bot: Bot, chat_id: int):
    msg = await bot.send_message(chat_id, "⏳ <i>Syncing manifest links...</i>")
    synced, empty, failures = await sync_all_assets(bot)
    err_block = f"\n<blockquote expandable>{html.escape(chr(10).join(failures[:8]))}</blockquote>" if failures else ""
    await msg.edit_text(f"🖼️ <b>Synced:</b> <code>{synced}</code> | <b>Skipped:</b> <code>{empty}</code> | <b>Failed:</b> <code>{len(failures)}</code>{err_block}")

@router.message(Command("dev"))
async def cmd_dev(message: Message):
    if not is_owner(message.from_user.id): return
    text = (
        "👑 <b>SOVEREIGN CONSOLE (/dev)</b>\n"
        "<blockquote><i>Supports ID, @username, or Reply!</i></blockquote>\n"
        "▸ <b>Engine:</b> <code>/ping</code> • <code>/sys</code> • <code>/users</code> • <code>/dbinfo</code> • <code>/eval</code> • <code>/maint</code>\n"
        "▸ <b>Players:</b> <code>/inspect</code> • <code>/add</code> • <code>/set</code> • <code>/refund</code> • <code>/resetuser</code>\n"
        "▸ <b>Mobs &amp; Media:</b> <code>/addmob</code> • <code>/mobs</code> • <code>/delmob</code> • <code>/addasset</code> • <code>/assets</code> • <code>/delasset</code>\n"
        "▸ <b>World:</b> <code>/sunday &lt;on|off&gt;</code> • <code>/news</code> • <code>/gban</code> • <code>/jail</code> • <code>/backup</code> • <code>/broadcast</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚡ Ping", callback_data="dev:ping"), btn("📊 System", callback_data="dev:sys")],
        [btn("👥 Users", callback_data="dev:users"), btn("🗄️ DB Info", callback_data="dev:dbinfo")],
        [btn("💾 Backup", callback_data="dev:backup"), btn("🖼️ Assets Check", callback_data="dev:assets")],
    ])
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("dev:"))
async def cb_dev_panel(callback: CallbackQuery):
    if not is_owner(callback.from_user.id): return
    act, cid = callback.data.split(":")[1], callback.message.chat.id
    await callback.answer()
    if act == "ping": await exec_ping(callback.bot, cid)
    elif act == "sys": await exec_sys(callback.bot, cid)
    elif act == "users": await exec_users(callback.bot, cid)
    elif act == "dbinfo": await exec_dbinfo(callback.bot, cid)
    elif act == "backup": await exec_backup(callback.bot, cid, callback.from_user.id)
    elif act == "assets": await send_assets_audit(callback.bot, cid)

@router.message(Command("eval"))
async def cmd_eval(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2: return await message.reply("Usage: <code>/eval &lt;python&gt;</code>")
    code = parts[1].strip()
    if code.startswith("```"):
        code = "\n".join(code.split("\n")[1:])
        if code.endswith("```"): code = code[:-3].strip()
    env = {"bot": message.bot, "message": message, "msg": message, "reply": message.reply_to_message, "db": db, "pool": db.pool, "config": config, "os": os, "json": json, "asyncio": asyncio}
    fn_code = "async def __eval_fn():\n" + "\n".join(f"    {line}" for line in code.splitlines()) + "\n"
    buf, t0 = io.StringIO(), time.perf_counter()
    try:
        exec(fn_code, env)
        with contextlib.redirect_stdout(buf):
            ret = await env["__eval_fn"]()
        out = buf.getvalue()
        if ret is not None: out += (f"\n=> {ret!r}" if out else repr(ret))
        result = out.strip() or "✅ Executed"
    except Exception:
        result = traceback.format_exc()
    ms = (time.perf_counter() - t0) * 1000.0
    if len(result) > 3500:
        return await message.reply_document(BufferedInputFile(result.encode("utf-8"), filename="eval.txt"), caption=f"🐍 ({ms:.1f} ms)")
    await message.reply(f"🐍 <b>EVAL</b> (<code>{ms:.1f} ms</code>)\n<pre><code>{html.escape(result)}</code></pre>")

@router.message(Command("ping"))
async def cmd_ping(message: Message):
    if is_sudo(message.from_user.id): await exec_ping(message.bot, message.chat.id)

@router.message(Command("sys"))
async def cmd_sys(message: Message):
    if is_sudo(message.from_user.id): await exec_sys(message.bot, message.chat.id)

@router.message(Command("users"))
async def cmd_users(message: Message):
    if is_sudo(message.from_user.id): await exec_users(message.bot, message.chat.id)

@router.message(Command("dbinfo"))
async def cmd_dbinfo(message: Message):
    if is_owner(message.from_user.id): await exec_dbinfo(message.bot, message.chat.id)

@router.message(Command("backup"))
async def cmd_backup(message: Message):
    if is_owner(message.from_user.id): await exec_backup(message.bot, message.chat.id, message.from_user.id)

@router.message(Command("syncassets"))
async def cmd_syncassets(message: Message):
    if is_owner(message.from_user.id): await exec_syncassets(message.bot, message.chat.id)

# ==========================================
# /addmob, /mobs, /delmob (Supports Long Display Names!)
# ==========================================
@router.message(Command("addmob"))
async def cmd_addmob(message: Message):
    if not is_owner(message.from_user.id): return
    raw = message.text.split(maxsplit=1)
    if len(raw) < 2 or "|" not in raw[1]:
        return await message.reply(
            "👹 <b>/addmob FORMAT</b>\n"
            "<code>/addmob id | region | lv_min-lv_max | tier | hp | atk | def | exp | b_min-b_max | Full Long Name</code>\n\n"
            "<b>Example:</b>\n"
            "<code>/addmob mob_smoothie | new_world | 85-95 | Elite | 5400 | 340 | 160 | 1500 | 900-1300 | Charlotte Smoothie — Sweet Commander</code>"
        )
    segs = [s.strip() for s in raw[1].split("|")]
    if len(segs) != 10:
        return await message.reply("❌ Need exact 10 fields separated by <code>|</code>.")
    mob_id, region, lv_r, tier, hp_s, atk_s, def_s, exp_s, b_r, full_name = segs
    mob_id = re.sub(r"[^a-z0-9_]", "_", mob_id.lower())[:24]
    if region not in ("east_blue", "paradise", "new_world"):
        return await message.reply("❌ Region must be: <code>east_blue</code>, <code>paradise</code>, or <code>new_world</code>.")
    try:
        lv_min, lv_max = [int(x) for x in lv_r.split("-")]
        b_min, b_max = [int(x) for x in b_r.split("-")]
        hp_b, atk_b, def_b, exp_v = int(hp_s), int(atk_s), int(def_s), int(exp_s)
    except Exception:
        return await message.reply("❌ Invalid numbers in lv/hp/atk/def/exp/berries.")

    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO custom_mobs (mob_id, name, region, tier, lv_min, lv_max, hp_base, atk_base, def_base, exp, b_min, b_max)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            ON CONFLICT (mob_id) DO UPDATE SET name=$2, region=$3, tier=$4, lv_min=$5, lv_max=$6, hp_base=$7, atk_base=$8, def_base=$9, exp=$10, b_min=$11, b_max=$12
            """,
            mob_id, full_name, region, tier, lv_min, lv_max, hp_b, atk_b, def_b, exp_v, b_min, b_max,
        )
    register_custom_mob({"mob_id": mob_id, "name": full_name, "region": region, "tier": tier, "lv_min": lv_min, "lv_max": lv_max, "hp_base": hp_b, "atk_base": atk_b, "def_base": def_b, "exp": exp_v, "b_min": b_min, "b_max": b_max})
    await message.reply(f"✅ <b>Added Monster!</b>\n▸ ID (use for /addasset): <code>{mob_id}</code>\n▸ Name: <b>{html.escape(full_name)}</b> (Lv.{lv_min}–{lv_max})")

@router.message(Command("mobs"))
async def cmd_list_mobs(message: Message):
    if not is_sudo(message.from_user.id): return
    by_reg = {"east_blue": [], "paradise": [], "new_world": []}
    for k, m in MONSTERS.items():
        if m["region"] in by_reg:
            icon = "🖼️" if m["asset_key"] in db.MEDIA_RAM_CACHE else "❌"
            by_reg[m["region"]].append(f"{icon} <code>{k}</code> — {html.escape(m['name'][:28])} (Lv.{m['lv_min']}-{m['lv_max']})")
    text = (
        f"👹 <b>MONSTER ROSTER ({len(MONSTERS)} total)</b>\n"
        f"<blockquote expandable><b>East Blue:</b>\n" + "\n".join(by_reg["east_blue"]) + "</blockquote>\n"
        f"<blockquote expandable><b>Paradise:</b>\n" + "\n".join(by_reg["paradise"]) + "</blockquote>\n"
        f"<blockquote expandable><b>New World:</b>\n" + "\n".join(by_reg["new_world"]) + "</blockquote>"
    )
    await message.answer(text)

@router.message(Command("delmob"))
async def cmd_delmob(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if len(parts) != 2: return await message.reply("Usage: <code>/delmob &lt;mob_id&gt;</code>")
    mid = parts[1].strip()
    async with db.pool.acquire() as conn:
        res = await conn.execute("DELETE FROM custom_mobs WHERE mob_id = $1", mid)
    MONSTERS.pop(mid, None)
    await message.reply(f"🗑️ Removed custom mob <code>{html.escape(mid)}</code> ({res}).")

# ==========================================
# /addasset (Reply -> Uploads to Catbox + Caches!) & /assets Missing Checker
# ==========================================
@router.message(Command("addasset"))
async def cmd_addasset(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split(maxsplit=3)

    if message.reply_to_message and len(parts) == 2:
        key = parts[1].strip()
        rep = message.reply_to_message
        if rep.photo:
            file_id, m_type, fname = rep.photo[-1].file_id, "photo", f"{key}.jpg"
        elif rep.animation:
            file_id, m_type, fname = rep.animation.file_id, "animation", f"{key}.mp4"
        elif rep.video:
            file_id, m_type, fname = rep.video.file_id, "animation", f"{key}.mp4"
        elif rep.document:
            mime = (rep.document.mime_type or "").lower()
            orig = rep.document.file_name or f"{key}.jpg"
            m_type = "animation" if ("gif" in mime or orig.lower().endswith((".gif", ".mp4"))) else "photo"
            file_id, fname = rep.document.file_id, orig
        else:
            return await message.reply("❌ Reply to a Photo, GIF, Video, or File!")

        wait = await message.reply("⏳ <i>Uploading to catbox.moe &amp; caching...</i>")
        try:
            tg_file = await message.bot.get_file(file_id)
            buf = io.BytesIO()
            await message.bot.download_file(tg_file.file_path, destination=buf)
            catbox_url = await upload_to_catbox(buf.getvalue(), fname)
            final_fid = await cache_single_asset(message.bot, key, m_type, catbox_url)
            await wait.edit_text(f"✅ <b>Uploaded &amp; Cached!</b>\n▸ Key: <code>{html.escape(key)}</code> [{m_type}]\n▸ Catbox: {catbox_url}\n▸ File ID: <code>{final_fid[:24]}...</code>")
        except Exception as e:
            await wait.edit_text(f"❌ Upload failed: <code>{html.escape(str(e))}</code>")
        return

    if len(parts) == 3 and parts[2].startswith("http"):
        key, url = parts[1].strip(), parts[2].strip()
        m_type = "animation" if url.split("#")[0].lower().endswith((".gif", ".mp4")) else "photo"
    elif len(parts) == 4 and parts[2] in ("photo", "animation"):
        _, key, m_type, url = parts
    else:
        return await message.reply("Reply to ANY Photo/GIF/File with <code>/addasset &lt;key&gt;</code> OR pass URL: <code>/addasset &lt;key&gt; &lt;url&gt;</code>")

    try:
        fid = await cache_single_asset(message.bot, key.strip(), m_type, url.strip())
        await message.reply(f"✅ <b>Cached</b> <code>{html.escape(key)}</code> [{m_type}]!\n<code>{fid}</code>")
    except Exception as e:
        await message.reply(f"❌ Failed: <code>{html.escape(str(e))}</code>")

async def send_assets_audit(bot: Bot, chat_id: int):
    all_keys = dict(ASSETS_MANIFEST)
    for mid, m in MONSTERS.items():
        all_keys.setdefault(m["asset_key"], ("photo", ""))
    for pid, p in PETS.items():
        all_keys.setdefault(p["asset_key"], ("photo", ""))

    cached = sorted(db.MEDIA_RAM_CACHE.keys())
    miss_photos = sorted(k for k, (mt, _) in all_keys.items() if mt == "photo" and k not in db.MEDIA_RAM_CACHE)
    miss_anims = sorted(k for k, (mt, _) in all_keys.items() if mt == "animation" and k not in db.MEDIA_RAM_CACHE)

    await bot.send_message(
        chat_id,
        f"🖼️ <b>MEDIA AUDIT ({len(cached)}/{len(all_keys)} Ready)</b>\n"
        f"<blockquote expandable><b>✅ Cached ({len(cached)}):</b> {', '.join(cached) or 'None'}</blockquote>\n"
        f"<blockquote expandable><b>❌ Missing Photos ({len(miss_photos)}):</b>\n{', '.join(miss_photos) or 'All done!'}</blockquote>\n"
        f"<blockquote expandable><b>🎬 Missing GIFs ({len(miss_anims)}):</b>\n{', '.join(miss_anims) or 'All done!'}</blockquote>\n"
        f"<i>Reply to any Photo/GIF/File with /addasset &lt;key&gt; to upload to Catbox &amp; cache!</i>"
    )

@router.message(Command("assets"))
async def cmd_list_assets(message: Message):
    if is_owner(message.from_user.id):
        await send_assets_audit(message.bot, message.chat.id)

@router.message(Command("delasset"))
async def cmd_delasset(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if len(parts) != 2: return await message.reply("Usage: <code>/delasset &lt;key&gt;</code>")
    removed = await delete_cached_asset(parts[1].strip())
    await message.reply(f"🗑️ Deleted <code>{html.escape(parts[1])}</code>." if removed else "⚠️ Not found.")

@router.message(Command("resetuser"))
async def cmd_resetuser(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    target_id = await resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not target_id: return await message.reply("Usage: <code>/resetuser &lt;id|@user|reply&gt;</code>")
    async with db.pool.acquire() as conn:
        for c in await conn.fetch("SELECT crew_id FROM crews WHERE captain_id = $1", target_id):
            await conn.execute("UPDATE players SET crew_id = NULL WHERE crew_id = $1", c["crew_id"])
            await conn.execute("DELETE FROM crews WHERE crew_id = $1", c["crew_id"])
        res = await conn.execute("DELETE FROM players WHERE user_id = $1", target_id)
        await conn.execute("DELETE FROM sessions WHERE session_key LIKE $1", f"%:{target_id}%")
    if hasattr(state.storage, "clear_user_key"): await state.storage.clear_user_key(target_id)
    REGISTERED_CACHE.discard(target_id)
    ACTIVE_BATTLES.pop(target_id, None)
    PENDING_ENCOUNTERS.pop(target_id, None)
    ACTIVE_DEALERS.pop(target_id, None)
    STORY_BATTLES.pop(target_id, None)
    await message.reply(f"♻️ <b>Wiped</b> <code>{target_id}</code> ({res}).")

@router.message(Command("add"))
async def cmd_add(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if message.reply_to_message and len(parts) == 3:
        target_id, field, raw_amt = message.reply_to_message.from_user.id, parts[1].lower(), parts[2]
    elif len(parts) == 4:
        target_id, field, raw_amt = await resolve_target_id(message, parts[1]), parts[2].lower(), parts[3]
    else:
        return await message.reply("Usage: <code>/add &lt;id|@user|reply&gt; &lt;field|item&gt; &lt;amt&gt;</code>")
    if not target_id or not raw_amt.lstrip("-").isdigit(): return await message.reply("❌ Invalid input.")
    amount = int(raw_amt)
    direct_cols = {"berries": "berries", "bank": "bank_berries", "stat_points": "stat_points", "pts": "stat_points", "bounty": "bounty", "infamy": "criminality", "fruit_exp": "fruit_exp", "str": "str_stat", "vit": "vit_stat", "spd": "spd_stat", "int": "int_stat", "acc": "acc_stat", "will": "will_stat"}
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", target_id)
        if not p: return await message.reply("❌ Player not found.")
        if field == "exp":
            new_lv, new_exp, gained_pts = p["level"], max(0, p["exp"] + amount), 0
            while new_exp >= exp_needed(new_lv):
                new_exp -= exp_needed(new_lv)
                new_lv += 1
                gained_pts += (15 if new_lv in (20, 40, 60, 80, 100) else 5)
            await conn.execute("UPDATE players SET level = $1, exp = $2, stat_points = stat_points + $3 WHERE user_id = $4", new_lv, new_exp, gained_pts, target_id)
            detail = f"+{amount:,} EXP → Lv.{new_lv}"
        elif field in ("level", "lv"):
            new_lv = max(1, p["level"] + amount)
            await conn.execute("UPDATE players SET level = $1, stat_points = stat_points + $2 WHERE user_id = $3", new_lv, max(0, amount) * 5, target_id)
            detail = f"Lv.{p['level']} → {new_lv}"
        elif field in direct_cols:
            col = direct_cols[field]
            nv = await conn.fetchval(f"UPDATE players SET {col} = GREATEST(0, {col} + $1) WHERE user_id = $2 RETURNING {col}", amount, target_id)
            detail = f"{amount:+,} {field} (Now: {nv:,})"
        elif field in PETS:
            await conn.execute("INSERT INTO player_pets (user_id, pet_id) VALUES ($1, $2)", target_id, field)
            await conn.execute("UPDATE players SET active_pet_id = COALESCE(active_pet_id, $1) WHERE user_id = $2", field, target_id)
            detail = f"Pet: {PETS[field]['name']}"
        else:
            item_id = f"shard_{field}" if field in DEVIL_FRUITS else field
            itype = "shard" if item_id.startswith("shard_") else ("weapon" if item_id in WEAPONS else (SHOP_ITEMS[item_id]["type"] if item_id in SHOP_ITEMS else "material"))
            nq = await conn.fetchval("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, GREATEST(0, $4)) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = GREATEST(0, inventory.quantity + $4) RETURNING quantity", target_id, item_id, itype, amount)
            detail = f"{amount:+,}x {item_id} (Now: {nq})"
    await message.reply(f"⚡ <b>Granted</b> <code>{target_id}</code>: <code>{html.escape(detail)}</code>")

@router.message(Command("set"))
async def cmd_set(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if message.reply_to_message and len(parts) == 3:
        target_id, field, val = message.reply_to_message.from_user.id, parts[1].lower(), parts[2]
    elif len(parts) == 4:
        target_id, field, val = await resolve_target_id(message, parts[1]), parts[2].lower(), parts[3]
    else: return await message.reply("Usage: <code>/set &lt;id|@user|reply&gt; &lt;level|fruit|weapon|region|haki&gt; &lt;val&gt;</code>")
    if not target_id: return await message.reply("❌ Not found.")
    async with db.pool.acquire() as conn:
        if field == "level" and val.isdigit(): await conn.execute("UPDATE players SET level = $1 WHERE user_id = $2", int(val), target_id)
        elif field == "fruit" and (val in DEVIL_FRUITS or val == "none"):
            fid = None if val == "none" else val
            await conn.execute("UPDATE players SET fruit_id = $1, fruit_tier = $2 WHERE user_id = $3", fid, 1 if fid else 0, target_id)
        elif field == "weapon" and val in WEAPONS: await conn.execute("UPDATE players SET weapon_id = $1 WHERE user_id = $2", val, target_id)
        elif field == "region" and val in ("east_blue", "paradise", "new_world"): await conn.execute("UPDATE players SET current_region = $1, unlocked_regions = ARRAY['east_blue','paradise','new_world'] WHERE user_id = $2", val, target_id)
        elif field == "haki" and val.isdigit(): await conn.execute("UPDATE players SET haki_armament=$1, haki_observation=$1, haki_conqueror=$1 WHERE user_id=$2", int(val), target_id)
        else: return await message.reply("❌ Invalid field/value.")
    await message.reply(f"🛠️ Set <code>{html.escape(field)}={html.escape(val)}</code> for <code>{target_id}</code>.")

@router.message(Command("inspect"))
async def cmd_inspect(message: Message):
    if not is_sudo(message.from_user.id): return
    parts = message.text.split()
    tid = await resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not tid: return await message.reply("Usage: <code>/inspect &lt;id|@user|reply&gt;</code>")
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", tid)
    if not p: return await message.reply("❌ Not found.")
    await message.answer(f"🔍 <b>{html.escape(p['character_name'])}</b> [<code>{tid}</code>] • Lv.{p['level']} • {p['berries']:,} ฿ • Fruit: <code>{p['fruit_id']}</code> • Haki: <code>{p['haki_armament']}/{p['haki_observation']}/{p['haki_conqueror']}</code>")

@router.message(Command("refund"))
async def cmd_refund(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split(maxsplit=4)
    if len(parts) < 5: return await message.reply("Usage: <code>/refund &lt;id|@user&gt; &lt;what&gt; &lt;amt&gt; &lt;reason&gt;</code>")
    tid = await resolve_target_id(message, parts[1])
    if not tid or not parts[3].isdigit(): return await message.reply("❌ Invalid.")
    what, amt, reason = parts[2].lower(), int(parts[3]), parts[4]
    async with db.pool.acquire() as conn:
        if what in ("berries", "exp"): await conn.execute(f"UPDATE players SET {what} = {what} + $1 WHERE user_id = $2", amt, tid)
        else: await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1,$2,'refund',$3) ON CONFLICT (user_id,item_id) DO UPDATE SET quantity=inventory.quantity+$3", tid, what, amt)
    await message.reply(f"✅ Refunded <code>+{amt:,} {html.escape(what)}</code> to <code>{tid}</code>.")

@router.message(Command("clearbattles"))
async def cmd_clear_battles(message: Message):
    if is_sudo(message.from_user.id):
        ACTIVE_BATTLES.clear(); PENDING_ENCOUNTERS.clear(); ACTIVE_DEALERS.clear(); STORY_BATTLES.clear(); ACTIVE_PVP.clear(); PENDING_FIGHTS.clear()
        await message.reply("🧹 Cleared all RAM battles.")

@router.message(Command("maint"))
async def cmd_maint(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if len(parts) != 2 or parts[1].lower() not in ("on", "off"): return await message.reply("Usage: <code>/maint &lt;on|off&gt;</code>")
    db.MAINTENANCE_MODE = parts[1].lower() == "on"
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO world_state (key, value, updated_at) VALUES ('maintenance', $1::jsonb, NOW()) ON CONFLICT (key) DO UPDATE SET value=$1::jsonb, updated_at=NOW()", json.dumps({"on": db.MAINTENANCE_MODE}))
    await message.reply(f"🔧 Maintenance: {'ON' if db.MAINTENANCE_MODE else 'OFF'}")

@router.message(Command("sudo"))
async def cmd_manage_sudo(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if len(parts) < 2 or parts[1].lower() not in ("add", "remove"): return await message.reply("Usage: <code>/sudo &lt;add|remove&gt; &lt;id|@user|reply&gt;</code>")
    tid = await resolve_target_id(message, parts[2] if len(parts) > 2 else None)
    if not tid or tid == config.OWNER_ID: return await message.reply("❌ Invalid.")
    config.SUDO_IDS.add(tid) if parts[1].lower() == "add" else config.SUDO_IDS.discard(tid)
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO world_state (key, value, updated_at) VALUES ('dynamic_sudos', $1::jsonb, NOW()) ON CONFLICT (key) DO UPDATE SET value=$1::jsonb, updated_at=NOW()", json.dumps({"ids": list(config.SUDO_IDS)}))
    await message.reply(f"🛡️ Sudo updated: <code>{tid}</code>")

@router.message(Command("news"))
async def cmd_inject_news(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2: return await message.reply("Usage: <code>/news &lt;headline&gt;</code>")
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('breaking', $1)", parts[1])
    await message.reply("🗞️ Headline published!")

@router.message(Command("sunday"))
async def cmd_sunday_toggle(message: Message):
    if not is_owner(message.from_user.id): return
    parts = message.text.split()
    if len(parts) != 2 or parts[1].lower() not in ("on", "off"): return await message.reply("Usage: <code>/sunday &lt;on|off&gt;</code>")
    flag = parts[1].lower() == "on"
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO world_state (key, value, updated_at) VALUES ('sunday_override', $1::jsonb, NOW()) ON CONFLICT (key) DO UPDATE SET value=$1::jsonb, updated_at=NOW()", json.dumps({"open": flag}))
    await message.reply(f"🃏 Sunday Shop: {'OPEN' if flag else 'CLOSED'}")

@router.message(Command("gban"))
async def cmd_gban(message: Message):
    if not is_sudo(message.from_user.id): return
    parts = message.text.split(maxsplit=2)
    tid = await resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not tid or tid == config.OWNER_ID: return await message.reply("❌ Invalid.")
    reason = parts[1] if message.reply_to_message and len(parts) > 1 else (parts[2] if len(parts) > 2 else "Rules violation.")
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO players (user_id, character_name, race, faction, is_banned, ban_reason) VALUES ($1,'Banned User','human','pirate',TRUE,$2) ON CONFLICT (user_id) DO UPDATE SET is_banned=TRUE, ban_reason=$2", tid, reason)
    db.BANNED_USERS.add(tid)
    await message.reply(f"🔨 Banned <code>{tid}</code>.")

@router.message(Command("ungban"))
async def cmd_ungban(message: Message):
    if not is_sudo(message.from_user.id): return
    parts = message.text.split()
    tid = await resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not tid: return
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET is_banned = FALSE, ban_reason = NULL WHERE user_id = $1", tid)
    db.BANNED_USERS.discard(tid)
    await message.reply(f"🕊️ Unbanned <code>{tid}</code>.")

@router.message(Command("jail"))
async def cmd_jail(message: Message):
    if not is_sudo(message.from_user.id): return
    parts = message.text.split()
    tid = await resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    lv = max(1, min(6, int(parts[-1]))) if tid and parts[-1].isdigit() else 1
    if not tid: return
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '1 hour') WHERE user_id = $2", lv, tid)
    await message.reply(f"⛓️ Jailed <code>{tid}</code> (Lv.{lv}).")

@router.message(Command("unjail"))
async def cmd_unjail(message: Message):
    if not is_sudo(message.from_user.id): return
    parts = message.text.split()
    tid = await resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not tid: return
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", tid)
    await message.reply(f"🔓 Freed <code>{tid}</code>.")

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message):
    if not is_owner(message.from_user.id): return
    rep, parts = message.reply_to_message, message.text.split(maxsplit=1)
    txt = parts[1] if len(parts) > 1 else None
    if not rep and not txt: return await message.reply("Usage: <code>/broadcast &lt;HTML&gt;</code> OR reply to media!")
    async with db.pool.acquire() as conn:
        users = await conn.fetch("SELECT user_id FROM players WHERE is_banned = FALSE AND character_name != 'Banned User'")
    sent, failed = 0, 0
    status = await message.reply(f"📢 Broadcasting to <code>{len(users)}</code>...")
    for r in users:
        try:
            await (rep.copy_to(r["user_id"]) if rep else message.bot.send_message(r["user_id"], f"📢 <b>WORLD ANNOUNCEMENT</b>\n\n{txt}"))
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 0.5)
            try:
                await (rep.copy_to(r["user_id"]) if rep else message.bot.send_message(r["user_id"], f"📢 <b>WORLD ANNOUNCEMENT</b>\n\n{txt}"))
                sent += 1
            except Exception: failed += 1
        except (TelegramForbiddenError, TelegramBadRequest, Exception): failed += 1
        await asyncio.sleep(0.05)
    await status.edit_text(f"📢 Done: ✅ <code>{sent}/{len(users)}</code> | ❌ <code>{failed}</code>")