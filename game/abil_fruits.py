from game.fruits import DEVIL_FRUITS

def _ab(s1_n, s1_e, s1_m, s1_p, s1_eff, s1_desc, s1_scale,
        u_n, u_e, u_c, u_m, u_p, u_eff, u_desc, u_scale,
        *, mode_name=None, mode_turns=0, cd=3, limit=2,
        sub1=None, sub2=None, hijack=None, restrict=None):
    return {
        "sig_1": {"name": s1_n, "tier_req": 1, "energy": s1_e, "charges": 0, "mult": s1_m, "posture_dmg": s1_p, "effect": s1_eff, "summary": s1_desc, "tier_notes": s1_scale},
        "ult": {"name": u_n, "tier_req": 3, "energy": u_e, "charges": u_c, "mult": u_m, "posture_dmg": u_p, "effect": u_eff, "summary": u_desc, "tier_notes": u_scale, "cooldown": cd, "limit": limit},
        "mode": {"name": mode_name, "turns": mode_turns, "sub_1": sub1, "sub_2": sub2} if mode_name else None,
        "ui_hijack": hijack,
        "restrictions": restrict or "Standard Energy & Charge rules apply; sealed by Seastone or Yami-Yami.",
    }

FRUIT_ABILITIES = {
    "bara_bara": _ab(
        "Bara Bara Cannon", 40, 1.55, 18, None,
        "Launches detached fist past front guard mitigation.", "[Rookie] 1.55x | [T4+] +20% Crit",
        "World Sever Festival", 105, 3, 2.75, 45, "evade_buff",
        "Splits body into a whirling blade storm (+35% Dodge for 2 turns).",
        "[Non-Haki] Immune to Slash counters | [Awakened T5] Shreds ground (-25% DEF).",
    ),
    "sube_sube": _ab(
        "Frictionless Tackle", 35, 1.45, 15, "evade_buff",
        "High-speed slide granting +35% Dodge for 2 turns.", "[Base] 1.45x + Dodge | [T3+] +15% SPD",
        "Zero-Grip Mirage", 95, 3, 2.40, 32, "evade_buff",
        "Makes enemy footing frictionless—evading Heavy Strikes without Haki.",
        "[Non-Haki] Heavy miss window | [Haki] Reduces incoming damage.",
    ),
    "kilo_kilo": _ab(
        "10,000 Kilo Guillotine", 50, 1.75, 42, "shatter_posture",
        "Crushing mass drop that shreds Boss Posture.", "[Base] +42 Posture | [T4+] Stuns Staggered foes",
        "Gravity Meteor Press", 115, 3, 2.95, 75, "shatter_posture",
        "Full-mass meteor drop shattering Guard stances.", "[Guarding Target] Breaks Guard instantly.",
    ),
    "bane_bane": _ab(
        "Spring Hopper", 40, 1.55, 22, None,
        "Ricochets off walls for a high-velocity strike.", "[Base] Fast | [Mastery] +20% Crit",
        "Sonic Spring Snipe", 105, 3, 2.85, 48, "stagger_bonus",
        "Full-coil bullet punch across the arena.", "[Base] 2.85x | [T5] +35% SPD surge.",
    ),
    "awa_awa": _ab(
        "Golden Hour Soap", 40, 1.40, 16, "weaken_atk",
        "Washed armor: cuts enemy ATK by 25% for 2 turns.", "[Base] -25% ATK | [T3+] Cuts Accuracy",
        "Bubble Prison Cleanse", 100, 3, 2.50, 35, "weaken_atk",
        "Traps enemy inside giant soap bubble, stripping buffs.", "[Non-Haki] Halves next hit.",
    ),
    "bomu_bomu": _ab(
        "Nose Fancy Cannon", 45, 1.65, 28, "burn",
        "Armor-piercing explosive blast + Burn.", "[Base] 20% Armor Pen | [T3+] Burn tick",
        "Breeze Breath Detonation", 115, 3, 2.95, 52, "burn",
        "Full-body blast wave scorching the entire battlefield.", "[Base] 2.95x + Burn.",
    ),
    "doru_doru": _ab(
        "Candle Champion Fist", 45, 1.55, 26, "shield",
        "Strikes with steel-hard wax + grants 20% HP Shield.", "[Weakness] Fire melts Wax 2x faster.",
        "Candelabra Bastion", 105, 3, 2.55, 42, "shield",
        "Raises a steel-wax fortress shielding 25% Max HP.", "[Non-Haki] Traps enemy 1 turn.",
    ),
    "ori_ori": _ab(
        "Awase Baori Shackles", 45, 1.50, 25, "stun_chance",
        "Iron rings bind target (55% Stun chance).", "[Base] Bind Stun | [T3+] Locks Flee",
        "Iron Cage Execution", 110, 3, 2.65, 50, "stun_chance",
        "Drops an iron cage around target, crushing Posture.", "[Rookie/Elite] Stun + -30% SPD.",
    ),
    "guru_guru": _ab(
        "Propeller Cyclone", 40, 1.55, 22, "evade_buff",
        "High-RPM slash while rising out of melee range.", "[Base] 1.55x + Dodge | [T3+] +15% Crit",
        "Tempest Rotor Dive", 105, 3, 2.75, 44, None,
        "Supersonic dive bomb propelled by full-body rotors.", "[Base] 2.75x High-Crit strike.",
    ),
    "supa_supa": _ab(
        "Atomic Spar", 45, 1.70, 32, "bleed",
        "Razor blade forearms inflict deep Bleeding (4% HP/turn).", "[Steel Body] Reflects 15% melee DMG.",
        "Spiral Hollow Shredder", 115, 3, 3.00, 58, "bleed",
        "Spinning buzzsaw lunge shredding Steel and Armor.", "[All Tiers] Ignores 30% DEF + Bleed.",
    ),
    "mane_mane": _ab(
        "Mocking Mimic", 40, 1.55, 20, "weaken_atk",
        "Copies enemy stance (+10% ATK mirror) & drops their ATK.", "[Base] Mirror strike + -20% Enemy ATK.",
        "Twin-Face Mirage", 100, 3, 2.60, 38, "scramble_ui",
        "Morphs into enemy's exact appearance, scrambling PvP buttons!", "[PvP] Shuffles enemy controls 1 turn!",
        hijack="shambles_scramble",
    ),
    "bari_bari": _ab(
        "Barrier Crash", 45, 1.60, 36, "shield",
        "Slams solid crystal wall forward + refreshes 15% Barrier.", "[Base] High Posture break + Shield.",
        "Bari Bari no Pistol Dome", 115, 3, 2.80, 55, "shield",
        "Crushes target between impenetrable barriers (30% Shield!).", "[All Tiers] Blocks next non-Ryuo burst.",
    ),

    # ==========================================
    # PARADISE & HIGH-TIER FRUITS
    # ==========================================
    "horo_horo": _ab(
        "Negative Hollow", 65, 1.65, 25, "negative_hollow",
        "Ghosts hijack enemy controls—forcing self-drain buttons!", "[Low WILL] Replaces buttons with Despair!",
        "Toku Horo — Soul Detonation", 140, 4, 3.45, 55, "negative_hollow",
        "Exploding ghost wave draining Energy & Charges.", "[Non-Haki] Guaranteed Morale Collapse.",
        mode_name="Astral Projection", mode_turns=3,
        sub1={"name": "Mini-Hollow Swarm", "energy": 45, "mult": 1.85, "effect": "negative_hollow"},
        sub2={"name": "Soul Drain Gaze", "energy": 35, "mult": 1.40, "effect": "weaken_atk"},
        hijack="negative_hollow",
        restrict="Real body immobilized if WILL < Enemy WILL; negated by pure optimism (Usopp/Nika).",
    ),
    "suna_suna": _ab(
        "Desert Spada", 70, 1.95, 35, "bleed",
        "Razor sand blade splitting the earth + Bleed.", "[Water Weakness] Fish-Man hits disable Logia!",
        "Ground Death — Drought", 155, 4, 3.90, 68, "shatter_posture",
        "Sucks all moisture from the arena, crumbling shields.", "[Desert] +25% DMG | [Wet] Logia disabled 2t.",
        mode_name="Sandstorm Vortex", mode_turns=3,
        sub1={"name": "Barchan Crescent", "energy": 55, "mult": 2.10, "effect": "weaken_atk"},
        sub2={"name": "Sables: Sand Tornado", "energy": 70, "mult": 2.45, "effect": "evade_buff"},
        restrict="Water/Blood/Fish-Man Karate disables Sand Logia intangibility for 2 turns!",
    ),
    "moku_moku": _ab(
        "White Out Snare", 60, 1.75, 35, "stun_chance",
        "Dense smoke tendrils choke & bind target.", "[Base] Logia Dodge + -15% Enemy Accuracy.",
        "White Launcher: Seastone Surge", 145, 4, 3.60, 65, "stun_chance",
        "Propels through smoke for a blinding stun impact.", "[Non-Haki] 65% Stun + Smoke Cloud.",
    ),
    "doku_doku": _ab(
        "Hydra — Venom Dragons", 75, 1.90, 35, "poison",
        "Triple liquid poison heads; [Poison] bypasses DEF & Shields!", "[Stacks 3x] Lethal % HP decay every turn.",
        "Venom Demon: Hell's Judgment", 170, 4, 4.10, 72, "poison",
        "Crimson contagious toxin eating through stone and wax.", "[All Tiers] Ignores Barriers + 8% HP/t Poison.",
        mode_name="Venom Demon Form", mode_turns=4, limit=1,
        sub1={"name": "Chloro Ball", "energy": 55, "mult": 2.05, "effect": "weaken_atk"},
        sub2={"name": "Venom Road Rush", "energy": 65, "mult": 2.40, "effect": "poison"},
        restrict="Max 1 Demon transformation per match; Wax/Antidotes reduce Poison tick by 50%.",
    ),
    "ito_ito": _ab(
        "Overheat — Whip String", 75, 2.00, 38, "burn",
        "Blazing compressed string whip slicing across the sea.", "[Base] 2.0x + Burn | [T4+] 25% Armor Pierce.",
        "Birdcage & God Thread", 175, 4, 4.15, 78, "parasite_lock",
        "Drops the shrinking BIRDCAGE: locks Flee & hijacks enemy Attack via Parasite!",
        "[PvP] Replaces enemy Strike with Self-Hit for 1t! [All] Bleed/turn.",
        mode_name="Birdcage Domain", mode_turns=4, limit=1,
        sub1={"name": "Black Knight Clone", "energy": 60, "mult": 1.85, "effect": "shield"},
        sub2={"name": "Self-Stitch Repair", "energy": 50, "mult": 0.0, "effect": "heal_25"},
        hijack="parasite_lock",
        restrict="Birdcage can only activate once per match; blocks both sides from fleeing!",
    ),
    "kage_kage": _ab(
        "Brick Bat Swarm", 65, 1.80, 30, "weaken_atk",
        "Shape-shifting shadow bats swarm & weaken target.", "[Base] -20% Enemy ATK + 1.8x DMG.",
        "Shadows Asgard", 160, 4, 3.85, 70, "evade_buff",
        "Absorbs stolen shadows for massive brute power & Doppelman swap.", "[Salt/Light] Weakened vs pure light.",
    ),
    "nikyu_nikyu": _ab(
        "Pad Cannon", 75, 2.05, 45, "shatter_posture",
        "Repels air at light speed—piercing 35% DEF!", "[Base] Ignores Guard stances.",
        "Ursus Shock", 175, 4, 4.25, 88, "shatter_posture",
        "Compresses a giant Paw air-bomb; devastating shockwave.", "[All Tiers] Massive Posture Break + Deflect.",
        mode_name="Repel Stance", mode_turns=3,
        sub1={"name": "Pain Extraction", "energy": 60, "mult": 1.90, "effect": "heal_20"},
        sub2={"name": "Light-Speed Pad", "energy": 55, "mult": 2.30, "effect": "evade_buff"},
    ),
    "mochi_mochi": _ab(
        "Power Mochi", 75, 2.05, 45, "stun_chance",
        "Haki-hardened giant mochi fist slamming down.", "[Future Sight Synergy] +25% Dodge while active!",
        "Buzz Cut Mochi (Awakened)", 175, 4, 4.30, 82, "evade_buff",
        "Turns arena floor into sticky mochi & spins at lethal speed.", "[Observation T3] 45% Morph Dodge!",
    ),
    "mera_mera": _ab(
        "Hiken — Fire Fist", 75, 2.05, 35, "burn",
        "Roaring fire pillar; inflicts Burn for 3 turns.", "[Vs Ice] Triggers Steam Fog (-20% ACC).",
        "Dai Enkai: Entei", 165, 4, 4.15, 72, "burn",
        "Conjures a miniature sun and slams it into the arena.", "[Vs Magu] Magma out-heats Fire (-15% DMG).",
    ),
    "hie_hie": _ab(
        "Ice Time", 80, 2.00, 42, "freeze",
        "Flash-freezes enemy limbs (-30% SPD & 45% Turn Freeze!).", "[Vs Fire] Cancels Burn into Steam Fog.",
        "Ice Age — Absolute Zero", 180, 4, 4.30, 78, "freeze",
        "Freezes the battlefield solid—locking enemy speed & freezing turns.", "[Non-Haki] Guaranteed 1-Turn Freeze.",
        mode_name="Ice Age Domain", mode_turns=3,
        sub1={"name": "Partisan Ice Spears", "energy": 60, "mult": 2.25, "effect": "bleed"},
        sub2={"name": "Ice Block: Pheasant", "energy": 70, "mult": 2.60, "effect": "freeze"},
    ),
    "goro_goro": _ab(
        "El Thor — Sky Judgment", 80, 2.15, 34, "paralyze_guard",
        "Orbital lightning pillar paralyzing enemy Guard!", "[Vs Rubber] 0 DMG unless Busoshoku Haki active!",
        "200M Volt Amaru — Raigo", 180, 4, 4.45, 76, "paralyze_guard",
        "Transforms into Thunder God and drops an island-erasing storm.", "[Defibrillate] 1x Auto-Revive (20% HP)!",
        hijack="paralyze_shock",
        restrict="Completely nullified by Gomu/Nika users unless coated with Busoshoku Haki!",
    ),
    "pika_pika": _ab(
        "Lightspeed Kick", 80, 2.15, 38, "evade_buff",
        "Blinding kick at c-velocity (+30% Dodge).", "[Speed] +40% SPD Passive (Turn 1 Priority!).",
        "Yasakani Sacred Jewel", 185, 4, 4.50, 80, "shatter_posture",
        "Hovers overhead firing a relentless barrage of light beams.", "[All Tiers] Pierces 35% DEF; impossible to outrun.",
    ),
    "magu_magu": _ab(
        "Dai Funka — Great Eruption", 85, 2.30, 52, "burn",
        "Colossal magma fist shattering armor & burning intensely.", "[Max Logia AP] +20% Base ATK passive.",
        "Ryusei Kazan — Meteor Volcano", 195, 5, 4.95, 95, "burn",
        "Rains molten magma meteors across the sea—melts shields!", "[All Tiers] Ignores 45% DEF + Severe Burn.",
    ),
    "zushi_zushi": _ab(
        "Gravito — Horizontal Crush", 80, 2.10, 58, "gravity_pin",
        "Pins target to the ground—forcing Enemy Dodge to 0%!", "[Gravity Pin] Negates Logia/Speed evasion.",
        "Raging Tiger + Orbital Meteor", 190, 5, 4.75, 105, "gravity_pin",
        "Pulls an asteroid from deep space onto a gravity-pinned enemy.", "[All Tiers] Un-dodgeable impact + Massive Stagger!",
        hijack="gravity_pin",
    ),
    "ope_ope": _ab(
        "ROOM: Gamma Knife", 85, 2.20, 42, "scramble_ui",
        "Internal surgical blade (45% Armor Pen) + scrambles stance.", "[ROOM] Cuts enemy healing.",
        "K-ROOM: Puncture Wille", 195, 5, 4.90, 95, "scramble_ui",
        "Opens full ROOM Domain: scrambles opponent's Telegram buttons & pierces 70% DEF!",
        "[PvP] Scrambles enemy buttons every turn! [Boss] 70% Armor Pierce.",
        mode_name="Surgical ROOM", mode_turns=4, limit=2,
        sub1={"name": "Mes — Heart Lock", "energy": 65, "mult": 2.15, "effect": "seal_guard"},
        sub2={"name": "Shambles Dodge", "energy": 55, "mult": 1.60, "effect": "evade_buff"},
        hijack="shambles_scramble",
        restrict="High Energy drain; superior Busoshoku Haki resists ROOM button-swaps.",
    ),
    "yami_yami": _ab(
        "Kurouzu — Dark Vortex", 85, 2.00, 48, "seal_fruit",
        "Gravity pull that SEALS enemy Devil Fruit buttons for 2 turns!", "[Drawback] Takes +15% extra pain.",
        "Black Hole: Liberation", 190, 5, 4.55, 90, "seal_fruit",
        "Swallows the battlefield in darkness, disabling ALL DF powers for 3 turns!",
        "[Vs DF] 3-Turn Fruit Silence + 1.3x DMG | [Vs Pure Haki] Normal DMG.",
        hijack="seal_fruit",
        restrict="Cannot turn intangible like other Logias—absorbs +15% extra counter pain!",
    ),
    "soru_soru": _ab(
        "Heavenly Fire (Prometheus)", 85, 2.15, 45, "burn",
        "Commands Sun Homie Prometheus for scorching AoE.", "[Soul Stocks] Starts with 2 Soul Stocks.",
        "Soul Pocus — Life or Treat!", 195, 5, 4.70, 88, "soul_pocus",
        "Forces terrifying Life-or-Treat choice on enemy's Telegram screen!",
        "[Low WILL] Instant 25% HP drain! [Conqueror] Can Stand Firm to resist!",
        mode_name="Misery Homie Fusion", mode_turns=4, limit=1,
        sub1={"name": "Indra Lightning", "energy": 65, "mult": 2.45, "effect": "paralyze_guard"},
        sub2={"name": "Napoleon Cognac", "energy": 70, "mult": 2.75, "effect": "burn"},
        hijack="soul_pocus",
        restrict="Soul Pocus execution fails against fearless Conqueror's Haki (Jinbe/Luffy rule)!",
    ),
    "gura_gura": _ab(
        "Kabutowari — Quake Orb", 90, 2.35, 70, "shatter_posture",
        "Cracks air itself; demolishes Boss Posture shields!", "[High Stakes] Adds Infamy on use.",
        "Heaven & Earth Shatter", 205, 5, 5.25, 130, "shatter_posture",
        "Tilts the sea itself—cataclysmic shockwaves bypassing 60% DEF!",
        "[All Tiers] Auto-breaks Guard & Staggers! +25 Infamy.",
    ),
    "tori_phoenix": _ab(
        "Bluebird — Azure Talon", 80, 2.05, 40, "heal_15",
        "Supersonic phoenix talon strike + heals 15% Max HP!", "[Revive] 2 Blue Flame Stocks revive you at 35% HP!",
        "Undying Blue Flame Form", 185, 4, 4.10, 75, "heal_25",
        "Ignites full Phoenix rebirth flames—immune to Burn/Poison & restores +1 Flame Stock!",
        "[Seastone/Yami] Seals Flame Revival for 2 turns! [ACoC] Cuts heal to 20%.",
        mode_name="Phoenix Rebirth Form", mode_turns=4, limit=2,
        sub1={"name": "Crane Talon Blitz", "energy": 55, "mult": 2.30, "effect": None},
        sub2={"name": "Thistle Flame Shield", "energy": 60, "mult": 0.0, "effect": "shield"},
        restrict="Cannot cast Awakening finishers while Thistle Shielding; Seastone halts regeneration.",
    ),
    "uo_uo_seiryu": _ab(
        "Bolo Breath", 90, 2.30, 52, "burn",
        "Superheated dragon beam; heavy Burn for 3 turns.", "[Dragon Scales] -25% non-Ryuo DMG taken!",
        "Flame Bagua — Rising Dragon", 210, 5, 5.15, 100, "burn",
        "Coats giant dragon form in magma-hot Flame Clouds and lunges!",
        "[Non-Ryuo] 45% Damage Reduction | [ACoC] Sky-Split Clash!",
        mode_name="Hybrid Azure Form", mode_turns=4, limit=2,
        sub1={"name": "Demolition Gust", "energy": 60, "mult": 2.35, "effect": "bleed"},
        sub2={"name": "Thunder Bagua", "energy": 85, "mult": 3.15, "effect": "shatter_posture"},
    ),
    "hito_hito_daibutsu": _ab(
        "Golden Shockwave Palm", 85, 2.20, 60, "shield",
        "Massive Buddha palm shockwave + 20% Golden Armor.", "[Base] +30% DEF + Pierces Guard.",
        "Heavenly Buddha Judgment", 195, 5, 4.85, 110, "shatter_posture",
        "Radiates blinding golden waves crushing shields & stunning foes.",
        "[All Tiers] Massive Posture Break + 30% DEF surge.",
    ),
    "hito_hito_nika": _ab(
        "White Star Gun", 85, 2.35, 62, "rubber_toon",
        "Warps enemy like cartoon rubber—heals 12% HP + high Stun!", "[Rubber] 100% Immune to Lightning w/o Haki.",
        "Bajrang Gun — Drums of Liberation", 215, 5, 5.45, 125, "rubber_toon",
        "Enters TOON WORLD: island-sized fist + bounces 45% of enemy burst back!",
        "[Drums Active] +12% HP heal + Comic Button Bounce!",
        mode_name="Drums of Liberation", mode_turns=4, limit=2,
        sub1={"name": "Dawn Cymbal", "energy": 65, "mult": 2.55, "effect": "stun_chance"},
        sub2={"name": "Gigant Bounce", "energy": 55, "mult": 2.10, "effect": "evade_buff"},
        hijack="toon_rubber",
        restrict="Ending Liberation causes 1-turn Old-Man Exhaustion (-25% Energy recovery).",
    ),
}

def format_fruit_ledger(fruit_id: str, current_tier: int = 1) -> str:
    f = DEVIL_FRUITS[fruit_id]
    ab = FRUIT_ABILITIES[fruit_id]
    s1, ult, mode = ab["sig_1"], ab["ult"], ab["mode"]
    ult_lock = "🔓 UNLOCKED" if current_tier >= ult["tier_req"] else f"🔒 Unlocks Tier {ult['tier_req']}"

    mode_block = ""
    if mode:
        s_a = mode["sub_1"]["name"] if mode["sub_1"] else "—"
        s_b = mode["sub_2"]["name"] if mode["sub_2"] else "—"
        mode_block = (
            f"\n▸ <b>ACTIVE MODE: {mode['name']} ({mode['turns']} Turns)</b>\n"
            f"• Sub-Abilities: <code>{s_a}</code> • <code>{s_b}</code>\n"
        )

    hijack_line = f"\n▸ <b>UI / CONTROL HIJACK:</b> <code>{ab['ui_hijack'].replace('_',' ').upper()}</code>" if ab["ui_hijack"] else ""

    return (
        f"┏━━ 🍇 <b>{f['name'].upper()}</b> ━━┓\n"
        f"◈ <i>{f['alias']}</i> • <b>{f['type']}</b> • {f['grade']}\n"
        f"◈ Destruction Lv: <code>{f['destruction_lv']}/10</code>  |  Cooldown: <code>{ult['cooldown']}t</code>  |  Limit: <code>{ult['limit']}/match</code>\n\n"
        f"▸ <b>INNATE PASSIVE</b>\n{f['passive']}\n\n"
        f"▸ <b>1. {s1['name']}</b> (⚡{s1['energy']} • 🔥0)\n"
        f"{s1['summary']}\n<i>{s1['tier_notes']}</i>\n\n"
        f"▸ <b>2. {ult['name']}</b> [{ult_lock}] (⚡{ult['energy']} • 🔥{ult['charges']})\n"
        f"{ult['summary']}\n<i>{ult['tier_notes']}</i>"
        f"{mode_block}{hijack_line}\n"
        f"<blockquote expandable><b>Restrictions & Counters:</b> {ab['restrictions']}</blockquote>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )