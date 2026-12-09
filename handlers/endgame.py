import html
import json
import random
import time
from datetime import datetime, timezone
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.characters import compute_derived_stats
from game.fruits import DEVIL_FRUITS, SHARD_FRUIT_IDS
from game.monsters import MONSTERS
from game.weapons import get_weapon_atk
from utils.ui_helpers import btn, progress_bar, send_with_optional_media, smart_edit

router = Router()

YONKO_IDS = [mid for mid, m in MONSTERS.items() if m.get("is_yonko")]
YONKO_HIT_COOLDOWN: dict[int, float] = {}  # 5 min per strike

# ==========================
# /help — PLAYER MANUAL
# ==========================
@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "🧭 <b>ONE PIECE RPG — COMMAND LEDGER</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "▸ <b>ADVENTURE & GRIND (DM)</b>\n"
        "• <code>/explore</code> — Hunt mobs, wild Pets & Dealers\n"
        "• <code>/open</code> / <code>/close</code> — Fast 1-button grind keyboard\n"
        "• <code>/gate</code> & <code>/travel</code> — Beat Gatekeepers & sail new Seas\n"
        "• <code>/story</code> — Play animated Canon Sagas\n"
        "• <code>/quests</code> — Claim Daily Contracts\n\n"
        "▸ <b>POWER, GEAR & ECONOMY (DM)</b>\n"
        "• <code>/train</code> — Spend Level-Up Stat Points\n"
        "• <code>/fruit</code> — Lv.25 1-of-3 Draft & Shard Magnet\n"
        "• <code>/haki</code> — Lv.60+ Haki & Black Blade Forging\n"
        "• <code>/forge</code> — Upgrade Weapons (+1 to +15)\n"
        "• <code>/shop</code> & <code>/sundayshop</code> — Gear & Sunday Black Market\n"
        "• <code>/bank</code> — Deposit/Withdraw Berries safely\n\n"
        "▸ <b>SOCIAL, CREWS & WORLD (Groups + DM)</b>\n"
        "• <code>/profile</code> • <code>/poster</code> • <code>/inventory</code>\n"
        "• <code>/fight</code> — PvP (Casual or Ranked + Speed Initiative!)\n"
        "• <code>/yonko</code> — Server-Wide Emperor World Raid\n"
        "• <code>/crew</code> • <code>/createcrew</code> • <code>/linkcrew</code> • <code>/salary</code>\n"
        "• <code>/impeldown</code> • <code>/rescue</code> • <code>/give</code> • <code>/referral</code>\n"
        "• <code>/top</code> • <code>/bounty</code> • <code>/newspaper</code>"
    )

# ==========================
# /bank — SAFE VAULT
# ==========================
@router.message(Command("bank"))
async def cmd_bank(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Access your Vault in Private Chat: <code>/bank</code>")

    uid = message.from_user.id
    parts = message.text.split()

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT berries, bank_berries FROM players WHERE user_id = $1", uid))

        if len(parts) == 3 and parts[1].lower() in ("deposit", "dep", "withdraw", "wd"):
            action = parts[1].lower()
            raw_amt = parts[2].lower()

            if action in ("deposit", "dep"):
                amt = p["berries"] if raw_amt == "all" else (int(raw_amt) if raw_amt.isdigit() else 0)
                if amt <= 0 or amt > p["berries"]:
                    return await message.reply("❌ Invalid deposit amount.")
                await conn.execute(
                    "UPDATE players SET berries = berries - $1, bank_berries = bank_berries + $1 WHERE user_id = $2",
                    amt, uid,
                )
                return await message.answer(f"🏦 Deposited <code>{amt:,} ฿</code> into your Vault!")

            amt = p["bank_berries"] if raw_amt == "all" else (int(raw_amt) if raw_amt.isdigit() else 0)
            if amt <= 0 or amt > p["bank_berries"]:
                return await message.reply("❌ Invalid withdraw amount.")
            await conn.execute(
                "UPDATE players SET bank_berries = bank_berries - $1, berries = berries + $1 WHERE user_id = $2",
                amt, uid,
            )
            return await message.answer(f"💰 Withdrew <code>{amt:,} ฿</code> to your pocket!")

    await message.answer(
        f"🏦 <b>GRAND LINE VAULT</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"• 💰 Pocket (Risked in Ranked /fight): <code>{p['berries']:,} ฿</code>\n"
        f"• 🔒 Vault (100% Protected): <code>{p['bank_berries']:,} ฿</code>\n\n"
        f"<i>Commands:</i>\n"
        f"• <code>/bank deposit &lt;amount|all&gt;</code>\n"
        f"• <code>/bank withdraw &lt;amount|all&gt;</code>"
    )

# ==========================
# /top & /bounty — LEADERBOARDS (Groups + DM)
# ==========================
async def fetch_leaderboard(mode: str) -> str:
    async with db.pool.acquire() as conn:
        if mode == "level":
            rows = await conn.fetch(
                "SELECT character_name, epithet, level, bounty FROM players "
                "WHERE is_banned = FALSE ORDER BY level DESC, exp DESC LIMIT 10"
            )
            lines = "\n".join(
                f"{i+1}. <b>{html.escape(r['epithet'])} {html.escape(r['character_name'])}</b> — Lv.<code>{r['level']}</code>"
                for i, r in enumerate(rows)
            )
            return f"⚡ <b>TOP VOYAGERS BY LEVEL</b>\n━━━━━━━━━━━━━━━━━━━━━\n{lines or 'No players yet.'}"

        if mode == "crew":
            rows = await conn.fetch(
                "SELECT name, faction, level, treasury FROM crews ORDER BY level DESC, treasury DESC LIMIT 10"
            )
            lines = "\n".join(
                f"{i+1}. {'⚓' if r['faction']=='marine' else '🏴‍☠️'} <b>{html.escape(r['name'])}</b> — Lv.<code>{r['level']}</code> (<code>{r['treasury']:,} ฿</code>)"
                for i, r in enumerate(rows)
            )
            return f"🏴‍☠️ <b>TOP CREWS & MARINE FLEETS</b>\n━━━━━━━━━━━━━━━━━━━━━\n{lines or 'No crews founded yet.'}"

        rows = await conn.fetch(
            "SELECT character_name, epithet, faction, bounty FROM players "
            "WHERE is_banned = FALSE ORDER BY bounty DESC LIMIT 10"
        )
        lines = "\n".join(
            f"{i+1}. <b>{html.escape(r['epithet'])} {html.escape(r['character_name'])}</b> — <code>{r['bounty']:,} ฿</code>"
            for i, r in enumerate(rows)
        )
        return f"📜 <b>MOST WANTED BOUNTY BOARD</b>\n━━━━━━━━━━━━━━━━━━━━━\n{lines or 'No bounties yet.'}"

def top_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        btn("📜 Bounties", callback_data="top:bounty"),
        btn("⚡ Levels", callback_data="top:level"),
        btn("🏴‍☠️ Crews", callback_data="top:crew"),
    ]])

@router.message(Command("top", "bounty"))
async def cmd_top(message: Message):
    text = await fetch_leaderboard("bounty")
    await message.answer(text, reply_markup=top_kb())

@router.callback_query(F.data.startswith("top:"))
async def cb_top_tab(callback: CallbackQuery):
    mode = callback.data.split(":")[1]
    text = await fetch_leaderboard(mode)
    await smart_edit(callback, text, reply_markup=top_kb())
    await callback.answer()

# ==========================
# /impeldown & /rescue — PRISON SYSTEM
# ==========================
@router.message(Command("impeldown"))
async def cmd_impeldown(message: Message):
    if message.chat.type != "private":
        return await message.reply("⛓️ Manage your Impel Down escape in Private Chat: <code>/impeldown</code>")

    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["jail_level"] <= 0:
            return await message.answer("🕊️ You are a free voyager—not imprisoned in Impel Down!")

        if p["jail_until"] and datetime.now(timezone.utc) >= p["jail_until"]:
            await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", uid)
            return await message.answer("🔓 <b>Your sentence expired!</b> You walked free from Impel Down.")

    bail = p["jail_level"] * 25_000
    rem = p["jail_until"] - datetime.now(timezone.utc) if p["jail_until"] else None
    rem_txt = f"<code>{int(rem.total_seconds()//60)}m</code>" if rem else "Unknown"

    text = (
        f"⛓️ <b>IMPEL DOWN — LEVEL {p['jail_level']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"⏳ Time Remaining: {rem_txt}\n"
        f"💰 Pocket Berries: <code>{p['berries']:,} ฿</code>\n\n"
        f"• Break out by overpowering a Jailer Beast (45% chance) or pay <code>{bail:,} ฿</code> bribe!\n"
        f"• <i>Or ask a Crewmate to type <code>/rescue</code> replying to you!</i>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🥊 Attempt Jailbreak (45%)", callback_data="jail:break", style="danger")],
        [btn(f"💰 Pay Bribe ({bail:,} ฿)", callback_data="jail:bribe")],
    ])
    await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key="loc_impel_down")

@router.callback_query(F.data == "jail:bribe")
async def cb_jail_bribe(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT jail_level, berries FROM players WHERE user_id = $1", uid)
        if not p or p["jail_level"] <= 0:
            return await callback.answer("Already free!", show_alert=True)
        bail = p["jail_level"] * 25_000
        res = await conn.execute(
            "UPDATE players SET berries = berries - $1, jail_level = 0, jail_until = NULL "
            "WHERE user_id = $2 AND berries >= $1",
            bail, uid,
        )
        if res == "UPDATE 0":
            return await callback.answer(f"💰 Need {bail:,} ฿!", show_alert=True)
    await smart_edit(callback, f"🔓 <b>BRIBE ACCEPTED!</b> Paid <code>{bail:,} ฿</code> and slipped out of Impel Down.")
    await callback.answer("🔓 Escaped!")

@router.callback_query(F.data == "jail:break")
async def cb_jail_break(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT jail_level, character_name, epithet FROM players WHERE user_id = $1", uid)
        if not p or p["jail_level"] <= 0:
            return await callback.answer("Already free!", show_alert=True)
        if random.random() < 0.45:
            await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", uid)
            await conn.execute(
                "INSERT INTO world_news (category, headline) VALUES ('jail', $1)",
                f"JAILBREAK: {p['epithet']} {p['character_name']} broke out of Impel Down Lv.{p['jail_level']}!",
            )
            await smart_edit(callback, "💥 <b>JAILBREAK SUCCESS!</b> You knocked out the Minotaurus and escaped Impel Down!")
            return await callback.answer("🔓 Escaped!")
        await conn.execute("UPDATE players SET jail_until = jail_until + INTERVAL '15 minutes' WHERE user_id = $1", uid)
    await callback.answer("🚨 Caught by Magellan's guards! +15m added to sentence.", show_alert=True)

@router.message(Command("rescue"))
async def cmd_rescue(message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        return await message.reply("🚨 Reply to an imprisoned Crewmate's message with <code>/rescue</code>!")
    rescuer_id = message.from_user.id
    target_id = message.reply_to_message.from_user.id
    if rescuer_id == target_id:
        return await message.reply("Use <code>/impeldown</code> in DM to break yourself out!")

    async with db.pool.acquire() as conn:
        r_row = await conn.fetchrow("SELECT crew_id, character_name, berries FROM players WHERE user_id = $1", rescuer_id)
        t_row = await conn.fetchrow("SELECT crew_id, character_name, jail_level FROM players WHERE user_id = $1", target_id)
        if not t_row or t_row["jail_level"] <= 0:
            return await message.reply("🕊️ That player isn't in Impel Down.")
        if not r_row["crew_id"] or r_row["crew_id"] != t_row["crew_id"]:
            return await message.reply("❌ You must be in the <b>same Crew/Fleet</b> to launch a rescue!")
        cost = 20_000
        if r_row["berries"] < cost:
            return await message.reply(f"💰 Crew Raid costs <code>{cost:,} ฿</code>!")

        await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", cost, rescuer_id)
        await conn.execute("UPDATE players SET jail_level = 0, jail_until = NULL WHERE user_id = $1", target_id)
        await conn.execute(
            "INSERT INTO world_news (category, headline) VALUES ('jail', $1)",
            f"CREW RESCUE: {r_row['character_name']} raided Impel Down and freed {t_row['character_name']}!",
        )

    await message.reply(f"🔓💥 <b>RESCUE SUCCESS!</b> {html.escape(r_row['character_name'])} broke {html.escape(t_row['character_name'])} out of Impel Down!")

# ==========================
# /yonko — SERVER-WIDE EMPEROR WORLD RAIDS
# ==========================
async def get_or_spawn_yonko() -> dict:
    async with db.pool.acquire() as conn:
        raw = await conn.fetchval("SELECT value FROM world_state WHERE key = 'active_yonko_raid'")
        raid = json.loads(raw) if isinstance(raw, str) else raw
        if raid and raid.get("hp", 0) > 0:
            return raid

        boss_id = random.choice(YONKO_IDS)
        m = MONSTERS[boss_id]
        raid = {
            "boss_id": boss_id,
            "hp": m["hp_base"] * 12,  # Server-wide Raid HP pool!
            "max_hp": m["hp_base"] * 12,
            "dmg_map": {},
        }
        await conn.execute(
            """
            INSERT INTO world_state (key, value, updated_at)
            VALUES ('active_yonko_raid', $1::jsonb, NOW())
            ON CONFLICT (key) DO UPDATE SET value = $1::jsonb, updated_at = NOW()
            """,
            json.dumps(raid),
        )
        return raid

def yonko_text(raid: dict) -> str:
    m = MONSTERS[raid["boss_id"]]
    bar = progress_bar(raid["hp"], raid["max_hp"], 12)
    dmg_items = sorted(raid["dmg_map"].items(), key=lambda x: x[1]["dmg"], reverse=True)[:5]
    top_lines = "\n".join(
        f"{i+1}. <b>{html.escape(v['name'])}</b> — <code>{v['dmg']:,}</code> DMG"
        for i, (_, v) in enumerate(dmg_items)
    ) or "• No strikes landed yet!"

    return (
        f"👑 <b>EMPEROR WORLD RAID: {m['name'].upper()}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"❤️ <code>{raid['hp']:,} / {raid['max_hp']:,}</code>\n"
        f"[{bar}]\n\n"
        f"<i>{m['flavor']}</i>\n\n"
        f"🔥 <b>TOP RAID CONTRIBUTORS</b>\n{top_lines}\n\n"
        f"<i>Strike once every 5 mins! Top 5 & Final Blow win huge Berries + 25% Shard rolls!</i>"
    )

@router.message(Command("yonko"))
async def cmd_yonko(message: Message):
    raid = await get_or_spawn_yonko()
    m = MONSTERS[raid["boss_id"]]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"⚔️ Strike {m['name']}", callback_data="yonko:hit", style="danger")],
        [btn("🔄 Refresh HP", callback_data="yonko:refresh")],
    ])
    await send_with_optional_media(message.bot, message.chat.id, yonko_text(raid), reply_markup=kb, asset_key=m["asset_key"])

@router.callback_query(F.data == "yonko:refresh")
async def cb_yonko_refresh(callback: CallbackQuery):
    raid = await get_or_spawn_yonko()
    m = MONSTERS[raid["boss_id"]]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"⚔️ Strike {m['name']}", callback_data="yonko:hit", style="danger")],
        [btn("🔄 Refresh HP", callback_data="yonko:refresh")],
    ])
    await smart_edit(callback, yonko_text(raid), reply_markup=kb)
    await callback.answer("Refreshed!")

@router.callback_query(F.data == "yonko:hit")
async def cb_yonko_hit(callback: CallbackQuery):
    uid = callback.from_user.id
    now = time.time()
    rem = YONKO_HIT_COOLDOWN.get(uid, 0) - now
    if rem > 0:
        return await callback.answer(f"⏳ Recovering from Emperor Haki! Wait {int(rem)}s.", show_alert=True)

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        raw = await conn.fetchval("SELECT value FROM world_state WHERE key = 'active_yonko_raid'")
        raid = json.loads(raw) if isinstance(raw, str) else raw
        if not raid or raid["hp"] <= 0:
            return await callback.answer("👑 This Emperor was already defeated! Run /yonko for the next!", show_alert=True)

        d = compute_derived_stats(p)
        w_atk = get_weapon_atk(p["weapon_id"], p["weapon_upgrade"], p["is_black_blade"])
        total_atk = d["atk"] + w_atk
        haki_mult = 1.0 + (p["haki_armament"] * 0.15) + (p["haki_conqueror"] * 0.25)
        fruit_mult = 1.0 + (p["fruit_tier"] * 0.12)
        dmg = max(50, int(total_atk * haki_mult * fruit_mult * random.uniform(1.8, 2.6)))

        YONKO_HIT_COOLDOWN[uid] = now + 300
        raid["hp"] = max(0, raid["hp"] - dmg)
        entry = raid["dmg_map"].get(str(uid), {"name": p["character_name"], "dmg": 0})
        entry["dmg"] += dmg
        entry["name"] = p["character_name"]
        raid["dmg_map"][str(uid)] = entry

        m = MONSTERS[raid["boss_id"]]

        if raid["hp"] > 0:
            await conn.execute(
                "UPDATE world_state SET value = $1::jsonb, updated_at = NOW() WHERE key = 'active_yonko_raid'",
                json.dumps(raid),
            )
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [btn(f"⚔️ Strike {m['name']}", callback_data="yonko:hit", style="danger")],
                [btn("🔄 Refresh HP", callback_data="yonko:refresh")],
            ])
            await smart_edit(callback, yonko_text(raid), reply_markup=kb)
            return await callback.answer(f"💥 Dealt {dmg:,} DMG to {m['name']}!")

        # EMPEROR DEFEATED! Distribute payouts to Top 5 + Last Hit!
        await conn.execute(
            "UPDATE world_state SET value = $1::jsonb, updated_at = NOW() WHERE key = 'active_yonko_raid'",
            json.dumps(raid),
        )
        ranked = sorted(raid["dmg_map"].items(), key=lambda x: x[1]["dmg"], reverse=True)
        reward_lines = []
        for idx, (k_uid_str, info) in enumerate(ranked[:5]):
            k_uid = int(k_uid_str)
            b_pay = max(100_000, 600_000 - (idx * 100_000))
            e_pay = max(20_000, 100_000 - (idx * 15_000))
            await conn.execute(
                "UPDATE players SET berries = berries + $1, exp = exp + $2, bounty = bounty + $3 WHERE user_id = $4",
                b_pay, e_pay, 500_000 if idx == 0 else 150_000, k_uid,
            )
            shard_note = ""
            if random.random() < 0.30:
                focus = await conn.fetchval("SELECT active_shard_focus FROM players WHERE user_id = $1", k_uid)
                sfid = focus or random.choice(SHARD_FRUIT_IDS)
                await conn.execute(
                    "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'shard', 1) "
                    "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
                    k_uid, f"shard_{sfid}",
                )
                shard_note = f" + 💎 {DEVIL_FRUITS[sfid]['name']} Shard"
            reward_lines.append(f"{idx+1}. <b>{html.escape(info['name'])}</b>: +{b_pay:,} ฿{shard_note}")

        # Final Blow Bonus
        await conn.execute("UPDATE players SET berries = berries + 150000 WHERE user_id = $1", uid)
        await conn.execute(
            "INSERT INTO world_news (category, headline) VALUES ('yonko', $1)",
            f"EMPEROR FALLEN: {p['character_name']} dealt the FINAL BLOW to {m['name']}!",
        )

    await smart_edit(
        callback,
        f"👑🏆 <b>EMPEROR SLAIN: {m['name'].upper()}!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💥 Final Blow: <b>{html.escape(p['character_name'])}</b> (+150,000 ฿)\n\n"
        f"🎁 <b>TOP RAID PAYOUTS</b>\n" + "\n".join(reward_lines) + "\n\n"
        f"<i>Run /yonko anytime to summon the next Emperor!</i>",
    )
    await callback.answer("👑 EMPEROR DEFEATED!", show_alert=True)