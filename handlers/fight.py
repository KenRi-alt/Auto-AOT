import html
import random
import time
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.abil_fruits import FRUIT_ABILITIES
from game.characters import compute_derived_stats
from game.combat import calc_damage
from game.weapons import WEAPONS, get_weapon_atk
from utils.ui_helpers import btn, progress_bar, smart_edit

router = Router()

# Keyed by fight_id string
PENDING_FIGHTS: dict[str, dict] = {}
ACTIVE_PVP: dict[str, dict] = {}
# Anti-alt Ranked cooldown: (winner_id, loser_id) -> timestamp
RANKED_COOLDOWNS: dict[tuple[int, int], float] = {}

def get_pvp_speed(p: dict) -> int:
    spd = compute_derived_stats(p)["speed"]
    if p.get("fruit_id") == "goro_goro":
        spd = int(spd * 1.25)
    return spd

def build_fighter_obj(p: dict) -> dict:
    d = compute_derived_stats(p)
    w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(p["weapon_id"], p["weapon_upgrade"], p["is_black_blade"])
    spd = get_pvp_speed(p)
    max_hp = int(d["max_hp"] * (1.20 if p.get("fruit_id") == "uo_uo_seiryu" else 1.0))

    return {
        "uid": p["user_id"],
        "name": f"{p['epithet']} {p['character_name']}",
        "lv": p["level"],
        "faction": p["faction"],
        "bounty": p["bounty"],
        "hp": max_hp,
        "max_hp": max_hp,
        "energy": d["max_energy"],
        "max_energy": d["max_energy"],
        "atk": d["atk"] + w_atk,
        "def": d["def"],
        "spd": spd,
        "crit": d["crit_pct"],
        "dodge": d["dodge_pct"],
        "will": p["will_stat"],
        "charges": 0,
        "max_charges": 5,
        "fruit_id": p.get("fruit_id"),
        "fruit_tier": p.get("fruit_tier", 1),
        "weapon": w,
        "haki_arm": p.get("haki_armament", 0),
        "haki_obs": p.get("haki_observation", 0),
        "haki_conq": p.get("haki_conqueror", 0),
        "guarding": False,
        "parrying": False,
        "sealed_turns": 0,
        "burn_turns": 0,
        "second_wind": False,
    }

def lobby_text(lob: dict) -> str:
    p1, p2 = lob["p1"], lob["p2"]
    mode_txt = "🏆 <b>RANKED (High Stakes!)</b>" if lob["ranked"] else "🎮 <b>CASUAL (Just for Fun)</b>"
    stakes = (
        "• Winner steals <code>10%</code> pocket Berries (max 500k) + Bounty!\n• Marines beating Pirates lock them in Impel Down!"
        if lob["ranked"]
        else "• Zero Berries or Bounty lost — pure pride & build testing!"
    )
    first_name = html.escape(p1["character_name"] if lob["p1_spd"] >= lob["p2_spd"] else p2["character_name"])

    return (
        f"⚔️ <b>CHALLENGE ISSUED: /FIGHT</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ <b>{html.escape(p1['character_name'])}</b> (Lv.{p1['level']} • ⚡SPD <code>{lob['p1_spd']}</code>)\n"
        f"   🆚\n"
        f"▸ <b>{html.escape(p2['character_name'])}</b> (Lv.{p2['level']} • ⚡SPD <code>{lob['p2_spd']}</code>)\n\n"
        f"💨 <b>First Turn Advantage:</b> {first_name}\n"
        f"⚙️ <b>Mode:</b> {mode_txt}\n"
        f"{stakes}\n\n"
        f"<i>Waiting for {html.escape(p2['character_name'])} to respond...</i>"
    )

def lobby_kb(fid: str, ranked: bool) -> InlineKeyboardMarkup:
    toggle_label = "🔄 Switch to Casual" if ranked else "🔄 Switch to Ranked 🏆"
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("⚔️ Accept Fight", callback_data=f"pvp:acc:{fid}", style="success"),
            btn("❌ Decline", callback_data=f"pvp:dec:{fid}"),
        ],
        [btn(toggle_label, callback_data=f"pvp:tog:{fid}")],
    ])

def pvp_hud(b: dict) -> str:
    f1, f2 = b["f1"], b["f2"]
    cur = f1 if b["turn_uid"] == f1["uid"] else f2
    b1 = progress_bar(f1["hp"], f1["max_hp"], 10)
    b2 = progress_bar(f2["hp"], f2["max_hp"], 10)
    mode_tag = "🏆 RANKED" if b["ranked"] else "🎮 CASUAL"
    logs = "\n".join(b["logs"][-4:])

    return (
        f"⚔️ <b>ONE PIECE /FIGHT [{mode_tag}]</b>  •  Turn {b['turn']}\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"1️⃣ <b>{html.escape(f1['name'])}</b> (Lv.{f1['lv']} • SPD {f1['spd']})\n"
        f"❤️ <code>{f1['hp']:,}/{f1['max_hp']:,}</code>  •  ⚡ <code>{f1['energy']}</code>  •  🔥 <code>{f1['charges']}/5</code>\n"
        f"[{b1}]\n\n"
        f"2️⃣ <b>{html.escape(f2['name'])}</b> (Lv.{f2['lv']} • SPD {f2['spd']})\n"
        f"❤️ <code>{f2['hp']:,}/{f2['max_hp']:,}</code>  •  ⚡ <code>{f2['energy']}</code>  •  🔥 <code>{f2['charges']}/5</code>\n"
        f"[{b2}]\n\n"
        f"{logs}\n\n"
        f"👉 <b>Current Turn:</b> <code>{html.escape(cur['name'])}</code>"
    )

def pvp_kb(b: dict, fid: str) -> InlineKeyboardMarkup:
    cur = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    rows = [
        [btn("⚔️ Strike", callback_data=f"pvp:act:{fid}:strike"),
         btn(f"🗡️ {cur['weapon']['skill_name'][:16]}", callback_data=f"pvp:act:{fid}:weapon")]
    ]
    if cur["fruit_id"] and cur["fruit_id"] in FRUIT_ABILITIES and cur["sealed_turns"] == 0:
        s1 = FRUIT_ABILITIES[cur["fruit_id"]]["sig_1"]
        ult = FRUIT_ABILITIES[cur["fruit_id"]]["ult"]
        ult_ok = cur["fruit_tier"] >= ult["tier_req"] and cur["charges"] >= ult["charges"] and cur["energy"] >= ult["energy"]
        ubtn = btn(f"🔥 {ult['name'][:16]}", callback_data=f"pvp:act:{fid}:fruit_ult", style="danger") if ult_ok else btn(f"🔒 {ult['name'][:14]} ({cur['charges']}/{ult['charges']})", callback_data=f"pvp:act:{fid}:fruit_ult")
        rows.append([btn(f"🍇 {s1['name'][:16]}", callback_data=f"pvp:act:{fid}:fruit_1"), ubtn])

    rows.append([
        btn("🛡️ Guard", callback_data=f"pvp:act:{fid}:guard"),
        btn("👁️ Parry", callback_data=f"pvp:act:{fid}:parry"),
    ])
    rows.append([btn("🏳️ Surrender", callback_data=f"pvp:surr:{fid}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("fight"))
async def cmd_fight(message: Message):
    uid = message.from_user.id
    parts = message.text.split()
    target_id = None
    if message.reply_to_message and message.reply_to_message.from_user:
        target_id = message.reply_to_message.from_user.id
    elif len(parts) == 2 and parts[1].isdigit():
        target_id = int(parts[1])

    if not target_id or target_id == uid:
        return await message.reply("⚔️ Reply to an opponent's message with <code>/fight</code> (or use <code>/fight &lt;user_id&gt;</code>)!")

    async with db.pool.acquire() as conn:
        p1 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
        p2 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1 AND is_banned = FALSE", target_id)

    if not p1 or not p2:
        return await message.reply("❌ Both fighters must register in DM via /start first!")

    p1d, p2d = dict(p1), dict(p2)
    fid = f"{uid}_{target_id}_{int(time.time())}"
    lob = {
        "fid": fid,
        "p1": p1d,
        "p2": p2d,
        "p1_spd": get_pvp_speed(p1d),
        "p2_spd": get_pvp_speed(p2d),
        "ranked": False,  # Default Casual; Challenger can toggle Ranked!
    }
    PENDING_FIGHTS[fid] = lob
    await message.reply(lobby_text(lob), reply_markup=lobby_kb(fid, False))

@router.callback_query(F.data.startswith("pvp:tog:"))
async def cb_pvp_toggle(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob:
        return await callback.answer("Challenge expired.", show_alert=True)
    if callback.from_user.id != lob["p1"]["user_id"]:
        return await callback.answer("Only the Challenger can toggle Ranked/Casual!", show_alert=True)
    lob["ranked"] = not lob["ranked"]
    await smart_edit(callback, lobby_text(lob), reply_markup=lobby_kb(fid, lob["ranked"]))
    await callback.answer("Toggled mode!")

@router.callback_query(F.data.startswith("pvp:dec:"))
async def cb_pvp_decline(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob:
        return await callback.answer("Expired.", show_alert=True)
    if callback.from_user.id not in (lob["p1"]["user_id"], lob["p2"]["user_id"]):
        return await callback.answer("Not your fight!", show_alert=True)
    PENDING_FIGHTS.pop(fid, None)
    await smart_edit(callback, "❌ <i>Fight challenge declined/cancelled.</i>")
    await callback.answer("Cancelled.")

@router.callback_query(F.data.startswith("pvp:acc:"))
async def cb_pvp_accept(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob:
        return await callback.answer("Challenge expired.", show_alert=True)
    if callback.from_user.id != lob["p2"]["user_id"]:
        return await callback.answer("Only the challenged player can Accept!", show_alert=True)

    PENDING_FIGHTS.pop(fid, None)
    f1 = build_fighter_obj(lob["p1"])
    f2 = build_fighter_obj(lob["p2"])

    if f1["spd"] > f2["spd"]:
        first_uid = f1["uid"]
        init_log = f"⚡ <b>{html.escape(f1['name'])}</b> is faster (SPD {f1['spd']} vs {f2['spd']}) and strikes FIRST!"
    elif f2["spd"] > f1["spd"]:
        first_uid = f2["uid"]
        init_log = f"⚡ <b>{html.escape(f2['name'])}</b> is faster (SPD {f2['spd']} vs {f1['spd']}) and strikes FIRST!"
    else:
        first_uid = random.choice([f1["uid"], f2["uid"]])
        winner_n = f1["name"] if first_uid == f1["uid"] else f2["name"]
        init_log = f"🪙 Speed Tied ({f1['spd']})! Coin flip gives <b>{html.escape(winner_n)}</b> Turn 1!"

    b = {
        "fid": fid,
        "ranked": lob["ranked"],
        "f1": f1,
        "f2": f2,
        "turn_uid": first_uid,
        "turn": 1,
        "logs": [init_log],
        "finished": False,
    }
    ACTIVE_PVP[fid] = b
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer("⚔️ Fight Begun!")

@router.callback_query(F.data.startswith("pvp:surr:"))
async def cb_pvp_surr(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    b = ACTIVE_PVP.get(fid)
    if not b or callback.from_user.id not in (b["f1"]["uid"], b["f2"]["uid"]):
        return await callback.answer("Not in this fight.", show_alert=True)
    loser = b["f1"] if callback.from_user.id == b["f1"]["uid"] else b["f2"]
    winner = b["f2"] if loser["uid"] == b["f1"]["uid"] else b["f1"]
    await finish_pvp_match(callback, b, winner, loser, surrendered=True)

@router.callback_query(F.data.startswith("pvp:act:"))
async def cb_pvp_act(callback: CallbackQuery):
    _, _, fid, action = callback.data.split(":")
    b = ACTIVE_PVP.get(fid)
    if not b or b["finished"]:
        return await callback.answer("Fight already ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]:
        return await callback.answer("⏳ Wait for your opponent's turn!", show_alert=True)

    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]

    att["guarding"] = False
    att["parrying"] = False
    logs = []

    if action == "guard":
        att["guarding"] = True
        rec = int(att["max_energy"] * 0.25)
        att["energy"] = min(att["max_energy"], att["energy"] + rec)
        att["charges"] = min(att["max_charges"], att["charges"] + 2)
        logs.append(f"🛡️ <b>{html.escape(att['name'])}</b> guarded (+{rec} ⚡, +2🔥)!")
    elif action == "parry":
        att["parrying"] = True
        logs.append(f"👁️ <b>{html.escape(att['name'])}</b> entered Observation Parry stance!")
    else:
        mult, cost, chg_req, label = 1.0, 0, 0, "Strike"
        pen = 0.15 if att["haki_arm"] > 0 else 0.0
        if action == "weapon":
            w = att["weapon"]
            mult, cost, label = w["skill_mult"], w["energy_cost"], w["skill_name"]
            if att["energy"] < cost:
                return await callback.answer(f"⚡ Need {cost} Energy!", show_alert=True)
            att["energy"] -= cost
        elif action in ("fruit_1", "fruit_ult"):
            if not att["fruit_id"] or att["sealed_turns"] > 0:
                return await callback.answer("🚫 Fruit sealed or none!", show_alert=True)
            sk = FRUIT_ABILITIES[att["fruit_id"]]["sig_1" if action == "fruit_1" else "ult"]
            if att["fruit_tier"] < sk["tier_req"] or att["energy"] < sk["energy"] or att["charges"] < sk["charges"]:
                return await callback.answer("🔒 Insufficient Tier, Energy, or Charges!", show_alert=True)
            att["energy"] -= sk["energy"]
            att["charges"] -= sk["charges"]
            mult, label = sk["mult"], sk["name"]
            if att["fruit_id"] == "yami_yami":
                dfd["sealed_turns"] = 2
                logs.append("🌑 Darkness sealed opponent's Devil Fruit!")

        if action != "fruit_ult":
            att["charges"] = min(att["max_charges"], att["charges"] + 1)

        if dfd["parrying"] and action in ("weapon", "fruit_1", "fruit_ult"):
            c_dmg, _ = calc_damage(dfd["atk"], 1.5, att["def"], pen=0.20, crit_pct=dfd["crit"])
            att["hp"] = max(0, att["hp"] - c_dmg)
            logs.append(f"⚡ <b>PARRIED!</b> {html.escape(dfd['name'])} negated <b>{label}</b> & countered for <code>{c_dmg:,}</code>!")
        else:
            if random.random() * 100 < dfd["dodge"]:
                logs.append(f"🍃 <b>{html.escape(dfd['name'])}</b> dodged <b>{label}</b>!")
            else:
                dmg, crit = calc_damage(att["atk"], mult, dfd["def"], pen=pen, crit_pct=att["crit"])
                if att["haki_conq"] >= 3:
                    dmg = int(dmg * 1.35)
                if dfd["guarding"]:
                    dmg = max(1, int(dmg * 0.30))
                dfd["hp"] -= dmg
                logs.append(f"⚔️ <b>{html.escape(att['name'])}</b> used <b>{label}</b> → <code>{dmg:,}</code> DMG! {'💥' if crit else ''}")

    # Second Wind Willpower Clutch
    for ftr in (att, dfd):
        if ftr["hp"] <= 0 and not ftr["second_wind"] and (ftr["will"] >= 20 or ftr["haki_conq"] > 0):
            ftr["second_wind"] = True
            ftr["hp"] = 1
            ftr["charges"] = min(5, ftr["charges"] + 2)
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> survived on <code>1 HP</code>!")

    if dfd["hp"] <= 0:
        return await finish_pvp_match(callback, b, att, dfd)
    if att["hp"] <= 0:
        return await finish_pvp_match(callback, b, dfd, att)

    att["sealed_turns"] = max(0, att["sealed_turns"] - 1)
    b["turn"] += 1
    b["turn_uid"] = dfd["uid"]
    b["logs"].extend(logs)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer()

async def finish_pvp_match(callback: CallbackQuery, b: dict, winner: dict, loser: dict, surrendered: bool = False):
    b["finished"] = True
    ACTIVE_PVP.pop(b["fid"], None)
    end_note = "🏳️ (Surrender)" if surrendered else "💥 (KO!)"

    if not b["ranked"]:
        await smart_edit(
            callback,
            f"🎮 <b>CASUAL /FIGHT OVER {end_note}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏆 <b>Winner:</b> {html.escape(winner['name'])}\n"
            f"<i>Just for fun — no Berries, Bounty, or Prison penalties applied!</i>",
        )
        return await callback.answer("🏆 Casual Fight Over!")

    # RANKED HIGH STAKES!
    now = time.time()
    pair = (winner["uid"], loser["uid"])
    anti_alt = now < RANKED_COOLDOWNS.get(pair, 0)
    stake_lines = []

    if anti_alt:
        stake_lines.append("🛡️ <i>24h Repeat-Opponent Cap: Ranked Glory only (0 Berry/Bounty transfer).</i>")
    else:
        RANKED_COOLDOWNS[pair] = now + 86400
        async with db.pool.acquire() as conn:
            l_row = await conn.fetchrow("SELECT berries, bounty, faction FROM players WHERE user_id = $1", loser["uid"])
            steal = min(500_000, max(0, l_row["berries"] // 10))
            bounty_gain = 15000 + (loser["lv"] * 500)
            async with conn.transaction():
                await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", steal, loser["uid"])
                await conn.execute("UPDATE players SET berries = berries + $1, bounty = bounty + $2 WHERE user_id = $3", steal, bounty_gain, winner["uid"])

                # Marine arrests high-bounty Pirate -> Impel Down!
                if winner["faction"] == "marine" and l_row["faction"] == "pirate" and l_row["bounty"] >= 50000:
                    j_lv = min(5, 1 + int(l_row["bounty"] // 250000))
                    await conn.execute(
                        "UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '30 minutes') WHERE user_id = $2",
                        j_lv, loser["uid"],
                    )
                    stake_lines.append(f"⛓️ <b>CAPTURED!</b> Marine locked {html.escape(loser['name'])} in <b>Impel Down Lv.{j_lv}</b>!")

                await conn.execute(
                    "INSERT INTO world_news (category, headline) VALUES ('pvp', $1)",
                    f"RANKED CLASH: {winner['name']} defeated {loser['name']} for {steal:,} ฿!",
                )
        stake_lines.insert(0, f"💰 Stolen: <code>{steal:,} ฿</code>  |  📜 Winner Bounty: <code>+{bounty_gain:,}</code>")

    await smart_edit(
        callback,
        f"🏆 <b>RANKED /FIGHT VICTORY {end_note}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👑 <b>Victor:</b> {html.escape(winner['name'])}\n"
        f"💀 <b>Defeated:</b> {html.escape(loser['name'])}\n\n" + "\n".join(stake_lines),
    )
    await callback.answer("🏆 Ranked Victory!")