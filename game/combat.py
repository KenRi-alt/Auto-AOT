import html
import random
from game.abil_fruits import FRUIT_ABILITIES
from game.characters import compute_derived_stats
from game.weapons import WEAPONS, get_weapon_atk
from utils.ui_helpers import progress_bar

ACTIVE_BATTLES: dict[int, dict] = {}

def create_battle_state(player: dict, monster: dict, pet_info: dict | None = None, region_name: str = "🌊 East Blue") -> dict:
    derived = compute_derived_stats(player)
    weapon = WEAPONS.get(player["weapon_id"], WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(player["weapon_id"], player["weapon_upgrade"], player["is_black_blade"])

    total_atk = derived["atk"] + w_atk
    total_def = derived["def"]
    spd = derived["speed"]
    dodge = derived["dodge_pct"]
    fruit_id = player.get("fruit_id")

    max_hp = derived["max_hp"]
    if fruit_id == "uo_uo_seiryu":
        max_hp = int(max_hp * 1.20)
    if fruit_id == "magu_magu":
        total_atk = int(total_atk * 1.20)
    if fruit_id == "hito_hito_daibutsu":
        total_def = int(total_def * 1.30)
    if fruit_id == "pika_pika":
        spd = int(spd * 1.40)
    elif fruit_id == "goro_goro":
        spd = int(spd * 1.25)
    if fruit_id == "sube_sube":
        dodge += 18.0
    elif fruit_id == "mochi_mochi":
        dodge += 20.0 + (15.0 if player.get("haki_observation", 0) >= 3 else 0.0)

    revive_stocks = 2 if fruit_id == "tori_phoenix" else (1 if fruit_id == "goro_goro" else 0)
    shield_hp = int(max_hp * 0.18) if fruit_id == "bari_bari" else 0

    state = {
        "user_id": player["user_id"],
        "player_name": f"{player['epithet']} {player['character_name']}",
        "player_lv": player["level"],
        "race": player["race"],
        "faction": player["faction"],
        "region_name": region_name,
        "hp": max_hp,
        "max_hp": max_hp,
        "energy": derived["max_energy"],
        "max_energy": derived["max_energy"],
        "atk": total_atk,
        "def": total_def,
        "spd": spd,
        "crit_pct": derived["crit_pct"],
        "dodge_pct": min(65.0, dodge),
        "will": player["will_stat"],
        "charges": 0,
        "max_charges": 5,
        "fruit_id": fruit_id,
        "fruit_tier": player.get("fruit_tier", 1),
        "refused_fruit": player.get("refused_fruit", False),
        "weapon_id": player["weapon_id"],
        "weapon": weapon,
        "haki_arm": player.get("haki_armament", 0),
        "haki_obs": player.get("haki_observation", 0),
        "haki_conq": player.get("haki_conqueror", 0),
        "pet_info": pet_info,
        "active_shard_focus": player.get("active_shard_focus"),
        # Tactical Mode, Stocks & Limits
        "evade_turns": 0,
        "shield_hp": shield_hp,
        "revive_stocks": revive_stocks,
        "mode_turns": 0,
        "mode_name": None,
        "ult_cd": 0,
        "ult_uses": 0,
        "second_wind_used": False,
        "fruit_sealed_turns": 0,
        "turn": 1,
        "monster": monster,
        "log": [f"⚔️ {monster['flavor']}"],
        "finished": False,
        "victory": False,
    }
    ACTIVE_BATTLES[player["user_id"]] = state
    return state

def can_hit_logia(b: dict) -> bool:
    return (
        b["haki_arm"] > 0
        or b["weapon"]["seastone"]
        or b["fruit_id"] in ("yami_yami", "goro_goro", "mera_mera", "magu_magu", "hie_hie", "gura_gura")
        or b["race"] == "fishman"
    )

def calc_damage(atk: int, mult: float, enemy_def: int, pen: float = 0.0, crit_pct: float = 10.0) -> tuple[int, bool]:
    eff_def = max(0.0, enemy_def * (1.0 - pen))
    mitigation = 100.0 / (100.0 + eff_def)
    raw = atk * mult * mitigation * random.uniform(0.94, 1.06)
    is_crit = random.random() * 100 < crit_pct
    if is_crit:
        raw *= 1.55
    return max(1, int(raw)), is_crit

def _apply_skill_effect(b: dict, m: dict, eff: str | None, logs: list[str]):
    if not eff:
        return
    if eff == "burn":
        m["burn_turns"] = 3
        logs.append("🔥 Target is <b>BURNING</b> (3t)!")
    elif eff == "bleed":
        m["bleed_turns"] = 3
        logs.append("🩸 Deep laceration—<b>BLEEDING</b> (3t)!")
    elif eff == "poison":
        m["poison_stacks"] = min(3, m.get("poison_stacks", 0) + 1)
        logs.append(f"☠️ Hydra Venom applied! (Stacks: <code>{m['poison_stacks']}/3</code>)")
    elif eff == "freeze":
        if random.random() < 0.65:
            m["stun_turns"] = max(m["stun_turns"], 1)
            logs.append("❄️ Target <b>FROZEN SOLID</b> (1t)!")
    elif eff in ("paralyze_guard", "stun_chance") and random.random() < 0.55:
        m["stun_turns"] = max(m["stun_turns"], 1)
        logs.append("⚡ Target <b>STUNNED / PARALYZED</b> (1t)!")
    elif eff == "weaken_atk":
        m["weaken_turns"] = 2
        logs.append("🫧 Target ATK reduced by <b>25%</b> (2t)!")
    elif eff == "evade_buff":
        b["evade_turns"] = 2
        logs.append("💨 Evasion surged (+35% Dodge for 2t)!")
    elif eff == "shield":
        add_s = int(b["max_hp"] * 0.22)
        b["shield_hp"] += add_s
        logs.append(f"🛡️ Barrier Shield formed (<code>+{add_s:,}</code>)!")
    elif eff in ("heal_15", "heal_20", "heal_25", "rubber_toon"):
        pct = 0.25 if eff == "heal_25" else (0.20 if eff == "heal_20" else (0.15 if eff == "heal_15" else 0.12))
        heal = int(b["max_hp"] * pct)
        b["hp"] = min(b["max_hp"], b["hp"] + heal)
        logs.append(f"💚 Restored <code>+{heal:,} HP</code>!")
    elif eff == "negative_hollow":
        m["weaken_turns"] = 2
        m["stun_turns"] = 1
        logs.append("👻 <b>NEGATIVE HOLLOW!</b> Target collapsed in despair!")
    elif eff == "gravity_pin":
        m["stun_turns"] = max(m["stun_turns"], 1)
        logs.append("☄️ <b>GRAVITY PIN!</b> Crushed into the earth!")

def execute_player_turn(b: dict, action: str) -> dict:
    m = b["monster"]
    logs = []
    guarding = False
    parrying = False

    if action == "strike":
        b["charges"] = min(b["max_charges"], b["charges"] + 1)
        b["energy"] = min(b["max_energy"], b["energy"] + 20)
        pen = 0.12 if b["haki_arm"] > 0 else 0.0
        dmg, crit = calc_damage(b["atk"], 1.0, m["def"], pen=pen, crit_pct=b["crit_pct"])
        if m["is_logia"] and not can_hit_logia(b):
            dmg = max(1, int(dmg * 0.15))
            logs.append(f"💨 <b>Logia!</b> Strike grazed for <code>{dmg}</code> DMG.")
        else:
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - 20)
            logs.append(f"⚔️ Struck <b>{m['name']}</b> for <code>{dmg:,}</code> DMG! {'💥' if crit else ''}")

    elif action == "weapon":
        w = b["weapon"]
        cost = w["energy_cost"]
        if b["energy"] < cost:
            return {"error": f"⚡ Need {cost} Energy! Guard to recover."}
        b["energy"] -= cost
        b["charges"] = min(b["max_charges"], b["charges"] + 1)

        if w.get("curse") == "enma_drain":
            drain = int(b["max_energy"] * 0.12)
            if b["energy"] >= drain:
                b["energy"] -= drain
                logs.append(f"🟣 <i>Enma drank {drain}⚡!</i>")
            else:
                hp_drain = int(b["max_hp"] * 0.12)
                b["hp"] = max(1, b["hp"] - hp_drain)
                logs.append(f"🩸 <b>ENMA CURSE:</b> -{hp_drain} HP!")

        pen = 0.28 if (b["haki_arm"] > 0 or w["seastone"]) else 0.0
        dmg, crit = calc_damage(b["atk"], w["skill_mult"], m["def"], pen=pen, crit_pct=b["crit_pct"] + 8)
        if m["is_logia"] and not can_hit_logia(b):
            dmg = max(1, int(dmg * 0.15))
            logs.append(f"💨 <b>Logia!</b> {w['skill_name']} grazed for <code>{dmg}</code>!")
        else:
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - w["posture_dmg"])
            if w["seastone"] and m["is_logia"]:
                m["stun_turns"] = max(m["stun_turns"], 1)
                logs.append("💠 <b>SEASTONE PIN!</b> Disabled Logia for 1t!")
            logs.append(f"🗡️ <b>{w['skill_name']}</b> → <code>{dmg:,}</code> DMG! {'💥' if crit else ''}")

    elif action in ("fruit_1", "fruit_ult", "sub_1", "sub_2"):
        fid = b["fruit_id"]
        if not fid or fid not in FRUIT_ABILITIES or b["fruit_sealed_turns"] > 0:
            return {"error": "🚫 Devil Fruit unavailable or sealed!"}
        ab = FRUIT_ABILITIES[fid]

        if action in ("sub_1", "sub_2"):
            if b["mode_turns"] <= 0 or not ab["mode"] or not ab["mode"][action]:
                return {"error": "🔒 Mode expired!"}
            sk = ab["mode"][action]
            if b["energy"] < sk["energy"]:
                return {"error": f"⚡ Need {sk['energy']} Energy!"}
            b["energy"] -= sk["energy"]
            mult, post_d, label, eff = sk["mult"], 35, sk["name"], sk.get("effect")
        else:
            sk_key = "sig_1" if action == "fruit_1" else "ult"
            sk = ab[sk_key]
            if b["fruit_tier"] < sk["tier_req"]:
                return {"error": f"🔒 Requires Fruit Tier {sk['tier_req']}!"}
            if action == "fruit_ult":
                if b["ult_uses"] >= sk["limit"]:
                    return {"error": f"🚫 Limit reached ({sk['limit']}/match)!"}
                if b["ult_cd"] > 0:
                    return {"error": f"⏳ Cooldown: {b['ult_cd']} turns left!"}
            if b["energy"] < sk["energy"]:
                return {"error": f"⚡ Need {sk['energy']} Energy!"}
            if b["charges"] < sk["charges"]:
                return {"error": f"🔥 Need {sk['charges']} Charges!"}

            b["energy"] -= sk["energy"]
            b["charges"] -= sk["charges"]
            if action == "fruit_1":
                b["charges"] = min(b["max_charges"], b["charges"] + 1)
            else:
                b["ult_uses"] += 1
                b["ult_cd"] = sk["cooldown"]
                if ab["mode"]:
                    b["mode_name"] = ab["mode"]["name"]
                    b["mode_turns"] = ab["mode"]["turns"]
                    logs.append(f"🌀 <b>MODE ACTIVE:</b> {b['mode_name']} ({b['mode_turns']}t)!")
            mult, post_d, label, eff = sk["mult"], sk["posture_dmg"], sk["name"], sk.get("effect")

        if mult > 0:
            pen = 0.55 if fid in ("ope_ope", "gura_gura", "magu_magu") else (0.25 if b["haki_arm"] > 0 else 0.0)
            dmg, crit = calc_damage(b["atk"], mult, m["def"], pen=pen, crit_pct=b["crit_pct"] + 6)
            if b["haki_conq"] >= 3:
                dmg = int(dmg * 1.30)
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - post_d)
            logs.append(f"🍇 <b>{label}</b> → <code>{dmg:,}</code> DMG! {'💥' if crit else ''}")
        else:
            logs.append(f"🍇 Activated <b>{label}</b>!")
        _apply_skill_effect(b, m, eff, logs)

    elif action == "guard":
        guarding = True
        rec = int(b["max_energy"] * 0.25)
        b["energy"] = min(b["max_energy"], b["energy"] + rec)
        b["charges"] = min(b["max_charges"], b["charges"] + 2)
        logs.append(f"🛡️ <b>GUARD!</b> <code>+{rec} ⚡</code> & <code>+2 🔥</code>")

    elif action == "counter":
        parrying = True
        logs.append("👁️ <b>OBSERVATION PARRY!</b> Reading enemy...")

    # Boss Posture Break
    if m["hp"] > 0 and m["posture"] <= 0 and m["stagger_turns"] == 0:
        m["stagger_turns"] = 2
        m["posture"] = m["posture_max"]
        logs.append(f"💥 <b>POSTURE BROKEN!</b> {m['name']} <b>STAGGERED</b> (1.75x DMG, 2t)!")

    # DoTs (Burn / Bleed / Hydra Poison)
    if m["hp"] > 0 and m["burn_turns"] > 0:
        bd = max(15, int(m["max_hp"] * 0.05))
        m["hp"] = max(0, m["hp"] - bd)
        m["burn_turns"] -= 1
        logs.append(f"🔥 Burn: <code>-{bd}</code> HP")
    if m["hp"] > 0 and m.get("bleed_turns", 0) > 0:
        bld = max(15, int(m["max_hp"] * 0.045))
        m["hp"] = max(0, m["hp"] - bld)
        m["bleed_turns"] -= 1
        logs.append(f"🩸 Bleed: <code>-{bld}</code> HP")
    if m["hp"] > 0 and m.get("poison_stacks", 0) > 0:
        pd = max(20, int(m["max_hp"] * 0.035 * m["poison_stacks"]))
        m["hp"] = max(0, m["hp"] - pd)
        logs.append(f"☠️ Hydra Venom (x{m['poison_stacks']}): <code>-{pd}</code> HP")

    if m["hp"] <= 0:
        if m["phases_left"] > 0:
            m["phases_left"] -= 1
            m["hp"] = int(m["max_hp"] * 0.75)
            m["atk"] = int(m["atk"] * 1.18)
            m["posture"] = m["posture_max"]
            m["intent"] = "heavy"
            logs.append(f"⚡ <b>PHASE 2!</b> {m['name']} roars back at 75% HP!")
        else:
            b["finished"] = True
            b["victory"] = True
            b["log"] = logs
            return {"ok": True}

    # Monster Turn
    if m["stun_turns"] > 0:
        m["stun_turns"] -= 1
        logs.append(f"💫 {m['name']} is incapacitated!")
    else:
        atk_mult = 1.65 if m["intent"] == "heavy" else 1.0
        move_name = m["heavy_move"] if m["intent"] == "heavy" else "Strike"
        m_atk = int(m["atk"] * (0.75 if m["weaken_turns"] > 0 else 1.0))

        if parrying and m["intent"] == "heavy":
            c_dmg, _ = calc_damage(b["atk"], 1.75, m["def"], pen=0.25, crit_pct=b["crit_pct"] + 25)
            m["hp"] = max(0, m["hp"] - c_dmg)
            m["posture"] = max(0, m["posture"] - 42)
            b["charges"] = min(b["max_charges"], b["charges"] + 2)
            logs.append(f"⚡ <b>COUNTERED {move_name}!</b> → <code>{c_dmg:,}</code> DMG!")
            if m["hp"] <= 0 and m["phases_left"] == 0:
                b["finished"] = True
                b["victory"] = True
                b["log"] = logs
                return {"ok": True}
        else:
            dodge_chance = b["dodge_pct"] + (30.0 if b["evade_turns"] > 0 else 0.0)
            if random.random() * 100 < dodge_chance:
                logs.append(f"🍃 <b>DODGED</b> {move_name}!")
            else:
                e_dmg, _ = calc_damage(m_atk, atk_mult, b["def"], crit_pct=8.0)
                if b["fruit_id"] == "uo_uo_seiryu":
                    e_dmg = int(e_dmg * 0.75)
                elif b["fruit_id"] == "yami_yami":
                    e_dmg = int(e_dmg * 1.15)
                if guarding:
                    e_dmg = max(1, int(e_dmg * 0.30))
                if b["shield_hp"] > 0:
                    abs_d = min(b["shield_hp"], e_dmg)
                    b["shield_hp"] -= abs_d
                    e_dmg -= abs_d

                b["hp"] -= e_dmg
                logs.append(f"👹 {m['name']} <b>{move_name}</b> → <code>{e_dmg:,}</code> DMG!")

                if b["fruit_id"] == "supa_supa" and e_dmg > 0:
                    ref_d = max(5, int(e_dmg * 0.15))
                    m["hp"] = max(1, m["hp"] - ref_d)

                # Phoenix Blue Flame / Goro Defibrillate Revival Stocks!
                if b["hp"] <= 0 and b.get("revive_stocks", 0) > 0:
                    b["revive_stocks"] -= 1
                    pct = 0.35 if b["fruit_id"] == "tori_phoenix" else 0.20
                    b["hp"] = max(1, int(b["max_hp"] * pct))
                    tag = "🔥 <b>BLUE FLAME REBIRTH!</b>" if b["fruit_id"] == "tori_phoenix" else "⚡ <b>SELF-DEFIBRILLATE!</b>"
                    logs.append(f"{tag} Revived at <code>{b['hp']:,} HP</code>! (Stocks: {b['revive_stocks']})")

                # Will of D. Clutch
                elif b["hp"] <= 0 and not b["second_wind_used"] and (b["will"] >= 15 or b["haki_conq"] > 0):
                    b["second_wind_used"] = True
                    b["hp"] = 1
                    b["charges"] = min(b["max_charges"], b["charges"] + 2)
                    logs.append("🔥 <b>UNBREAKABLE WILL!</b> Survived on <code>1 HP</code> (+2🔥)!")

                if b["hp"] <= 0:
                    b["hp"] = 0
                    b["finished"] = True
                    b["victory"] = False

    b["turn"] += 1
    b["evade_turns"] = max(0, b["evade_turns"] - 1)
    b["ult_cd"] = max(0, b["ult_cd"] - 1)
    if b["mode_turns"] > 0:
        b["mode_turns"] -= 1
        if b["mode_turns"] == 0:
            b["mode_name"] = None
    b["fruit_sealed_turns"] = max(0, b["fruit_sealed_turns"] - 1)
    m["stagger_turns"] = max(0, m["stagger_turns"] - 1)
    m["weaken_turns"] = max(0, m["weaken_turns"] - 1)

    m["intent"] = "heavy" if (not b["finished"] and random.random() < 0.35) else "normal"
    b["log"] = logs[-4:]
    return {"ok": True}

def format_battle_hud(b: dict) -> str:
    m = b["monster"]
    m_bar = progress_bar(m["hp"], m["max_hp"], length=10, fill="▓", empty="░")
    p_bar = progress_bar(b["hp"], b["max_hp"], length=10, fill="▓", empty="░")

    telegraph = f"\n⚠️ <i>TELEGRAPH: <b>{m['heavy_move']}</b> incoming!</i>" if m["intent"] == "heavy" else ""
    stagger_tag = " 💥[STAGGERED]" if m["stagger_turns"] > 0 else ""
    mode_tag = f"\n🌀 <b>{b['mode_name']}</b> ({b['mode_turns']}t)" if b.get("mode_turns", 0) > 0 else ""
    shield_tag = f" • 🛡️{b['shield_hp']:,}" if b.get("shield_hp", 0) > 0 else ""
    stock_tag = f" • 🔥Rev:{b['revive_stocks']}" if b.get("revive_stocks", 0) > 0 else ""
    history = "\n".join(b["log"])

    return (
        f"⚔️ <b>{b['region_name']}</b>  •  Turn <code>{b['turn']}</code>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👹 <b>{m['name']}</b> (Lv.{m['level']}){stagger_tag}\n"
        f"❤️ <code>{m['hp']:,}/{m['max_hp']:,}</code>  •  🛡️ <code>{m['posture']}/{m['posture_max']}</code>\n"
        f"[{m_bar}]{telegraph}\n\n"
        f"🏴‍☠️ <b>{html.escape(b['player_name'])}</b> (Lv.{b['player_lv']})\n"
        f"❤️ <code>{b['hp']:,}/{b['max_hp']:,}</code>  •  ⚡ <code>{b['energy']}</code>  •  🔥 <code>{b['charges']}/{b['max_charges']}</code>{shield_tag}{stock_tag}\n"
        f"[{p_bar}]{mode_tag}\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"{history}"
    )