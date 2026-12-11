import html
import random
from datetime import datetime, timezone
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.characters import REGION_NAMES
from game.monsters import MONSTERS
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "🧭 <b>ONE PIECE RPG — MANUAL</b>\n"
        "<blockquote><i>You are the legend. Grind hard, master Fruits &amp; Haki, and seize the Grand Line.</i></blockquote>\n\n"
        "▸ <b>VOYAGE (DM)</b>\n"
        "• <code>/explore</code> • <code>/open</code> / <code>/close</code> • <code>/gate</code> • <code>/travel</code> • <code>/story</code> • <code>/quests</code>\n\n"
        "▸ <b>POWER &amp; ECONOMY (DM)</b>\n"
        "• <code>/train</code> • <code>/fruit</code> • <code>/purgefruit</code> • <code>/haki</code>\n"
        "• <code>/myweapon</code> • <code>/shop</code> • <code>/buy</code> • <code>/sundayshop</code> • <code>/bank</code>\n\n"
        "▸ <b>WORLD, HUNT &amp; SOCIAL (Groups + DM)</b>\n"
        "• <code>/profile</code> • <code>/poster</code> • <code>/inventory</code> • <code>/info</code>\n"
        "• <code>/fight</code> • <code>/targets</code> • <code>/hire</code> • <code>/seats</code>\n"
        "• <code>/crew</code> • <code>/heist</code> • <code>/salary</code> • <code>/impeldown</code> • <code>/rescue</code>\n"
        "• <code>/top</code> • <code>/bounty</code> • <code>/newspaper</code> • <code>/give</code> • <code>/referral</code>"
    )

@router.message(Command("seats"))
async def cmd_seats(message: Message):
    """Displays the 4 Living Emperors of the Sea (NPC or Usurper Players!)."""
    async with db.pool.acquire() as conn:
        seats = await conn.fetch(
            "SELECT s.title, s.npc_boss_id, s.holder_user_id, p.character_name, p.bounty "
            "FROM world_seats s LEFT JOIN players p ON s.holder_user_id = p.user_id ORDER BY s.seat_key"
        )
    lines = []
    for s in seats:
        if s["holder_user_id"] and s["character_name"]:
            holder = f"🏴‍☠️ <b>{html.escape(s['character_name'])}</b> (฿ {s['bounty']:,})"
        else:
            holder = f"👹 {MONSTERS[s['npc_boss_id']]['name']} <i>(Find in New World Storm Reefs!)</i>"
        lines.append(f"👑 <b>{s['title']}:</b>\n   ▸ {holder}")
    await message.answer(
        "👑 <b>FOUR EMPERORS OF THE SEA</b>\n"
        "<blockquote><i>Defeat a reigning Emperor in the New World or Ranked /fight to claim their throne!</i></blockquote>\n\n" + "\n".join(lines)
    )

@router.message(Command("targets"))
async def cmd_targets(message: Message):
    """Daily Hit Board for Marines & Bounty Hunters + Private /hire Contracts!"""
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT faction FROM players WHERE user_id = $1", uid)
        if not p or p["faction"] not in ("marine", "bounty_hunter"):
            return await message.reply("🎯 Only <b>Marines</b> and <b>Bounty Hunters</b> receive Hit Targets!")

        if p["faction"] == "marine":
            wanted = await conn.fetch(
                "SELECT user_id, character_name, current_region, bounty FROM players "
                "WHERE is_banned = FALSE AND faction IN ('pirate', 'revolutionary') AND bounty >= 10000 "
                "ORDER BY bounty DESC LIMIT 6"
            )
            title = "⚓ <b>NAVY DAILY WANTED TARGETS</b>"
            sub = "<i>Capture these pirates in Ranked /fight to lock them in Impel Down &amp; earn Merit!</i>"
        else:
            wanted = await conn.fetch(
                "SELECT user_id, character_name, current_region, bounty FROM players "
                "WHERE is_banned = FALSE AND user_id != $1 AND bounty >= 10000 "
                "ORDER BY bounty DESC LIMIT 6", uid,
            )
            title = "🎯 <b>CROSS GUILD BOUNTY TARGETS</b>"
            sub = "<i>Hunt Pirates &amp; Marines in Ranked /fight to claim Bounties &amp; Contracts!</i>"

        contracts = await conn.fetch(
            "SELECT c.target_id, c.reward_berries, p.character_name, p.current_region "
            "FROM hit_contracts c JOIN players p ON c.target_id = p.user_id "
            "WHERE c.status = 'open' ORDER BY c.reward_berries DESC LIMIT 5"
        )

    w_lines = "\n".join(
        f"• <b>{html.escape(w['character_name'])}</b> [<code>{w['user_id']}</code>] — <code>{w['bounty']:,} ฿</code> ({REGION_NAMES.get(w['current_region'], 'Sea')})"
        for w in wanted
    ) or "• No high-bounty targets right now."

    c_lines = "\n".join(
        f"• 💀 <b>{html.escape(c['character_name'])}</b> [<code>{c['target_id']}</code>] — Reward: <code>{c['reward_berries']:,} ฿</code>"
        for c in contracts
    ) or "• No open player /hire contracts."

    await message.answer(
        f"{title}\n<blockquote>{sub}</blockquote>\n\n{w_lines}\n\n"
        f"📜 <b>ACTIVE /hire CONTRACTS</b>\n{c_lines}"
    )

@router.message(Command("hire"))
async def cmd_hire_hunter(message: Message):
    """Any player can place a Cross Guild Hit Contract: /hire <id|@user|reply> <berries>"""
    hirer_id = message.from_user.id
    parts = message.text.split()
    target_id = None
    raw_amt = None

    if message.reply_to_message and message.reply_to_message.from_user and len(parts) == 2:
        target_id, raw_amt = message.reply_to_message.from_user.id, parts[1]
    elif len(parts) == 3:
        tok, raw_amt = parts[1], parts[2]
        if tok.isdigit(): target_id = int(tok)
        elif tok.startswith("@"):
            async with db.pool.acquire() as conn:
                target_id = await conn.fetchval("SELECT user_id FROM players WHERE LOWER(username) = LOWER($1)", tok[1:])
    else:
        return await message.reply("Usage: <code>/hire &lt;user_id|@user|reply&gt; &lt;berries (min 25,000)&gt;</code>")

    if not target_id or target_id == hirer_id or not raw_amt or not raw_amt.isdigit():
        return await message.reply("❌ Provide a valid target and integer Berry reward.")
    reward = int(raw_amt)
    if reward < 25_000:
        return await message.reply("💰 Minimum Cross Guild Contract reward is <code>25,000 ฿</code>!")

    total_cost = int(reward * 1.05)  # 5% Cross Guild posting fee
    async with db.pool.acquire() as conn:
        t_row = await conn.fetchrow("SELECT character_name FROM players WHERE user_id = $1 AND is_banned = FALSE", target_id)
        if not t_row:
            return await message.reply("❌ Target player not registered.")
        res = await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1", total_cost, hirer_id)
        if res == "UPDATE 0":
            return await message.reply(f"💰 Need <code>{total_cost:,} ฿</code> (includes 5% Cross Guild fee).")
        await conn.execute("INSERT INTO hit_contracts (hirer_id, target_id, reward_berries) VALUES ($1, $2, $3)", hirer_id, target_id, reward)
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('contract', $1)", f"CROSS GUILD CONTRACT: A ฿{reward:,} hit was placed on {t_row['character_name']}!")

    await message.reply(f"🎯 <b>CONTRACT POSTED!</b>\n▸ Target: <b>{html.escape(t_row['character_name'])}</b>\n▸ Payout: <code>{reward:,} ฿</code> (Visible to Hunters in <code>/targets</code>)")

@router.message(Command("bank"))
async def cmd_bank(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Access your Vault in Private Chat.")
    uid, parts = message.from_user.id, message.text.split()
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT berries, bank_berries FROM players WHERE user_id = $1", uid))
        if len(parts) == 3 and parts[1].lower() in ("deposit", "dep", "withdraw", "wd"):
            act, raw = parts[1].lower(), parts[2].lower()
            if act in ("deposit", "dep"):
                amt = p["berries"] if raw == "all" else (int(raw) if raw.isdigit() else 0)
                if amt <= 0 or amt > p["berries"]: return await message.reply("❌ Invalid amount.")
                await conn.execute("UPDATE players SET berries = berries - $1, bank_berries = bank_berries + $1 WHERE user_id = $2", amt, uid)
                return await message.answer(f"🏦 Deposited <code>{amt:,} ฿</code> safely into Vault!")
            amt = p["bank_berries"] if raw == "all" else (int(raw) if raw.isdigit() else 0)
            if amt <= 0 or amt > p["bank_berries"]: return await message.reply("❌ Invalid amount.")
            await conn.execute("UPDATE players SET bank_berries = bank_berries - $1, berries = berries + $1 WHERE user_id = $2", amt, uid)
            return await message.answer(f"💰 Withdrew <code>{amt:,} ฿</code> to pocket!")

    await message.answer(
        f"🏦 <b>GRAND LINE VAULT</b>\n"
        f"• 💰 Pocket: <code>{p['berries']:,} ฿</code>  |  🔒 Vault: <code>{p['bank_berries']:,} ฿</code>\n"
        f"<blockquote><i>/bank deposit &lt;amt|all&gt; • /bank withdraw &lt;amt|all&gt;</i></blockquote>"
    )

async def fetch_leaderboard(mode: str) -> str:
    async with db.pool.acquire() as conn:
        if mode == "level":
            rows = await conn.fetch("SELECT character_name, level, kills_total FROM players WHERE is_banned = FALSE ORDER BY level DESC, exp DESC LIMIT 10")
            lines = "\n".join(f"{i+1}. <b>{html.escape(r['character_name'])}</b> — Lv.<code>{r['level']}</code> ({r['kills_total']:,} kills)" for i, r in enumerate(rows))
            return f"⚡ <b>TOP VOYAGERS BY LEVEL</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n{lines or 'None'}"
        if mode == "crew":
            rows = await conn.fetch("SELECT name, faction, level, renown FROM crews ORDER BY level DESC, renown DESC LIMIT 10")
            lines = "\n".join(f"{i+1}. <b>{html.escape(r['name'])}</b> — Tier <code>{r['level']}</code> (Renown: <code>{r['renown']:,}</code>)" for i, r in enumerate(rows))
            return f"🏴‍☠️ <b>TOP ORGANIZATIONS</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n{lines or 'None'}"
        rows = await conn.fetch("SELECT character_name, bounty FROM players WHERE is_banned = FALSE ORDER BY bounty DESC LIMIT 10")
        lines = "\n".join(f"{i+1}. <b>{html.escape(r['character_name'])}</b> — <code>{r['bounty']:,} ฿</code>" for i, r in enumerate(rows))
        return f"📜 <b>MOST WANTED BOUNTIES</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n{lines or 'None'}"

def top_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[btn("📜 Bounties", callback_data="top:bounty"), btn("⚡ Levels", callback_data="top:level"), btn("🏴‍☠️ Crews", callback_data="top:crew")]])

@router.message(Command("top", "bounty"))
async def cmd_top(message: Message):
    await message.answer(await fetch_leaderboard("bounty"), reply_markup=top_kb())

@router.callback_query(F.data.startswith("top:"))
async def cb_top_tab(callback: CallbackQuery):
    await smart_edit(callback, await fetch_leaderboard(callback.data.split(":")[1]), reply_markup=top_kb())
    await callback.answer()

@router.message(Command("impeldown"))
async def cmd_impeldown(message: Message):
    if message.chat.type != "private":
        return await message.reply("⛓️ Manage Impel Down escape in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["jail_level"] <= 0:
            return await message.answer("🕊️ You are free!")
        if p["jail_until"] and datetime.now(timezone.utc) >= p["jail_until"]:
            await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", uid)
            return await message.answer("🔓 <b>Sentence complete!</b> You walked free.")
    bail = p["jail_level"] * 25_000
    text = f"⛓️ <b>IMPEL DOWN LV.{p['jail_level']}</b>\n💰 Pocket: <code>{p['berries']:,} ฿</code>\n<blockquote><i>Bribe guards or overpower the Minotaurus (45%)!</i></blockquote>"
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🥊 Jailbreak (45%)", callback_data="jail:break", style="danger")], [btn(f"💰 Bribe ({bail:,} ฿)", callback_data="jail:bribe")]])
    await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key="loc_impel_down")

@router.callback_query(F.data == "jail:bribe")
async def cb_jail_bribe(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT jail_level FROM players WHERE user_id = $1", uid)
        if not p or p["jail_level"] <= 0: return await callback.answer("Already free!", show_alert=True)
        bail = p["jail_level"] * 25_000
        res = await conn.execute("UPDATE players SET berries = berries - $1, jail_level = 0, jail_until = NULL WHERE user_id = $2 AND berries >= $1", bail, uid)
        if res == "UPDATE 0": return await callback.answer(f"Need {bail:,} ฿!", show_alert=True)
    await smart_edit(callback, f"🔓 <b>ESCAPED!</b> Paid <code>{bail:,} ฿</code> bribe.")
    await callback.answer("🔓 Free!")

@router.callback_query(F.data == "jail:break")
async def cb_jail_break(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT jail_level, character_name FROM players WHERE user_id = $1", uid)
        if not p or p["jail_level"] <= 0: return await callback.answer("Free!", show_alert=True)
        if random.random() < 0.45:
            await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", uid)
            await conn.execute("INSERT INTO world_news (category, headline) VALUES ('jail', $1)", f"JAILBREAK: {p['character_name']} escaped Impel Down Lv.{p['jail_level']}!")
            await smart_edit(callback, "💥 <b>JAILBREAK SUCCESS!</b>")
            return await callback.answer("🔓 Escaped!")
        await conn.execute("UPDATE players SET jail_until = jail_until + INTERVAL '15 minutes' WHERE user_id = $1", uid)
    await callback.answer("🚨 Caught! +15m added.", show_alert=True)

@router.message(Command("rescue"))
async def cmd_rescue(message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        return await message.reply("🚨 Reply to an imprisoned Crewmate with <code>/rescue</code>!")
    rid, tid = message.from_user.id, message.reply_to_message.from_user.id
    async with db.pool.acquire() as conn:
        r_row = await conn.fetchrow("SELECT crew_id, character_name, berries FROM players WHERE user_id = $1", rid)
        t_row = await conn.fetchrow("SELECT crew_id, character_name, jail_level FROM players WHERE user_id = $1", tid)
        if not t_row or t_row["jail_level"] <= 0: return await message.reply("🕊️ Target isn't imprisoned.")
        if not r_row["crew_id"] or r_row["crew_id"] != t_row["crew_id"]: return await message.reply("❌ Must be in the same Crew/Fleet!")
        if r_row["berries"] < 20_000: return await message.reply("💰 Rescue raid costs <code>20,000 ฿</code>!")
        await conn.execute("UPDATE players SET berries = berries - 20000 WHERE user_id = $1", rid)
        await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", tid)
    await message.reply(f"🔓💥 <b>RESCUED!</b> {html.escape(r_row['character_name'])} broke {html.escape(t_row['character_name'])} out of Impel Down!")