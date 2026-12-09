import asyncio
import contextlib
import gzip
import html
import io
import json
import os
import time
import traceback
from datetime import datetime, timezone
import psutil
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup, Message
import config
from database import db
from game.characters import exp_needed
from game.combat import ACTIVE_BATTLES
from game.fruits import DEVIL_FRUITS
from game.monsters import MONSTERS
from game.pets import PETS
from game.shops import SHOP_ITEMS
from game.weapons import WEAPONS
from handlers.explore import ACTIVE_DEALERS, PENDING_ENCOUNTERS
from handlers.fight import ACTIVE_PVP, PENDING_FIGHTS
from handlers.story import STORY_BATTLES
from middlewares.registration import REGISTERED_CACHE
from utils.assets_manifest import ASSETS_MANIFEST
from utils.media_cache import cache_single_asset, sync_all_assets
from utils.ui_helpers import btn, progress_bar

router = Router()

def is_owner(uid: int) -> bool:
    return uid == config.OWNER_ID

def is_sudo(uid: int) -> bool:
    return uid in config.SUDO_IDS

def resolve_target_id(message: Message, arg_token: str | None = None) -> int | None:
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user.id
    if arg_token and arg_token.isdigit():
        return int(arg_token)
    return None

async def log_admin(bot: Bot, text: str):
    if config.LOG_CHANNEL_ID:
        try:
            await bot.send_message(config.LOG_CHANNEL_ID, text)
            return
        except Exception:
            pass
    if config.OWNER_ID:
        try:
            await bot.send_message(config.OWNER_ID, text)
        except Exception:
            pass

# ==========================================
# REUSABLE CORE DIAGNOSTIC EXECUTORS
# ==========================================
async def exec_ping(bot: Bot, chat_id: int):
    t0 = time.perf_counter()
    msg = await bot.send_message(chat_id, "⚡ <i>Probing Grand Line network nodes...</i>")
    tg_ms = (time.perf_counter() - t0) * 1000.0
    db_ms = await db.get_db_ping_ms()

    status = "🟢 <i>Optimal EU Link</i>" if db_ms <= 85 else "⚠️ <i>Cross-Region Lag Detected</i>"
    await msg.edit_text(
        f"┏━━ ⚡ <b>SPEED DIAGNOSTICS</b> ━━┓\n"
        f"◈ <b>Telegram API:</b> <code>{tg_ms:.1f} ms</code>\n"
        f"◈ <b>Supabase DB:</b> <code>{db_ms:.1f} ms</code>\n"
        f"◈ <b>RAM Media Cache:</b> <code>{len(db.MEDIA_RAM_CACHE)}</code> assets\n"
        f"◈ <b>Link Health:</b> {status}\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_sys(bot: Bot, chat_id: int):
    mem = psutil.virtual_memory()
    proc = psutil.Process()
    ram_mb = proc.memory_info().rss / (1024 * 1024)
    ram_bar = progress_bar(int(ram_mb), 512, length=10)

    async with db.pool.acquire() as conn:
        players = await conn.fetchval("SELECT COUNT(*) FROM players WHERE character_name != 'Banned User'")
        banned = await conn.fetchval("SELECT COUNT(*) FROM players WHERE is_banned = TRUE")
        crews = await conn.fetchval("SELECT COUNT(*) FROM crews")

    filled = sum(1 for _, (_, u) in ASSETS_MANIFEST.items() if u.strip())
    maint_badge = "🔴 ON" if db.MAINTENANCE_MODE else "🟢 OFF"

    await bot.send_message(
        chat_id,
        f"┏━━ 👑 <b>WORLD ENGINE TELEMETRY</b> ━━┓\n"
        f"◈ <b>Voyagers:</b> <code>{players}</code>  |  <b>Banned:</b> <code>{banned}</code>\n"
        f"◈ <b>Crews & Fleets:</b> <code>{crews}</code>\n"
        f"◈ <b>Maintenance Mode:</b> {maint_badge}\n\n"
        f"▸ <b>ACTIVE RAM ARENAS</b>\n"
        f"• PvE: <code>{len(ACTIVE_BATTLES)}</code>  •  PvP: <code>{len(ACTIVE_PVP)}</code>  •  Story: <code>{len(STORY_BATTLES)}</code>\n\n"
        f"▸ <b>MEDIA & MEMORY</b>\n"
        f"• Cached Media: <code>{len(db.MEDIA_RAM_CACHE)}</code> (Manifest: <code>{filled}/{len(ASSETS_MANIFEST)}</code>)\n"
        f"• Bot RAM: [{ram_bar}] <code>{ram_mb:.1f}/512 MB</code> ({mem.percent}%)\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_users(bot: Bot, chat_id: int):
    async with db.pool.acquire() as conn:
        total = await conn.fetchval("SELECT COUNT(*) FROM players WHERE character_name != 'Banned User'")
        today_new = await conn.fetchval(
            "SELECT COUNT(*) FROM players WHERE (created_at AT TIME ZONE 'UTC')::DATE = (NOW() AT TIME ZONE 'UTC')::DATE"
        )
        factions = await conn.fetch(
            "SELECT faction, COUNT(*) AS cnt FROM players WHERE is_banned = FALSE GROUP BY faction ORDER BY cnt DESC"
        )
        races = await conn.fetch(
            "SELECT race, COUNT(*) AS cnt FROM players WHERE is_banned = FALSE GROUP BY race ORDER BY cnt DESC"
        )
        top_lv = await conn.fetch(
            "SELECT user_id, character_name, level, berries, bounty FROM players "
            "WHERE is_banned = FALSE ORDER BY level DESC, exp DESC LIMIT 5"
        )

    fac_line = " • ".join(f"{r['faction'].title()}: <code>{r['cnt']}</code>" for r in factions) or "None"
    race_line = " • ".join(f"{r['race'].title()}: <code>{r['cnt']}</code>" for r in races) or "None"
    top_lines = "\n".join(
        f"{i+1}. <b>{html.escape(r['character_name'])}</b> [<code>{r['user_id']}</code>] — Lv.<code>{r['level']}</code> | <code>{r['berries']:,} ฿</code>"
        for i, r in enumerate(top_lv)
    ) or "• No voyagers yet"

    await bot.send_message(
        chat_id,
        f"┏━━ 👥 <b>GRAND LINE CENSUS</b> ━━┓\n"
        f"◈ <b>Total Registered:</b> <code>{total}</code>  |  <b>New Today (UTC):</b> <code>+{today_new}</code>\n\n"
        f"▸ <b>ALLEGIANCES</b>\n{fac_line}\n\n"
        f"▸ <b>BLOODLINES</b>\n{race_line}\n\n"
        f"▸ <b>TOP 5 HIGHEST LEVEL</b>\n{top_lines}\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_dbinfo(bot: Bot, chat_id: int):
    db_ms = await db.get_db_ping_ms()
    tables = ["players", "inventory", "player_pets", "player_quests", "crews", "media_assets", "world_state", "world_news"]

    async with db.pool.acquire() as conn:
        db_size = await conn.fetchval("SELECT pg_size_pretty(pg_database_size(current_database()))")
        tbl_lines = []
        for tbl in tables:
            cnt = await conn.fetchval(f"SELECT COUNT(*) FROM {tbl}")
            sz = await conn.fetchval(f"SELECT pg_size_pretty(pg_total_relation_size('{tbl}'))")
            tbl_lines.append(f"• <code>{tbl:<14}</code> <code>{cnt:>5}</code> rows (<i>{sz}</i>)")

    pool_sz = db.pool.get_size()
    idle_sz = db.pool.get_idle_size()
    await bot.send_message(
        chat_id,
        f"┏━━ 🗄️ <b>SUPABASE POSTGRES VAULT</b> ━━┓\n"
        f"◈ <b>Total DB Size:</b> <code>{db_size}</code> / 2 GB\n"
        f"◈ <b>Query Latency:</b> <code>{db_ms:.1f} ms</code>  |  <b>Pool:</b> <code>{pool_sz - idle_sz}/{pool_sz} active</code>\n\n"
        f"▸ <b>TABLE BREAKDOWN</b>\n" + "\n".join(tbl_lines) + "\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

async def exec_backup(bot: Bot, chat_id: int, fallback_uid: int):
    status_msg = await bot.send_message(chat_id, "⏳ <i>Forging compressed Supabase Postgres snapshot...</i>")
    tables = ["players", "inventory", "player_pets", "player_quests", "crews", "media_assets", "world_state", "world_news"]
    dump = {"exported_at_utc": datetime.now(timezone.utc).isoformat(), "tables": {}}
    async with db.pool.acquire() as conn:
        for tbl in tables:
            rows = await conn.fetch(f"SELECT * FROM {tbl}")
            dump["tables"][tbl] = [dict(r) for r in rows]

    gz_bytes = gzip.compress(json.dumps(dump, default=str, ensure_ascii=False).encode("utf-8"))
    fname = f"op_rpg_backup_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.json.gz"
    doc = BufferedInputFile(gz_bytes, filename=fname)
    cap = f"🗄️ <b>Supabase Full Backup</b>\n👥 Players: <code>{len(dump['tables']['players'])}</code> • 📦 <code>{len(gz_bytes)/1024:.1f} KB</code>"

    sent = False
    if config.LOG_CHANNEL_ID:
        try:
            await bot.send_document(config.LOG_CHANNEL_ID, document=doc, caption=cap)
            sent = True
        except Exception:
            pass
    if not sent:
        await bot.send_document(fallback_uid, document=doc, caption=cap)
    await status_msg.edit_text(f"✅ <b>Backup Secured!</b> (<code>{len(gz_bytes)/1024:.1f} KB</code>)")

async def exec_syncassets(bot: Bot, chat_id: int):
    msg = await bot.send_message(chat_id, "⏳ <i>Syncing Catbox links into Telegram Storage Channel...</i>")
    synced, empty, failed = await sync_all_assets(bot)
    await msg.edit_text(
        f"┏━━ 🖼️ <b>ASSET SYNC REPORT</b> ━━┓\n"
        f"◈ <b>Newly Cached:</b> <code>{synced}</code>\n"
        f"◈ <b>Empty Manifest Slots:</b> <code>{empty}</code>\n"
        f"◈ <b>Failed:</b> <code>{failed}</code>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

# ==========================================
# /dev — SOVEREIGN DEVELOPER CONSOLE (OWNER ONLY)
# ==========================================
@router.message(Command("dev"))
async def cmd_dev(message: Message):
    if not is_owner(message.from_user.id):
        return  # Completely silent to everyone else!

    text = (
        "┏━━ 👑 <b>SOVEREIGN GOD CONSOLE (/dev)</b> ━━┓\n"
        "◈ <i>Only visible to Owner ID. Reply to any player instead of typing IDs!</i>\n\n"
        "▸ <b>ENGINE & DIAGNOSTICS</b>\n"
        "• <code>/ping</code> • <code>/sys</code> • <code>/users</code> • <code>/dbinfo</code>\n"
        "• <code>/eval &lt;python&gt;</code> • <code>/clearbattles</code> • <code>/maint &lt;on|off&gt;</code>\n\n"
        "▸ <b>PLAYER MANIPULATION</b>\n"
        "• <code>/inspect &lt;id|reply&gt;</code> — Full player X-Ray\n"
        "• <code>/add &lt;id|reply&gt; &lt;field|item&gt; &lt;amt&gt;</code>\n"
        "• <code>/set &lt;id|reply&gt; &lt;level|fruit|weapon|region|haki&gt; &lt;val&gt;</code>\n"
        "• <code>/refund &lt;id&gt; &lt;what&gt; &lt;amt&gt; &lt;reason&gt;</code>\n"
        "• <code>/resetuser &lt;id|reply&gt;</code> — Full character wipe\n\n"
        "▸ <b>WORLD, JUSTICE & MEDIA</b>\n"
        "• <code>/sunday &lt;on|off&gt;</code> • <code>/spawnyonko &lt;id&gt;</code> • <code>/news &lt;text&gt;</code>\n"
        "• <code>/gban</code> • <code>/ungban</code> • <code>/jail</code> • <code>/unjail</code> • <code>/sudo</code>\n"
        "• <code>/addasset</code> • <code>/syncassets</code> • <code>/backup</code> • <code>/broadcast</code>\n\n"
        "<blockquote expandable>"
        "<b>/add Fields:</b> berries, bank, exp (auto-levels!), level, pts, bounty, infamy, "
        "fruit_exp, str, vit, spd, int, acc, will, or any pet/weapon/fruit/shop ID.\n"
        "<b>/broadcast:</b> Send text OR reply to any photo/GIF/post!"
        "</blockquote>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚡ Ping", callback_data="dev:ping"), btn("📊 System", callback_data="dev:sys")],
        [btn("👥 Users", callback_data="dev:users"), btn("🗄️ DB Info", callback_data="dev:dbinfo")],
        [btn("💾 Backup", callback_data="dev:backup"), btn("🖼️ Sync Media", callback_data="dev:sync")],
    ])
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("dev:"))
async def cb_dev_panel(callback: CallbackQuery):
    if not is_owner(callback.from_user.id):
        return
    act = callback.data.split(":")[1]
    await callback.answer()
    chat_id = callback.message.chat.id
    if act == "ping":
        await exec_ping(callback.bot, chat_id)
    elif act == "sys":
        await exec_sys(callback.bot, chat_id)
    elif act == "users":
        await exec_users(callback.bot, chat_id)
    elif act == "dbinfo":
        await exec_dbinfo(callback.bot, chat_id)
    elif act == "backup":
        await exec_backup(callback.bot, chat_id, callback.from_user.id)
    elif act == "sync":
        await exec_syncassets(callback.bot, chat_id)

# ==========================================
# /eval — ASYNC PYTHON EVALUATOR (OWNER ONLY)
# ==========================================
@router.message(Command("eval"))
async def cmd_eval(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return await message.reply("Usage: <code>/eval &lt;python code&gt;</code>")

    code = parts[1].strip()
    if code.startswith("```"):
        code = "\n".join(code.split("\n")[1:])
        if code.endswith("```"):
            code = code[:-3].strip()

    env = {
        "bot": message.bot,
        "message": message,
        "msg": message,
        "reply": message.reply_to_message,
        "db": db,
        "pool": db.pool,
        "config": config,
        "os": os,
        "json": json,
        "asyncio": asyncio,
    }

    indented = "\n".join(f"    {line}" for line in code.splitlines())
    fn_code = f"async def __eval_fn():\n{indented}\n"
    buf = io.StringIO()

    t0 = time.perf_counter()
    try:
        exec(fn_code, env)
        with contextlib.redirect_stdout(buf):
            ret = await env["__eval_fn"]()
        out = buf.getvalue()
        if ret is not None:
            out += (f"\n=> {ret!r}" if out else repr(ret))
        result = out.strip() or "✅ Executed (no output)"
    except Exception:
        result = traceback.format_exc()

    ms = (time.perf_counter() - t0) * 1000.0
    if len(result) > 3500:
        doc = BufferedInputFile(result.encode("utf-8"), filename="eval_output.txt")
        return await message.reply_document(doc, caption=f"🐍 <b>Eval Output</b> (<code>{ms:.1f} ms</code>)")

    await message.reply(f"🐍 <b>SOVEREIGN EVAL</b> (<code>{ms:.1f} ms</code>)\n<pre><code>{html.escape(result)}</code></pre>")

@router.message(Command("ping"))
async def cmd_ping(message: Message):
    if is_sudo(message.from_user.id):
        await exec_ping(message.bot, message.chat.id)

@router.message(Command("sys"))
async def cmd_sys(message: Message):
    if is_sudo(message.from_user.id):
        await exec_sys(message.bot, message.chat.id)

@router.message(Command("users"))
async def cmd_users(message: Message):
    if is_sudo(message.from_user.id):
        await exec_users(message.bot, message.chat.id)

@router.message(Command("dbinfo"))
async def cmd_dbinfo(message: Message):
    if is_owner(message.from_user.id):
        await exec_dbinfo(message.bot, message.chat.id)

@router.message(Command("backup"))
async def cmd_backup(message: Message):
    if is_owner(message.from_user.id):
        await exec_backup(message.bot, message.chat.id, message.from_user.id)

@router.message(Command("syncassets"))
async def cmd_syncassets(message: Message):
    if is_owner(message.from_user.id):
        await exec_syncassets(message.bot, message.chat.id)

# ==========================================
# PLAYER MANIPULATION (/add, /set, /inspect, /resetuser, /refund)
# ==========================================
@router.message(Command("add"))
async def cmd_add(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if message.reply_to_message and len(parts) == 3:
        target_id = message.reply_to_message.from_user.id
        field, raw_amt = parts[1].lower(), parts[2]
    elif len(parts) == 4 and parts[1].isdigit():
        target_id = int(parts[1])
        field, raw_amt = parts[2].lower(), parts[3]
    else:
        return await message.reply(
            "┏━━ ⚡ <b>/add USAGE</b> ━━┓\n"
            "<code>/add &lt;id|reply&gt; &lt;field|item&gt; &lt;amt&gt;</code>\n"
            "▸ <b>Fields:</b> <code>berries, bank, exp, level, pts, bounty, infamy, fruit_exp, str, vit, spd, int, acc, will</code>\n"
            "▸ <b>Items:</b> Any Pet ID, Weapon ID, Fruit ID (gives shards), or Shop Item ID\n"
            "┗━━━━━━━━━━━━━━━━━━┛"
        )

    if not raw_amt.lstrip("-").isdigit():
        return await message.reply("❌ Amount must be an integer.")
    amount = int(raw_amt)

    direct_cols = {
        "berries": "berries", "bank": "bank_berries", "stat_points": "stat_points",
        "pts": "stat_points", "bounty": "bounty", "infamy": "criminality",
        "criminality": "criminality", "fruit_exp": "fruit_exp",
        "str": "str_stat", "vit": "vit_stat", "spd": "spd_stat",
        "int": "int_stat", "acc": "acc_stat", "will": "will_stat",
    }

    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", target_id)
        if not p:
            return await message.reply(f"❌ Player <code>{target_id}</code> not found (must <code>/start</code> first).")

        if field == "exp":
            new_lv = p["level"]
            new_exp = max(0, p["exp"] + amount)
            gained_pts = 0
            while new_exp >= exp_needed(new_lv):
                new_exp -= exp_needed(new_lv)
                new_lv += 1
                pts = 15 if new_lv in (20, 40, 60, 80, 100) else 5
                if p["race"] == "human" and new_lv % 10 == 0:
                    pts += 2
                gained_pts += pts
            await conn.execute(
                "UPDATE players SET level = $1, exp = $2, stat_points = stat_points + $3 WHERE user_id = $4",
                new_lv, new_exp, gained_pts, target_id,
            )
            detail = f"<code>+{amount:,} EXP</code> → Lv.<code>{new_lv}</code> (<code>+{gained_pts} Pts</code>)"

        elif field in ("level", "lv"):
            new_lv = max(1, p["level"] + amount)
            pts_gain = max(0, amount) * 5
            await conn.execute(
                "UPDATE players SET level = $1, stat_points = stat_points + $2 WHERE user_id = $3",
                new_lv, pts_gain, target_id,
            )
            detail = f"Level <code>{p['level']} → {new_lv}</code> (<code>+{pts_gain} Pts</code>)"

        elif field in direct_cols:
            col = direct_cols[field]
            new_val = await conn.fetchval(
                f"UPDATE players SET {col} = GREATEST(0, {col} + $1) WHERE user_id = $2 RETURNING {col}",
                amount, target_id,
            )
            detail = f"<code>{amount:+,} {field}</code> (Total: <code>{new_val:,}</code>)"

        elif field in PETS:
            for _ in range(max(1, min(10, amount))):
                await conn.execute("INSERT INTO player_pets (user_id, pet_id) VALUES ($1, $2)", target_id, field)
            await conn.execute(
                "UPDATE players SET active_pet_id = COALESCE(active_pet_id, $1) WHERE user_id = $2",
                field, target_id,
            )
            detail = f"Pet Tamed: <b>{PETS[field]['name']}</b>"

        else:
            item_id = f"shard_{field}" if field in DEVIL_FRUITS else field
            if item_id.startswith("shard_"):
                itype = "shard"
            elif item_id in WEAPONS:
                itype = "weapon"
            elif item_id in SHOP_ITEMS:
                itype = SHOP_ITEMS[item_id]["type"]
            else:
                itype = "material"

            new_qty = await conn.fetchval(
                "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, GREATEST(0, $4)) "
                "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = GREATEST(0, inventory.quantity + $4) RETURNING quantity",
                target_id, item_id, itype, amount,
            )
            detail = f"<code>{amount:+,}x {item_id}</code> [{itype}] (Now: <code>{new_qty}</code>)"

    await log_admin(message.bot, f"⚡ <b>/add</b> → <code>{target_id}</code> | {detail}")
    await message.reply(f"⚡ <b>Granted to</b> <code>{target_id}</code>\n▸ {detail}")

@router.message(Command("set"))
async def cmd_set(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if message.reply_to_message and len(parts) == 3:
        target_id = message.reply_to_message.from_user.id
        field, val = parts[1].lower(), parts[2]
    elif len(parts) == 4 and parts[1].isdigit():
        target_id = int(parts[1])
        field, val = parts[2].lower(), parts[3]
    else:
        return await message.reply("Usage: <code>/set &lt;id|reply&gt; &lt;level|fruit|weapon|region|haki&gt; &lt;value&gt;</code>")

    async with db.pool.acquire() as conn:
        if field == "level" and val.isdigit():
            await conn.execute("UPDATE players SET level = $1 WHERE user_id = $2", int(val), target_id)
        elif field == "fruit" and (val in DEVIL_FRUITS or val == "none"):
            fid = None if val == "none" else val
            await conn.execute("UPDATE players SET fruit_id = $1, fruit_tier = $2 WHERE user_id = $3", fid, 1 if fid else 0, target_id)
        elif field == "weapon" and val in WEAPONS:
            await conn.execute("UPDATE players SET weapon_id = $1 WHERE user_id = $2", val, target_id)
        elif field == "region" and val in ("east_blue", "paradise", "new_world"):
            await conn.execute(
                "UPDATE players SET current_region = $1, unlocked_regions = ARRAY['east_blue', 'paradise', 'new_world'] WHERE user_id = $2",
                val, target_id,
            )
        elif field == "haki" and val.isdigit():
            hv = int(val)
            await conn.execute("UPDATE players SET haki_armament = $1, haki_observation = $1, haki_conqueror = $1 WHERE user_id = $2", hv, target_id)
        else:
            return await message.reply("❌ Invalid field or value.")

    await message.reply(f"🛠️ Set <code>{field} = {html.escape(val)}</code> for <code>{target_id}</code>.")

@router.message(Command("inspect"))
async def cmd_inspect(message: Message):
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    target_id = resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not target_id:
        return await message.reply("Usage: <code>/inspect &lt;user_id|reply&gt;</code>")

    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", target_id)
        items = await conn.fetch("SELECT item_id, quantity FROM inventory WHERE user_id = $1 AND quantity > 0", target_id)
    if not p:
        return await message.reply("❌ Player not found.")

    inv_text = ", ".join(f"{r['item_id']} x{r['quantity']}" for r in items) or "Empty"
    await message.answer(
        f"┏━━ 🔍 <b>GOD X-RAY: {html.escape(p['character_name'])}</b> ━━┓\n"
        f"◈ <b>ID:</b> <code>{target_id}</code>  |  <b>@{p['username'] or 'none'}</b>\n"
        f"◈ <b>Bloodline / Faction:</b> <code>{p['race']}</code> / <code>{p['faction']}</code>\n"
        f"◈ <b>Lv.</b> <code>{p['level']}</code> (EXP <code>{p['exp']:,}</code>)  |  <b>Pts:</b> <code>{p['stat_points']}</code>\n\n"
        f"▸ <b>ECONOMY & INFAMY</b>\n"
        f"• Pocket: <code>{p['berries']:,} ฿</code>  |  Vault: <code>{p['bank_berries']:,} ฿</code>\n"
        f"• Bounty: <code>{p['bounty']:,} ฿</code>  |  Infamy: <code>{p['criminality']}</code>\n\n"
        f"▸ <b>COMBAT BUILD</b>\n"
        f"• Fruit: <code>{p['fruit_id']}</code> (T{p['fruit_tier']}) | Focus: <code>{p['active_shard_focus']}</code>\n"
        f"• Weapon: <code>{p['weapon_id']}</code> (+{p['weapon_upgrade']}, Black:{p['is_black_blade']})\n"
        f"• Haki (A/O/C): <code>{p['haki_armament']}/{p['haki_observation']}/{p['haki_conqueror']}</code>\n"
        f"• Region: <code>{p['current_region']}</code> | Jail: <code>Lv.{p['jail_level']}</code>\n\n"
        f"<blockquote expandable><b>Inventory ({len(items)} types):</b> {html.escape(inv_text)}</blockquote>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

@router.message(Command("resetuser"))
async def cmd_resetuser(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    target_id = resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not target_id:
        return await message.reply("Usage: <code>/resetuser &lt;user_id|reply&gt;</code>")

    async with db.pool.acquire() as conn:
        await conn.execute("DELETE FROM players WHERE user_id = $1", target_id)

    REGISTERED_CACHE.discard(target_id)
    ACTIVE_BATTLES.pop(target_id, None)
    PENDING_ENCOUNTERS.pop(target_id, None)
    ACTIVE_DEALERS.pop(target_id, None)
    STORY_BATTLES.pop(target_id, None)

    await log_admin(message.bot, f"♻️ <b>RESET USER</b>: <code>{target_id}</code> wiped cleanly.")
    await message.reply(f"♻️ <b>Wiped Voyager</b> <code>{target_id}</code>. Ready for fresh <code>/start</code>!")

@router.message(Command("refund"))
async def cmd_refund(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split(maxsplit=4)
    if len(parts) < 5 or not parts[1].isdigit():
        return await message.reply("Usage: <code>/refund &lt;user_id&gt; &lt;berries|exp|item_id&gt; &lt;amount&gt; &lt;reason&gt;</code>")
    target_id, what, amount, reason = int(parts[1]), parts[2].lower(), int(parts[3]), parts[4]
    async with db.pool.acquire() as conn:
        if what in ("berries", "exp"):
            await conn.execute(f"UPDATE players SET {what} = {what} + $1 WHERE user_id = $2", amount, target_id)
        else:
            await conn.execute(
                "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'refund', $3) "
                "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $3",
                target_id, what, amount,
            )
    try:
        await message.bot.send_message(
            target_id,
            f"🎁 <b>OFFICIAL REFUND</b>\n━━━━━━━━━━━━━━━━━━\n▸ Credited: <code>+{amount:,} {what}</code>\n▸ Reason: <i>{html.escape(reason)}</i>",
        )
    except Exception:
        pass
    await log_admin(message.bot, f"💸 <b>REFUND</b> → <code>{target_id}</code> | <code>+{amount:,} {what}</code> | {html.escape(reason)}")
    await message.reply(f"✅ Refunded <code>{amount:,} {what}</code> to <code>{target_id}</code>.")

# ==========================================
# WORLD EVENTS, MODERATION, ASSETS & BROADCAST
# ==========================================
@router.message(Command("clearbattles"))
async def cmd_clear_battles(message: Message):
    if not is_sudo(message.from_user.id):
        return
    ACTIVE_BATTLES.clear()
    PENDING_ENCOUNTERS.clear()
    ACTIVE_DEALERS.clear()
    STORY_BATTLES.clear()
    ACTIVE_PVP.clear()
    PENDING_FIGHTS.clear()
    await message.reply("🧹 <b>Cleared all active RAM battle arenas, lobbies & dealers.</b>")

@router.message(Command("maint"))
async def cmd_maint(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2 or parts[1].lower() not in ("on", "off"):
        return await message.reply("Usage: <code>/maint &lt;on|off&gt;</code>")
    flag = parts[1].lower() == "on"
    db.MAINTENANCE_MODE = flag
    async with db.pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO world_state (key, value, updated_at) VALUES ('maintenance', $1::jsonb, NOW()) "
            "ON CONFLICT (key) DO UPDATE SET value = $1::jsonb, updated_at = NOW()",
            json.dumps({"on": flag}),
        )
    await message.reply(f"🔧 <b>Maintenance Mode:</b> {'🔴 ENABLED' if flag else '🟢 DISABLED'}")

@router.message(Command("sudo"))
async def cmd_manage_sudo(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) < 2 or parts[1].lower() not in ("add", "remove"):
        return await message.reply("Usage: <code>/sudo &lt;add|remove&gt; &lt;user_id|reply&gt;</code>")
    action = parts[1].lower()
    target_id = resolve_target_id(message, parts[2] if len(parts) > 2 else None)
    if not target_id or target_id == config.OWNER_ID:
        return await message.reply("❌ Provide a valid non-owner user ID or reply.")

    if action == "add":
        config.SUDO_IDS.add(target_id)
    else:
        config.SUDO_IDS.discard(target_id)

    async with db.pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO world_state (key, value, updated_at) VALUES ('dynamic_sudos', $1::jsonb, NOW()) "
            "ON CONFLICT (key) DO UPDATE SET value = $1::jsonb, updated_at = NOW()",
            json.dumps({"ids": list(config.SUDO_IDS)}),
        )
    await message.reply(f"🛡️ Sudo <b>{action.upper()}</b>: <code>{target_id}</code>")

@router.message(Command("news"))
async def cmd_inject_news(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return await message.reply("Usage: <code>/news &lt;headline&gt;</code>")
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('breaking', $1)", parts[1])
    await message.reply("🗞️ <b>Headline published to today's</b> <code>/newspaper</code>!")

@router.message(Command("spawnyonko"))
async def cmd_spawn_yonko(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2 or parts[1] not in MONSTERS or not MONSTERS[parts[1]].get("is_yonko"):
        opts = ", ".join(k for k, v in MONSTERS.items() if v.get("is_yonko"))
        return await message.reply(f"Usage: <code>/spawnyonko &lt;{opts}&gt;</code>")
    boss_id = parts[1]
    m = MONSTERS[boss_id]
    raid = {"boss_id": boss_id, "hp": m["hp_base"] * 12, "max_hp": m["hp_base"] * 12, "dmg_map": {}}
    async with db.pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO world_state (key, value, updated_at) VALUES ('active_yonko_raid', $1::jsonb, NOW()) "
            "ON CONFLICT (key) DO UPDATE SET value = $1::jsonb, updated_at = NOW()",
            json.dumps(raid),
        )
    await message.reply(f"👑 <b>Emperor World Raid Spawned:</b> {m['name']} (<code>{raid['max_hp']:,} HP</code>)!")

@router.message(Command("sunday"))
async def cmd_sunday_toggle(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2 or parts[1].lower() not in ("on", "off"):
        return await message.reply("Usage: <code>/sunday &lt;on|off&gt;</code>")
    open_flag = parts[1].lower() == "on"
    async with db.pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO world_state (key, value, updated_at) VALUES ('sunday_override', $1::jsonb, NOW()) "
            "ON CONFLICT (key) DO UPDATE SET value = $1::jsonb, updated_at = NOW()",
            json.dumps({"open": open_flag}),
        )
    await message.reply(f"🃏 <b>Sunday Black Market Override:</b> {'🟢 OPEN' if open_flag else '🔴 CLOSED'}")

@router.message(Command("gban"))
async def cmd_gban(message: Message):
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split(maxsplit=2)
    target_id = resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not target_id:
        return await message.reply("Usage: <code>/gban &lt;user_id|reply&gt; [reason]</code>")
    if target_id == config.OWNER_ID:
        return await message.reply("❌ Cannot gban the Owner.")
    reason = parts[1] if message.reply_to_message and len(parts) > 1 else (parts[2] if len(parts) > 2 else "Violating rules.")

    async with db.pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO players (user_id, character_name, race, faction, is_banned, ban_reason) "
            "VALUES ($1, 'Banned User', 'human', 'pirate', TRUE, $2) "
            "ON CONFLICT (user_id) DO UPDATE SET is_banned = TRUE, ban_reason = $2",
            target_id, reason,
        )
    db.BANNED_USERS.add(target_id)
    try:
        await message.bot.send_message(target_id, f"🚫 <b>GLOBAL BAN</b>\nReason: <i>{html.escape(reason)}</i>")
    except Exception:
        pass
    await log_admin(message.bot, f"🔨 <b>GBAN</b>: <code>{target_id}</code> | {html.escape(reason)}")
    await message.reply(f"🔨 Globally banned <code>{target_id}</code>.")

@router.message(Command("ungban"))
async def cmd_ungban(message: Message):
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    target_id = resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not target_id:
        return await message.reply("Usage: <code>/ungban &lt;user_id|reply&gt;</code>")
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET is_banned = FALSE, ban_reason = NULL WHERE user_id = $1", target_id)
    db.BANNED_USERS.discard(target_id)
    await log_admin(message.bot, f"🕊️ <b>UNGBAN</b>: <code>{target_id}</code>")
    await message.reply(f"🕊️ Unbanned <code>{target_id}</code>.")

@router.message(Command("jail"))
async def cmd_jail(message: Message):
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    target_id = resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    lv_str = parts[1] if message.reply_to_message and len(parts) > 1 else (parts[2] if len(parts) > 2 else "1")
    if not target_id or not lv_str.isdigit():
        return await message.reply("Usage: <code>/jail &lt;id|reply&gt; &lt;1-6&gt;</code>")
    lv = max(1, min(6, int(lv_str)))
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '1 hour') WHERE user_id = $2", lv, target_id)
    await message.reply(f"⛓️ Imprisoned <code>{target_id}</code> in <b>Impel Down Level {lv}</b>.")

@router.message(Command("unjail"))
async def cmd_unjail(message: Message):
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    target_id = resolve_target_id(message, parts[1] if len(parts) > 1 else None)
    if not target_id:
        return await message.reply("Usage: <code>/unjail &lt;id|reply&gt;</code>")
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", target_id)
    await message.reply(f"🔓 Freed <code>{target_id}</code> from Impel Down.")

@router.message(Command("addasset"))
async def cmd_addasset(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split(maxsplit=3)
    if len(parts) != 4:
        return await message.reply("Usage: <code>/addasset &lt;key&gt; &lt;photo|animation&gt; &lt;catbox_url&gt;</code>")
    _, key, m_type, url = parts
    if m_type not in ("photo", "animation"):
        return await message.reply("Type must be <code>photo</code> or <code>animation</code>.")
    file_id = await cache_single_asset(message.bot, key, m_type, url.strip())
    await message.reply(f"✅ <b>Cached</b> <code>{key}</code>!\n<code>{file_id}</code>")

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message):
    if not is_owner(message.from_user.id):
        return

    reply_msg = message.reply_to_message
    parts = message.text.split(maxsplit=1)
    text_payload = parts[1] if len(parts) > 1 else None

    if not reply_msg and not text_payload:
        return await message.reply(
            "📢 <b>BROADCAST USAGE</b>\n"
            "• <code>/broadcast &lt;HTML message&gt;</code>\n"
            "• Or <b>reply</b> to any photo/GIF/post with <code>/broadcast</code>!"
        )

    async with db.pool.acquire() as conn:
        users = await conn.fetch("SELECT user_id FROM players WHERE is_banned = FALSE AND character_name != 'Banned User'")

    total = len(users)
    status = await message.reply(f"📢 <i>Broadcasting to <code>{total}</code> voyagers...</i>")
    sent = 0
    failed = 0

    for idx, r in enumerate(users, start=1):
        uid = r["user_id"]
        try:
            if reply_msg:
                await reply_msg.copy_to(chat_id=uid)
            else:
                await message.bot.send_message(uid, f"📢 <b>WORLD ANNOUNCEMENT</b>\n━━━━━━━━━━━━━━━━━━\n{text_payload}")
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 0.5)
            try:
                if reply_msg:
                    await reply_msg.copy_to(chat_id=uid)
                else:
                    await message.bot.send_message(uid, f"📢 <b>WORLD ANNOUNCEMENT</b>\n━━━━━━━━━━━━━━━━━━\n{text_payload}")
                sent += 1
            except Exception:
                failed += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            failed += 1
        except Exception:
            failed += 1

        if idx % 25 == 0:
            try:
                await status.edit_text(f"📢 Broadcasting... <code>{idx}/{total}</code> (✅ {sent} | ❌ {failed})")
            except Exception:
                pass
        await asyncio.sleep(0.05)

    await status.edit_text(
        f"┏━━ 📢 <b>BROADCAST COMPLETE</b> ━━┓\n"
        f"◈ <b>Delivered:</b> <code>{sent}/{total}</code>\n"
        f"◈ <b>Blocked/Failed:</b> <code>{failed}</code>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )