import html
import random
import time
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.abil_fruits import FRUIT_ABILITIES
from game.abil_haki import ACTIVE_HAKI_MOVES
from game.characters import compute_derived_stats
from game.combat import LOGIA_FRUITS, calc_damage
from game.effects import apply_ladder_stack, get_status_modifiers, trigger_stage3_shatter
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
        "energy": 200, "max_energy": 200, "sta_discount": d["sta_discount"],
        "atk": int((d["atk"] + w_atk) * (1.20 if fid == "magu_magu" else 1.0)),
        "def": int(d["def"] * (1.30 if fid == "hito_hito_daibutsu" else 1.0)),
        "spd": get_pvp_speed(p), "crit": min(75.0, d["crit_pct"] + w.get("crit_bonus", 0.0)),
        "dodge": min(65.0, dodge), "will": p["will_stat"],
        "fruit_id": fid, "fruit_tier": p.get("fruit_tier", 1), "fruit_id_2": fid2, "fruit_tier_2": p.get("fruit_tier_2", 1),
        "weapon": w, "weapon_ore": p.get("weapon_ore"),
        "haki_arm": p.get("haki_armament", 0), "haki_obs": p.get("haki_observation", 0), "haki_conq": p.get("haki_conqueror", 0),
        "mv_cds": [0, 0, 0, 0, 0], "hk_cds": {}, "koka_turns": 0, "fs_turns": 0, "acoc_turns": 0,
        "summon_name": None, "summon_hp": 0, "summon_max": 0, "evade_turns": 0, "momentum": 0,
        "ladders": {}, "cc_immunity": {}, "dehydration_turns": 0, "blind_turns": 0, "gravity_turns": 0,
        "petrify_turns": 0, "silence_turns": 0, "terror_turns": 0, "confusion_turns": 0, "trauma_turns": 0,
        "second_wind": False, "revive_stocks": 2 if fid == "tori_phoenix" else (1 if fid == "goro_goro" else 0),
        "hj_despair": 0, "hj_scramble": 0, "hj_soul_pocus": 0, "hj_parasite": 0, "birdcage_locked": 0, "toon_bounce": 0,
    }

def lobby_text(lob: dict) -> str:
    p1, p2 = lob["p1"], lob["p2"]
    mode = "🏆 <b>RANKED (High Stakes)</b>" if lob["ranked"] else "🎮 <b>CASUAL (Just for Fun)</b>"
    stakes = "<blockquote>• Steals 10% pocket Berries (max 500k) + Bounty &amp; Contracts.\n• Marines lock defeated Pirates in Impel Down!</blockquote>" if lob["ranked"] else "<blockquote><i>Pure pride &amp; build testing — zero stakes!</i></blockquote>"
    return (
        f"⚔️ <b>CHALLENGE: /FIGHT</b>\n───────────────\n"
        f"▸ <b>{html.escape(p1['character_name'])}</b> (Lv.{p1['level']})  🆚  <b>{html.escape(p2['character_name'])}</b> (Lv.{p2['level']})\n"
        f"⚙️ Mode: {mode}\n{stakes}\n<i>Waiting for {html.escape(p2['character_name'])}...</i>"
    )

def lobby_kb(fid: str, ranked: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚔️ Accept", callback_data=f"pvp:acc:{fid}", style="success"), btn("❌ Decline", callback_data=f"pvp:dec:{fid}")],
        [btn("🔄 Switch to Casual" if ranked else "🔄 Switch to Ranked 🏆", callback_data=f"pvp:tog:{fid}")],
    ])

def _fighter_line(f: dict, num: str) -> str:
    if f.get("host_active") and f.get("armor_hp", 0) > 0:
        bar = progress_bar(f["armor_hp"], f["armor_max"], 10, "▓", "░")
        stat_l = f"🍪 Host Armor: <code>{f['armor_hp']:,}/{f['armor_max']:,}</code> (<i>HP Hidden</i>)"
    else:
        bar = progress_bar(f["hp"], f["max_hp"], 10, "▓", "░")
        arm = f" • 🧱{f['armor_hp']:,}" if f.get("armor_hp", 0) > 0 else ""
        stat_l = f"❤️ <code>{f['hp']:,}/{f['max_hp']:,}</code> • ⚡ <code>{f['energy']}/200</code>{arm}"
    tags = " ".join(f"{'❄️' if k=='hypothermia' else ('🔥' if k=='scorch' else ('☠️' if k=='toxin' else ('⚡' if k=='overcharge' else '🩸')))}S{v}" for k, v in f.get("ladders", {}).items() if v > 0)
    blk = f" 🛡️x{f['blocks']}" if f.get("blocks", 0) > 0 else ""
    s_l = f"\n   👥 {f['summon_name']}: <code>{f['summon_hp']:,}</code>" if f.get("summon_hp", 0) > 0 else ""
    return f"{num} <b>{html.escape(f['name'])}</b> (Lv.{f['lv']}){blk} {tags}\n{stat_l}\n[{bar}]{s_l}"

def pvp_hud(b: dict) -> str:
    f1, f2 = b["f1"], b["f2"]
    cur = f1 if b["turn_uid"] == f1["uid"] else f2
    mode_tag = "🏆 RANKED" if b["ranked"] else "🎮 CASUAL"
    return (
        f"⚔️ <b>/FIGHT [{mode_tag}]</b> • Round <code>{b['turn']}</code>\n"
        f"───────────────\n"
        f"{_fighter_line(f1, '1️⃣')}\n\n{_fighter_line(f2, '2️⃣')}\n"
        f"<blockquote>" + "\n".join(b["logs"][-4:]) + f"</blockquote>\n👉 <b>Turn:</b> <code>{html.escape(cur['name'])}</code>"
    )

def pvp_kb(b: dict, fid: str, submenu: str = "main") -> InlineKeyboardMarkup:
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

    if submenu == "fruit" and cur.get("fruit_id") in FRUIT_ABILITIES and cur["silence_turns"] == 0:
        ab = FRUIT_ABILITIES[cur["fruit_id"]]
        rows = []
        for idx, mv in enumerate(ab["moves"]):
            cd = cur["mv_cds"][idx]
            cost = max(6, int(mv["stamina"] * (1.0 - cur["sta_discount"])))
            lbl = f"🔒 {mv['name'][:16]} (T{mv['tier_req']})" if cur["fruit_tier"] < mv["tier_req"] else (f"⏳ {mv['name'][:15]} ({cd}r)" if cd > 0 else f"🍇 {mv['name'][:17]} ({cost}⚡)")
            rows.append([btn(lbl, callback_data=f"pvp:act:{fid}:mv:{idx}")])
        rows.append([btn("🔙 Back", callback_data=f"pvp:menu:{fid}:main")])
        return InlineKeyboardMarkup(inline_keyboard=rows)

    if submenu == "haki":
        rows = []
        bmap = {"armament": cur["haki_arm"], "observation": cur["haki_obs"], "conqueror": cur["haki_conq"]}
        for hk_id, hk in ACTIVE_HAKI_MOVES.items():
            if bmap[hk["branch"]] >= hk["req_tier"]:
                cd = cur["hk_cds"].get(hk_id, 0)
                lbl = f"⏳ {hk['name'][:15]} ({cd}r)" if cd > 0 else f"{hk['name'][:17]} ({hk['stamina']}⚡)"
                rows.append([btn(lbl, callback_data=f"pvp:act:{fid}:hk:{hk_id}")])
        rows.append([btn("🔙 Back", callback_data=f"pvp:menu:{fid}:main")])
        return InlineKeyboardMarkup(inline_keyboard=rows)

    strike_b = btn("🧵 PARASITE: HIT SELF!", callback_data=f"pvp:hj:{fid}:selfhit", style="danger") if cur["hj_parasite"] > 0 else btn("⚔️ Strike (+18⚡)", callback_data=f"pvp:act:{fid}:strike")
    w = cur["weapon"]
    w_cost = max(8, int((w["energy_cost"] * 0.45) * (1.0 - cur["sta_discount"])))
    weap_b = btn(f"🗡️ {w['skill_name'][:14]} ({w_cost}⚡)", callback_data=f"pvp:act:{fid}:weapon")
    pool = [strike_b, weap_b]

    if cur.get("fruit_id") in FRUIT_ABILITIES:
        pool.append(btn("🚫 FRUIT SEALED", callback_data=f"pvp:hj:{fid}:sealed") if cur["silence_turns"] > 0 else btn("🍇 Devil Fruit (5)", callback_data=f"pvp:menu:{fid}:fruit", style="primary"))
    if cur["haki_arm"] > 0 or cur["haki_obs"] > 0 or cur["haki_conq"] > 0:
        pool.append(btn("⚡ Haki Arts", callback_data=f"pvp:menu:{fid}:haki"))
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
    tid = message.reply_to_message.from_user.id if (message.reply_to_message and message.reply_to_message.from_user) else (int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else None)
    if not tid or tid == uid:
        return await message.reply("⚔️ Reply to an opponent with <code>/fight</code>!")
    async with db.pool.acquire() as conn:
        p1 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
        p2 = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1 AND is_banned = FALSE", tid)
    if not p1 or not p2: return await message.reply("❌ Both fighters must start in DM first!")
    fid = f"{uid % 100000}_{int(time.time()) % 100000}"  # Compact 11-byte ID (always <64B!)
    lob = {"fid": fid, "p1": dict(p1), "p2": dict(p2), "ranked": False}
    PENDING_FIGHTS[fid] = lob
    await message.reply(lobby_text(lob), reply_markup=lobby_kb(fid, False))

@router.callback_query(F.data.startswith("pvp:tog:"))
async def cb_pvp_toggle(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob: return await callback.answer("Expired.", show_alert=True)
    if callback.from_user.id != lob["p1"]["user_id"]: return await callback.answer("Challenger only!", show_alert=True)
    lob["ranked"] = not lob["ranked"]
    await smart_edit(callback, lobby_text(lob), reply_markup=lobby_kb(fid, lob["ranked"]))
    await callback.answer("Mode toggled!")

@router.callback_query(F.data.startswith("pvp:dec:"))
async def cb_pvp_decline(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    lob = PENDING_FIGHTS.get(fid)
    if not lob or callback.from_user.id not in (lob["p1"]["user_id"], lob["p2"]["user_id"]): return await callback.answer("Not yours.", show_alert=True)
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
    first_uid = f1["uid"] if f1["spd"] > f2["spd"] else (f2["uid"] if f2["spd"] > f1["spd"] else random.choice([f1["uid"], f2["uid"]]))
    b = {"fid": fid, "ranked": lob["ranked"], "f1": f1, "f2": f2, "turn_uid": first_uid, "turn": 1, "logs": ["⚔️ Combat commenced!"], "finished": False}
    ACTIVE_PVP[fid] = b
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer("⚔️ Fight Start!")

@router.callback_query(F.data.startswith("pvp:menu:"))
async def cb_pvp_menu(callback: CallbackQuery):
    _, _, fid, sub = callback.data.split(":")
    b = await get_pvp(fid)
    if not b or b["finished"]: return await callback.answer("Ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]: return await callback.answer("⏳ Wait your turn!", show_alert=True)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=pvp_kb(b, fid, sub))

@router.callback_query(F.data.startswith("pvp:surr:"))
async def cb_pvp_surr(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    b = await get_pvp(fid)
    if not b or callback.from_user.id not in (b["f1"]["uid"], b["f2"]["uid"]): return await callback.answer("Not in fight.", show_alert=True)
    loser = b["f1"] if callback.from_user.id == b["f1"]["uid"] else b["f2"]
    winner = b["f2"] if loser["uid"] == b["f1"]["uid"] else b["f1"]
    await finish_pvp_match(callback, b, winner, loser, surrendered=True)

@router.callback_query(F.data.startswith("pvp:hj:"))
async def cb_pvp_hijack(callback: CallbackQuery):
    _, _, fid, htype = callback.data.split(":")
    b = await get_pvp(fid)
    if not b or b["finished"]: return await callback.answer("Ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]: return await callback.answer("⏳ Not your turn!", show_alert=True)
    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]
    if htype == "sealed": return await callback.answer("🚫 Locked!", show_alert=True)
    if htype == "despair":
        att["hj_despair"] = 0; att["energy"] = max(0, att["energy"] - 30)
        b["logs"].append(f"👻 <b>{html.escape(att['name'])}</b> lost 30⚡ in despair!")
    elif htype == "selfhit":
        att["hj_parasite"] = 0
        dmg, _ = calc_damage(att["atk"], 1.15, att["def"])
        att["hp"] -= dmg
        b["logs"].append(f"🧵 <b>PARASITE!</b> {html.escape(att['name'])} struck self for <code>{dmg:,}</code>!")
    elif htype == "soul_pay":
        att["hj_soul_pocus"] = 0; loss = max(80, int(att["max_hp"] * 0.25)); att["hp"] -= loss
        b["logs"].append(f"💀 <b>SOUL POCUS!</b> Paid <code>{loss:,} HP</code>!")
    elif htype == "soul_resist":
        att["hj_soul_pocus"] = 0
        if att["haki_conq"] > 0 or att["will"] >= 25: b["logs"].append(f"🔥 <b>{html.escape(att['name'])}</b> stood firm vs Soul Pocus!")
        else:
            loss = max(120, int(att["max_hp"] * 0.30)); att["hp"] -= loss
            b["logs"].append(f"😱 Will broke! Lost <code>{loss:,} HP</code>!")
    if att["hp"] <= 0: return await finish_pvp_match(callback, b, dfd, att)
    b["turn"] += 1; b["turn_uid"] = dfd["uid"]
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer()

@router.callback_query(F.data.startswith("pvp:act:"))
async def cb_pvp_act(callback: CallbackQuery):
    parts = callback.data.split(":")
    fid, action = parts[2], ":".join(parts[3:])
    b = await get_pvp(fid)
    if not b or b["finished"]: return await callback.answer("Ended.", show_alert=True)
    if callback.from_user.id != b["turn_uid"]: return await callback.answer("⏳ Wait your turn!", show_alert=True)

    att = b["f1"] if b["turn_uid"] == b["f1"]["uid"] else b["f2"]
    dfd = b["f2"] if att["uid"] == b["f1"]["uid"] else b["f1"]
    a_mods, d_mods = get_status_modifiers(att), get_status_modifiers(dfd)
    logs = []

    if a_mods["skip_turn"] and action != "hk:haki_flare":
        logs.append(f"❄️🪨 <b>{html.escape(att['name'])}</b> is incapacitated and lost their turn!")
    elif action == "breathe":
        rec = int(42 * a_mods["sta_regen_mult"])
        att["energy"] = min(200, att["energy"] + rec)
        logs.append(f"🌬️ <b>{html.escape(att['name'])}</b> recovered <code>+{rec}⚡</code>.")
    elif action.startswith("hk:"):
        hk_id = action.split(":")[1]
        hk = ACTIVE_HAKI_MOVES.get(hk_id)
        if not hk or att["hk_cds"].get(hk_id, 0) > 0: return await callback.answer("⏳ Haki on cooldown!", show_alert=True)
        bmap = {"armament": att["haki_arm"], "observation": att["haki_obs"], "conqueror": att["haki_conq"]}
        if bmap[hk["branch"]] < hk["req_tier"] or att["energy"] < hk["stamina"]: return await callback.answer("🔒 Insufficient Haki/Stamina!", show_alert=True)
        att["energy"] -= hk["stamina"]; att["hk_cds"][hk_id] = hk["cooldown"]
        if hk_id == "haki_flare":
            att["ladders"].clear(); att["petrify_turns"] = 0; att["hp"] = max(1, att["hp"] - int(att["max_hp"] * 0.03))
            logs.append(f"🔥 <b>HAKI FLARE!</b> {html.escape(att['name'])} shattered restraints!")
        elif hk_id == "haki_koka": att["koka_turns"] = 3; logs.append(f"🛡️ {html.escape(att['name'])} coated in Koka!")
        elif hk_id == "haki_futuresight": att["fs_turns"] = 2; logs.append(f"👁️ {html.escape(att['name'])} activated Future Sight!")
        elif hk_id == "haki_acoc": att["acoc_turns"] = 3; logs.append(f"⚡👑 {html.escape(att['name'])} infused Conqueror's!")
        else:
            dmg, _ = calc_damage(att["atk"], hk["mult"], dfd["def"], pen=1.0 if hk_id == "haki_ryuo" else 0.35)
            dfd["hp"] -= dmg
            logs.append(f"{hk['name']} → <code>{dmg:,}</code>!")
    else:
        mult, label, tags = 1.0, "Strike", []
        pen = 0.20 if (att["koka_turns"] > 0 or att["haki_arm"] > 0) else 0.0
        if action == "strike":
            att["energy"] = min(200, att["energy"] + int(18 * a_mods["sta_regen_mult"]))
        elif action == "weapon":
            w = att["weapon"]
            cost = max(8, int((w["energy_cost"] * 0.45) * (1.0 - att["sta_discount"])))
            if att["energy"] < cost: return await callback.answer(f"⚡ Need {cost}⚡!", show_alert=True)
            att["energy"] -= cost; mult, label = w["skill_mult"], w["skill_name"]
        elif action.startswith("mv:"):
            idx = int(action.split(":")[1])
            if not att["fruit_id"] or att["silence_turns"] > 0: return await callback.answer("🚫 Sealed!", show_alert=True)
            mv = FRUIT_ABILITIES[att["fruit_id"]]["moves"][idx]
            if att["fruit_tier"] < mv["tier_req"] or att["mv_cds"][idx] > 0 or att["energy"] < mv["stamina"]:
                return await callback.answer("🔒 Need Tier, CD, or Stamina!", show_alert=True)
            att["energy"] -= mv["stamina"]; att["mv_cds"][idx] = mv["cd"]
            mult, label, tags = mv["mult"], mv["name"], mv["tags"]
            hj = FRUIT_ABILITIES[att["fruit_id"]].get("ui_hijack")
            if hj == "negative_hollow" and idx >= 2: dfd["hj_despair"] = 1
            elif hj == "shambles_scramble" and idx >= 1: dfd["hj_scramble"] = 2
            elif hj == "seal_fruit" and idx >= 2: dfd["silence_turns"] = 2
            elif hj == "soul_pocus" and idx == 4: dfd["hj_soul_pocus"] = 1
            elif hj == "parasite_lock" and idx == 4: dfd["hj_parasite"], dfd["birdcage_locked"] = 1, 3
            elif hj == "toon_rubber" and idx == 4: att["toon_bounce"] = 1

        if mult > 0:
            if dfd["fs_turns"] > 0 and att["acoc_turns"] == 0:
                dfd["fs_turns"] -= 1
                logs.append(f"👁️ <b>{html.escape(dfd['name'])}</b> foresaw &amp; evaded {label}!")
            elif dfd["fruit_id"] in LOGIA_FRUITS and att["haki_arm"] == 0 and att["koka_turns"] == 0 and dfd["energy"] >= 10:
                dfd["energy"] -= 10
                logs.append(f"🧊💨 <b>{html.escape(dfd['name'])}</b> Logia-reformed (0 DMG • -10⚡)!")
            elif dfd["blocks"] > 0 and "bypass_block" not in tags:
                dfd["blocks"] -= 1
                logs.append(f"🛡️ <b>BLOCKED</b> {label}!")
            else:
                dmg, crit = calc_damage(int(att["atk"] * a_mods["atk_mult"]), mult, int(dfd["def"] * d_mods["def_mult"]), pen=pen, crit_pct=att["crit"])
                if att["acoc_turns"] > 0: dmg = int(dmg * 1.40)
                if dfd["summon_hp"] > 0:
                    abs_s = min(dfd["summon_hp"], dmg); dfd["summon_hp"] -= abs_s; dmg -= abs_s
                    if dfd["summon_hp"] <= 0: dfd["summon_name"] = None
                if dmg > 0 and dfd["armor_hp"] > 0:
                    abs_a = min(dfd["armor_hp"], dmg); dfd["armor_hp"] -= abs_a; dmg -= abs_a
                    if dfd["armor_hp"] <= 0 and dfd["host_active"]: dfd["host_active"] = False; logs.append("🍪💥 <b>HOST SHATTERED!</b>")
                if dmg > 0:
                    dfd["hp"] -= dmg
                    logs.append(f"⚔️ <b>{html.escape(att['name'])}</b> {label} → <code>{dmg:,}</code>! {'💥' if crit else ''}")
                for t in tags:
                    if t.startswith("lad_hypo_"): apply_ladder_stack(dfd, "hypothermia", int(t[-1]), logs)
                    elif t.startswith("lad_scorch_"): apply_ladder_stack(dfd, "scorch", int(t[-1]), logs)
                    elif t.startswith("lad_toxin_"): apply_ladder_stack(dfd, "toxin", int(t[-1]), logs)
                    elif t.startswith("lad_volt_"): apply_ladder_stack(dfd, "overcharge", int(t[-1]), logs)
                    elif t.startswith("lad_bleed_"): apply_ladder_stack(dfd, "hemorrhage", int(t[-1]), logs)
                    elif t == "instant_freeze_check": apply_ladder_stack(dfd, "hypothermia", 3 if dfd.get("ladders", {}).get("hypothermia", 0) >= 1 else 2, logs)
                    elif t == "petrify_1": dfd["petrify_turns"] = 1; logs.append("🪨 Petrified!")

    if d_mods["dot"] > 0 and dfd["hp"] > 0:
        dfd["hp"] = max(0, dfd["hp"] - d_mods["dot"])
    for ftr in (att, dfd):
        if ftr["hp"] <= 0 and ftr["revive_stocks"] > 0:
            ftr["revive_stocks"] -= 1; ftr["hp"] = int(ftr["max_hp"] * 0.35)
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> REVIVED!")
        elif ftr["hp"] <= 0 and not ftr["second_wind"] and (ftr["will"] >= 20 or ftr["haki_conq"] > 0):
            ftr["second_wind"], ftr["hp"] = True, 1
            logs.append(f"🔥 <b>{html.escape(ftr['name'])}</b> survived on <code>1 HP</code>!")

    if dfd["hp"] <= 0: return await finish_pvp_match(callback, b, att, dfd)
    if att["hp"] <= 0: return await finish_pvp_match(callback, b, dfd, att)

    att["energy"] = min(200, att["energy"] + 15)
    att["mv_cds"] = [max(0, c - 1) for c in att["mv_cds"]]
    att["hk_cds"] = {k: max(0, v - 1) for k, v in att["hk_cds"].items()}
    for k in ("koka_turns", "acoc_turns", "silence_turns", "hj_scramble", "birdcage_locked", "petrify_turns"):
        att[k] = max(0, att[k] - 1)
    b["turn"] += 1; b["turn_uid"] = dfd["uid"]; b["logs"].extend(logs)
    await db.save_session(f"pvp:{fid}", b)
    await smart_edit(callback, pvp_hud(b), reply_markup=pvp_kb(b, fid))
    await callback.answer()

async def finish_pvp_match(callback: CallbackQuery, b: dict, winner: dict, loser: dict, surrendered: bool = False):
    b["finished"] = True; ACTIVE_PVP.pop(b["fid"], None); await db.delete_session(f"pvp:{b['fid']}")
    end_note = "🏳️ (Surrender)" if surrendered else "💥 (KO!)"
    if not b["ranked"]:
        await smart_edit(callback, f"🎮 <b>CASUAL /FIGHT OVER {end_note}</b>\n🏆 Winner: <b>{html.escape(winner['name'])}</b>")
        return await callback.answer("🏆 Over!")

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
                if winner["faction"] == "marine" and l_row["faction"] in ("pirate", "revolutionary") and l_row["bounty"] >= 25000:
                    j_lv = min(5, 1 + int(l_row["bounty"] // 250000))
                    await conn.execute("UPDATE players SET jail_level = $1, jail_until = NOW() + ($1 * INTERVAL '30 minutes') WHERE user_id = $2", j_lv, loser["uid"])
                    await conn.execute("UPDATE players SET marine_merit = marine_merit + 100 WHERE user_id = $1", winner["uid"])
                    stake_lines.append(f"⛓️ <b>CAPTURED!</b> Locked {html.escape(loser['name'])} in <b>Impel Down Lv.{j_lv}</b>!")
                contracts = await conn.fetch("SELECT reward_berries FROM hit_contracts WHERE target_id = $1 AND status = 'open'", loser["uid"])
                if contracts and winner["faction"] in ("bounty_hunter", "marine"):
                    total_c = sum(c["reward_berries"] for c in contracts)
                    await conn.execute("UPDATE hit_contracts SET status = 'claimed', claimed_by = $1 WHERE target_id = $2 AND status = 'open'", winner["uid"], loser["uid"])
                    await conn.execute("UPDATE players SET berries = berries + $1 WHERE user_id = $2", total_c, winner["uid"])
                    stake_lines.append(f"🎯 <b>CONTRACT CLAIMED:</b> <code>+{total_c:,} ฿</code>!")
                if winner["faction"] == "pirate":
                    l_seat = await conn.fetchrow("SELECT seat_key, title FROM world_seats WHERE holder_user_id = $1", loser["uid"])
                    if l_seat:
                        await conn.execute("UPDATE world_seats SET holder_user_id = $1, updated_at = NOW() WHERE seat_key = $2", winner["uid"], l_seat["seat_key"])
                        stake_lines.append(f"👑 <b>EMPEROR USURPED!</b> Claimed <b>{l_seat['title']}</b>!")
                await conn.execute("INSERT INTO world_news (category, headline) VALUES ('pvp', $1)", f"RANKED: {winner['name']} defeated {loser['name']} ({steal:,} ฿)!")
        stake_lines.insert(0, f"💰 Stolen: <code>{steal:,} ฿</code>  |  📜 Bounty: <code>+{bounty_gain:,}</code>")

    await smart_edit(callback, f"🏆 <b>RANKED VICTORY {end_note}</b>\n───────────────\n👑 Victor: <b>{html.escape(winner['name'])}</b>\n💀 Defeated: <b>{html.escape(loser['name'])}</b>\n\n" + "\n".join(stake_lines))
    await callback.answer("🏆 Ranked Victory!")