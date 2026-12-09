import asyncio
import gzip
import json
from datetime import datetime, timezone
import psutil
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, Message
import config
from database import db
from utils.assets_manifest import ASSETS_MANIFEST
from utils.media_cache import cache_single_asset, sync_all_assets

router = Router()

def is_owner(uid: int) -> bool:
    return uid == config.OWNER_ID

def is_sudo(uid: int) -> bool:
    return uid in config.SUDO_IDS

async def log_admin(bot, text: str):
    if config.LOG_CHANNEL_ID:
        try:
            await bot.send_message(config.LOG_CHANNEL_ID, text)
        except Exception:
            pass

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
        cached = await conn.fetchval("SELECT COUNT(*) FROM media_assets WHERE telegram_file_id IS NOT NULL")

    filled_manifest = sum(1 for _, (_, u) in ASSETS_MANIFEST.items() if u.strip())
    await message.answer(
        f"👑 <b>SYSTEM STATUS</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🏴‍☠️ Players: <code>{players}</code> (Banned: <code>{banned}</code>)\n"
        f"⚓ Crews/Fleets: <code>{crews}</code>\n"
        f"🖼️ Cached Media: <code>{cached}</code> / Manifest Ready: <code>{filled_manifest}/{len(ASSETS_MANIFEST)}</code>\n"
        f"💾 Bot RAM: <code>{ram_mb:.1f} MB</code> / 512 MB ({mem.percent}%)"
    )

@router.message(Command("gban"))
async def cmd_gban(message: Message):
    """Usage: /gban <user_id> [reason]"""
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split(maxsplit=2)
    if len(parts) < 2 or not parts[1].isdigit():
        return await message.reply("Usage: <code>/gban &lt;user_id&gt; [reason]</code>")

    target_id = int(parts[1])
    if target_id == config.OWNER_ID:
        return await message.reply("❌ Cannot gban the Owner.")
    reason = parts[2] if len(parts) > 2 else "Violating game rules."

    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO players (user_id, character_name, race, faction, is_banned, ban_reason)
            VALUES ($1, 'Banned User', 'human', 'pirate', TRUE, $2)
            ON CONFLICT (user_id) DO UPDATE SET is_banned = TRUE, ban_reason = $2
            """,
            target_id, reason,
        )
    db.BANNED_USERS.add(target_id)

    try:
        await message.bot.send_message(target_id, f"🚫 <b>GLOBAL BAN</b>\nReason: <i>{reason}</i>")
    except Exception:
        pass

    await log_admin(message.bot, f"🔨 <b>GBAN</b>: <code>{target_id}</code> by <code>{message.from_user.id}</code>\nReason: {reason}")
    await message.reply(f"🔨 Globally banned <code>{target_id}</code>.\nReason: <i>{reason}</i>")

@router.message(Command("ungban"))
async def cmd_ungban(message: Message):
    """Usage: /ungban <user_id>"""
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.reply("Usage: <code>/ungban &lt;user_id&gt;</code>")

    target_id = int(parts[1])
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET is_banned = FALSE, ban_reason = NULL WHERE user_id = $1", target_id)
    db.BANNED_USERS.discard(target_id)

    await log_admin(message.bot, f"🕊️ <b>UNGBAN</b>: <code>{target_id}</code> by <code>{message.from_user.id}</code>")
    await message.reply(f"🕊️ Unbanned <code>{target_id}</code>.")

@router.message(Command("give"))
async def cmd_give(message: Message):
    """Usage: /give <user_id> <berries|exp|stat_points|bounty> <amount>"""
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 4 or not parts[1].isdigit():
        return await message.reply("Usage: <code>/give &lt;user_id&gt; &lt;berries|exp|stat_points|bounty&gt; &lt;amount&gt;</code>")

    target_id = int(parts[1])
    field = parts[2].lower()
    amount = int(parts[3])
    allowed = {"berries", "exp", "stat_points", "bounty"}
    if field not in allowed:
        return await message.reply("Field must be: berries, exp, stat_points, or bounty.")

    async with db.pool.acquire() as conn:
        res = await conn.execute(f"UPDATE players SET {field} = {field} + $1 WHERE user_id = $2", amount, target_id)
    await message.reply(f"⚡ Added <code>{amount:,} {field}</code> to <code>{target_id}</code> ({res}).")

@router.message(Command("refund"))
async def cmd_refund(message: Message):
    """Usage: /refund <user_id> <berries|exp|item_id> <amount> <reason>"""
    if not is_owner(message.from_user.id):
        return
    parts = message.text.split(maxsplit=4)
    if len(parts) < 5 or not parts[1].isdigit():
        return await message.reply("Usage: <code>/refund &lt;user_id&gt; &lt;berries|exp|item_id&gt; &lt;amount&gt; &lt;reason&gt;</code>")

    target_id = int(parts[1])
    what = parts[2].lower()
    amount = int(parts[3])
    reason = parts[4]

    async with db.pool.acquire() as conn:
        if what in ("berries", "exp"):
            await conn.execute(f"UPDATE players SET {what} = {what} + $1 WHERE user_id = $2", amount, target_id)
        else:
            await conn.execute(
                """
                INSERT INTO inventory (user_id, item_id, item_type, quantity)
                VALUES ($1, $2, 'refund', $3)
                ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $3
                """,
                target_id, what, amount,
            )

    try:
        await message.bot.send_message(
            target_id,
            f"🎁 <b>REFUND RECEIVED</b>\n▸ Credited: <code>+{amount:,} {what}</code>\n▸ Reason: <i>{reason}</i>",
        )
    except Exception:
        pass

    await log_admin(message.bot, f"💸 <b>REFUND</b> → <code>{target_id}</code> | <code>+{amount:,} {what}</code> | {reason}")
    await message.reply(f"✅ Refunded <code>{amount:,} {what}</code> to <code>{target_id}</code>.")

@router.message(Command("jail"))
async def cmd_jail(message: Message):
    """Usage: /jail <user_id> <1-6>"""
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return await message.reply("Usage: <code>/jail &lt;user_id&gt; &lt;1-6&gt;</code>")
    target_id, lv = int(parts[1]), max(1, min(6, int(parts[2])))
    async with db.pool.acquire() as conn:
        await conn.execute(
            "UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '1 hour') WHERE user_id = $2",
            lv, target_id,
        )
    await message.reply(f"⛓️ Sent <code>{target_id}</code> to Impel Down Level {lv}.")

@router.message(Command("unjail"))
async def cmd_unjail(message: Message):
    """Usage: /unjail <user_id>"""
    if not is_sudo(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.reply("Usage: <code>/unjail &lt;user_id&gt;</code>")
    target_id = int(parts[1])
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", target_id)
    await message.reply(f"🔓 Freed <code>{target_id}</code> from Impel Down.")

@router.message(Command("addasset"))
async def cmd_addasset(message: Message):
    """Usage: /addasset <key> <photo|animation> <catbox_url>"""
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
    await msg.edit_text(
        f"🖼️ <b>Asset Sync Complete</b>\n"
        f"▸ Newly Cached: <code>{synced}</code>\n"
        f"▸ Empty Slots Left: <code>{empty}</code>\n"
        f"▸ Failed: <code>{failed}</code>"
    )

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

    target = config.LOG_CHANNEL_ID or message.chat.id
    await message.bot.send_document(
        target,
        document=doc,
        caption=f"🗄️ <b>Supabase Backup</b>\n👥 Players: <code>{len(dump['tables']['players'])}</code> • 📦 <code>{len(gz_bytes)/1024:.1f} KB</code>",
    )
    await status_msg.edit_text(f"✅ Backup uploaded ({len(gz_bytes)/1024:.1f} KB).")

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
            await asyncio.sleep(0.05)  # Safe global rate limit
        except Exception:
            pass
    await message.reply(f"📢 Broadcast delivered to <code>{sent}/{len(users)}</code> players.")