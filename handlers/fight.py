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

PENDING_FIGHTS: dict[str, dict] = {}
ACTIVE_PVP: dict[str, dict] = {}
RANKED_COOLDOWNS: dict[tuple[int, int], float] = {}

def get_pvp_speed(p: dict) -> int:
    spd = compute_derived_stats(p)["speed"]
    if p.get("fruit_id") == "pika_pika":
        spd = int(spd * 1.40)
    elif p.get("fruit_id") == "goro_goro":
        spd = int(spd * 1.25)
    return spd

def build_fighter_obj(p: dict) -> dict:
    d = compute_derived_stats(p)
    w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(p["weapon_id"], p["weapon_upgrade"], p["is_black_blade"])
    spd = get_pvp_speed(p)
    max_hp = int(d["max_hp"] * (1.20 if p.get("fruit_id") == "uo_uo_seiryu" else 1.0))
    fid = p.get("fruit_id")
    revive = 2 if fid == "tori_phoenix" else (1 if fid == "goro_goro" else 0)

    return {
        "uid": p["user_id"], "name": f"{p['epithet']} {p['character_name']}", "lv": p["level"],
        "faction": p["faction"], "bounty": p["bounty"], "hp": max_hp, "max_hp": max_hp,
        "energy": d["max_energy"], "max_energy": d["max_energy"],
        "atk": int((d["atk"] + w_atk) * (1.20 if fid == "magu_magu" else 1.0)),
        "def": int(d["def"] * (1.30 if fid == "hito_hito_daibutsu" else 1.0)),
        "spd": spd, "crit": d["crit_pct"], "dodge": d["dodge_pct"], "will": p["will_stat"],
        "charges": 0, "max_charges": 5, "fruit_id": fid, "fruit_tier": p.get("fruit_tier", 1),
        "weapon": w, "haki_arm": p.get("haki_armament", 0), "haki_obs": p.get("haki_observation", 0),
        "haki_conq": p.get("haki_conqueror", 0), "guarding": False, "parrying": False,
        "sealed_turns": 0, "second_wind": False, "revive_stocks": revive,
        # Active UI Hijack States applied ON this fighter!
        "hj_despair": 0,      # Horo Horo: buttons replaced with "I AM WORTHLESS"
        "hj_scramble": 0,     # Ope Ope ROOM: buttons shuffled + guard locked
        "hj_soul_pocus": 0,   # Soru Soru: forced Life-or-Treat modal
        "hj_parasite": 0,     # Ito Ito: Strike replaced with Hit Yourself
        "hj_paralyzed": 0,    # Goro Goro: Guard replaced with Paralyzed
        "birdcage_locked": 0, # Ito Ito: Surrender locked
        "toon_bounce": 0,     # Nika: bounces 40% burst back
    }

def lobby_text(lob: dict) -> str:
    p1, p2 = lob["p1"], lob["p2"]
    mode_txt = "🏆 <b>RANKED (High Stakes!)</b>" if lob["ranked"] else "🎮 <b>CASUAL (Just for Fun)</b>"
    stakes = "• Winner takes <code>10%</code> pocket Berries (max 500k) + Bounty!\n• Marines imprison defeated Pirates in Impel Down!" if lob["ranked"] else "• Zero Berries or Bounty lost — pure pride!"
    first = html.escape(p1["character_name"] if lob["p1_spd"] >= lob["p2_spd"] else p2["character_name"])
    return (
        f"⚔️ <b>CHALLENGE ISSUED: /FIGHT</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ <b>{html.escape(p1['character_name'])}</b> (Lv.{p1['level']} • ⚡SPD <code>{lob['p1_spd']}</code>)\n"
        f"   🆚  <b>{html.escape(p2['character_name'])}</b> (Lv.{p2['level']} • ⚡SPD <code>{lob['p2_spd']}</code>)\n\n"
        f"💨 <b>First Turn (Speed):</b> {first}\n⚙️ <b>Mode:</b> {mode_txt}\n{stakes}"
    )

def lobby_kb(fid: str, ranked: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚔️ Accept Fight", callback_data=f"pvp:acc:{fid}", style="success"), btn("❌ Decline", callback_data=f"pvp:dec:{fid}")],
        [btn("🔄 Switch to Casual" if ranked else "🔄 Switch to Ranked 🏆", callback_data=f"pvp:tog:{fid}")],
    ])

def pvp_hud(b: dict) -> str:
    f1, f2 = b["f1"], b["f2"]
    cur = f1 if b["turn_uid"] == f1["uid"] else f2
    b1, b2 = progress_bar(f1["hp"], f1["max_hp"], 10, "▓", "░"), progress_bar(f2["hp"], f2["max_hp"], 10, "▓", "░")
    mode_tag = "🏆 RANKED" if b["ranked"] else "🎮 CASUAL"
    hj_notes = []
    if cur["hj_despair"] > 0: hj_notes.append("👻 <b>NEGATIVE HOLLOW ACTIVE!</b>")
    if cur["hj_soul_pocus"] > 0: hj_notes.append("🎂 <b>SOUL POCUS: LIFE OR TREAT!</b>")
    if cur["hj_scramble"] > 0: hj_notes.append("🌀 <b>ROOM SHAMBLES: Controls Scrambled!</b>")
    if cur["sealed_turns"] > 0: hj_notes.append("🌑 <b>DARKNESS: Fruit Sealed!</b>")
    if cur["hj_parasite"] > 0: hj_notes.append("🧵 <b>PARASITE THREADS ACTIVE!</b>")
    hj_line = ("\n" + " ".join(hj_notes)) if hj_notes else ""

    return (
        f"⚔️ <b>/FIGHT [{mode_tag}]</b> • Turn <code>{b['turn']}</code>\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"1️⃣ <b>{html.escape(f1['name'])}</b> (Lv.{f1['lv']} • SPD {f1['spd']})\n"
        f"❤️ <code>{f1['hp']:,}/{f1['max_hp']:,}</code> • ⚡ <code>{f1['energy']}</code> • 🔥 <code>{f1['charges']}/5</code>\n[{b1}]\n\n"
        f"2️⃣ <b>{html.escape(f2['name'])}</b> (Lv.{f2['lv']} • SPD {f2['spd']})\n"
        f"❤️ <code>{f2['hp']:,}/{f2['max_hp']:,}</code> • ⚡ <code>{f2['energy']}</code> • 🔥 <code>{f2['charges']}/5</code>\n[{b2}]\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n" + "\n".join(b["logs"][-4:]) + f"{hj_line}\n\n👉 <b>Turn:</b> <code>{html.escape(cur['name'])}</code>"
    )

def pvp_kb(b: dict, fid: str) -> InlineKeyboardMarkup:
    cur = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]

    # HIJACK 1: Soul Pocus Forced Choice!
    if cur["hj_soul_pocus"] > 0:
        return InlineKeyboardMarkup(inline_keyboard=[
            [btn("💀 GIVE 25% HP (FEAR)", callback_data=f"pvp:hj:{fid}:soul_pay", style="danger")],
            [btn("🔥 STAND FIRM (WILL / Conqueror)", callback_data=f"pvp:hj:{fid}:soul_resist", style="primary")],
        ])

    # HIJACK 2: Negative Hollow Despair Keyboard!
    if cur["hj_despair"] > 0:
        return InlineKeyboardMarkup(inline_keyboard=[
            [btn("😩 I AM WORTHLESS", callback_data=f"pvp:hj:{fid}:despair"), btn("😔 I WISH I WAS A CLAM", callback_data=f"pvp:hj:{fid}:despair")],
            [btn("🏳️ Surrender", callback_data=f"pvp:surr:{fid}")],
        ])

    strike_btn = (
        btn("🧵 PARASITE: HIT SELF!", callback_data=f"pvp:hj:{fid}:selfhit", style="danger")
        if cur["hj_parasite"] > 0
        else btn("⚔️ Strike", callback_data=f"pvp:act:{fid}:strike")
    )
    weap_btn = btn(f"🗡️ {cur['weapon']['skill_name'][:16]}", callback_data=f"pvp:act:{fid}:weapon")
    action_pool = [strike_btn, weap_btn]

    if cur["fruit_id"] and cur["fruit_id"] in FRUIT_ABILITIES:
        if cur["sealed_turns"] > 0:
            action_pool.append(btn("🚫 FRUIT SEALED (Darkness)", callback_data=f"pvp:hj:{fid}:sealed"))
        else:
            s1, ult = FRUIT_ABILITIES[cur["fruit_id"]]["sig_1"], FRUIT_ABILITIES[cur["fruit_id"]]["ult"]
            ult_ok = cur["fruit_tier"] >= ult["tier_req"] and cur["charges"] >= ult["charges"] and cur["energy"] >= ult["energy"]
            action_pool.append(btn(f"🍇 {s1['name'][:16]}", callback_data=f"pvp:act:{fid}:fruit_1"))
            action_pool.append(
                btn(f"🔥 {ult['name'][:16]}", callback_data=f"pvp:act:{fid}:fruit_ult", style="danger")
                if ult_ok else btn(f"🔒 {ult['name'][:13]} ({cur['charges']}/{ult['charges']})", callback_data=f"pvp:act:{fid}:fruit_ult")
            )

    guard_btn = (
        btn("⚡ PARALYZED!", callback_data=f"pvp:hj:{fid}:paralyzed") if cur["hj_paralyzed"] > 0
        else (btn("💔 HEART STOLEN", callback_data=f"pvp:hj:{fid}:sealed") if cur["hj_scramble"] > 0
        else btn("🛡️ Guard", callback_data=f"pvp:act:{fid}:guard"))
    )
    parry_btn = btn("👁️ Parry", callback_data=f"pvp:act:{fid}:parry")
    action_pool.extend([guard_btn, parry_btn])

    # HIJACK 3: Ope Ope ROOM Shambles Button Scramble!
    if cur["hj_scramble"] > 0:
        random.shuffle(action_pool)

    rows = [action_pool[i:i+2] for i in range(0, len(action_pool), 2)]
    surr_btn = btn("🚫 BIRDCAGE LOCKED", callback_data=f"pvp:hj:{fid}:sealed") if cur["birdcage_locked"] > 0 else btn("🏳️ Surrender", callback_data=f"pvp:surr:{fid}")
    rows.append([surr_btn])
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def get_pvp(fid: str) -> dict | None:
    b = ACTIVE_PVP.get(fid)
    if not b:
        b = await db.load_session(f"pvp:{fid}")
        if b:
            ACTIVE_PVP[fid] = b
    return b

@router.message(Command("fight"))
async def cmd_fight(message: Message):
    uid = message.from_user.id
    parts = message.text.split()
    target_id = message.reply_to_message.from_user.id if (message.reply_to_message and message.reply_to_message.from_user) else (int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else None)
    if not target_id or target_id == uid:
        return await message.reply("⚔️ Reply to an opponent with <code>/fight</code> (or <code>/fight &lt;user_id&gt;</code>)!")

    async with db.pool.acquire() as conn:
        p1 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
        p2 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1 AND is_banned = FALSE", target_id)
    if not p1 or not p2:
        return await message.reply("❌ Both fighters must register in DM via /start first!")

    p1d, p2d = dict(p1), dict(p2)
    fid = f"{uid}_{target_id}_{int(time.time())}"
    lob = {"fid": fid, "p1": p1d, "p2": p2d, "p1_spd": get_pvp_speed(p1d), "p2_spd": get_pvp_speed(p2d), "ranked": False}
    PENDING_FIGHTS[fid] = lob
    await message.reply(lobby_text(lob), reply_markup=lobby_kb(fid, False))

@router.callback_query(F.data.startswith("pvp:tog:"))
async def cb_pvp_toggle(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob:
        return await callback.answer("Challenge expired.", show_alert=True)
    if callback.from_user.id != lob["p1"]["user_id"]:
        return await callback.answer("Only the Challenger can toggle Casual/Ranked!", show_alert=True)
    lob["ranked"] = not lob["ranked"]
    await smart_edit(callback, lobby_text(lob), reply_markup=lobby_kb(fid, lob["ranked"]))
    await callback.answer("Mode toggled!")

@router.callback_query(F.data.startswith("pvp:dec:"))
async def cb_pvp_decline(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob:
        return await callback.answer("Expired.", show_alert=True)
    if callback.from_user.id not in (lob["p1"]["user_id"], lob["p2"]["user_id"]):
        return await callback.answer("Not your fight!", show_alert=True)
    PENDING_FIGHTS.pop(fid, None)
    await smart_edit(callback, "❌ <i>Fight challenge declined.</i>")
    await callback.answer("Declined.")

@router.callback_query(F.data.startswith("pvp:acc:"))
async def cb_pvp_accept(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob:
        return await callback.answer("Challenge expired.", show_alert=True)
    if callback.from_user.id != lob["p2"]["user_id"]:
        return await callback.answer("Only the challenged player can Accept!", show_alert=True)

    PENDING_FIGHTS.pop(fid, None)
    f1, f2 = build_fighter_obj(lob["p1"]), build_fighter_obj(lob["p2"])
    if f1["spd"] > f2["spd"]:
        first_uid, init_log = f1["uid"], f"⚡ <b>{html.escape(f1['name'])}</b> is faster (SPD {f1['spd']} vs {f2['spd']}) → Turn 1!"
    elif f2["spd"] > f1["spd"]:
        first_uid, init_log = f2["uid"], f"⚡ <b>{html.escape(f2['name'])}</b> is faster (SPD {f2['spd']} vs {f1['spd']}) → Turn 1!"
    else:
        first_uid = random.choice([f1["uid"], f2["uid"]])
        wname = f1["name"] if first_uid == f1["uid"] else f2["name"]
        init_log = f"🪙 Speed Tied ({f1['spd']})! Coin flip gives <b>{html.escape(wname)}</b> Turn 1!"

    b = {"fid": fid, "ranked": lob["ranked"], "f1": f1, "f2": f2, "turn_uid": first_uid, "turn": 1, "logs": [init_log], "finished": False}
    ACTIVE_PVP[fid] = b
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer("⚔️ Fight Start!")

@router.callback_query(F.data.startswith("pvp:surr:"))
async def cb_pvp_surr(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    b = await get_pvp(fid)
    if not b or callback.from_user.id not in (b["f1"]["uid"], b["f2"]["uid"]):
        return await callback.answer("Not in this fight.", show_alert=True)
    loser = b["f1"] if callback.from_user.id == b["f1"]["uid"] else b["f2"]
    winner = b["f2"] if loser["uid"] == b["f1"]["uid"] else b["f1"]
    await finish_pvp_match(callback, b, winner, loser, surrendered=True)

@router.callback_query(F.data.startswith("pvp:hj:"))
async def cb_pvp_hijack(callback: CallbackQuery):
    _, _, fid, htype = callback.data.split(":")
    b = await get_pvp(fid)
    if not b or b["finished"]:
        return await callback.answer("Fight ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]:
        return await callback.answer("⏳ Not your turn!", show_alert=True)

    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]

    if htype == "sealed":
        return await callback.answer("🚫 Locked by opponent's Devil Fruit!", show_alert=True)
    if htype == "paralyzed":
        att["hj_paralyzed"] = 0
        b["logs"].append(f"⚡ <b>{html.escape(att['name'])}</b> was paralyzed by lightning and lost their Guard!")
    elif htype == "despair":
        att["hj_despair"] = max(0, att["hj_despair"] - 1)
        att["energy"] = max(0, att["energy"] - int(att["max_energy"] * 0.15))
        att["charges"] = max(0, att["charges"] - 1)
        b["logs"].append(f"👻 <b>{html.escape(att['name'])}</b> groaned in despair (-15% ⚡, -1🔥)!")
    elif htype == "selfhit":
        att["hj_parasite"] = 0
        dmg, _ = calc_damage(att["atk"], 1.15, att["def"], crit_pct=10.0)
        att["hp"] -= dmg
        b["logs"].append(f"🧵 <b>PARASITE!</b> {html.escape(att['name'])} sliced THEMSELVES for <code>{dmg:,}</code>!")
    elif htype == "soul_pay":
        att["hj_soul_pocus"] = 0
        loss = max(50, int(att["max_hp"] * 0.25))
        att["hp"] -= loss
        b["logs"].append(f"💀 <b>SOUL POCUS!</b> Paid <code>{loss:,} HP</code> in sheer terror!")
    elif htype == "soul_resist":
        att["hj_soul_pocus"] = 0
        if att["haki_conq"] > 0 or att["will"] >= 25:
            b["logs"].append(f"🔥 <b>{html.escape(att['name'])}</b> STOOD FIRM against Soul Pocus! Zero fear!")
        else:
            loss = max(80, int(att["max_hp"] * 0.30))
            att["hp"] -= loss
            b["logs"].append(f"😱 Willpower broke! Soul Pocus tore <code>{loss:,} HP</code>!")

    if att["hp"] <= 0:
        return await finish_pvp_match(callback, b, dfd, att)

    b["turn"] += 1
    b["turn_uid"] = dfd["uid"]
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer()

@router.callback_query(F.data.startswith("pvp:act:"))
async def cb_pvp_act(callback: CallbackQuery):
    _, _, fid, action = callback.data.split(":")
    b = await get_pvp(fid)
    if not b or b["finished"]:
        return await callback.answer("Fight ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]:
        return await callback.answer("⏳ Wait for your opponent's turn!", show_alert=True)

    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]
    att["guarding"], att["parrying"] = False, False
    logs = []

    if action == "guard":
        att["guarding"] = True
        rec = int(att["max_energy"] * 0.25)
        att["energy"] = min(att["max_energy"], att["energy"] + rec)
        att["charges"] = min(att["max_charges"], att["charges"] + 2)
        logs.append(f"🛡️ <b>{html.escape(att['name'])}</b> guarded (+{rec}⚡, +2🔥)!")
    elif action == "parry":
        att["parrying"] = True
        logs.append(f"👁️ <b>{html.escape(att['name'])}</b> readies Observation Parry!")
    else:
        mult, cost, label = 1.0, 0, "Strike"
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
            ab = FRUIT_ABILITIES[att["fruit_id"]]
            sk = ab["sig_1" if action == "fruit_1" else "ult"]
            if att["fruit_tier"] < sk["tier_req"] or att["energy"] < sk["energy"] or att["charges"] < sk["charges"]:
                return await callback.answer("🔒 Insufficient Tier, Energy, or Charges!", show_alert=True)
            att["energy"] -= sk["energy"]
            att["charges"] -= sk["charges"]
            mult, label = sk["mult"], sk["name"]

            # APPLY DEVIL FRUIT TELEGRAM UI BUTTON HIJACKS!
            hj = ab.get("ui_hijack")
            if hj == "negative_hollow":
                dfd["hj_despair"] = 1
                logs.append("👻 <b>UI HIJACK:</b> Enemy buttons turned into Despair!")
            elif hj == "shambles_scramble":
                dfd["hj_scramble"] = 2
                logs.append("🌀 <b>ROOM SHAMBLES:</b> Enemy controls scrambled & Guard stolen!")
            elif hj == "seal_fruit":
                dfd["sealed_turns"] = 2
                logs.append("🌑 <b>DARKNESS:</b> Enemy Devil Fruit buttons SEALED!")
            elif hj == "soul_pocus" and action == "fruit_ult":
                dfd["hj_soul_pocus"] = 1
                logs.append("🎂 <b>SOUL POCUS:</b> Forced Life-or-Treat popup!")
            elif hj == "parasite_lock" and action == "fruit_ult":
                dfd["hj_parasite"] = 1
                dfd["birdcage_locked"] = 3
                logs.append("🧵 <b>BIRDCAGE & PARASITE:</b> Surrender locked & Strike hijacked!")
            elif hj == "paralyze_shock":
                dfd["hj_paralyzed"] = 1
                logs.append("⚡ <b>SHOCKED:</b> Enemy Guard replaced with Paralyzed!")
            elif hj == "toon_rubber" and action == "fruit_ult":
                att["toon_bounce"] = 1
                logs.append("🥁 <b>DRUMS OF LIBERATION:</b> Next enemy burst bounces back!")

        if action != "fruit_ult":
            att["charges"] = min(att["max_charges"], att["charges"] + 1)

        if dfd["parrying"] and action in ("weapon", "fruit_1", "fruit_ult"):
            c_dmg, _ = calc_damage(dfd["atk"], 1.5, att["def"], pen=0.20, crit_pct=dfd["crit"])
            att["hp"] = max(0, att["hp"] - c_dmg)
            logs.append(f"⚡ <b>PARRIED!</b> {html.escape(dfd['name'])} countered for <code>{c_dmg:,}</code>!")
        elif att["fruit_id"] == "goro_goro" and dfd["fruit_id"] == "hito_hito_nika" and att["haki_arm"] == 0:
            logs.append("⚡😂 <b>RUBBER IMMUNITY!</b> Lightning did <code>0 DMG</code> without Armament Haki!")
        else:
            if random.random() * 100 < dfd["dodge"]:
                logs.append(f"🍃 <b>{html.escape(dfd['name'])}</b> dodged <b>{label}</b>!")
            else:
                dmg, crit = calc_damage(att["atk"], mult, dfd["def"], pen=pen, crit_pct=att["crit"])
                if att["haki_conq"] >= 3:
                    dmg = int(dmg * 1.35)
                if dfd["guarding"]:
                    dmg = max(1, int(dmg * 0.30))
                if dfd["toon_bounce"] > 0:
                    dfd["toon_bounce"] = 0
                    bounce = int(dmg * 0.40)
                    dmg -= bounce
                    att["hp"] -= bounce
                    logs.append(f"🥁 <i>BOING!</i> Bounced <code>{bounce:,}</code> DMG back!")
                dfd["hp"] -= dmg
                logs.append(f"⚔️ <b>{html.escape(att['name'])}</b> <b>{label}</b> → <code>{dmg:,}</code>! {'💥' if crit else ''}")

    for ftr in (att, dfd):
        if ftr["hp"] <= 0 and ftr["revive_stocks"] > 0:
            ftr["revive_stocks"] -= 1
            ftr["hp"] = int(ftr["max_hp"] * (0.35 if ftr["fruit_id"] == "tori_phoenix" else 0.20))
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> REVIVED at <code>{ftr['hp']:,} HP</code>!")
        elif ftr["hp"] <= 0 and not ftr["second_wind"] and (ftr["will"] >= 20 or ftr["haki_conq"] > 0):
            ftr["second_wind"] = True
            ftr["hp"] = 1
            ftr["charges"] = min(5, ftr["charges"] + 2)
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> survived on <code>1 HP</code>!")

    if dfd["hp"] <= 0:
        return await finish_pvp_match(callback, b, att, dfd)
    if att["hp"] <= 0:
        return await finish_pvp_match(callback, b, dfd, att)

    att["sealed_turns"] = max(0, att["sealed_turns"] - 1)
    att["hj_scramble"] = max(0, att["hj_scramble"] - 1)
    att["birdcage_locked"] = max(0, att["birdcage_locked"] - 1)
    b["turn"] += 1
    b["turn_uid"] = dfd["uid"]
    b["logs"].extend(logs)
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer()

async def finish_pvp_match(callback: CallbackQuery, b: dict, winner: dict, loser: dict, surrendered: bool = False):
    b["finished"] = True
    ACTIVE_PVP.pop(b["fid"], None)
    await db.delete_session(f"pvp:{b['fid']}")
    end_note = "🏳️ (Surrender)" if surrendered else "💥 (KO!)"

    if not b["ranked"]:
        await smart_edit(
            callback,
            f"🎮 <b>CASUAL /FIGHT OVER {end_note}</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏆 <b>Winner:</b> {html.escape(winner['name'])}\n<i>Just for fun — zero stakes!</i>",
        )
        return await callback.answer("🏆 Casual Fight Over!")

    now = time.time()
    pair = (winner["uid"], loser["uid"])
    stake_lines = []
    if now < RANKED_COOLDOWNS.get(pair, 0):
        stake_lines.append("🛡️ <i>24h Repeat-Opponent Cap: Glory only.</i>")
    else:
        RANKED_COOLDOWNS[pair] = now + 86400
        async with db.pool.acquire() as conn:
            l_row = await conn.fetchrow("SELECT berries, bounty, faction FROM players WHERE user_id = $1", loser["uid"])
            steal = min(500_000, max(0, l_row["berries"] // 10))
            bounty_gain = 15000 + (loser["lv"] * 500)
            async with conn.transaction():
                await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", steal, loser["uid"])
                await conn.execute("UPDATE players SET berries = berries + $1, bounty = bounty + $2 WHERE user_id = $3", steal, bounty_gain, winner["uid"])
                if winner["faction"] == "marine" and l_row["faction"] == "pirate" and l_row["bounty"] >= 50000:
                    j_lv = min(5, 1 + int(l_row["bounty"] // 250000))
                    await conn.execute("UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '30 minutes') WHERE user_id = $2", j_lv, loser["uid"])
                    stake_lines.append(f"⛓️ <b>CAPTURED!</b> Locked {html.escape(loser['name'])} in <b>Impel Down Lv.{j_lv}</b>!")
                await conn.execute("INSERT INTO world_news (category, headline) VALUES ('pvp', $1)", f"RANKED: {winner['name']} beat {loser['name']} ({steal:,} ฿)!")
        stake_lines.insert(0, f"💰 Stolen: <code>{steal:,} ฿</code>  |  📜 Bounty: <code>+{bounty_gain:,}</code>")

    await smart_edit(
        callback,
        f"🏆 <b>RANKED VICTORY {end_note}</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"👑 <b>Victor:</b> {html.escape(winner['name'])}\n💀 <b>Defeated:</b> {html.escape(loser['name'])}\n\n" + "\n".join(stake_lines),
    )
    await callback.answer("🏆 Ranked Victory!")