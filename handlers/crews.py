import html
from datetime import datetime, timedelta, timezone
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from database import db

router = Router()

CREW_CREATE_LV = 30
CREW_CREATE_COST = 250_000

def crew_max_members(lv: int) -> int:
    return min(30, 8 + (lv - 1))

@router.message(Command("crew"))
async def cmd_crew(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if not p["crew_id"]:
            label = "Marine Fleet" if p["faction"] == "marine" else "Pirate Crew"
            extra = "\n⚓ <i>Marines MUST join a Fleet to unlock 12h /salary!</i>" if p["faction"] == "marine" else ""
            return await message.answer(
                f"🚩 <b>NO {label.upper()} AFFILIATION</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"• Join existing: <code>/joincrew &lt;Exact Name&gt;</code>\n"
                f"• Found new (Lv.{CREW_CREATE_LV}+ & <code>{CREW_CREATE_COST:,} ฿</code>): <code>/createcrew &lt;Name&gt;</code>{extra}"
            )

        c = dict(await conn.fetchrow("SELECT * FROM crews WHERE crew_id = $1", p["crew_id"]))
        members = await conn.fetch(
            "SELECT character_name, level, bounty FROM players WHERE crew_id = $1 ORDER BY level DESC LIMIT 10",
            c["crew_id"],
        )
        cnt = await conn.fetchval("SELECT COUNT(*) FROM players WHERE crew_id = $1", c["crew_id"])

    tag = "⚓ FLEET" if c["faction"] == "marine" else "🏴‍☠️ CREW"
    m_lines = "\n".join(f"• {html.escape(m['character_name'])} (Lv.{m['level']})" for m in members)
    linked = "✅ Linked to Crew Group" if c["crew_chat_id"] else "❌ Not linked (Captain: use /linkcrew in your group)"

    await message.answer(
        f"┏━━ {tag}: <b>{html.escape(c['name'].upper())}</b> ━━┓\n"
        f"◈ <b>Level:</b> <code>{c['level']}</code>  |  <b>Members:</b> <code>{cnt}/{crew_max_members(c['level'])}</code>\n"
        f"◈ <b>Treasury:</b> <code>{c['treasury']:,} ฿</code>\n"
        f"◈ <b>Group Chat:</b> {linked}\n\n"
        f"▸ <b>TOP ROSTER</b>\n{m_lines}\n\n"
        f"<i>Commands: /donate &lt;amt&gt; • /leavecrew • /salary (Marines)</i>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

@router.message(Command("createcrew"))
async def cmd_createcrew(message: Message):
    uid = message.from_user.id
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not (3 <= len(parts[1].strip()) <= 24):
        return await message.reply("Usage: <code>/createcrew &lt;3–24 char Name&gt;</code>")
    name = parts[1].strip()

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["crew_id"]:
            return await message.reply("❌ Leave your current Crew/Fleet first with <code>/leavecrew</code>.")
        if p["level"] < CREW_CREATE_LV:
            return await message.reply(f"🔒 Reach <b>Level {CREW_CREATE_LV}</b> to found a Crew/Fleet!")
        if p["berries"] < CREW_CREATE_COST:
            return await message.reply(f"💰 Founding requires <code>{CREW_CREATE_COST:,} ฿</code>!")

        c_faction = "marine" if p["faction"] == "marine" else "pirate"
        try:
            async with conn.transaction():
                await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", CREW_CREATE_COST, uid)
                cid = await conn.fetchval(
                    "INSERT INTO crews (name, captain_id, faction) VALUES ($1, $2, $3) RETURNING crew_id",
                    name, uid, c_faction,
                )
                await conn.execute("UPDATE players SET crew_id = $1 WHERE user_id = $2", cid, uid)
        except Exception:
            return await message.reply("❌ That Crew/Fleet name is already taken!")

    title = "Marine Fleet" if c_faction == "marine" else "Pirate Crew"
    await message.answer(
        f"🎉 <b>{title.upper()} FOUNDED: {html.escape(name)}!</b>\n"
        f"▸ Add this bot to your private Crew/Fleet group and type <code>/linkcrew</code>!"
    )

@router.message(Command("joincrew"))
async def cmd_joincrew(message: Message):
    uid = message.from_user.id
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return await message.reply("Usage: <code>/joincrew &lt;Exact Crew/Fleet Name&gt;</code>")
    name = parts[1].strip()

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["crew_id"]:
            return await message.reply("❌ Already in a Crew/Fleet! Use <code>/leavecrew</code> first.")
        c = await conn.fetchrow("SELECT * FROM crews WHERE LOWER(name) = LOWER($1)", name)
        if not c:
            return await message.reply("❌ Crew/Fleet not found.")
        if c["faction"] == "marine" and p["faction"] != "marine":
            return await message.reply("⚓ Only <b>Marines</b> can join a Marine Fleet!")
        if c["faction"] != "marine" and p["faction"] == "marine":
            return await message.reply("🏴‍☠️ Marines cannot join Pirate Crews!")

        cnt = await conn.fetchval("SELECT COUNT(*) FROM players WHERE crew_id = $1", c["crew_id"])
        if cnt >= crew_max_members(c["level"]):
            return await message.reply("❌ Crew/Fleet is full! Level it up with /donate.")
        await conn.execute("UPDATE players SET crew_id = $1 WHERE user_id = $2", c["crew_id"], uid)

    await message.reply(f"✅ Joined <b>{html.escape(c['name'])}</b>!")

@router.message(Command("leavecrew"))
async def cmd_leavecrew(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT crew_id FROM players WHERE user_id = $1", uid)
        if not p or not p["crew_id"]:
            return await message.reply("You are not in a Crew/Fleet.")
        c = await conn.fetchrow("SELECT captain_id FROM crews WHERE crew_id = $1", p["crew_id"])
        if c and c["captain_id"] == uid:
            await conn.execute("UPDATE players SET crew_id = NULL WHERE crew_id = $1", p["crew_id"])
            await conn.execute("DELETE FROM crews WHERE crew_id = $1", p["crew_id"])
            return await message.reply("💥 Disbanded your Crew/Fleet.")
        await conn.execute("UPDATE players SET crew_id = NULL WHERE user_id = $1", uid)
    await message.reply("🚪 Left your Crew/Fleet.")

@router.message(Command("donate"))
async def cmd_donate(message: Message):
    uid = message.from_user.id
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit() or int(parts[1]) <= 0:
        return await message.reply("Usage: <code>/donate &lt;berries&gt;</code>")
    amt = int(parts[1])

    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT crew_id, berries, character_name FROM players WHERE user_id = $1", uid)
        if not p or not p["crew_id"]:
            return await message.reply("❌ Join a Crew/Fleet first!")
        if p["berries"] < amt:
            return await message.reply("💰 Not enough pocket Berries.")

        async with conn.transaction():
            await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", amt, uid)
            c = await conn.fetchrow(
                "UPDATE crews SET treasury = treasury + $1, exp = exp + $2 WHERE crew_id = $3 RETURNING *",
                amt, amt // 10, p["crew_id"],
            )
            need_exp = c["level"] * 50000
            if c["exp"] >= need_exp and c["level"] < 20:
                await conn.execute("UPDATE crews SET level = level + 1, exp = exp - $1 WHERE crew_id = $2", need_exp, c["crew_id"])
                if c["crew_chat_id"]:
                    try:
                        await message.bot.send_message(c["crew_chat_id"], f"🎉 <b>CREW LEVEL UP!</b> <b>{html.escape(c['name'])}</b> reached <b>Lv.{c['level']+1}</b>!")
                    except Exception:
                        pass

    await message.reply(f"💰 Donated <code>{amt:,} ฿</code> to Crew Treasury!")

@router.message(Command("linkcrew"))
async def cmd_linkcrew(message: Message):
    if message.chat.type == "private":
        return await message.reply("👥 Run <code>/linkcrew</code> inside your Crew's own Telegram Group!")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        c = await conn.fetchrow("SELECT crew_id, name FROM crews WHERE captain_id = $1", uid)
        if not c:
            return await message.reply("❌ Only a Crew/Fleet Captain can link a group.")
        await conn.execute("UPDATE crews SET crew_chat_id = $1 WHERE crew_id = $2", message.chat.id, c["crew_id"])
    await message.reply(f"✅ Linked this group to <b>{html.escape(c['name'])}</b>! Alerts & Raid calls will appear here.")

@router.message(Command("salary"))
async def cmd_salary(message: Message):
    """Marines ONLY — strictly requires joining a Marine Fleet first!"""
    if message.chat.type != "private":
        return await message.reply("🔒 Claim Marine Salary in Private Chat: <code>/salary</code>")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["faction"] != "marine":
            return await message.reply("⚓ Only <b>Marines</b> receive Navy Salaries!")
        if not p["crew_id"]:
            return await message.reply(
                "🚫 <b>SALARY LOCKED!</b>\n"
                "Fresh Marines get <b>NO salary</b> until they join an official <b>Marine Fleet</b>!\n"
                "Use <code>/crew</code> or <code>/joincrew &lt;Fleet Name&gt;</code> first."
            )

        now = datetime.now(timezone.utc)
        if p["last_salary_at"] and now - p["last_salary_at"] < timedelta(hours=12):
            wait = timedelta(hours=12) - (now - p["last_salary_at"])
            hrs = int(wait.total_seconds() // 3600)
            mins = int((wait.total_seconds() % 3600) // 60)
            return await message.reply(f"⏳ Next Navy Paycheck ready in <code>{hrs}h {mins}m</code>.")

        fleet = await conn.fetchrow("SELECT name, level FROM crews WHERE crew_id = $1", p["crew_id"])
        payout = 1500 + (p["level"] * 180) + ((fleet["level"] if fleet else 1) * 400)
        await conn.execute("UPDATE players SET berries = berries + $1, last_salary_at = NOW() WHERE user_id = $2", payout, uid)

    await message.answer(
        f"⚓ <b>NAVY FLEET PAYCHECK CLAIMED!</b>\n"
        f"▸ Fleet: <b>{html.escape(fleet['name']) if fleet else 'Fleet'}</b>\n"
        f"▸ Credited: <code>+{payout:,} ฿</code>"
    )