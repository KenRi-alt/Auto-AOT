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
    spd = compute_derived_stats(p)["speed"] + WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"]).get("spd_bonus", 0)
    if p.get("fruit_id") == "pika_pika": spd = int(spd * 1.40)
    elif p.get("fruit_id") == "goro_goro": spd = int(spd * 1.25)
    return spd

def build_fighter_obj(p: dict) -> dict:
    d = compute_derived_stats(p)
    w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(p["weapon_id"], p["weapon_upgrade"], p["is_black_blade"], p.get("weapon_durability", 50), p.get("weapon_max_durability", 50))
    fid, fid2 = p.get("fruit_id"), p.get("fruit_id_2")
    max_hp = int(d["max_hp"] * (1.20 if fid == "uo_uo_seiryu" else 1.0))
    armor_hp = int(max_hp * (0.25 if fid in ("bisu_bisu", "hito_hito_daibutsu") else (0.18 if fid == "bari_bari" else (0.15 if fid == "doru_doru" else 0.0))))
    dodge = d["dodge_pct"] + (18.0 if fid == "sube_sube" else (20.0 + (20.0 if p.get("haki_observation", 0) >= 3 else 0.0) if fid == "mochi_mochi" else 0.0))

    return {
        "uid": p["user_id"], "name": f"{p['epithet']} {p['character_name']}", "lv": p["level"],
        "faction": p["faction"], "bounty": p["bounty"], "hp": max_hp, "max_hp": max_hp,
        "armor_hp": armor_hp, "armor_max": armor_hp, "host_active": (fid == "bisu_bisu"),
        "blocks": 1 if fid in ("bari_bari", "nikyu_nikyu") else 0,
        "energy": d["max_energy"], "max_energy": d["max_energy"],
        "atk": int((d["atk"] + w_atk) * (1.20 if fid == "magu_magu" else 1.0)),
        "def": int(d["def"] * (1.30 if fid == "hito_hito_daibutsu" else 1.0)),
        "spd": get_pvp_speed(p), "crit": min(75.0, d["crit_pct"] + w.get("crit_bonus", 0.0)),
        "dodge": min(65.0, dodge), "will": p["will_stat"], "charges": 0, "max_charges": 5,
        "fruit_id": fid, "fruit_tier": p.get("fruit_tier", 1),
        "fruit_id_2": fid2, "fruit_tier_2": p.get("fruit_tier_2", 1),
        "weapon": w, "haki_arm": p.get("haki_armament", 0), "haki_obs": p.get("haki_observation", 0),
        "haki_conq": p.get("haki_conqueror", 0),
        "summon_name": None, "summon_hp": 0, "summon_max": 0,
        "evade_turns": 0, "disrupt_pct": 0, "momentum": 0,
        "burn_turns": 0, "burn_atk": 0, "poison_stacks": 0,
        "sealed_turns": 0, "second_wind": False,
        "revive_stocks": 2 if fid == "tori_phoenix" else (1 if fid == "goro_goro" else 0),
        "hj_despair": 0, "hj_scramble": 0, "hj_soul_pocus": 0,
        "hj_parasite": 0, "hj_paralyzed": 0, "birdcage_locked": 0, "toon_bounce": 0,
    }

def lobby_text(lob: dict) -> str:
    p1, p2 = lob["p1"], lob["p2"]
    mode = "🏆 <b>RANKED (High Stakes)</b>" if lob["ranked"] else "🎮 <b>CASUAL (Just for Fun)</b>"
    stakes = "<blockquote>• Takes 10% pocket Berries (max 500k) + Bounty &amp; Contracts.\n• Marines lock defeated Pirates in Impel Down!</blockquote>" if lob["ranked"] else "<blockquote><i>Pure pride &amp; build testing — zero losses!</i></blockquote>"
    return (
        f"⚔️ <b>CHALLENGE: /FIGHT</b>\n"
        f"▸ <b>{html.escape(p1['character_name'])}</b> (Lv.{p1['level']})  🆚  <b>{html.escape(p2['character_name'])}</b> (Lv.{p2['level']})\n"
        f"⚙️ Mode: {mode}\n{stakes}\n"
        f"<i>Waiting for {html.escape(p2['character_name'])}...</i>"
    )

def lobby_kb(fid: str, ranked: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚔️ Accept", callback_data=f"pvp:acc:{fid}", style="success"), btn("❌ Decline", callback_data=f"pvp:dec:{fid}")],
        [btn("🔄 Switch to Casual" if ranked else "🔄 Switch to Ranked 🏆", callback_data=f"pvp:tog:{fid}")],
    ])

def _fighter_line(f: dict, num: str) -> str:
    if f.get("host_active") and f.get("armor_hp", 0) > 0:
        bar = progress_bar(f["armor_hp"], f["armor_max"], 10, "▓", "░")
        stat_l = f"🍪 Biscuit Host: <code>{f['armor_hp']:,}/{f['armor_max']:,}</code> (<i>HP Hidden</i>)"
    else:
        bar = progress_bar(f["hp"], f["max_hp"], 10, "▓", "░")
        arm = f" • 🧱{f['armor_hp']:,}" if f.get("armor_hp", 0) > 0 else ""
        stat_l = f"❤️ <code>{f['hp']:,}/{f['max_hp']:,}</code> • ⚡ <code>{f['energy']}</code> • 🔥 <code>{f['charges']}/5</code>{arm}"
    blk = f" 🛡️x{f['blocks']}" if f.get("blocks", 0) > 0 else ""
    s_l = f"\n   👥 {f['summon_name']}: <code>{f['summon_hp']:,}/{f['summon_max']:,}</code>" if f.get("summon_hp", 0) > 0 else ""
    return f"{num} <b>{html.escape(f['name'])}</b> (Lv.{f['lv']}){blk}\n{stat_l}\n[{bar}]{s_l}"

def pvp_hud(b: dict) -> str:
    f1, f2 = b["f1"], b["f2"]
    cur = f1 if b["turn_uid"] == f1["uid"] else f2
    mode_tag = "🏆 RANKED" if b["ranked"] else "🎮 CASUAL"
    return (
        f"⚔️ <b>/FIGHT [{mode_tag}]</b> • Round <code>{b['turn']}</code>\n"
        f"▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n"
        f"{_fighter_line(f1, '1️⃣')}\n\n{_fighter_line(f2, '2️⃣')}\n"
        f"<blockquote>" + "\n".join(b["logs"][-4:]) + f"</blockquote>\n👉 <b>Turn:</b> <code>{html.escape(cur['name'])}</code>"
    )

def pvp_kb(b: dict, fid: str) -> InlineKeyboardMarkup:
    cur = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    if cur["hj_soul_pocus"] > 0:
        return InlineKeyboardMarkup(inline_keyboard=[
            [btn("💀 GIVE 25% HP (FEAR)", callback_data=f"pvp:hj:{fid}:soul_pay", style="danger")],
            [btn("🔥 STAND FIRM (WILL)", callback_data=f"pvp:hj:{fid}:soul_resist", style="primary")],
        ])
    if cur["hj_despair"] > 0:
        return InlineKeyboardMarkup(inline_keyboard=[
            [btn("😩 I AM WORTHLESS", callback_data=f"pvp:hj:{fid}:despair"), btn("😔 WISH I WAS A CLAM", callback_data=f"pvp:hj:{fid}:despair")],
            [btn("🏳️ Surrender", callback_data=f"pvp:surr:{fid}")],
        ])

    strike_b = btn("🧵 PARASITE: HIT SELF!", callback_data=f"pvp:hj:{fid}:selfhit", style="danger") if cur["hj_parasite"] > 0 else btn("⚔️ Strike", callback_data=f"pvp:act:{fid}:strike")
    weap_b = btn(f"🗡️ {cur['weapon']['skill_name'][:16]}", callback_data=f"pvp:act:{fid}:weapon")
    pool = [strike_b, weap_b]

    if cur["fruit_id"] and cur["fruit_id"] in FRUIT_ABILITIES:
        if cur["sealed_turns"] > 0:
            pool.append(btn("🚫 FRUIT SEALED", callback_data=f"pvp:hj:{fid}:sealed"))
        else:
            s1, ult = FRUIT_ABILITIES[cur["fruit_id"]]["sig_1"], FRUIT_ABILITIES[cur["fruit_id"]]["ult"]
            ult_ok = cur["fruit_tier"] >= ult["tier_req"] and cur["charges"] >= ult["charges"] and cur["energy"] >= ult["energy"]
            pool.append(btn(f"🍇 {s1['name'][:16]}", callback_data=f"pvp:act:{fid}:fruit_1"))
            pool.append(btn(f"🔥 {ult['name'][:16]}", callback_data=f"pvp:act:{fid}:fruit_ult", style="danger") if ult_ok else btn(f"🔒 {ult['name'][:12]} ({cur['charges']}/{ult['charges']})", callback_data=f"pvp:act:{fid}:fruit_ult"))

    if cur.get("fruit_id_2") and cur["fruit_id_2"] in FRUIT_ABILITIES and cur["sealed_turns"] == 0:
        pool.append(btn(f"🌑 {FRUIT_ABILITIES[cur['fruit_id_2']]['sig_1']['name'][:15]}", callback_data=f"pvp:act:{fid}:fruit2_1"))

    pool.append(btn("🌬️ Catch Breath", callback_data=f"pvp:act:{fid}:breathe"))
    if cur["hj_scramble"] > 0:
        random.shuffle(pool)

    rows = [pool[i:i+2] for i in range(0, len(pool), 2)]
    rows.append([btn("🚫 BIRDCAGE LOCKED", callback_data=f"pvp:hj:{fid}:sealed") if cur["birdcage_locked"] > 0 else btn("🏳️ Surrender", callback_data=f"pvp:surr:{fid}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def get_pvp(fid: str) -> dict | None:
    b = ACTIVE_PVP.get(fid)
    if not b:
        b = await db.load_session(f"pvp:{fid}")
        if b: ACTIVE_PVP[fid] = b
    return b

@router.message(Command("fight"))
async def cmd_fight(message: Message):
    uid = message.from_user.id
    parts = message.text.split()
    target_id = message.reply_to_message.from_user.id if (message.reply_to_message and message.reply_to_message.from_user) else (int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else None)
    if not target_id or target_id == uid:
        return await message.reply("⚔️ Reply to an opponent with <code>/fight</code>!")

    async with db.pool.acquire() as conn:
        p1 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
        p2 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1 AND is_banned = FALSE", target_id)
    if not p1 or not p2:
        return await message.reply("❌ Both fighters must start in DM first!")

    fid = f"{uid}_{target_id}_{int(time.time())}"
    lob = {"fid": fid, "p1": dict(p1), "p2": dict(p2), "ranked": False}
    PENDING_FIGHTS[fid] = lob
    await message.reply(lobby_text(lob), reply_markup=lobby_kb(fid, False))

@router.callback_query(F.data.startswith("pvp:tog:"))
async def cb_pvp_toggle(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob: return await callback.answer("Expired.", show_alert=True)
    if callback.from_user.id != lob["p1"]["user_id"]: return await callback.answer("Only Challenger can toggle!", show_alert=True)
    lob["ranked"] = not lob["ranked"]
    await smart_edit(callback, lobby_text(lob), reply_markup=lobby_kb(fid, lob["ranked"]))
    await callback.answer("Toggled!")

@router.callback_query(F.data.startswith("pvp:dec:"))
async def cb_pvp_decline(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob or callback.from_user.id not in (lob["p1"]["user_id"], lob["p2"]["user_id"]):
        return await callback.answer("Not yours.", show_alert=True)
    PENDING_FIGHTS.pop(fid, None)
    await smart_edit(callback, "❌ <i>Challenge declined.</i>")
    await callback.answer()

@router.callback_query(F.data.startswith("pvp:acc:"))
async def cb_pvp_accept(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.pop(fid, None)
    if not lob: return await callback.answer("Expired.", show_alert=True)
    if callback.from_user.id != lob["p2"]["user_id"]: return await callback.answer("Only target can accept!", show_alert=True)

    f1, f2 = build_fighter_obj(lob["p1"]), build_fighter_obj(lob["p2"])
    # Silent Speed Initiative — NO speed numbers or spoilers printed!
    first_uid = f1["uid"] if f1["spd"] > f2["spd"] else (f2["uid"] if f2["spd"] > f1["spd"] else random.choice([f1["uid"], f2["uid"]]))
    b = {"fid": fid, "ranked": lob["ranked"], "f1": f1, "f2": f2, "turn_uid": first_uid, "turn": 1, "logs": ["⚔️ Battle commenced!"], "finished": False}
    ACTIVE_PVP[fid] = b
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer("⚔️ Fight Start!")

@router.callback_query(F.data.startswith("pvp:surr:"))
async def cb_pvp_surr(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    b = await get_pvp(fid)
    if not b or callback.from_user.id not in (b["f1"]["uid"], b["f2"]["uid"]):
        return await callback.answer("Not in fight.", show_alert=True)
    loser = b["f1"] if callback.from_user.id == b["f1"]["uid"] else b["f2"]
    winner = b["f2"] if loser["uid"] == b["f1"]["uid"] else b["f1"]
    await finish_pvp_match(callback, b, winner, loser, surrendered=True)

@router.callback_query(F.data.startswith("pvp:hj:"))
async def cb_pvp_hijack(callback: CallbackQuery):
    _, _, fid, htype = callback.data.split(":")
    b = await get_pvp(fid)
    if not b or b["finished"]: return await callback.answer("Ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]: return await callback.answer("⏳ Wait your turn!", show_alert=True)

    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]

    if htype == "sealed": return await callback.answer("🚫 Locked by opponent's Devil Fruit!", show_alert=True)
    if htype == "despair":
        att["hj_despair"] = 0
        att["energy"] = max(0, att["energy"] - int(att["max_energy"] * 0.15))
        att["charges"] = max(0, att["charges"] - 1)
        b["logs"].append(f"👻 <b>{html.escape(att['name'])}</b> collapsed in despair (-15% ⚡)!")
    elif htype == "selfhit":
        att["hj_parasite"] = 0
        dmg, _ = calc_damage(att["atk"], 1.15, att["def"])
        att["hp"] -= dmg
        b["logs"].append(f"🧵 <b>PARASITE!</b> {html.escape(att['name'])} hit self for <code>{dmg:,}</code>!")
    elif htype == "soul_pay":
        att["hj_soul_pocus"] = 0
        loss = max(50, int(att["max_hp"] * 0.25))
        att["hp"] -= loss
        b["logs"].append(f"💀 <b>SOUL POCUS!</b> Paid <code>{loss:,} HP</code>!")
    elif htype == "soul_resist":
        att["hj_soul_pocus"] = 0
        if att["haki_conq"] > 0 or att["will"] >= 25:
            b["logs"].append(f"🔥 <b>{html.escape(att['name'])}</b> resisted Soul Pocus without fear!")
        else:
            loss = max(80, int(att["max_hp"] * 0.30))
            att["hp"] -= loss
            b["logs"].append(f"😱 Will broke! Lost <code>{loss:,} HP</code>!")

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
    if not b or b["finished"]: return await callback.answer("Ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]: return await callback.answer("⏳ Wait your turn!", show_alert=True)

    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]
    logs = []

    if att["disrupt_pct"] > 0 and action != "breathe" and random.random() * 100 < att["disrupt_pct"]:
        att["disrupt_pct"] = 0
        logs.append(f"💫 <b>DISRUPTED!</b> {html.escape(att['name'])}'s move misfired!")
    elif action == "breathe":
        rec = int(att["max_energy"] * 0.30)
        att["energy"] = min(att["max_energy"], att["energy"] + rec)
        att["charges"] = min(att["max_charges"], att["charges"] + 1)
        logs.append(f"🌬️ <b>{html.escape(att['name'])}</b> caught breath (+{rec}⚡, +1🔥).")
    else:
        mult, label, tags = 1.0, "Strike", []
        pen = 0.15 if att["haki_arm"] > 0 else 0.0
        if action == "weapon":
            w = att["weapon"]
            mult, cost, label = w["skill_mult"], w["energy_cost"], w["skill_name"]
            if att["energy"] < cost: return await callback.answer(f"⚡ Need {cost}⚡!", show_alert=True)
            att["energy"] -= cost
        elif action in ("fruit_1", "fruit_ult", "fruit2_1"):
            use_fid = att["fruit_id_2"] if action == "fruit2_1" else att["fruit_id"]
            if not use_fid or att["sealed_turns"] > 0: return await callback.answer("🚫 Sealed!", show_alert=True)
            ab = FRUIT_ABILITIES[use_fid]
            sk = ab["sig_1" if action in ("fruit_1", "fruit2_1") else "ult"]
            t_chk = att["fruit_tier_2"] if action == "fruit2_1" else att["fruit_tier"]
            if t_chk < sk["tier_req"] or att["energy"] < sk["energy"] or att["charges"] < sk["charges"]:
                return await callback.answer("🔒 Need Tier, Energy, or Charges!", show_alert=True)
            att["energy"] -= sk["energy"]
            att["charges"] -= sk["charges"]
            mult, label, tags = sk["mult"], sk["name"], sk.get("tags", [])

            hj = ab.get("ui_hijack")
            if hj == "negative_hollow": dfd["hj_despair"] = 1
            elif hj == "shambles_scramble": dfd["hj_scramble"] = 2
            elif hj == "seal_fruit": dfd["sealed_turns"] = 2
            elif hj == "soul_pocus" and action == "fruit_ult": dfd["hj_soul_pocus"] = 1
            elif hj == "parasite_lock" and action == "fruit_ult": dfd["hj_parasite"], dfd["birdcage_locked"] = 1, 3
            elif hj == "toon_rubber" and action == "fruit_ult": att["toon_bounce"] = 1

        if action != "fruit_ult":
            att["charges"] = min(att["max_charges"], att["charges"] + 1)

        if "block_1" in tags: att["blocks"] = min(4, att["blocks"] + 1)
        if "block_2" in tags: att["blocks"] = min(4, att["blocks"] + 2)
        if "armor_20" in tags or "armor_25" in tags or "armor_30" in tags:
            add_a = int(att["max_hp"] * 0.25)
            att["armor_hp"] += add_a
        if "summon_unit" in tags and att["fruit_id"] in FRUIT_ABILITIES and FRUIT_ABILITIES[att["fruit_id"]]["summon"]:
            s = FRUIT_ABILITIES[att["fruit_id"]]["summon"]
            att["summon_name"], att["summon_hp"], att["summon_max"] = s["name"], int(att["max_hp"] * s["hp_pct"]), int(att["max_hp"] * s["hp_pct"])
            logs.append(f"👥 Summoned <b>{s['name']}</b>!")

        if att["fruit_id"] == "goro_goro" and dfd["fruit_id"] == "hito_hito_nika" and att["haki_arm"] == 0:
            logs.append("⚡😂 Rubber Immunity! 0 DMG without Haki!")
        elif mult > 0:
            dodge_eff = 0.0 if "gravity_pin" in tags else (dfd["dodge"] + (30.0 if dfd["evade_turns"] > 0 else 0.0))
            if random.random() * 100 < dodge_eff:
                logs.append(f"🍃 <b>{html.escape(dfd['name'])}</b> dodged <b>{label}</b>!")
            elif dfd["blocks"] > 0 and "bypass_block" not in tags:
                dfd["blocks"] -= 1
                logs.append(f"🛡️ <b>BLOCKED</b> {label}! (Blocks left: {dfd['blocks']})")
            else:
                if "bypass_armor" in tags: pen = max(pen, 0.55)
                dmg, crit = calc_damage(att["atk"], mult, dfd["def"], pen=pen, crit_pct=att["crit"])
                if att["haki_conq"] >= 3: dmg = int(dmg * 1.35)
                if dfd["toon_bounce"] > 0:
                    dfd["toon_bounce"] = 0
                    b_dmg = int(dmg * 0.40)
                    dmg -= b_dmg
                    att["hp"] -= b_dmg
                    logs.append(f"🥁 <i>BOING!</i> Bounced <code>{b_dmg:,}</code> back!")
                if dfd["summon_hp"] > 0:
                    abs_s = min(dfd["summon_hp"], dmg)
                    dfd["summon_hp"] -= abs_s
                    dmg -= abs_s
                    if dfd["summon_hp"] <= 0: dfd["summon_name"] = None
                if dmg > 0 and dfd["armor_hp"] > 0:
                    abs_a = min(dfd["armor_hp"], dmg)
                    dfd["armor_hp"] -= abs_a
                    dmg -= abs_a
                    if dfd["armor_hp"] <= 0 and dfd["host_active"]:
                        dfd["host_active"] = False
                        logs.append("🍪💥 <b>ARMOR SHATTERED!</b> True HP exposed!")
                if dmg > 0:
                    dfd["hp"] -= dmg
                    logs.append(f"⚔️ <b>{html.escape(att['name'])}</b> {label} → <code>{dmg:,}</code>! {'💥' if crit else ''}")
                    if any(t.startswith("max_hp_") for t in tags):
                        shave = int(dmg * 0.20)
                        dfd["max_hp"] = max(1, dfd["max_hp"] - shave)
                        dfd["hp"] = min(dfd["hp"], dfd["max_hp"])
                if "disrupt_25" in tags: dfd["disrupt_pct"] = 25
                if "disrupt_35" in tags: dfd["disrupt_pct"] = 35
                if "burn_50" in tags: dfd["burn_turns"], dfd["burn_atk"] = 3, int(att["atk"] * 0.5)
                if "burn_100" in tags: dfd["burn_turns"], dfd["burn_atk"] = 3, int(att["atk"] * 1.0)
                if "poison_stack" in tags: dfd["poison_stacks"] = min(3, dfd["poison_stacks"] + 1)

    for ftr in (att, dfd):
        if ftr["hp"] <= 0 and ftr["revive_stocks"] > 0:
            ftr["revive_stocks"] -= 1
            ftr["hp"] = int(ftr["max_hp"] * (0.35 if ftr["fruit_id"] == "tori_phoenix" else 0.20))
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> REVIVED at <code>{ftr['hp']:,} HP</code>!")
        elif ftr["hp"] <= 0 and not ftr["second_wind"] and (ftr["will"] >= 20 or ftr["haki_conq"] > 0):
            ftr["second_wind"], ftr["hp"], ftr["charges"] = True, 1, min(5, ftr["charges"] + 2)
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> survived on <code>1 HP</code>!")

    if dfd["hp"] <= 0: return await finish_pvp_match(callback, b, att, dfd)
    if att["hp"] <= 0: return await finish_pvp_match(callback, b, dfd, att)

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
        await smart_edit(callback, f"🎮 <b>CASUAL /FIGHT OVER {end_note}</b>\n🏆 Winner: <b>{html.escape(winner['name'])}</b>")
        return await callback.answer("🏆 Casual Fight Over!")

    now, pair, stake_lines = time.time(), (winner["uid"], loser["uid"]), []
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

                # Marine Capture -> Impel Down + Merit
                if winner["faction"] == "marine" and l_row["faction"] in ("pirate", "revolutionary") and l_row["bounty"] >= 25000:
                    j_lv = min(5, 1 + int(l_row["bounty"] // 250000))
                    await conn.execute("UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '30 minutes') WHERE user_id = $2", j_lv, loser["uid"])
                    await conn.execute("UPDATE players SET marine_merit = marine_merit + 100 WHERE user_id = $1", winner["uid"])
                    stake_lines.append(f"⛓️ <b>CAPTURED!</b> Locked {html.escape(loser['name'])} in <b>Impel Down Lv.{j_lv}</b>!")

                # Cross Guild /hire Contract Payout!
                contracts = await conn.fetch("SELECT contract_id, hirer_id, reward_berries FROM hit_contracts WHERE target_id = $1 AND status = 'open'", loser["uid"])
                if contracts and winner["faction"] in ("bounty_hunter", "marine"):
                    total_c = sum(c["reward_berries"] for c in contracts)
                    await conn.execute("UPDATE hit_contracts SET status = 'claimed', claimed_by = $1 WHERE target_id = $2 AND status = 'open'", winner["uid"], loser["uid"])
                    await conn.execute("UPDATE players SET berries = berries + $1 WHERE user_id = $2", total_c, winner["uid"])
                    stake_lines.append(f"🎯 <b>CONTRACT CLAIMED:</b> <code>+{total_c:,} ฿</code>!")

                # Living Emperor Seat Usurpation!
                if winner["faction"] == "pirate":
                    l_seat = await conn.fetchrow("SELECT seat_key, title FROM world_seats WHERE holder_user_id = $1", loser["uid"])
                    if l_seat:
                        await conn.execute("UPDATE world_seats SET holder_user_id = $1, updated_at = NOW() WHERE seat_key = $2", winner["uid"], l_seat["seat_key"])
                        stake_lines.append(f"👑 <b>EMPEROR USURPED!</b> Claimed <b>{l_seat['title']}</b>!")

                await conn.execute("INSERT INTO world_news (category, headline) VALUES ('pvp', $1)", f"RANKED: {winner['name']} defeated {loser['name']} ({steal:,} ฿)!")
        stake_lines.insert(0, f"💰 Stolen: <code>{steal:,} ฿</code>  |  📜 Bounty: <code>+{bounty_gain:,}</code>")

    await smart_edit(
        callback,
        f"🏆 <b>RANKED VICTORY {end_note}</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n"
        f"👑 Victor: <b>{html.escape(winner['name'])}</b>\n💀 Defeated: <b>{html.escape(loser['name'])}</b>\n\n" + "\n".join(stake_lines),
    )
    await callback.answer("🏆 Ranked Victory!")