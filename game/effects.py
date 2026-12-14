# 15 Authentic Status Mechanics: 5 Multi-Stage Ladders + 10 Tactical Combat Effects

STATUS_LADDERS = {
    "hypothermia": {
        "name": "Hypothermia", "emoji": "❄️",
        "stage_1": {"name": "Chilled", "spd_cut": 0.15, "dodge_cut": 10.0, "acc_cut": 10.0, "sta_tax": 0.10, "dot": 0},
        "stage_2": {"name": "Frostbitten", "spd_cut": 0.30, "atk_cut": 0.20, "def_cut": 0.20, "dot": 95},
        "stage_3": {"name": "Deep-Frozen", "skip_turn": True, "chip_mit": 0.30, "shatter_crit": 0.65},
    },
    "scorch": {
        "name": "Solar Meltdown", "emoji": "🔥",
        "stage_1": {"name": "Singed", "def_cut": 0.10, "sta_tax": 0.10, "dot": 55},
        "stage_2": {"name": "Scorched", "def_cut": 0.25, "atk_cut": 0.15, "dot": 130},
        "stage_3": {"name": "Meltdown", "def_cut": 0.35, "atk_cut": 0.20, "shatter_crit": 0.55, "dot": 220},
    },
    "toxin": {
        "name": "Hydra Neurotoxin", "emoji": "☠️",
        "stage_1": {"name": "Intoxicated", "dodge_cut": 8.0, "acc_cut": 12.0, "dot": 65},
        "stage_2": {"name": "Organ Failure", "atk_cut": 0.25, "spd_cut": 0.20, "dot": 145},
        "stage_3": {"name": "Venom Hell", "skill_fail_pct": 45, "shatter_crit": 0.50, "dot": 240},
    },
    "overcharge": {
        "name": "Voltage Overload", "emoji": "⚡",
        "stage_1": {"name": "Static", "dodge_cut": 10.0, "sta_tax": 0.15, "dot": 35},
        "stage_2": {"name": "Arc-Paralyzed", "spd_cut": 0.35, "skill_fail_pct": 30, "dot": 90},
        "stage_3": {"name": "Cardiac Arrest", "skip_turn": True, "chip_mit": 0.10, "shatter_crit": 0.60},
    },
    "hemorrhage": {
        "name": "Hemorrhage", "emoji": "🩸",
        "stage_1": {"name": "Gashed", "dot": 60},
        "stage_2": {"name": "Arterial Bleed", "sta_regen_cut": 0.25, "dot": 135},
        "stage_3": {"name": "Tendon Sever", "spd_cut": 0.30, "atk_cut": 0.25, "shatter_crit": 0.45, "dot": 180},
    },
}

# Secondary Tactical Statuses tracked cleanly on every fighter dict:
#   dehydration_turns: -50% Healing & -50% Stamina Regen (Suna Suna)
#   blind_turns: -35% Accuracy (Moku Moku / Steam Clash)
#   gravity_turns: 0% Dodge + +15 Stamina tax (Zushi Zushi)
#   petrify_turns: Skips turn, next heavy hit shatters for 1.65x (Mero / Seastone)
#   silence_turns: Locks Devil Fruit active skills (Yami / Seastone)
#   terror_turns: -30% ATK & Crit (Horo / Soru / Conqueror Pressure)
#   confusion_turns: 30% chance active move hits self / misfires (Ope / Mane)
#   trauma_turns: -30% Healing received (Post-Shatter)
#   death_mark: {"turns": int, "accum_dmg": int} -> Detonates for 35% of dmg taken during mark!
#   thorns_pct: Reflects % of close-range melee hits back!
#   regen_turns: Heals +8% Max HP per round (Phoenix / Self-Stitch)

def apply_ladder_stack(target: dict, ladder_id: str, amount: int = 1, logs: list[str] | None = None) -> int:
    if ladder_id not in STATUS_LADDERS:
        return 0
    ladders = target.setdefault("ladders", {})
    cur = ladders.get(ladder_id, 0)
    imm = target.setdefault("cc_immunity", {}).get(ladder_id, 0)

    new_val = min(3, cur + amount)
    if new_val == 3 and imm > 0:
        new_val = 2
        if logs is not None:
            logs.append(f"🛡️ Post-Shock Immunity prevented Stage 3 {STATUS_LADDERS[ladder_id]['name']}!")

    ladders[ladder_id] = new_val
    info = STATUS_LADDERS[ladder_id]
    if logs is not None and new_val > cur:
        logs.append(f"{info['emoji']} <b>{info['name']} → Stage {new_val}: {info[f'stage_{new_val}']['name']}!</b>")
    return new_val

def trigger_stage3_shatter(target: dict, ladder_id: str, logs: list[str] | None = None) -> float:
    ladders = target.get("ladders", {})
    if ladders.get(ladder_id, 0) < 3:
        return 1.0
    info = STATUS_LADDERS[ladder_id]
    bonus = 1.0 + info["stage_3"]["shatter_crit"]
    ladders[ladder_id] = 0
    target.setdefault("cc_immunity", {})[ladder_id] = 2
    target["trauma_turns"] = max(target.get("trauma_turns", 0), 2)
    if logs is not None:
        logs.append(f"💥{info['emoji']} <b>BRITTLE SHATTER!</b> (+{int(info['stage_3']['shatter_crit']*100)}% Crit &amp; 2t Internal Trauma!)")
    return bonus

def get_status_modifiers(target: dict) -> dict:
    ladders = target.get("ladders", {})
    spd_cut, atk_cut, def_cut, dodge_cut, acc_cut, sta_tax = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    sta_regen_mult = 1.0
    dot_total, skill_fail_pct, chip_mit = 0, 0, 0.0
    skip_turn = target.get("petrify_turns", 0) > 0

    for lid, stg in ladders.items():
        if stg <= 0 or lid not in STATUS_LADDERS:
            continue
        s = STATUS_LADDERS[lid][f"stage_{stg}"]
        spd_cut += s.get("spd_cut", 0.0)
        atk_cut += s.get("atk_cut", 0.0)
        def_cut += s.get("def_cut", 0.0)
        dodge_cut += s.get("dodge_cut", 0.0)
        acc_cut += s.get("acc_cut", 0.0)
        sta_tax += s.get("sta_tax", 0.0)
        sta_regen_mult *= (1.0 - s.get("sta_regen_cut", 0.0))
        dot_total += s.get("dot", 0)
        skill_fail_pct = max(skill_fail_pct, s.get("skill_fail_pct", 0))
        if s.get("skip_turn"):
            skip_turn = True
        chip_mit = max(chip_mit, s.get("chip_mit", 0.0))

    if target.get("dehydration_turns", 0) > 0:
        sta_regen_mult *= 0.50
    if target.get("blind_turns", 0) > 0:
        acc_cut += 35.0
    if target.get("terror_turns", 0) > 0:
        atk_cut += 0.30
    if target.get("gravity_turns", 0) > 0:
        dodge_cut += 100.0
        sta_tax += 0.25

    return {
        "spd_mult": max(0.25, 1.0 - spd_cut),
        "atk_mult": max(0.35, 1.0 - atk_cut),
        "def_mult": max(0.35, 1.0 - def_cut),
        "dodge_cut": dodge_cut,
        "acc_cut": acc_cut,
        "sta_tax": 1.0 + sta_tax,
        "sta_regen_mult": max(0.0, sta_regen_mult),
        "dot": dot_total,
        "skill_fail_pct": skill_fail_pct,
        "skip_turn": skip_turn,
        "chip_mit": chip_mit,
    }