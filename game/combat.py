import html
import random
from game.abil_fruits import FRUIT_ABILITIES
from game.abil_haki import ACTIVE_HAKI_MOVES
from game.characters import compute_derived_stats
from game.effects import apply_ladder_stack, get_status_modifiers, trigger_stage3_shatter
from game.weapons import WEAPONS, get_weapon_atk
from utils.ui_helpers import progress_bar

ACTIVE_BATTLES: dict[int, dict] = {}

LOGIA_FRUITS = {"hie_hie", "mera_mera", "magu_magu", "goro_goro", "pika_pika", "suna_suna", "moku_moku", "yuki_yuki", "numa_numa", "gasu_gasu"}

def create_battle_state(player: dict, monster: dict, pet_info: dict | None = None, region_name: str = "🌊 East Blue", weather: str = "", gauntlet_wave: int = 0) -> dict:
    d = compute_derived_stats(player)
    wid = player["weapon_id"]
    weapon = WEAPONS.get(wid, WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(wid, player["weapon_upgrade"], player["is_black_blade"], player.get("weapon_durability", 50), player.get("weapon_max_durability", 50))

    total_atk = d["atk"] + w_atk
    total_def = d["def"]
    spd = d["speed"] + weapon.get("spd_bonus", 0)
    crit = d["crit_pct"] + weapon.get("crit_bonus", 0.0)
    dodge = d["dodge_pct"]
    fid, fid2 = player.get("fruit_id"), player.get("fruit_id_2")

    max_hp = int(d["max_hp"] * (1.20 if fid == "uo_uo_seiryu" else 1.0))
    if fid == "magu_magu": total_atk = int(total_atk * 1.20)
    if fid == "hito_hito_daibutsu": total_def = int(total_def * 1.30)
    if fid == "pika_pika": spd = int(spd * 1.40)
    elif fid == "goro_goro": spd = int(spd * 1.25)
    elif fid in ("tori_falcon", "neko_leopard"): spd = int(spd * 1.22)
    if fid == "sube_sube": dodge += 18.0
    elif fid == "mochi_mochi": dodge += 20.0 + (20.0 if player.get("haki_observation", 0) >= 3 else 0.0)

    sulong = player["race"] == "mink" and "FULL MOON" in weather.upper()
    if sulong:
        total_atk, spd = int(total_atk * 1.35), int(spd * 1.35)

    armor_hp, host_active = 0, False
    if fid == "bisu_bisu": armor_hp, host_active = int(max_hp * 0.25), True
    elif fid in ("doru_doru",): armor_hp = int(max_hp * 0.15)
    elif fid == "bari_bari": armor_hp = int(max_hp * 0.18)
    elif fid == "hito_hito_daibutsu": armor_hp = int(max_hp * 0.25)

    return _register_battle({
        "user_id": player["user_id"], "player_name": f"{player['epithet']} {player['character_name']}",
        "player_lv": player["level"], "race": player["race"], "faction": player["faction"],
        "region_name": region_name, "sulong": sulong,
        "hp": max_hp, "max_hp": max_hp, "armor_hp": armor_hp, "armor_max": armor_hp, "host_active": host_active,
        "blocks": 1 if fid in ("bari_bari", "nikyu_nikyu") else 0,
        "energy": 200, "max_energy": 200, "sta_discount": d["sta_discount"],
        "atk": total_atk, "def": total_def, "spd": spd, "crit_pct": min(75.0, crit), "dodge_pct": min(65.0, dodge),
        "will": player["will_stat"], "fruit_id": fid, "fruit_tier": player.get("fruit_tier", 1),
        "fruit_id_2": fid2, "fruit_tier_2": player.get("fruit_tier_2", 1),
        "refused_fruit": player.get("refused_fruit", False),
        "weapon_id": wid, "weapon": weapon, "weapon_ore": player.get("weapon_ore"),
        "haki_arm": player.get("haki_armament", 0), "haki_obs": player.get("haki_observation", 0), "haki_conq": player.get("haki_conqueror", 0),
        "pet_info": pet_info, "summon_name": None, "summon_hp": 0, "summon_max": 0,
        "mv_cds": [0, 0, 0, 0, 0], "mv_uses": [0, 0, 0, 0, 0], "hk_cds": {},
        "koka_turns": 0, "fs_turns": 0, "acoc_turns": 0, "domain": None, "domain_turns": 0,
        "channel_mv": None, "exhausted_turns": 0, "evade_turns": 0, "thorns_pct": 0.0,
        "regen_turns": 0, "momentum": 0, "revive_stocks": 2 if fid == "tori_phoenix" else (1 if fid == "goro_goro" else 0),
        "second_wind_used": False, "ladders": {}, "cc_immunity": {},
        "dehydration_turns": 0, "blind_turns": 0, "gravity_turns": 0, "petrify_turns": 0,
        "silence_turns": 0, "terror_turns": 0, "confusion_turns": 0, "trauma_turns": 0,
        "gauntlet_wave": gauntlet_wave, "turn": 1, "monster": monster,
        "log": [f"⚔️ {monster['flavor']}"], "finished": False, "victory": False,
    })

def _register_battle(state: dict) -> dict:
    ACTIVE_BATTLES[state["user_id"]] = state
    return state

def can_hit_logia(b: dict) -> bool:
    return b["haki_arm"] > 0 or b["koka_turns"] > 0 or b["weapon"]["seastone"] or b.get("weapon_ore") == "seastone_ore" or b["fruit_id"] in ("yami_yami", "gura_gura") or b["race"] == "fishman"

def calc_damage(atk: int, mult: float, enemy_def: int, pen: float = 0.0, crit_pct: float = 10.0) -> tuple[int, bool]:
    eff_def = max(0.0, enemy_def * (1.0 - min(0.95, pen)))
    mit = 140.0 / (140.0 + eff_def)
    raw = atk * mult * mit * random.uniform(0.94, 1.06)
    is_crit = random.random() * 100 < crit_pct
    return max(1, int(raw * (1.55 if is_crit else 1.0))), is_crit

def _apply_combat_tags(b: dict, m: dict, tags: list[str], dealt: int, logs: list[str]):
    fid = b["fruit_id"]
    for t in tags:
        if t.startswith("lad_hypo_"): apply_ladder_stack(m, "hypothermia", int(t[-1]), logs)
        elif t.startswith("lad_scorch_"): apply_ladder_stack(m, "scorch", int(t[-1]), logs)
        elif t.startswith("lad_toxin_"): apply_ladder_stack(m, "toxin", int(t[-1]), logs)
        elif t.startswith("lad_volt_"): apply_ladder_stack(m, "overcharge", int(t[-1]), logs)
        elif t.startswith("lad_bleed_"): apply_ladder_stack(m, "hemorrhage", int(t[-1]), logs)
        elif t == "instant_freeze_check":
            cur = m.setdefault("ladders", {}).get("hypothermia", 0)
            apply_ladder_stack(m, "hypothermia", 3 if cur >= 1 else 2, logs)
            m["posture"] = max(0, m["posture"] - 25)
        elif t == "freeze_if_2" and m.get("ladders", {}).get("hypothermia", 0) >= 2:
            apply_ladder_stack(m, "hypothermia", 1, logs)
        elif t == "brittle_bleed" and m.get("ladders", {}).get("hypothermia", 0) >= 2:
            apply_ladder_stack(m, "hemorrhage", 1, logs)
        elif t == "shatter_hypo":
            if m.get("ladders", {}).get("hypothermia", 0) >= 3:
                bonus = int(dealt * (trigger_stage3_shatter(m, "hypothermia", logs) - 1.0))
                m["hp"] = max(0, m["hp"] - bonus)
        elif t == "shatter_scorch" and m.get("ladders", {}).get("scorch", 0) >= 3:
            bonus = int(dealt * (trigger_stage3_shatter(m, "scorch", logs) - 1.0))
            m["hp"] = max(0, m["hp"] - bonus)
        elif t == "shatter_volt" and m.get("ladders", {}).get("overcharge", 0) >= 3:
            bonus = int(dealt * (trigger_stage3_shatter(m, "overcharge", logs) - 1.0))
            m["hp"] = max(0, m["hp"] - bonus)
        elif t == "blind_1": m["blind_turns"] = max(m["blind_turns"], 2); logs.append("🌫️ Enemy Blinded (-35% ACC)!")
        elif t == "dehydrate_2": m["dehydration_turns"] = 2; logs.append("🏜️ Target Dehydrated (-50% Heal/Regen)!")
        elif t == "gravity_2": m["gravity_turns"] = 2; logs.append("☄️ Gravity Pin (0% Dodge)!")
        elif t == "petrify_1": m["petrify_turns"] = 1; logs.append("🪨 <b>PETRIFIED!</b> Turned to stone (1t)!")
        elif t == "silence_2" or t == "silence_3": m["silence_turns"] = int(t[-1]); logs.append("🌑 Target Abilities Sealed!")
        elif t == "terror_2": m["terror_turns"] = 2; logs.append("👻 Soul Terror (-30% ATK)!")
        elif t == "confusion_2": m["confusion_turns"] = 2; logs.append("🌀 Spatial Confusion applied!")
        elif t == "trauma_2": m["trauma_turns"] = 2; logs.append("🩻 Internal Trauma (-30% Heal)!")
        elif t == "stun_1": m["stagger_turns"] = max(m["stagger_turns"], 1); logs.append("💫 Target Stunned (1t)!")
        elif t == "evade_25" or t == "evade_30": b["evade_turns"] = 2; logs.append("💨 Evasion surged!")
        elif t == "momentum_10": b["momentum"] = min(6, b["momentum"] + 1); logs.append(f"📈 Momentum +{b['momentum']*10}%!")
        elif t in ("block_1", "block_2"): b["blocks"] = min(4, b["blocks"] + int(t[-1])); logs.append(f"🛡️ +{t[-1]} Real Block!")
        elif t.startswith("armor_") or t == "host_reforge":
            pct = int(t.split("_")[1]) / 100.0 if t != "host_reforge" else 0.28
            add_a = int(b["max_hp"] * pct)
            b["armor_hp"] += add_a
            b["armor_max"] = max(b["armor_max"], b["armor_hp"])
            if t == "host_reforge": b["host_active"] = True
            logs.append(f"🧱 Armor fortified (+{add_a:,})!")
        elif t.startswith("heal_"):
            pct = int(t.split("_")[1]) / 100.0
            heal = int(b["max_hp"] * pct * (0.70 if b.get("trauma_turns", 0) > 0 else 1.0))
            b["hp"] = min(b["max_hp"], b["hp"] + heal)
            logs.append(f"💚 Healed +{heal:,} HP!")
        elif t == "regen_3": b["regen_turns"] = 3; logs.append("🩹 Flame Regeneration active (3r)!")
        elif t in ("thorns_20", "thorns_25"): b["thorns_pct"] = int(t.split("_")[1]) / 100.0; logs.append("🔥 Molten Thorns active!")
        elif t == "summon_unit" and fid in FRUIT_ABILITIES and FRUIT_ABILITIES[fid]["summon"]:
            s = FRUIT_ABILITIES[fid]["summon"]
            shp = int(b["max_hp"] * s["hp_pct"])
            b["summon_name"], b["summon_hp"], b["summon_max"] = s["name"], shp, shp
            logs.append(f"👥 Summoned <b>{s['name']}</b> ({shp:,} HP)!")
        elif t.startswith("shave_") and dealt > 0:
            shave = max(25, int(dealt * int(t.split("_")[1]) / 100.0))
            m["max_hp"] = max(m["hp"], m["max_hp"] - shave)
            logs.append(f"🌋 Max HP Cap shaved -{shave:,}!")

def execute_player_turn(b: dict, action: str) -> dict:
    m = b["monster"]
    logs = []
    p_mods = get_status_modifiers(b)
    m_mods = get_status_modifiers(m)

    # Check if Player is Frozen / Petrified / Stunned unless using Haki Flare Escape!
    if p_mods["skip_turn"] and action != "hk:haki_flare":
        return {"error": "❄️ You are incapacitated! Use 'Haki Flare Escape' (35⚡) or Skip/Recover!"}

    # Resolve Pending Channeled Ultimate if ready!
    if b.get("channel_mv") is not None:
        idx = b["channel_mv"]
        b["channel_mv"] = None
        mv = FRUIT_ABILITIES[b["fruit_id"]]["moves"][idx]
        logs.append(f"☄️ <b>CHANNELED FINISHER UNLEASHED: {mv['name']}!</b>")
        dealt, crit = calc_damage(int(b["atk"] * p_mods["atk_mult"]), mv["mult"] * 1.35, int(m["def"] * m_mods["def_mult"]), pen=0.50, crit_pct=b["crit_pct"] + 15)
        m["hp"] = max(0, m["hp"] - dealt)
        m["posture"] = max(0, m["posture"] - mv["posture"])
        logs.append(f"💥 Dealt <code>{dealt:,}</code> DMG! {'CRIT!' if crit else ''}")
        _apply_combat_tags(b, m, mv["tags"], dealt, logs)

    # 1. HAKI FLARE ESCAPE OR ACTIVE HAKI MOVES
    elif action.startswith("hk:"):
        hk_id = action.split(":")[1]
        hk = ACTIVE_HAKI_MOVES.get(hk_id)
        if not hk: return {"error": "Invalid Haki move."}
        if b["exhausted_turns"] > 0: return {"error": "😵 Exhausted! Recover Stamina first."}
        if b["hk_cds"].get(hk_id, 0) > 0: return {"error": f"⏳ Cooldown: {b['hk_cds'][hk_id]}r!"}
        branch_map = {"armament": b["haki_arm"], "observation": b["haki_obs"], "conqueror": b["haki_conq"]}
        if branch_map[hk["branch"]] < hk["req_tier"]:
            return {"error": f"🔒 Requires {hk['branch'].title()} Realm {hk['req_tier']}!"}
        cost = int(hk["stamina"] * p_mods["sta_tax"])
        if b["energy"] < cost: return {"error": f"⚡ Need {cost} Stamina!"}
        b["energy"] -= cost
        b["hk_cds"][hk_id] = hk["cooldown"]

        if hk_id == "haki_flare":
            recoil = max(20, int(b["max_hp"] * 0.03))
            b["hp"] = max(1, b["hp"] - recoil)
            b["ladders"].clear()
            b["petrify_turns"] = 0
            logs.append(f"🔥 <b>HAKI FLARE ESCAPE!</b> Shattered restraints (-{recoil} HP)!")
        elif hk_id == "haki_koka":
            b["koka_turns"] = 3
            logs.append("🛡️ <b>Busoshoku: Koka</b> active (3r: +25% ATK, +20% DEF, Logia Pierce)!")
        elif hk_id == "haki_futuresight":
            b["fs_turns"] = 2
            logs.append("👁️ <b>Future Sight</b> active (2r: Auto-evade + Counter)!")
        elif hk_id == "haki_acoc":
            b["acoc_turns"] = 3
            logs.append("⚡👑 <b>Haoshoku Infusion (ACoC)</b> active (3r: +40% DMG)!")
        else:
            pen = 1.0 if hk_id == "haki_ryuo" else 0.35
            dealt, crit = calc_damage(int(b["atk"] * p_mods["atk_mult"]), hk["mult"], int(m["def"] * m_mods["def_mult"]), pen=pen, crit_pct=b["crit_pct"] + 12)
            m["hp"] = max(0, m["hp"] - dealt)
            m["posture"] = max(0, m["posture"] - 55)
            if hk_id == "haki_conq_blast": m["terror_turns"] = 2
            logs.append(f"{hk['name']} → <code>{dealt:,}</code> DMG! {'💥' if crit else ''}")

    # 2. BASIC STRIKE OR RECOVER
    elif action == "strike":
        b["energy"] = min(200, b["energy"] + int(18 * p_mods["sta_regen_mult"]))
        pen = 0.20 if (b["koka_turns"] > 0 or b["haki_arm"] > 0) else 0.0
        atk_eff = int(b["atk"] * p_mods["atk_mult"] * (1.25 if b["koka_turns"] > 0 else 1.0) * (1.40 if b["acoc_turns"] > 0 else 1.0))
        dealt, crit = calc_damage(atk_eff, 1.0, int(m["def"] * m_mods["def_mult"]), pen=pen, crit_pct=b["crit_pct"])
        if m["is_logia"] and not can_hit_logia(b):
            dealt = max(1, int(dealt * 0.10))
            logs.append(f"💨 Logia reformed! Strike grazed for <code>{dealt}</code>.")
        else:
            if m["stagger_turns"] > 0: dealt = int(dealt * 1.75)
            m["hp"] = max(0, m["hp"] - dealt)
            m["posture"] = max(0, m["posture"] - 22)
            logs.append(f"⚔️ Struck <b>{m['name']}</b> → <code>{dealt:,}</code>! {'💥' if crit else ''}")

    elif action == "breathe":
        rec = int(42 * p_mods["sta_regen_mult"])
        b["energy"] = min(200, b["energy"] + rec)
        b["exhausted_turns"] = 0
        logs.append(f"🌬️ <b>Caught Breath:</b> Restored <code>+{rec}⚡ Stamina</code>!")

    # 3. WEAPON ART
    elif action == "weapon":
        w = b["weapon"]
        cost = max(8, int((w["energy_cost"] * 0.45) * (1.0 - b["sta_discount"]) * p_mods["sta_tax"]))
        if b["energy"] < cost: return {"error": f"⚡ Need {cost} Stamina!"}
        b["energy"] -= cost
        ore = b.get("weapon_ore")
        pen = 0.30 if (b["koka_turns"] > 0 or b["haki_arm"] > 0 or w["seastone"] or ore == "seastone_ore") else 0.0
        if ore == "wapometal": pen += 0.20
        atk_eff = int(b["atk"] * p_mods["atk_mult"] * (1.25 if b["koka_turns"] > 0 else 1.0) * (1.40 if b["acoc_turns"] > 0 else 1.0))
        dealt, crit = calc_damage(atk_eff, w["skill_mult"], int(m["def"] * m_mods["def_mult"]), pen=pen, crit_pct=b["crit_pct"] + 10)
        if m["is_logia"] and not can_hit_logia(b):
            dealt = max(1, int(dealt * 0.10))
            logs.append(f"💨 Logia body! {w['skill_name']} grazed for <code>{dealt}</code>.")
        else:
            if m["stagger_turns"] > 0: dealt = int(dealt * 1.75)
            m["hp"] = max(0, m["hp"] - dealt)
            m["posture"] = max(0, m["posture"] - w["posture_dmg"])
            if ore == "tamahagane": apply_ladder_stack(m, "scorch", 1, logs)
            logs.append(f"🗡️ <b>{w['skill_name']}</b> → <code>{dealt:,}</code>! {'💥' if crit else ''}")

    # 4. 5-MOVE DEVIL FRUIT KIT (mv:0..4 or mv2:0)
    elif action.startswith("mv:") or action.startswith("mv2:"):
        is_f2 = action.startswith("mv2:")
        idx = int(action.split(":")[1])
        fid = b["fruit_id_2"] if is_f2 else b["fruit_id"]
        tier = b["fruit_tier_2"] if is_f2 else b["fruit_tier"]
        if not fid or fid not in FRUIT_ABILITIES or b["silence_turns"] > 0 or b["exhausted_turns"] > 0:
            return {"error": "🚫 Devil Fruit sealed or Exhausted!"}

        mv = FRUIT_ABILITIES[fid]["moves"][idx]
        if tier < mv["tier_req"]: return {"error": f"🔒 Requires Fruit Tier {mv['tier_req']}!"}
        if not is_f2 and b["mv_cds"][idx] > 0: return {"error": f"⏳ Cooldown: {b['mv_cds'][idx]}r!"}
        if not is_f2 and b["mv_uses"][idx] >= mv["limit"]: return {"error": f"🚫 Limit ({mv['limit']}/match) reached!"}

        dom_disc = 0.75 if b.get("domain") == "permafrost" and fid == "hie_hie" else 1.0
        cost = max(6, int(mv["stamina"] * (1.0 - b["sta_discount"]) * dom_disc * p_mods["sta_tax"]))
        if b["energy"] < cost: return {"error": f"⚡ Need {cost} Stamina!"}
        b["energy"] -= cost
        if not is_f2:
            b["mv_cds"][idx] = mv["cd"]
            b["mv_uses"][idx] += 1

        if mv.get("channel"):
            b["channel_mv"] = idx
            logs.append(f"⏳ <b>CHANNELING: {mv['name']}!</b> <i>(Unleashes next round!)</i>")
        else:
            if mv.get("domain"):
                b["domain"], b["domain_turns"] = mv["domain"], 3
                logs.append(f"🌐 <b>DOMAIN ACTIVATED: {mv['name']} (3r)!</b>")
            dealt = 0
            if mv["mult"] > 0:
                pen = 0.35 if "bypass_armor" in mv["tags"] else (0.20 if b["koka_turns"] > 0 else 0.0)
                atk_eff = int(b["atk"] * p_mods["atk_mult"] * (1.40 if b["acoc_turns"] > 0 else 1.0))
                dealt, crit = calc_damage(atk_eff, mv["mult"], int(m["def"] * m_mods["def_mult"]), pen=pen, crit_pct=b["crit_pct"] + 8)
                if m["stagger_turns"] > 0: dealt = int(dealt * 1.75)
                if m.get("petrify_turns", 0) > 0:
                    dealt = int(dealt * 1.65)
                    m["petrify_turns"] = 0
                    logs.append("🪨💥 <b>STONE SHATTER!</b>")
                m["hp"] = max(0, m["hp"] - dealt)
                m["posture"] = max(0, m["posture"] - mv["posture"])
                logs.append(f"🍇 <b>{mv['name']}</b> → <code>{dealt:,}</code>! {'💥' if crit else ''}")
            else:
                logs.append(f"🍇 Activated <b>{mv['name']}</b>!")
            _apply_combat_tags(b, m, mv["tags"], dealt, logs)

    # Check Exhaustion if Stamina hits 0!
    if b["energy"] <= 0:
        b["energy"] = 0
        b["exhausted_turns"] = 1
        logs.append("😵 <b>STAMINA DEPLETED!</b> Exhausted for 1 round!")

    # Boss Posture Break
    if m["hp"] > 0 and m["posture"] <= 0 and m["stagger_turns"] == 0:
        m["stagger_turns"] = 2
        m["posture"] = m["posture_max"]
        logs.append(f"💥 <b>POSTURE BROKEN!</b> {m['name']} Staggered (1.75x DMG)!")

    # Enemy Round-End Status DoTs & Domain Effects
    m_dot = get_status_modifiers(m)["dot"]
    if m["hp"] > 0 and m_dot > 0:
        m["hp"] = max(0, m["hp"] - m_dot)
        logs.append(f"☣️ Status DoT: <code>-{m_dot:,}</code> HP!")
    if m["hp"] > 0 and b.get("domain_turns", 0) > 0:
        if b["domain"] == "permafrost":
            apply_ladder_stack(m, "hypothermia", 1, logs)
        elif b["domain"] in ("inferno", "magma_field"):
            apply_ladder_stack(m, "scorch", 1, logs)
        elif b["domain"] == "venom_hell":
            apply_ladder_stack(m, "toxin", 1, logs)

    if m["hp"] <= 0:
        if m["phases_left"] > 0:
            m["phases_left"] -= 1
            m["hp"] = int(m["max_hp"] * 0.75)
            m["atk"] = int(m["atk"] * 1.18)
            m["posture"] = m["posture_max"]
            m["ladders"].clear()
            logs.append(f"⚡ <b>PHASE 2!</b> {m['name']} erupts back at 75% HP!")
        else:
            b["finished"], b["victory"], b["log"] = True, True, logs
            return {"ok": True}

    # Monster Turn
    m_mods_now = get_status_modifiers(m)
    if m_mods_now["skip_turn"] or m["stagger_turns"] > 0:
        logs.append(f"❄️💫 {m['name']} is locked and loses their turn!")
    elif m_mods_now["skill_fail_pct"] > 0 and random.random() * 100 < m_mods_now["skill_fail_pct"]:
        logs.append(f"⚡☠️ {m['name']} convulsed and failed their attack!")
    else:
        atk_mult = 1.55 if m["intent"] == "heavy" else 1.0
        move_name = m["heavy_move"] if m["intent"] == "heavy" else "Strike"
        m_atk = int(m["atk"] * m_mods_now["atk_mult"])

        # True Logia Cryo/Flame/Voltage Reformation (Costs 10 Stamina, 0 HP!)
        is_logia_player = b["fruit_id"] in LOGIA_FRUITS
        reform_cost = 0 if b.get("domain") == "permafrost" and b["fruit_id"] == "hie_hie" else 10
        enemy_has_haki = m["level"] >= 60 or m["is_gate"] or m["is_yonko"]

        if b["fs_turns"] > 0:
            b["fs_turns"] -= 1
            c_dmg, _ = calc_damage(b["atk"], 1.15, m["def"], pen=0.25)
            m["hp"] = max(1, m["hp"] - c_dmg)
            logs.append(f"👁️ <b>FUTURE SIGHT!</b> Auto-dodged {move_name} &amp; countered for <code>{c_dmg:,}</code>!")
        elif is_logia_player and not enemy_has_haki and b["exhausted_turns"] == 0 and b["energy"] >= reform_cost:
            b["energy"] -= reform_cost
            logs.append(f"🧊 <b>Logia Reform!</b> {move_name} shattered your elemental body (0 HP • -{reform_cost}⚡)!")
            if b["fruit_id"] == "hie_hie":
                apply_ladder_stack(m, "hypothermia", 1, logs)
            elif b["fruit_id"] == "mera_mera":
                apply_ladder_stack(m, "scorch", 1, logs)
            elif b["fruit_id"] == "goro_goro":
                apply_ladder_stack(m, "overcharge", 1, logs)
        elif b["blocks"] > 0:
            b["blocks"] -= 1
            logs.append(f"🛡️ <b>BLOCKED</b> {move_name}! (Blocks left: {b['blocks']})")
        elif random.random() * 100 < max(0.0, b["dodge_pct"] - p_mods["dodge_cut"]):
            logs.append(f"🍃 <b>DODGED</b> {move_name}!")
        else:
            def_eff = int(b["def"] * p_mods["def_mult"] * (1.20 if b["koka_turns"] > 0 else 1.0))
            e_dmg, _ = calc_damage(m_atk, atk_mult, def_eff, crit_pct=8.0)
            if b["fruit_id"] == "uo_uo_seiryu": e_dmg = int(e_dmg * 0.75)
            if b["exhausted_turns"] > 0: e_dmg = int(e_dmg * 1.20)
            if b["summon_hp"] > 0:
                abs_s = min(b["summon_hp"], e_dmg)
                b["summon_hp"] -= abs_s
                e_dmg -= abs_s
                logs.append(f"👥 <b>{b['summon_name']}</b> tanked <code>{abs_s:,}</code>!")
                if b["summon_hp"] <= 0: b["summon_name"] = None
            if e_dmg > 0 and b["armor_hp"] > 0:
                abs_a = min(b["armor_hp"], e_dmg)
                b["armor_hp"] -= abs_a
                e_dmg -= abs_a
                if b["armor_hp"] <= 0 and b["host_active"]:
                    b["host_active"] = False
                    logs.append("🍪💥 <b>ARMOR HOST SHATTERED!</b>")
            if e_dmg > 0:
                b["hp"] -= e_dmg
                logs.append(f"👹 {m['name']} <b>{move_name}</b> → <code>{e_dmg:,}</code>!")
                if b["thorns_pct"] > 0:
                    m["hp"] = max(1, m["hp"] - int(e_dmg * b["thorns_pct"]))

            if b["hp"] <= 0 and b["revive_stocks"] > 0:
                b["revive_stocks"] -= 1
                b["hp"] = max(1, int(b["max_hp"] * (0.35 if b["fruit_id"] == "tori_phoenix" else 0.20)))
                logs.append(f"🔥 <b>REVIVED</b> at <code>{b['hp']:,} HP</code>!")
            elif b["hp"] <= 0 and not b["second_wind_used"] and (b["will"] >= 15 or b["haki_conq"] > 0):
                b["second_wind_used"], b["hp"] = True, 1
                logs.append("🔥 <b>UNBREAKABLE WILL!</b> Survived on <code>1 HP</code>!")
            if b["hp"] <= 0:
                b["hp"], b["finished"], b["victory"] = 0, True, False

    # Round End Tick & +15 Stamina Natural Regen
    b["turn"] += 1
    b["energy"] = min(200, b["energy"] + int(15 * get_status_modifiers(b)["sta_regen_mult"]))
    b["mv_cds"] = [max(0, c - 1) for c in b["mv_cds"]]
    b["hk_cds"] = {k: max(0, v - 1) for k, v in b["hk_cds"].items()}
    for k in ("koka_turns", "acoc_turns", "domain_turns", "exhausted_turns", "evade_turns", "regen_turns", "silence_turns", "trauma_turns"):
        b[k] = max(0, b[k] - 1)
    if b["domain_turns"] == 0: b["domain"] = None
    for k in ("stagger_turns", "blind_turns", "dehydration_turns", "gravity_turns", "petrify_turns", "terror_turns", "confusion_turns", "trauma_turns"):
        m[k] = max(0, m[k] - 1)
    for lid in list(m.get("cc_immunity", {}).keys()):
        m["cc_immunity"][lid] = max(0, m["cc_immunity"][lid] - 1)
    m["intent"] = "heavy" if (not b["finished"] and random.random() < 0.35) else "normal"
    b["log"] = logs[-4:]
    return {"ok": True}

def format_battle_hud(b: dict) -> str:
    m = b["monster"]
    m_bar = progress_bar(m["hp"], m["max_hp"], 10, "▓", "░")
    if b.get("host_active") and b.get("armor_hp", 0) > 0:
        p_status = f"🍪 Host Armor: <code>{b['armor_hp']:,}/{b['armor_max']:,}</code> (<i>HP Hidden</i>)\n[{progress_bar(b['armor_hp'], b['armor_max'], 10, '▓', '░')}]"
    else:
        arm = f" • 🧱{b['armor_hp']:,}" if b.get("armor_hp", 0) > 0 else ""
        p_status = f"❤️ <code>{b['hp']:,}/{b['max_hp']:,}</code> • ⚡ <code>{b['energy']}/200</code>{arm}\n[{progress_bar(b['hp'], b['max_hp'], 10, '▓', '░')}]"

    m_tags = " ".join(f"{'❄️' if k=='hypothermia' else ('🔥' if k=='scorch' else ('☠️' if k=='toxin' else ('⚡' if k=='overcharge' else '🩸')))}S{v}" for k, v in m.get("ladders", {}).items() if v > 0)
    dom_l = f"\n🌐 Domain: <b>{b['domain'].title()}</b> ({b['domain_turns']}r)" if b.get("domain") else ""
    sum_l = f"\n👥 {b['summon_name']}: <code>{b['summon_hp']:,}</code>" if b.get("summon_hp", 0) > 0 else ""
    blk = f" 🛡️x{b['blocks']}" if b.get("blocks", 0) > 0 else ""
    tele = f"\n⚠️ <i>Winding up <b>{m['heavy_move']}</b>!</i>" if m["intent"] == "heavy" else ""

    return (
        f"⚔️ <b>{b['region_name']}</b> • Round <code>{b['turn']}</code>\n"
        f"───────────────\n"
        f"👹 <b>{html.escape(m['name'])}</b> (Lv.{m['level']}) {m_tags}\n"
        f"❤️ <code>{m['hp']:,}/{m['max_hp']:,}</code> • 🛡️ <code>{m['posture']}/{m['posture_max']}</code>\n[{m_bar}]{tele}\n\n"
        f"🏴‍☠️ <b>{html.escape(b['player_name'])}</b>{blk}\n{p_status}{dom_l}{sum_l}\n"
        f"<blockquote>" + "\n".join(b["log"]) + "</blockquote>"
    )