import html
import random
from game.abil_fruits import FRUIT_ABILITIES
from game.characters import compute_derived_stats
from game.weapons import WEAPONS, get_weapon_atk
from utils.ui_helpers import progress_bar

ACTIVE_BATTLES: dict[int, dict] = {}

def create_battle_state(
    player: dict,
    monster: dict,
    pet_info: dict | None = None,
    region_name: str = "🌊 East Blue",
    weather: str = "",
    gauntlet_wave: int = 0,
) -> dict:
    derived = compute_derived_stats(player)
    wid = player["weapon_id"]
    weapon = WEAPONS.get(wid, WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(
        wid, player["weapon_upgrade"], player["is_black_blade"],
        player.get("weapon_durability", 50), player.get("weapon_max_durability", 50),
    )

    total_atk = derived["atk"] + w_atk
    total_def = derived["def"]
    spd = derived["speed"] + weapon.get("spd_bonus", 0)
    crit = derived["crit_pct"] + weapon.get("crit_bonus", 0.0)
    dodge = derived["dodge_pct"]
    fid = player.get("fruit_id")
    fid2 = player.get("fruit_id_2")

    max_hp = derived["max_hp"]
    if fid == "uo_uo_seiryu":
        max_hp = int(max_hp * 1.20)
    if fid == "magu_magu":
        total_atk = int(total_atk * 1.20)
    if fid == "hito_hito_daibutsu":
        total_def = int(total_def * 1.30)
    if fid == "pika_pika":
        spd = int(spd * 1.40)
    elif fid == "goro_goro":
        spd = int(spd * 1.25)
    if fid == "sube_sube":
        dodge += 18.0
    elif fid == "mochi_mochi":
        dodge += 20.0 + (20.0 if player.get("haki_observation", 0) >= 3 else 0.0)

    # Full Moon Mink Sulong Buff!
    sulong = player["race"] == "mink" and "FULL MOON" in weather.upper()
    if sulong:
        total_atk = int(total_atk * 1.35)
        spd = int(spd * 1.35)

    # Starting Armor / Host / Blocks / Revive Stocks
    armor_hp = 0
    host_active = False
    if fid == "bisu_bisu":
        armor_hp = int(max_hp * 0.25)
        host_active = True
    elif fid == "doru_doru":
        armor_hp = int(max_hp * 0.15)
    elif fid == "bari_bari":
        armor_hp = int(max_hp * 0.18)
    elif fid == "hito_hito_daibutsu":
        armor_hp = int(max_hp * 0.25)

    blocks = 1 if fid in ("bari_bari", "nikyu_nikyu") else 0
    revive_stocks = 2 if fid == "tori_phoenix" else (1 if fid == "goro_goro" else 0)

    state = {
        "user_id": player["user_id"],
        "player_name": f"{player['epithet']} {player['character_name']}",
        "player_lv": player["level"],
        "race": player["race"],
        "faction": player["faction"],
        "region_name": region_name,
        "sulong": sulong,
        "hp": max_hp, "max_hp": max_hp,
        "armor_hp": armor_hp, "armor_max": armor_hp, "host_active": host_active,
        "blocks": blocks,
        "energy": derived["max_energy"], "max_energy": derived["max_energy"],
        "atk": total_atk, "def": total_def, "spd": spd,
        "crit_pct": min(75.0, crit), "dodge_pct": min(65.0, dodge),
        "will": player["will_stat"],
        "charges": 0, "max_charges": 5,
        "fruit_id": fid, "fruit_tier": player.get("fruit_tier", 1),
        "fruit_id_2": fid2, "fruit_tier_2": player.get("fruit_tier_2", 1),
        "refused_fruit": player.get("refused_fruit", False),
        "weapon_id": wid, "weapon": weapon, "weapon_ore": player.get("weapon_ore"),
        "is_black_blade": player.get("is_black_blade", False),
        "haki_arm": player.get("haki_armament", 0),
        "haki_obs": player.get("haki_observation", 0),
        "haki_conq": player.get("haki_conqueror", 0),
        "pet_info": pet_info,
        # Living Field Summon (own HP bar!)
        "summon_name": None, "summon_hp": 0, "summon_max": 0,
        # Tactical States
        "evade_turns": 0, "momentum": 0, "revive_stocks": revive_stocks,
        "mode_turns": 0, "mode_name": None, "ult_cd": 0, "ult_uses": 0,
        "second_wind_used": False, "fruit_sealed_turns": 0,
        "gauntlet_wave": gauntlet_wave,
        "turn": 1, "monster": monster,
        "log": [f"⚔️ {monster['flavor']}"],
        "finished": False, "victory": False,
    }
    ACTIVE_BATTLES[player["user_id"]] = state
    return state

def can_hit_logia(b: dict) -> bool:
    return (
        b["haki_arm"] > 0
        or b["weapon"]["seastone"]
        or b.get("weapon_ore") == "seastone_ore"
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

def _apply_tags(b: dict, m: dict, tags: list[str], dealt_dmg: int, logs: list[str]):
    fid = b["fruit_id"]
    for tag in tags:
        if tag == "burn_50":
            m["burn_turns"] = 3
            m["burn_atk"] = max(20, int(b["atk"] * 0.50))
            logs.append("🔥 Ignited (50% ATK Burn/round, 3t)!")
        elif tag == "burn_100":
            m["burn_turns"] = 3
            m["burn_atk"] = max(35, int(b["atk"] * 1.00))
            logs.append("🌋 Blazing Inferno (100% ATK Burn/round, 3t)!")
        elif tag == "bleed":
            m["bleed_turns"] = 3
            logs.append("🩸 Inflicted deep Bleed (3t)!")
        elif tag == "poison_stack":
            m["poison_stacks"] = min(3, m.get("poison_stacks", 0) + 1)
            logs.append(f"☠️ Hydra Venom (<code>{m['poison_stacks']}/3</code>)!")
        elif tag in ("freeze_1", "freeze_2"):
            m["stun_turns"] = max(m["stun_turns"], 2 if tag == "freeze_2" else 1)
            logs.append(f"❄️ Target FROZEN ({m['stun_turns']}t)!")
        elif tag == "paralyze_guard":
            if random.random() < 0.60:
                m["stun_turns"] = max(m["stun_turns"], 1)
                logs.append("⚡ Paralyzed by 200M Volts!")
        elif tag in ("disrupt_25", "disrupt_35"):
            m["disrupt_pct"] = 35 if tag == "disrupt_35" else 25
            logs.append(f"💫 Move Disruption ({m['disrupt_pct']}%) active!")
        elif tag == "weaken_25":
            m["weaken_turns"] = 2
            logs.append("🫧 Target ATK reduced by 25% (2t)!")
        elif tag == "evade_30":
            b["evade_turns"] = 2
            logs.append("💨 Evasion boosted (+30% for 2t)!")
        elif tag == "momentum_10":
            b["momentum"] = min(6, b["momentum"] + 1)
            logs.append(f"📈 Momentum rising (+{b['momentum']*10}% DMG)!")
        elif tag in ("block_1", "block_2"):
            add_b = 2 if tag == "block_2" else 1
            b["blocks"] = min(4, b["blocks"] + add_b)
            logs.append(f"🛡️ Gained <code>+{add_b}</code> Real Block!")
        elif tag in ("armor_15", "armor_20", "armor_25", "armor_30", "host_reforge"):
            pct = int(tag.split("_")[1]) / 100.0 if "_" in tag and tag != "host_reforge" else 0.28
            add_a = int(b["max_hp"] * pct)
            b["armor_hp"] += add_a
            b["armor_max"] = max(b["armor_max"], b["armor_hp"])
            if tag == "host_reforge":
                b["host_active"] = True
            logs.append(f"🧱 Armor fortified (<code>+{add_a:,}</code>)!")
        elif tag in ("heal_15", "heal_20", "heal_25"):
            pct = int(tag.split("_")[1]) / 100.0
            heal = int(b["max_hp"] * pct)
            b["hp"] = min(b["max_hp"], b["hp"] + heal)
            logs.append(f"💚 Regenerated <code>+{heal:,} HP</code>!")
        elif tag == "summon_unit" and fid in FRUIT_ABILITIES and FRUIT_ABILITIES[fid]["summon"]:
            s = FRUIT_ABILITIES[fid]["summon"]
            shp = int(b["max_hp"] * s["hp_pct"])
            b["summon_name"], b["summon_hp"], b["summon_max"] = s["name"], shp, shp
            logs.append(f"👥 Summoned <b>{s['name']}</b> (<code>{shp:,} HP</code>)!")
        elif tag in ("max_hp_15", "max_hp_20", "max_hp_25") and dealt_dmg > 0:
            pct = int(tag.split("_")[2]) / 100.0
            shave = max(10, int(dealt_dmg * pct))
            m["max_hp"] = max(m["hp"], m["max_hp"] - shave)
            logs.append(f"🌋 Permanently scarred Max HP by <code>-{shave:,}</code>!")
        elif tag == "negative_hollow":
            m["weaken_turns"] = 2
            m["stun_turns"] = max(m["stun_turns"], 1)
            logs.append("👻 Negative Hollow shattered target morale!")

def execute_player_turn(b: dict, action: str) -> dict:
    m = b["monster"]
    logs = []
    mom_mult = 1.0 + (b["momentum"] * 0.10)

    if action == "strike":
        b["charges"] = min(b["max_charges"], b["charges"] + 1)
        b["energy"] = min(b["max_energy"], b["energy"] + 22)
        pen = 0.12 if b["haki_arm"] > 0 else 0.0
        dmg, crit = calc_damage(int(b["atk"] * mom_mult), 1.0, m["def"], pen=pen, crit_pct=b["crit_pct"])
        if m["is_logia"] and not can_hit_logia(b):
            dmg = max(1, int(dmg * 0.15))
            logs.append(f"💨 Logia body grazed for <code>{dmg}</code> DMG.")
        else:
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - 20)
            logs.append(f"⚔️ Struck <b>{m['name']}</b> for <code>{dmg:,}</code>! {'💥' if crit else ''}")

    elif action == "weapon":
        w = b["weapon"]
        cost = w["energy_cost"]
        if b["energy"] < cost:
            return {"error": f"⚡ Need {cost} Energy! Catch Breath to recover."}
        b["energy"] -= cost
        b["charges"] = min(b["max_charges"], b["charges"] + 1)

        if w.get("curse") == "enma_drain":
            drain = int(b["max_energy"] * 0.12)
            if b["energy"] >= drain:
                b["energy"] -= drain
                logs.append(f"🟣 <i>Enma drank {drain}⚡!</i>")
            else:
                hp_d = int(b["max_hp"] * 0.12)
                b["hp"] = max(1, b["hp"] - hp_d)
                logs.append(f"🩸 <b>ENMA CURSE:</b> -{hp_d} HP!")
        elif w.get("curse") == "kitetsu_gamble" and random.random() < 0.12:
            self_c = max(10, int(b["max_hp"] * 0.06))
            b["hp"] = max(1, b["hp"] - self_c)
            logs.append(f"🩸 <i>Kitetsu bit back (-{self_c} HP)!</i>")

        ore = b.get("weapon_ore")
        pen = 0.30 if (b["haki_arm"] > 0 or w["seastone"] or ore == "seastone_ore") else 0.0
        if ore == "wapometal":
            pen += 0.20
        w_mult = w["skill_mult"] * (1.25 if (ore == "tamahagane" and b["hp"] <= b["max_hp"] * 0.30) else 1.0)

        dmg, crit = calc_damage(int(b["atk"] * mom_mult), w_mult, m["def"], pen=min(0.85, pen), crit_pct=b["crit_pct"] + 8)
        if m["is_logia"] and not can_hit_logia(b):
            dmg = max(1, int(dmg * 0.15))
            logs.append(f"💨 Logia grazed by {w['skill_name']} for <code>{dmg}</code>!")
        else:
            if m["stagger_turns"] > 0:
                dmg = int(dmg * 1.75)
            m["hp"] = max(0, m["hp"] - dmg)
            m["posture"] = max(0, m["posture"] - w["posture_dmg"])
            if (w["seastone"] or ore == "seastone_ore") and m["is_logia"]:
                m["stun_turns"] = max(m["stun_turns"], 1)
                logs.append("💠 <b>KAIROSEKI PIN!</b> Logia suppressed 1t!")
            if ore == "tamahagane":
                m["burn_turns"] = 3
                m["burn_atk"] = max(20, int(b["atk"] * 0.45))
            logs.append(f"🗡️ <b>{w['skill_name']}</b> → <code>{dmg:,}</code>! {'💥' if crit else ''}")

    elif action in ("fruit_1", "fruit_ult", "sub_1", "sub_2", "fruit2_1"):
        use_fid = b["fruit_id_2"] if action == "fruit2_1" else b["fruit_id"]
        if not use_fid or use_fid not in FRUIT_ABILITIES or b["fruit_sealed_turns"] > 0:
            return {"error": "🚫 Devil Fruit sealed or none!"}
        ab = FRUIT_ABILITIES[use_fid]

        if action in ("sub_1", "sub_2"):
            if b["mode_turns"] <= 0 or not ab["mode"]:
                return {"error": "🔒 Form expired!"}
            sk = ab["mode"][action]
            if b["energy"] < sk["energy"]:
                return {"error": f"⚡ Need {sk['energy']} Energy!"}
            b["energy"] -= sk["energy"]
            mult, post_d, label, tags = sk["mult"], 38, sk["name"], sk.get("tags", [])
        else:
            sk_key = "sig_1" if action in ("fruit_1", "fruit2_1") else "ult"
            sk = ab[sk_key]
            tier_chk = b["fruit_tier_2"] if action == "fruit2_1" else b["fruit_tier"]
            if tier_chk < sk["tier_req"]:
                return {"error": f"🔒 Requires Tier {sk['tier_req']}!"}
            if action == "fruit_ult":
                if b["ult_uses"] >= sk["limit"]:
                    return {"error": f"🚫 Limit reached ({sk['limit']}/match)!"}
                if b["ult_cd"] > 0:
                    return {"error": f"⏳ Cooldown: {b['ult_cd']}t left!"}
            if b["energy"] < sk["energy"] or b["charges"] < sk["charges"]:
                return {"error": f"⚡/🔥 Need {sk['energy']}⚡ & {sk['charges']}🔥!"}

            b["energy"] -= sk["energy"]
            b["charges"] -= sk["charges"]
            if action in ("fruit_1", "fruit2_1"):
                b["charges"] = min(b["max_charges"], b["charges"] + 1)
            else:
                b["ult_uses"] += 1
                b["ult_cd"] = sk["cooldown"]
                if ab["mode"]:
                    b["mode_name"], b["mode_turns"] = ab["mode"]["name"], ab["mode"]["turns"]
                    logs.append(f"🌀 <b>FORM ACTIVE:</b> {b['mode_name']} ({b['mode_turns']}t)!")
            mult, post_d, label, tags = sk["mult"], sk["posture_dmg"], sk["name"], sk.get("tags", [])

        dealt = 0
        if mult > 0:
            pen = 0.25 if b["haki_arm"] > 0 else 0.0
            if "bypass_armor" in tags:
                pen = max(pen, 0.55)
            dealt, crit = calc_damage(int(b["atk"] * mom_mult), mult, m["def"], pen=pen, crit_pct=b["crit_pct"] + 6)
            if b["haki_conq"] >= 3:
                dealt = int(dealt * 1.30)
            if m["stagger_turns"] > 0:
                dealt = int(dealt * 1.75)
            m["hp"] = max(0, m["hp"] - dealt)
            m["posture"] = max(0, m["posture"] - post_d)
            logs.append(f"🍇 <b>{label}</b> → <code>{dealt:,}</code>! {'💥' if crit else ''}")
        else:
            logs.append(f"🍇 Activated <b>{label}</b>!")
        _apply_tags(b, m, tags, dealt, logs)

    elif action == "breathe":
        rec = int(b["max_energy"] * 0.32)
        b["energy"] = min(b["max_energy"], b["energy"] + rec)
        b["charges"] = min(b["max_charges"], b["charges"] + 1)
        logs.append(f"🌬️ <b>Caught Breath:</b> <code>+{rec} ⚡</code> & <code>+1 🔥</code>")

    # Boss Posture Shatter
    if m["hp"] > 0 and m["posture"] <= 0 and m["stagger_turns"] == 0:
        m["stagger_turns"] = 2
        m["posture"] = m["posture_max"]
        logs.append(f"💥 <b>POSTURE BROKEN!</b> {m['name']} staggered (1.75x DMG, 2t)!")

    # Enemy DoTs (Burn / Bleed / Hydra Poison)
    if m["hp"] > 0 and m["burn_turns"] > 0:
        bd = m.get("burn_atk", max(20, int(m["max_hp"] * 0.05)))
        m["hp"] = max(0, m["hp"] - bd)
        m["burn_turns"] -= 1
        logs.append(f"🔥 Burn ticked: <code>-{bd:,}</code>")
    if m["hp"] > 0 and m.get("bleed_turns", 0) > 0:
        bld = max(15, int(m["max_hp"] * 0.045))
        m["hp"] = max(0, m["hp"] - bld)
        m["bleed_turns"] -= 1
        logs.append(f"🩸 Bleed: <code>-{bld:,}</code>")
    if m["hp"] > 0 and m.get("poison_stacks", 0) > 0:
        pd = max(20, int(m["max_hp"] * 0.035 * m["poison_stacks"]))
        m["hp"] = max(0, m["hp"] - pd)
        logs.append(f"☠️ Venom (x{m['poison_stacks']}): <code>-{pd:,}</code>")

    if m["hp"] <= 0:
        if m["phases_left"] > 0:
            m["phases_left"] -= 1
            m["hp"] = int(m["max_hp"] * 0.75)
            m["atk"] = int(m["atk"] * 1.18)
            m["posture"] = m["posture_max"]
            m["intent"] = "heavy"
            logs.append(f"⚡ <b>PHASE 2!</b> {m['name']} surges back at 75% HP!")
        else:
            b["finished"] = True
            b["victory"] = True
            b["log"] = logs
            return {"ok": True}

    # Monster Counter-Turn
    if m["stun_turns"] > 0:
        m["stun_turns"] -= 1
        logs.append(f"💫 {m['name']} couldn't move!")
    elif m.get("disrupt_pct", 0) > 0 and random.random() * 100 < m["disrupt_pct"]:
        m["disrupt_pct"] = 0
        logs.append(f"🌀 <b>DISRUPTED!</b> {m['name']}'s attack misfired!")
    else:
        m["disrupt_pct"] = 0
        atk_mult = 1.65 if m["intent"] == "heavy" else 1.0
        move_name = m["heavy_move"] if m["intent"] == "heavy" else "Strike"
        m_atk = int(m["atk"] * (0.75 if m["weaken_turns"] > 0 else 1.0))

        dodge_chance = b["dodge_pct"] + (30.0 if b["evade_turns"] > 0 else 0.0)
        if random.random() * 100 < dodge_chance:
            logs.append(f"🍃 <b>DODGED</b> {move_name}!")
            if b["fruit_id"] == "soru_soru" and b["summon_hp"] > 0:
                z_dmg, _ = calc_damage(b["atk"], 0.85, m["def"])
                m["hp"] = max(1, m["hp"] - z_dmg)
                logs.append(f"⚡ <i>Zeus struck on Dodge for <code>{z_dmg:,}</code>!</i>")
        elif b["blocks"] > 0:
            b["blocks"] -= 1
            logs.append(f"🛡️ <b>BLOCKED</b> {move_name}! (Blocks left: <code>{b['blocks']}</code>)")
        else:
            e_dmg, _ = calc_damage(m_atk, atk_mult, b["def"], crit_pct=8.0)
            if b["fruit_id"] == "uo_uo_seiryu":
                e_dmg = int(e_dmg * 0.75)
            elif b["fruit_id"] == "yami_yami":
                e_dmg = int(e_dmg * 1.15)

            # 1. Living Summon absorbs FIRST!
            if b["summon_hp"] > 0:
                abs_s = min(b["summon_hp"], e_dmg)
                b["summon_hp"] -= abs_s
                e_dmg -= abs_s
                logs.append(f"👥 <b>{b['summon_name']}</b> tanked <code>{abs_s:,}</code>!")
                if b["summon_hp"] <= 0:
                    b["summon_name"] = None
                    logs.append("💥 Summon destroyed!")

            # 2. Breakable Armor / Biscuit Host absorbs SECOND!
            if e_dmg > 0 and b["armor_hp"] > 0:
                abs_a = min(b["armor_hp"], e_dmg)
                b["armor_hp"] -= abs_a
                e_dmg -= abs_a
                if b["armor_hp"] <= 0 and b["host_active"]:
                    b["host_active"] = False
                    logs.append("🍪💥 <b>ARMOR SHATTERED!</b> Real body exposed!")

            # 3. Real HP takes remaining DMG!
            if e_dmg > 0:
                b["hp"] -= e_dmg
                logs.append(f"👹 {m['name']} <b>{move_name}</b> → <code>{e_dmg:,}</code>!")
                if b["fruit_id"] == "supa_supa":
                    m["hp"] = max(1, m["hp"] - max(5, int(e_dmg * 0.15)))

            if b["hp"] <= 0 and b.get("revive_stocks", 0) > 0:
                b["revive_stocks"] -= 1
                b["hp"] = max(1, int(b["max_hp"] * (0.35 if b["fruit_id"] == "tori_phoenix" else 0.20)))
                logs.append(f"🔥 <b>REVIVED</b> at <code>{b['hp']:,} HP</code>! (Stocks: {b['revive_stocks']})")
            elif b["hp"] <= 0 and not b["second_wind_used"] and (b["will"] >= 15 or b["haki_conq"] > 0):
                b["second_wind_used"] = True
                b["hp"] = 1
                b["charges"] = min(b["max_charges"], b["charges"] + 2)
                logs.append("🔥 <b>UNBREAKABLE WILL!</b> Survived on <code>1 HP</code>!")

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
    m_bar = progress_bar(m["hp"], m["max_hp"], 10, "▓", "░")

    if b.get("host_active") and b.get("armor_hp", 0) > 0:
        a_bar = progress_bar(b["armor_hp"], b["armor_max"], 10, "▓", "░")
        p_status = f"🍪 <b>Biscuit Armor Host</b>: <code>{b['armor_hp']:,}/{b['armor_max']:,}</code> (<i>HP Hidden</i>)\n[{a_bar}]"
    else:
        p_bar = progress_bar(b["hp"], b["max_hp"], 10, "▓", "░")
        armor_tag = f" • 🧱{b['armor_hp']:,}" if b.get("armor_hp", 0) > 0 else ""
        p_status = f"❤️ <code>{b['hp']:,}/{b['max_hp']:,}</code> • ⚡ <code>{b['energy']}</code> • 🔥 <code>{b['charges']}/5</code>{armor_tag}\n[{p_bar}]"

    sum_line = f"\n👥 <b>{b['summon_name']}</b>: <code>{b['summon_hp']:,}/{b['summon_max']:,}</code>" if b.get("summon_hp", 0) > 0 else ""
    blk_tag = f" • 🛡️x{b['blocks']}" if b.get("blocks", 0) > 0 else ""
    mode_tag = f" • 🌀 {b['mode_name']} ({b['mode_turns']}t)" if b.get("mode_turns", 0) > 0 else ""
    stagger = " 💥[STAGGERED]" if m["stagger_turns"] > 0 else ""
    tele = f"\n⚠️ <i>{m['name']} is winding up <b>{m['heavy_move']}</b>!</i>" if m["intent"] == "heavy" else ""

    return (
        f"⚔️ <b>{b['region_name']}</b> • Turn <code>{b['turn']}</code>\n"
        f"▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n"
        f"👹 <b>{m['name']}</b> (Lv.{m['level']}){stagger}\n"
        f"❤️ <code>{m['hp']:,}/{m['max_hp']:,}</code> • 🛡️ <code>{m['posture']}/{m['posture_max']}</code>\n[{m_bar}]{tele}\n\n"
        f"🏴‍☠️ <b>{html.escape(b['player_name'])}</b>{blk_tag}{mode_tag}\n{p_status}{sum_line}\n"
        f"<blockquote>" + "\n".join(b["log"]) + "</blockquote>"
    )