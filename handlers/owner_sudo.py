import asyncio
import gzip
import json
import time
from datetime import datetime, timezone
import psutil
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup, Message
import config
from database import db
from game.combat import ACTIVE_BATTLES
from game.fruits import DEVIL_FRUITS
from game.monsters import MONSTERS
from game.weapons import WEAPONS
from handlers.explore import ACTIVE_DEALERS, PENDING_ENCOUNTERS
from handlers.fight import ACTIVE_PVP, PENDING_FIGHTS
from handlers.story import STORY_BATTLES
from middlewares.registration import REGISTERED_CACHE
from utils.assets_manifest import ASSETS_MANIFEST
from utils.media_cache import cache_single_asset, sync_all_assets
from utils.ui_helpers import btn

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

async def log_admin(bot, text: str):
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

@router.message(Command("dev"))
async def cmd_dev(message: Message):
    if not is_owner(message.from_user.id):
        return  # Completely silent to non-owners!

    text = (
        "👑 <b>GOD DEVELOPER CONSOLE (/dev)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "<i>Tip: Reply to any user's message instead of typing their ID!</i>\n\n"
        "▸ <b>SPEED & DIAGNOSTICS</b>\n"
        "• <code>/ping</code> — Measure Telegram API + Supabase ms latency\n"
        "• <code>/sys</code> — Live RAM, Players, Cache & Active Battles\n"
        "• <code>/clearbattles</code> — Wipe stuck RAM battle states\n"
        "• <code>/maint &lt;on|off&gt;</code> — Toggle Maintenance Mode\n\n"
        "▸ <b>PLAYER GOD CONTROLS</b>\n"
        "• <code>/inspect &lt;id|reply&gt;</code> — Full player X-Ray\n"
        "• <code>/resetuser &lt;id|reply&gt;</code> — Wipe & reset user back to /start\n"
        "• <code>/add &lt;id|reply&gt; &lt;berries|exp|stat_points|bounty|infamy|item_id&gt; &lt;amt&gt;</code>\n"
        "• <code>/set &lt;id|reply&gt; &lt;level|fruit|weapon|region|haki&gt; &lt;value&gt;</code>\n"
        "• <code>/refund &lt;id&gt; &lt;berries|exp|item_id&gt; &lt;amt&gt; &lt;reason&gt;</code>\n\n"
        "▸ <b>WORLD, MODS & ASSETS</b>\n"
        "• <code>/sunday &lt;on|off&gt;</code>  |  <code>/spawnyonko &lt;yonko_kaido|yonko_shanks&gt;</code>\n"
        "• <code>/news &lt;headline&gt;</code> — Inject headline into /newspaper\n"
        "• <code>/gban &lt;id|reply&gt; [reason]</code>  |  <code>/ungban &lt;id&gt;</code>\n"
        "• <code>/jail &lt;id|reply&gt; &lt;1-6&gt;</code>  |  <code>/unjail &lt;id|reply&gt;</code>\n"
        "• <code>/sudo &lt;add|remove&gt; &lt;id|reply&gt;</code>\n"
        "• <code>/addasset</code> • <code>/syncassets</code> • <code>/backup</code> • <code>/broadcast</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚡ /ping", callback_data="dev:ping"), btn("📊 /sys", callback_data="dev:sys")],
        [btn("🗄️ /backup", callback_data="dev:backup"), btn("🖼️ /syncassets", callback_data="dev:sync")],
    ])
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("dev:"))
async def cb_dev_panel(callback: CallbackQuery):
    if not is_owner(callback.from_user.id):
        return
    act = callback.data.split(":")[1]
    if act == "ping":
        await cmd_ping(callback.message)
    elif act == "sys":
        await cmd_sys(callback.message)
    elif act == "backup":
        await cmd_backup(callback.message)
    elif act == "sync":
        await cmd_syncassets(callback.message)
    await callback.answer()

@router.message(Command("ping"))
async def cmd_ping(message: Message):
    if not is_sudo(message.from_user.id):
        return
    t0 = time.perf_counter()
    msg = await message.answer("⚡ <i>Measuring latency...</i>")
    tg_ms = (time.perf_counter() - t0) * 1000.0
    db_ms = await db.get_db_ping_ms()

    region_hint = (
        "\n⚠️ <i>DB Ping &gt; 80ms! Put Render & Supabase in the SAME region (e.g. Frankfurt) for ~25ms!</i>"
        if db_ms > 80 else "\n✅ <i>Fast same-region DB link!</i>"
    )
    await msg.edit_text(
        f"⚡ <b>SPEED DIAGNOSTICS</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"• 🤖 Telegram API: <code>{tg_ms:.1f} ms</code>\n"
        f"• 🗄️ Supabase DB: <code>{db_ms:.1f} ms</code>\n"
        f"• 🧠 RAM Media Hits: <code>{len(db.MEDIA_RAM_CACHE)}</code> cached"
        f"{region_hint}"
    )

@router.message(Command("sys"))
async def cmd_sys(message: Message):
    if not is_sudo(message.from_user.id):
        return
    mem = psutil.virtual_memory()
    proc = psutil.Process()
    ram_mb = proc.memory_info().rss / (1024 * 1024)

    async with db.pool.acquire() as conn:
        players = await conn.fetchval("SELECT COUNT(*) FROM players")
        banned = await conn.fetchval("SELECT COUNT(*) FROM players WHERE is_banned = TRUE")
        crews = await conn.fetchval("SELECT COUNT(*) FROM crews")

    filled = sum(1 for _, (_, u) in ASSETS_MANIFEST.items() if u.strip())
    await message.answer(
        f"👑 <b>SYSTEM STATUS</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🏴‍☠️ Players: <code>{players}</code> (Banned: <code>{banned}</code>)\n"
        f"⚓ Crews/Fleets: <code>{crews}</code>\n"
        f"⚔️ Active RAM Battles: PvE <code>{len(ACTIVE_BATTLES)}</code> | PvP <code>{len(ACTIVE_PVP)}</code> | Story <code>{len(STORY_BATTLES)}</code>\n"
        f"🖼️ Cached Media: <code>{len(db.MEDIA_RAM_CACHE)}</code> / Ready: <code>{filled}/{len(ASSETS_MANIFEST)}</code>\n"
        f"🔧 Maintenance: <b>{'ON' if db.MAINTENANCE_MODE else 'OFF'}</b>\n"
        f"💾 Bot RAM: <code>{ram_mb:.1f} MB</code> / 512 MB ({mem.percent}%)"
    )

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
        inv_cnt = await conn.fetchval("SELECT COALESCE(SUM(quantity), 0) FROM inventory WHERE user_id = $1", target_id)
    if not p:
        return await message.reply("❌ Player not found.")

    await message.answer(
        f"🔍 <b>GOD X-RAY: {p['character_name']}</b> [<code>{target_id}</code>]\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"• Race/Faction: <code>{p['race']}</code> / <code>{p['faction']}</code>\n"
        f"• Lv: <code>{p['level']}</code> | EXP: <code>{p['exp']:,}</code> | Pts: <code>{p['stat_points']}</code>\n"
        f"• Pocket: <code>{p['berries']:,} ฿</code> | Bank: <code>{p['bank_berries']:,} ฿</code>\n"
        f"• Bounty: <code>{p['bounty']:,} ฿</code> | Infamy: <code>{p['criminality']}</code>\n"
        f"• Fruit: <code>{p['fruit_id']}</code> (T{p['fruit_tier']}) | Focus: <code>{p['active_shard_focus']}</code>\n"
        f"• Weapon: <code>{p['weapon_id']}</code> (+{p['weapon_upgrade']}, Black:{p['is_black_blade']})\n"
        f"• Haki (A/O/C): <code>{p['haki_armament']}/{p['haki_observation']}/{p['haki_conqueror']}</code>\n"
        f"• Region: <code>{p['current_region']}</code> | Jail: <code>Lv.{p['jail_level']}</code> | Items: <code>{inv_cnt}</code>"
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
    await message.reply(f"♻️ Completely wiped <code>{target_id}</code>. They can run <code>/start</code> fresh!")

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
    await message.reply("🧹 Cleared all active RAM battles, dealers & pending lobbies.")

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
    await message.reply(f"🔧 Maintenance Mode: <b>{'ENABLED' if flag else 'DISABLED'}</b>.")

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
    await message.reply(f"🛡️ Sudo {action.upper()}: <code>{target_id}</code>")

@router.message(Command("news"))
async def cmd_inject_news(message: Message):
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return await message.reply("Usage: <code>/news &lt;headline&gt;</code>")
    async with db.pool.acquire() as conn:
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('breaking', $1)", parts[1])
    await message.reply("🗞️ Injected breaking headline into today's <code>/newspaper</code>!")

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
    await message.reply(f"👑 Spawned Emperor World Raid: <b>{m['name']}</b> ({raid['max_hp']:,} HP)!")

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
    await message.reply(f"🃏 Sunday Black Market override: <b>{'OPEN' if open_flag else 'CLOSED'}</b>.")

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
        return await message.reply("Usage: <code>/add &lt;user_id|reply&gt; &lt;berries|exp|stat_points|bounty|infamy|item_id&gt; &lt;amount&gt;</code>")

    if not raw_amt.lstrip("-").isdigit():
        return await message.reply("❌ Amount must be an integer.")
    amount = int(raw_amt)
    col_map = {"berries": "berries", "exp": "exp", "stat_points": "stat_points", "bounty": "bounty", "infamy": "criminality"}

    async with db.pool.acquire() as conn:
        if field in col_map:
            col = col_map[field]
            res = await conn.execute(f"UPDATE players SET {col} = GREATEST(0, {col} + $1) WHERE user_id = $2", amount, target_id)
        else:
            itype = "shard" if field.startswith("shard_") else ("weapon" if field in WEAPONS else "tool")
            await conn.execute(
                "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, $4) "
                "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = GREATEST(0, inventory.quantity + $4)",
                target_id, field, itype, amount,
            )
            res = "INVENTORY UPDATED"

    await log_admin(message.bot, f"⚡ <b>/add</b> → <code>{target_id}</code> | <code>+{amount:,} {field}</code>")
    await message.reply(f"⚡ Granted <code>{amount:+,} {field}</code> to <code>{target_id}</code> ({res}).")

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

    await message.reply(f"🛠️ Set <code>{field} = {val}</code> for <code>{target_id}</code>.")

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
        await message.bot.send_message(target_id, f"🚫 <b>GLOBAL BAN</b>\nReason: <i>{reason}</i>")
    except Exception:
        pass
    await log_admin(message.bot, f"🔨 <b>GBAN</b>: <code>{target_id}</code> | {reason}")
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
        await message.bot.send_message(target_id, f"🎁 <b>REFUND RECEIVED</b>\n▸ <code>+{amount:,} {what}</code>\n▸ Reason: <i>{reason}</i>")
    except Exception:
        pass
    await log_admin(message.bot, f"💸 <b>REFUND</b> → <code>{target_id}</code> | <code>+{amount:,} {what}</code> | {reason}")
    await message.reply(f"✅ Refunded <code>{amount:,} {what}</code> to <code>{target_id}</code>.")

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
    await message.reply(f"⛓️ Imprisoned <code>{target_id}</code> in Impel Down Level {lv}.")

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
    await message.reply(f"✅ Asset <code>{key}</code> cached!\n<code>{file_id}</code>")

@router.message(Command("syncassets"))
async def cmd_syncassets(message: Message):
    if not is_owner(message.from_user.id):
        return
    msg = await message.reply("⏳ Syncing Catbox links from <code>assets_manifest.py</code>...")
    synced, empty, failed = await sync_all_assets(message.bot)
    await msg.edit_text(f"🖼️ <b>Asset Sync Complete</b>\n▸ Cached: <code>{synced}</code> | Empty: <code>{empty}</code> | Failed: <code>{failed}</code>")

@router.message(Command("backup"))
async def cmd_backup(message: Message):
    if not is_owner(message.from_user.id):
        return
    status_msg = await message.reply("⏳ Exporting Supabase Postgres snapshot...")
    tables = ["players", "inventory", "player_pets", "player_quests", "crews", "media_assets", "world_state", "world_news"]
    dump = {"exported_at_utc": datetime.now(timezone.utc).isoformat(), "tables": {}}
    async with db.pool.acquire() as conn:
        for tbl in tables:
            rows = await conn.fetch(f"SELECT * FROM {tbl}")
            dump["tables"][tbl] = [dict(r) for r in rows]

    gz_bytes = gzip.compress(json.dumps(dump, default=str, ensure_ascii=False).encode("utf-8"))
    fname = f"op_rpg_backup_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.json.gz"
    doc = BufferedInputFile(gz_bytes, filename=fname)

    sent = False
    if config.LOG_CHANNEL_ID:
        try:
            await message.bot.send_document(config.LOG_CHANNEL_ID, document=doc, caption=f"🗄️ Supabase Backup ({len(gz_bytes)/1024:.1f} KB)")
            sent = True
        except Exception:
            pass
    if not sent:
        await message.bot.send_document(message.from_user.id, document=doc, caption=f"🗄️ Supabase Backup ({len(gz_bytes)/1024:.1f} KB)")
    await status_msg.edit_text(f"✅ Backup complete ({len(gz_bytes)/1024:.1f} KB).")

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message):
    if not is_owner(message.from_user.id):
        return
    text = message.text.split(maxsplit=1)
    if len(text) < 2:
        return await message.reply("Usage: <code>/broadcast &lt;HTML message&gt;</code>")
    async with db.pool.acquire() as conn:
        users = await conn.fetch("SELECT user_id FROM players WHERE is_banned = FALSE")
    sent = 0
    for r in users:
        try:
            await message.bot.send_message(r["user_id"], f"📢 <b>WORLD ANNOUNCEMENT</b>\n━━━━━━━━━━━━━━━━━━\n{text[1]}")
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            pass
    await message.reply(f"📢 Delivered to <code>{sent}/{len(users)}</code> players.")