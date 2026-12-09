import random
from game.abil_fruits import FRUIT_ABILITIES
from game.characters import compute_derived_stats
from game.fruits import DEVIL_FRUITS
from game.weapons import WEAPONS, get_weapon_atk
from utils.ui_helpers import progress_bar

# Active single-character battles stored cleanly in RAM (keyed by player user_id)
ACTIVE_BATTLES: dict[int, dict] = {}

def create_battle_state(player: dict, monster: dict, pet_info: dict | None = None, region_name: str = "🌊 East Blue") -> dict:
    derived = compute_derived_stats(player)
    weapon = WEAPONS.get(player["weapon_id"], WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(player["weapon_id"], player["weapon_upgrade"], player["is_black_blade"])

    total_atk = derived["atk"] + w_atk
    fruit_id = player.get("fruit_id")
    fruit = DEVIL_FRUITS.get(fruit_id) if fruit_id else None

    max_hp = derived["max_hp"]
    if fruit_id == "uo_uo_seiryu":
        max_hp = int(max_hp * 1.20)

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
        "def": derived["def"],
        "spd": derived["speed"],
        "crit_pct": derived["crit_pct"],
        "dodge_pct": derived["dodge_pct"],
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
        # Tactical battle buffs
        "evade_turns": 0,
        "shield_hp": 0,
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
        or b["fruit_id"] in ("yami_yami", "goro_goro", "mera_mera", "gura_gura")
        or b["race"] == "fishman"  # Water shockwaves graze Logias!
    )

def calc_damage(atk: int, mult: float, enemy_def: int, pen: float = 0.0, crit_pct: float = 10.0) -> tuple[int, bool]:
    eff_def = max(0.0, enemy_def * (1.0 - pen))
    mitigation = 100.0 / (100.0 + eff_def)
    raw = atk * mult * mitigation * random.uniform(0.94, 1.06)
    is_crit = random.random() * 100 < crit_pct
    if is_crit:
        raw *= 1.55
    return max(1, int(raw)), is_crit

def execute_player_turn(b: dict, action: str) -> dict:
    """Processes Player Action + Monster Counter-Turn with Posture, Guard, Parry, Phase-2 & Will of D."""
    m = b["monster"]
    logs = []
    guarding = False
    parrying = False

    # 1. Player Action Resolution
    if action == "strike":
        b["charges"] = min(b["max_charges"], b["charges"] + 1)
        b["energy"] = min(b["max_energy"], b["energy"] + 18)
        dmg, crit = calc_damage(b["atk"], 1.0, m["def"], pen=0.10 if b["haki_arm"] > 0 else 0.0, crit_pct=b["crit_pct"])
        if m["is_logia"] and not can_hit_logia(b):
            dmg = max(1, int(dmg * 0.15))
            logs.append(f"💨 <b>Logia Body!</b> Your strike passed through smoke for only <code>{dmg}</code> DMG!")
        else:
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - 18)
            tag = "💥 CRIT!" if crit else ""
            logs.append(f"⚔️ You struck <b>{m['name']}</b> for <code>{dmg:,}</code> DMG! {tag}")

    elif action == "weapon":
        w = b["weapon"]
        cost = w["energy_cost"]
        if b["energy"] < cost:
            return {"error": f"⚡ Need {cost} Energy! Guard to recover."}
        b["energy"] -= cost
        b["charges"] = min(b["max_charges"], b["charges"] + 1)

        # Enma Curse Check!
        if w.get("curse") == "enma_drain":
            drain = int(b["max_energy"] * 0.12)
            if b["energy"] >= drain:
                b["energy"] -= drain
                logs.append(f"🟣 <i>Enma drank {drain} Energy!</i>")
            else:
                hp_drain = int(b["max_hp"] * 0.12)
                b["hp"] = max(1, b["hp"] - hp_drain)
                logs.append(f"🩸 <b>ENMA CURSE!</b> Drained <code>{hp_drain} HP</code>!")

        pen = 0.25 if (b["haki_arm"] > 0 or w["seastone"]) else 0.0
        dmg, crit = calc_damage(b["atk"], w["skill_mult"], m["def"], pen=pen, crit_pct=b["crit_pct"] + 8)
        if m["is_logia"] and not can_hit_logia(b):
            dmg = max(1, int(dmg * 0.15))
            logs.append(f"💨 <b>Logia Body!</b> {w['skill_name']} only grazed for <code>{dmg}</code> DMG!")
        else:
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - w["posture_dmg"])
            if w["seastone"] and m["is_logia"]:
                m["stun_turns"] = max(m["stun_turns"], 1)
                logs.append(f"💠 <b>SEASTONE HIT!</b> Sealed {m['name']}'s Logia for 1 turn!")
            logs.append(f"🗡️ <b>{w['skill_name']}</b> dealt <code>{dmg:,}</code> DMG! {'💥 CRIT!' if crit else ''}")

    elif action in ("fruit_1", "fruit_ult"):
        fid = b["fruit_id"]
        if not fid or b["fruit_sealed_turns"] > 0:
            return {"error": "🚫 Devil Fruit unavailable or sealed!"}
        sk_key = "sig_1" if action == "fruit_1" else "ult"
        sk = FRUIT_ABILITIES[fid][sk_key]
        if b["fruit_tier"] < sk["tier_req"]:
            return {"error": f"🔒 Requires Fruit Tier {sk['tier_req']}!"}
        if b["energy"] < sk["energy"]:
            return {"error": f"⚡ Need {sk['energy']} Energy!"}
        if b["charges"] < sk["charges"]:
            return {"error": f"🔥 Need {sk['charges']} Charges!"}

        b["energy"] -= sk["energy"]
        b["charges"] -= sk["charges"]
        if action == "fruit_1":
            b["charges"] = min(b["max_charges"], b["charges"] + 1)

        pen = 0.45 if fid in ("ope_ope", "gura_gura") else (0.20 if b["haki_arm"] > 0 else 0.0)
        dmg, crit = calc_damage(b["atk"], sk["mult"], m["def"], pen=pen, crit_pct=b["crit_pct"] + 5)
        if m["stagger_turns"] > 0:
            dmg = int(dmg * 1.75)
        m["hp"] = max(0, m["hp"] - dmg)
        m["posture"] = max(0, m["posture"] - sk["posture_dmg"])
        logs.append(f"🍇 <b>{sk['name']}</b> unleashed! <code>{dmg:,}</code> DMG! {'💥 CRIT!' if crit else ''}")

        eff = sk.get("effect")
        if eff == "burn":
            m["burn_turns"] = 3
            logs.append("🔥 Target is <b>BURNING</b> (3 turns)!")
        elif eff in ("paralyze_guard", "stun_chance") and random.random() < 0.55:
            m["stun_turns"] = 1
            logs.append("⚡ Target <b>STUNNED / PARALYZED</b> for 1 turn!")
        elif eff == "weaken_atk":
            m["weaken_turns"] = 2
            logs.append("🫧 Target ATK reduced by <b>25%</b> (2 turns)!")
        elif eff == "evade_buff":
            b["evade_turns"] = 2
            logs.append("💨 Evasion surged (+35% Dodge for 2 turns)!")
        elif eff == "shield":
            b["shield_hp"] += int(b["max_hp"] * 0.20)
            logs.append("🛡️ Wax Shield formed!")
        elif eff == "rubber_toon":
            heal = int(b["max_hp"] * 0.12)
            b["hp"] = min(b["max_hp"], b["hp"] + heal)
            logs.append(f"🥁 <i>Drums of Liberation!</i> Recovered <code>+{heal} HP</code>!")
        elif eff == "negative_hollow":
            m["weaken_turns"] = 2
            m["stun_turns"] = 1
            logs.append("👻 <b>NEGATIVE HOLLOW!</b> Target fell into despair (Stunned)!")

    elif action == "guard":
        guarding = True
        rec = int(b["max_energy"] * 0.25)
        b["energy"] = min(b["max_energy"], b["energy"] + rec)
        b["charges"] = min(b["max_charges"], b["charges"] + 2)
        logs.append(f"🛡️ <b>GUARD & BREATHE!</b> Recovered <code>+{rec} ⚡</code> & gained <code>+2 🔥 Charges</code>!")

    elif action == "counter":
        parrying = True
        logs.append("👁️ <b>OBSERVATION PARRY!</b> Reading enemy stance...")

    # Check Boss Posture Break -> Stagger!
    if m["hp"] > 0 and m["posture"] <= 0 and m["stagger_turns"] == 0:
        m["stagger_turns"] = 2
        m["posture"] = m["posture_max"]
        logs.append(f"💥 <b>POSTURE SHATTERED!</b> {m['name']} is <b>STAGGERED</b> (1.75x DMG for 2 turns)!")

    # Burn Tick
    if m["hp"] > 0 and m["burn_turns"] > 0:
        burn_dmg = max(15, int(m["max_hp"] * 0.05))
        m["hp"] = max(0, m["hp"] - burn_dmg)
        m["burn_turns"] -= 1
        logs.append(f"🔥 Burn ticked for <code>{burn_dmg}</code> DMG!")

    # Check Phase 2 Awakening or Victory!
    if m["hp"] <= 0:
        if m["phases_left"] > 0:
            m["phases_left"] -= 1
            m["hp"] = int(m["max_hp"] * 0.75)
            m["atk"] = int(m["atk"] * 1.18)
            m["posture"] = m["posture_max"]
            m["intent"] = "heavy"
            logs.append(f"⚡ <b>PHASE 2 — SECOND WIND!</b> {m['name']} roars back at 75% HP & +18% ATK!")
        else:
            b["finished"] = True
            b["victory"] = True
            b["log"] = logs
            return {"ok": True}

    # 2. Monster Turn
    if m["stun_turns"] > 0:
        m["stun_turns"] -= 1
        logs.append(f"💫 {m['name']} is stunned and couldn't move!")
    else:
        atk_mult = 1.65 if m["intent"] == "heavy" else 1.0
        move_name = m["heavy_move"] if m["intent"] == "heavy" else "Strike"
        m_atk = int(m["atk"] * (0.75 if m["weaken_turns"] > 0 else 1.0))

        # Parry Check!
        if parrying and m["intent"] == "heavy":
            counter_dmg, _ = calc_damage(b["atk"], 1.75, m["def"], pen=0.25, crit_pct=b["crit_pct"] + 25)
            m["hp"] = max(0, m["hp"] - counter_dmg)
            m["posture"] = max(0, m["posture"] - 40)
            b["charges"] = min(b["max_charges"], b["charges"] + 2)
            logs.append(f"⚡ <b>PERFECT COUNTER!</b> Negated <b>{move_name}</b> & struck back for <code>{counter_dmg:,}</code> DMG!")
            if m["hp"] <= 0 and m["phases_left"] == 0:
                b["finished"] = True
                b["victory"] = True
                b["log"] = logs
                return {"ok": True}
        else:
            dodge_chance = b["dodge_pct"] + (30.0 if b["evade_turns"] > 0 else 0.0)
            if random.random() * 100 < dodge_chance:
                logs.append(f"🍃 <b>DODGED!</b> You evaded {m['name']}'s {move_name}!")
            else:
                e_dmg, _ = calc_damage(m_atk, atk_mult, b["def"], crit_pct=8.0)
                if guarding:
                    e_dmg = max(1, int(e_dmg * 0.30))
                if b["shield_hp"] > 0:
                    absorbed = min(b["shield_hp"], e_dmg)
                    b["shield_hp"] -= absorbed
                    e_dmg -= absorbed

                b["hp"] -= e_dmg
                logs.append(f"👹 {m['name']} used <b>{move_name}</b> → <code>{e_dmg:,}</code> DMG!")

                # Will of D. / Second Wind Clutch!
                if b["hp"] <= 0 and not b["second_wind_used"] and (b["will"] >= 15 or b["haki_conq"] > 0):
                    b["second_wind_used"] = True
                    b["hp"] = 1
                    b["charges"] = min(b["max_charges"], b["charges"] + 2)
                    logs.append("🔥 <b>UNBREAKABLE WILL!</b> You survived on <code>1 HP</code> (+2 Charges)!")

                if b["hp"] <= 0:
                    b["hp"] = 0
                    b["finished"] = True
                    b["victory"] = False

    # Tick Down Timers & Roll Next Enemy Intent
    b["turn"] += 1
    b["evade_turns"] = max(0, b["evade_turns"] - 1)
    b["fruit_sealed_turns"] = max(0, b["fruit_sealed_turns"] - 1)
    m["stagger_turns"] = max(0, m["stagger_turns"] - 1)
    m["weaken_turns"] = max(0, m["weaken_turns"] - 1)

    m["intent"] = "heavy" if (not b["finished"] and random.random() < 0.35) else "normal"
    b["log"] = logs[-4:]
    return {"ok": True}

def format_battle_hud(b: dict) -> str:
    m = b["monster"]
    m_bar = progress_bar(m["hp"], m["max_hp"], length=10)
    p_bar = progress_bar(b["hp"], b["max_hp"], length=10)

    telegraph = f"\n⚠️ <i>TELEGRAPH: Preparing <b>{m['heavy_move']}</b> next turn! (Parry/Guard ready!)</i>" if m["intent"] == "heavy" else ""
    stagger_tag = " 💥[STAGGERED]" if m["stagger_turns"] > 0 else ""
    pet_line = f"\n🐾 Pet: {b['pet_info']['name']} <i>(Grind Bonus Active)</i>" if b["pet_info"] else ""
    history = "\n".join(b["log"])

    return (
        f"<b>{b['region_name']}</b>  •  Turn <code>{b['turn']}</code>\n"
        f"─────────────────────────\n"
        f"👹 <b>{m['name']}</b> (Lv.{m['level']}){stagger_tag}\n"
        f"❤️ <code>{m['hp']:,} / {m['max_hp']:,}</code>  •  🛡️ Posture: <code>{m['posture']}/{m['posture_max']}</code>\n"
        f"[{m_bar}]{telegraph}\n\n"
        f"🏴‍☠️ <b>{b['player_name']}</b> (Lv.{b['player_lv']})\n"
        f"❤️ <code>{b['hp']:,} / {b['max_hp']:,}</code>  •  ⚡ Energy: <code>{b['energy']}/{b['max_energy']}</code>  •  🔥 Chg: <code>{b['charges']}/{b['max_charges']}</code>\n"
        f"[{p_bar}]{pet_line}\n\n"
        f"{history}"
    )