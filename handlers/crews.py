import html
import random
import time
from datetime import datetime, timedelta, timezone
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from utils.ui_helpers import btn, smart_edit

router = Router()

CREW_CREATE_LV = 30
CREW_CREATE_COST = 250_000
ACTIVE_HEISTS: dict[int, dict] = {}
HEIST_COOLDOWNS: dict[int, float] = {}

ORG_META = {
    "pirate": ("🏴‍☠️", "Pirate Crew", "Captain", "First Mate", "Convoy Heist"),
    "marine": ("⚓", "Marine Fleet", "Fleet Commander", "Vice Commander", "Fleet Crackdown"),
    "revolutionary": ("🐉", "Revolutionary Cell", "Chief Commander", "Deputy", "Gov Sabotage"),
    "bounty_hunter": ("🎯", "Cross Guild Syndicate", "Director", "Enforcer", "Syndicate Raid"),
}

def crew_max_members(lv: int) -> int:
    return min(35, 8 + (lv - 1) * 2)

def tier_requirements(cur_lv: int) -> tuple[int, int, int]:
    """Returns (req_renown, req_treasury, req_members) to promote to cur_lv + 1."""
    return cur_lv * 2500, cur_lv * 150_000, min(12, 1 + (cur_lv // 2))

async def build_crew_hub(uid: int) -> tuple[str, InlineKeyboardMarkup | None]:
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if not p["crew_id"]:
            icon, org_name, _, _, _ = ORG_META.get(p["faction"], ORG_META["pirate"])
            extra = "\n<blockquote>⚓ <i>Marines unlock 12h /salary ONLY after joining a Fleet!</i></blockquote>" if p["faction"] == "marine" else ""
            return (
                f"{icon} <b>NO {org_name.upper()} AFFILIATION</b>\n"
                f"• Join existing: <code>/joincrew &lt;Name&gt;</code>\n"
                f"• Found new (Lv.{CREW_CREATE_LV}+ &amp; <code>{CREW_CREATE_COST:,} ฿</code>): <code>/createcrew &lt;Name&gt;</code>"
                f"{extra}",
                None,
            )

        c = dict(await conn.fetchrow("SELECT * FROM crews WHERE crew_id = $1", p["crew_id"]))
        members = await conn.fetch(
            "SELECT user_id, character_name, crew_role, crew_contribution FROM players "
            "WHERE crew_id = $1 ORDER BY crew_contribution DESC",
            c["crew_id"],
        )

    icon, org_name, cap_title, mate_title, heist_name = ORG_META.get(c["faction"], ORG_META["pirate"])
    cap_name = next((m["character_name"] for m in members if m["user_id"] == c["captain_id"]), "Unknown")
    mate_name = next((m["character_name"] for m in members if m["crew_role"] == "first_mate"), "Vacant")
    req_r, req_t, req_m = tier_requirements(c["level"])
    cnt = len(members)
    max_m = crew_max_members(c["level"])

    note = html.escape(c["manifesto"]) if c.get("manifesto") else "Set a crew manifesto with /setnote &lt;text&gt;."
    r_ok = "✅" if c["renown"] >= req_r else "❌"
    t_ok = "✅" if c["treasury"] >= req_t else "❌"
    m_ok = "✅" if cnt >= req_m else "❌"

    text = (
        f"{icon} <b>{html.escape(c['name'].upper())}</b> [{org_name}]\n"
        f"<blockquote><i>{note}</i></blockquote>\n"
        f"▸ {cap_title}: <b>{html.escape(cap_name)}</b> • {mate_title}: <b>{html.escape(mate_name)}</b>\n"
        f"▸ Tier: <code>{c['level']}/20</code> • Members: <code>{cnt}/{max_m}</code> • Ship: <code>Lv.{c['ship_level']}</code>\n"
        f"▸ Renown: <code>{c['renown']:,}</code> • Treasury: <code>{c['treasury']:,} ฿</code>\n\n"
        f"<b>Requirements to Promote Tier ({c['level']+1}):</b>\n"
        f"• Renown: <code>{c['renown']:,}/{req_r:,}</code> {r_ok}\n"
        f"• Treasury: <code>{c['treasury']:,}/{req_t:,} ฿</code> {t_ok}\n"
        f"• Members: <code>{cnt}/{req_m}</code> {m_ok}"
    )

    cid = c["crew_id"]
    rows = [
        [btn(f"⚔️ {heist_name} (T3+)", callback_data=f"crew:heist:{cid}", style="danger"), btn("🚢 Shipyard (T5+)", callback_data=f"crew:ship:{cid}")],
        [btn("👥 Roster & Contrib", callback_data=f"crew:roster:{cid}"), btn("⬆️ Promote Tier", callback_data=f"crew:promote:{cid}", style="success")],
    ]
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("crew"))
async def cmd_crew(message: Message):
    text, kb = await build_crew_hub(message.from_user.id)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("crew:hub:"))
async def cb_crew_hub(callback: CallbackQuery):
    text, kb = await build_crew_hub(callback.from_user.id)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("crew:roster:"))
async def cb_crew_roster(callback: CallbackQuery):
    cid = int(callback.data.split(":")[2])
    async with db.pool.acquire() as conn:
        members = await conn.fetch(
            "SELECT character_name, level, crew_role, crew_contribution FROM players "
            "WHERE crew_id = $1 ORDER BY crew_contribution DESC LIMIT 15",
            cid,
        )
    lines = "\n".join(
        f"{i+1}. <b>{html.escape(m['character_name'])}</b> (Lv.{m['level']}) — <code>{m['crew_contribution']:,}</code> pts 〖{m['crew_role'].replace('_',' ').title()}〗"
        for i, m in enumerate(members)
    ) or "• No members."
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🔙 Crew Hub", callback_data=f"crew:hub:{cid}")]])
    await smart_edit(callback, f"👥 <b>MEMBER CONTRIBUTION LEDGER</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n{lines}", reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("crew:promote:"))
async def cb_crew_promote(callback: CallbackQuery):
    cid = int(callback.data.split(":")[2])
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT * FROM crews WHERE crew_id = $1", cid)
        p = await conn.fetchrow("SELECT crew_role FROM players WHERE user_id = $1", uid)
        if not c or (c["captain_id"] != uid and p["crew_role"] != "first_mate"):
            return await callback.answer("🔒 Only Captain or First Mate can promote Tier!", show_alert=True)
        if c["level"] >= 20:
            return await callback.answer("👑 Already MAX Tier 20!", show_alert=True)
        cnt = await conn.fetchval("SELECT COUNT(*) FROM players WHERE crew_id = $1", cid)
        req_r, req_t, req_m = tier_requirements(c["level"])
        if c["renown"] < req_r or c["treasury"] < req_t or cnt < req_m:
            return await callback.answer("❌ Tier requirements not met yet!", show_alert=True)
        await conn.execute(
            "UPDATE crews SET level = level + 1, renown = renown - $1, treasury = treasury - $2 WHERE crew_id = $3",
            req_r, req_t, cid,
        )
    text, kb = await build_crew_hub(uid)
    await smart_edit(callback, f"🎉 <b>TIER PROMOTED!</b>\n\n{text}", reply_markup=kb)
    await callback.answer("⬆️ Tier Up!")

@router.callback_query(F.data.startswith("crew:ship:"))
async def cb_crew_ship(callback: CallbackQuery):
    cid = int(callback.data.split(":")[2])
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT level, ship_level, treasury, captain_id FROM crews WHERE crew_id = $1", cid)
    if not c or c["level"] < 5:
        return await callback.answer("🔒 Shipyard unlocks at Organization Tier 5!", show_alert=True)
    cost = c["ship_level"] * 300_000
    text = (
        f"🚢 <b>CREW SHIPYARD</b>\n"
        f"▸ Current Flagship: <code>Lv.{c['ship_level']}/10</code> (+{c['ship_level']*3}% Hunt Berries)\n"
        f"▸ Upgrade Cost: <code>{cost:,} ฿</code> (Treasury: <code>{c['treasury']:,} ฿</code>)"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🔨 Upgrade Flagship", callback_data=f"crew:ship_up:{cid}", style="success")],
        [btn("🔙 Crew Hub", callback_data=f"crew:hub:{cid}")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("crew:ship_up:"))
async def cb_crew_ship_up(callback: CallbackQuery):
    cid = int(callback.data.split(":")[2])
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT captain_id, ship_level, treasury FROM crews WHERE crew_id = $1", cid)
        if not c or c["captain_id"] != uid:
            return await callback.answer("🔒 Captain only!", show_alert=True)
        if c["ship_level"] >= 10:
            return await callback.answer("MAX Flagship Lv.10!", show_alert=True)
        cost = c["ship_level"] * 300_000
        if c["treasury"] < cost:
            return await callback.answer(f"Need {cost:,} ฿ in Treasury!", show_alert=True)
        await conn.execute("UPDATE crews SET treasury = treasury - $1, ship_level = ship_level + 1 WHERE crew_id = $2", cost, cid)
    await callback.answer("🚢 Flagship Upgraded!", show_alert=True)
    callback.data = f"crew:ship:{cid}"
    await cb_crew_ship(callback)

# ==========================
# CREW-ONLY CO-OP /heist
# ==========================
@router.message(Command("heist"))
async def cmd_heist(message: Message):
    await start_heist_lobby(message.from_user.id, message)

@router.callback_query(F.data.startswith("crew:heist:"))
async def cb_crew_heist(callback: CallbackQuery):
    await callback.answer()
    await start_heist_lobby(callback.from_user.id, callback.message)

async def start_heist_lobby(uid: int, msg_obj: Message):
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT crew_id, crew_role, character_name FROM players WHERE user_id = $1", uid)
        if not p or not p["crew_id"]:
            return await msg_obj.answer("❌ <b>/heist</b> is exclusive to Organizations! Join or found one with <code>/crew</code>.")
        c = await conn.fetchrow("SELECT * FROM crews WHERE crew_id = $1", p["crew_id"])

    if c["level"] < 3:
        return await msg_obj.answer(f"🔒 Organization must reach <b>Tier 3</b> to launch a /heist! (Current: Tier {c['level']})")

    cid = c["crew_id"]
    now = time.time()
    rem = HEIST_COOLDOWNS.get(cid, 0) - now
    if rem > 0:
        return await msg_obj.answer(f"⏳ Crew recovering from last operation! Wait <code>{int(rem//60)}m {int(rem%60)}s</code>.")

    if cid in ACTIVE_HEISTS:
        return await msg_obj.answer("⚔️ Your Crew already has an open Heist lobby!")

    _, _, _, _, heist_name = ORG_META.get(c["faction"], ORG_META["pirate"])
    ACTIVE_HEISTS[cid] = {"cid": cid, "leader": uid, "faction": c["faction"], "name": c["name"], "joined": {uid: p["character_name"]}}
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚔️ Join Operation", callback_data=f"heist:join:{cid}", style="primary")],
        [btn("🚀 Execute Raid!", callback_data=f"heist:go:{cid}", style="danger")],
    ])
    target_chat = c["crew_chat_id"] or msg_obj.chat.id
    await msg_obj.bot.send_message(
        target_chat,
        f"🚨 <b>{heist_name.upper()} LOBBY — {html.escape(c['name'])}</b>\n"
        f"<blockquote><i>At least 2 members (or Tier 3+ Squad) must rally together!</i></blockquote>\n"
        f"▸ <b>Squad (1):</b> {html.escape(p['character_name'])}",
        reply_markup=kb,
    )

@router.callback_query(F.data.startswith("heist:join:"))
async def cb_heist_join(callback: CallbackQuery):
    cid = int(callback.data.split(":")[2])
    h = ACTIVE_HEISTS.get(cid)
    if not h: return await callback.answer("Lobby expired.", show_alert=True)
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT crew_id, character_name FROM players WHERE user_id = $1", uid)
    if not p or p["crew_id"] != cid:
        return await callback.answer("❌ Only members of this Crew/Fleet can join!", show_alert=True)
    h["joined"][uid] = p["character_name"]
    names = ", ".join(html.escape(n) for n in h["joined"].values())
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚔️ Join Operation", callback_data=f"heist:join:{cid}", style="primary")],
        [btn("🚀 Execute Raid!", callback_data=f"heist:go:{cid}", style="danger")],
    ])
    await smart_edit(callback, f"🚨 <b>OPERATION READY — {html.escape(h['name'])}</b>\n▸ <b>Squad ({len(h['joined'])}):</b> {names}", reply_markup=kb)
    await callback.answer("✅ Joined Squad!")

@router.callback_query(F.data.startswith("heist:go:"))
async def cb_heist_go(callback: CallbackQuery):
    cid = int(callback.data.split(":")[2])
    h = ACTIVE_HEISTS.get(cid)
    if not h: return await callback.answer("Expired.", show_alert=True)
    if callback.from_user.id != h["leader"]:
        return await callback.answer("Only the initiator can launch!", show_alert=True)
    if len(h["joined"]) < 2:
        return await callback.answer("👥 Need at least 2 Crewmates in the squad for a Heist!", show_alert=True)

    ACTIVE_HEISTS.pop(cid, None)
    HEIST_COOLDOWNS[cid] = time.time() + 3600
    squad_size = len(h["joined"])
    treasury_loot = random.randint(15000, 32000) * squad_size
    renown_gain = 350 * squad_size
    player_cut = random.randint(2500, 6000)

    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE crews SET treasury = treasury + $1, renown = renown + $2 WHERE crew_id = $3", treasury_loot, renown_gain, cid)
        for uid in h["joined"]:
            await conn.execute("UPDATE players SET berries = berries + $1, crew_contribution = crew_contribution + 350 WHERE user_id = $2", player_cut, uid)
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('heist', $1)", f"CREW HEIST: {h['name']} ({squad_size} raiders) plundered ฿{treasury_loot:,}!")

    await smart_edit(
        callback,
        f"🏆 <b>HEIST VICTORY — {html.escape(h['name']).upper()}!</b>\n"
        f"<blockquote><i>The convoy vault cracked wide open under coordinated assault!</i></blockquote>\n"
        f"• 🏦 Crew Treasury: <code>+{treasury_loot:,} ฿</code>\n"
        f"• ⭐ Crew Renown: <code>+{renown_gain:,}</code>\n"
        f"• 💰 Each Raider: <code>+{player_cut:,} ฿</code> (+350 Contrib)",
    )
    await callback.answer("🏆 Heist Complete!")

@router.message(Command("createcrew"))
async def cmd_createcrew(message: Message):
    uid = message.from_user.id
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not (3 <= len(parts[1].strip()) <= 24):
        return await message.reply("Usage: <code>/createcrew &lt;3–24 char Name&gt;</code>")
    name = parts[1].strip()

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["crew_id"]: return await message.reply("❌ Leave current organization first (<code>/leavecrew</code>).")
        if p["level"] < CREW_CREATE_LV: return await message.reply(f"🔒 Requires <b>Level {CREW_CREATE_LV}</b>!")
        if p["berries"] < CREW_CREATE_COST: return await message.reply(f"💰 Requires <code>{CREW_CREATE_COST:,} ฿</code>!")

        c_fac = p["faction"]
        try:
            async with conn.transaction():
                await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", CREW_CREATE_COST, uid)
                cid = await conn.fetchval("INSERT INTO crews (name, captain_id, faction) VALUES ($1, $2, $3) RETURNING crew_id", name, uid, c_fac)
                await conn.execute("UPDATE players SET crew_id = $1, crew_role = 'captain' WHERE user_id = $2", cid, uid)
        except Exception:
            return await message.reply("❌ Name already taken!")

    _, org_name, _, _, _ = ORG_META.get(c_fac, ORG_META["pirate"])
    await message.answer(f"🎉 <b>{org_name.upper()} FOUNDED: {html.escape(name)}!</b>\n<i>Add the bot to your Crew Group &amp; run /linkcrew!</i>")

@router.message(Command("joincrew"))
async def cmd_joincrew(message: Message):
    uid, parts = message.from_user.id, message.text.split(maxsplit=1)
    if len(parts) < 2: return await message.reply("Usage: <code>/joincrew &lt;Exact Name&gt;</code>")
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["crew_id"]: return await message.reply("❌ Already in an organization!")
        c = await conn.fetchrow("SELECT * FROM crews WHERE LOWER(name) = LOWER($1)", parts[1].strip())
        if not c: return await message.reply("❌ Not found.")
        if c["faction"] != p["faction"]:
            return await message.reply(f"❌ This is a <b>{c['faction'].replace('_',' ').title()}</b> organization—wrong faction!")
        cnt = await conn.fetchval("SELECT COUNT(*) FROM players WHERE crew_id = $1", c["crew_id"])
        if cnt >= crew_max_members(c["level"]): return await message.reply("❌ Full! Promote Crew Tier first.")
        await conn.execute("UPDATE players SET crew_id = $1, crew_role = 'member', crew_contribution = 0 WHERE user_id = $2", c["crew_id"], uid)
    await message.reply(f"✅ Joined <b>{html.escape(c['name'])}</b>!")

@router.message(Command("leavecrew"))
async def cmd_leavecrew(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT crew_id FROM players WHERE user_id = $1", uid)
        if not p or not p["crew_id"]: return await message.reply("Not in an organization.")
        c = await conn.fetchrow("SELECT captain_id FROM crews WHERE crew_id = $1", p["crew_id"])
        if c and c["captain_id"] == uid:
            await conn.execute("UPDATE players SET crew_id = NULL, crew_role = 'member' WHERE crew_id = $1", p["crew_id"])
            await conn.execute("DELETE FROM crews WHERE crew_id = $1", p["crew_id"])
            return await message.reply("💥 Disbanded organization.")
        await conn.execute("UPDATE players SET crew_id = NULL, crew_role = 'member' WHERE user_id = $1", uid)
    await message.reply("🚪 Departed cleanly.")

@router.message(Command("donate"))
async def cmd_donate(message: Message):
    uid, parts = message.from_user.id, message.text.split()
    if len(parts) != 2 or not parts[1].isdigit() or int(parts[1]) <= 0: return await message.reply("Usage: <code>/donate &lt;berries&gt;</code>")
    amt = int(parts[1])
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT crew_id, berries FROM players WHERE user_id = $1", uid)
        if not p or not p["crew_id"]: return await message.reply("❌ Join a Crew/Fleet first!")
        if p["berries"] < amt: return await message.reply("💰 Not enough pocket Berries.")
        async with conn.transaction():
            await conn.execute("UPDATE players SET berries = berries - $1, crew_contribution = crew_contribution + $2 WHERE user_id = $3", amt, amt // 10, uid)
            await conn.execute("UPDATE crews SET treasury = treasury + $1, renown = renown + $2 WHERE crew_id = $3", amt, amt // 20, p["crew_id"])
    await message.reply(f"💰 Donated <code>{amt:,} ฿</code> to Treasury (+{amt//10:,} Contribution)!")

@router.message(Command("setnote"))
async def cmd_setnote(message: Message):
    uid, parts = message.from_user.id, message.text.split(maxsplit=1)
    if len(parts) < 2: return await message.reply("Usage: <code>/setnote &lt;manifesto text&gt;</code>")
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT crew_id FROM crews WHERE captain_id = $1", uid)
        if not c: return await message.reply("🔒 Captain only.")
        await conn.execute("UPDATE crews SET manifesto = $1 WHERE crew_id = $2", parts[1][:140], c["crew_id"])
    await message.reply("📜 Crew Manifesto updated!")

@router.message(Command("promote"))
async def cmd_promote_mate(message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        return await message.reply("Reply to a Crewmate with <code>/promote</code> to appoint First Mate!")
    uid, tid = message.from_user.id, message.reply_to_message.from_user.id
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT crew_id FROM crews WHERE captain_id = $1", uid)
        if not c: return await message.reply("🔒 Captain only.")
        res = await conn.execute("UPDATE players SET crew_role = 'first_mate' WHERE user_id = $1 AND crew_id = $2", tid, c["crew_id"])
        if res == "UPDATE 0": return await message.reply("❌ Not in your organization.")
    await message.reply("🎖️ Appointed <b>First Mate</b>!")

@router.message(Command("linkcrew"))
async def cmd_linkcrew(message: Message):
    if message.chat.type == "private": return await message.reply("👥 Run inside your Crew's own Telegram Group!")
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT crew_id, name FROM crews WHERE captain_id = $1", message.from_user.id)
        if not c: return await message.reply("❌ Captain only.")
        await conn.execute("UPDATE crews SET crew_chat_id = $1 WHERE crew_id = $2", message.chat.id, c["crew_id"])
    await message.reply(f"✅ Linked group to <b>{html.escape(c['name'])}</b>!")

@router.message(Command("salary"))
async def cmd_salary(message: Message):
    if message.chat.type != "private": return await message.reply("🔒 Claim salary in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["faction"] != "marine": return await message.reply("⚓ Only <b>Marines</b> receive Navy Salaries!")
        if not p["crew_id"]: return await message.reply("🚫 <b>SALARY LOCKED!</b> Join an official <b>Marine Fleet</b> first via <code>/crew</code>!")
        now = datetime.now(timezone.utc)
        if p["last_salary_at"] and now - p["last_salary_at"] < timedelta(hours=12):
            wait = timedelta(hours=12) - (now - p["last_salary_at"])
            return await message.reply(f"⏳ Next Paycheck in <code>{int(wait.total_seconds()//3600)}h {int((wait.total_seconds()%3600)//60)}m</code>.")
        fleet = await conn.fetchrow("SELECT name, level FROM crews WHERE crew_id = $1", p["crew_id"])
        payout = 600 + (p["level"] * 55) + ((fleet["level"] if fleet else 1) * 250)
        await conn.execute("UPDATE players SET berries = berries + $1, last_salary_at = NOW() WHERE user_id = $2", payout, uid)
    await message.answer(f"⚓ <b>NAVY FLEET PAYCHECK:</b> <code>+{payout:,} ฿</code>")