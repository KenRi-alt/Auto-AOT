from game.fruits import DEVIL_FRUITS

def _ab(s1_n, s1_e, s1_m, s1_p, s1_tags, s1_desc,
        u_n, u_e, u_c, u_m, u_p, u_tags, u_desc,
        *, mode_name=None, mode_turns=0, cd=3, limit=2,
        sub1=None, sub2=None, summon=None, hijack=None, traits=None, restrict=None):
    return {
        "sig_1": {"name": s1_n, "tier_req": 1, "energy": s1_e, "charges": 0, "mult": s1_m, "posture_dmg": s1_p, "tags": s1_tags, "summary": s1_desc},
        "ult": {"name": u_n, "tier_req": 3, "energy": u_e, "charges": u_c, "mult": u_m, "posture_dmg": u_p, "tags": u_tags, "summary": u_desc, "cooldown": cd, "limit": limit},
        "mode": {"name": mode_name, "turns": mode_turns, "sub_1": sub1, "sub_2": sub2} if mode_name else None,
        "summon": summon,       # {"name": str, "hp_pct": float, "perk": str}
        "ui_hijack": hijack,
        "traits": traits or [], # Crisp numbered (i), (ii), (iii) mechanics shown in /info!
        "restrictions": restrict or "Sealed by Kairoseki (Seastone) contact or Yami-Yami Darkness.",
    }

FRUIT_ABILITIES = {
    "bara_bara": _ab(
        "Bara Bara Cannon", 40, 1.55, 18, ["bypass_block"],
        "Launches detached fist past enemy front Blocks.",
        "World Sever Festival", 105, 3, 2.75, 45, ["evade_30", "armor_shred"],
        "Splits body into a whirling storm (+30% Dodge 2t & shreds 20% Armor).",
        traits=["Immune to non-Haki Blade strikes; -30% Slash DMG even vs Armament.", "Detached limbs strike past standard front Blocks."],
    ),
    "sube_sube": _ab(
        "Frictionless Tackle", 35, 1.45, 15, ["evade_30"],
        "High-speed slide granting +30% Dodge for 2 rounds.",
        "Zero-Grip Mirage", 95, 3, 2.40, 32, ["evade_30", "disrupt_25"],
        "Removes floor friction—25% chance to disrupt enemy's next move.",
        traits=["+18% Evasion; 35% chance Haki-less hits slide off completely."],
    ),
    "kilo_kilo": _ab(
        "10,000 Kilo Guillotine", 50, 1.75, 45, ["bypass_armor"],
        "Crushing drop bypassing 35% Armor & breaking Posture.",
        "Gravity Meteor Press", 115, 3, 2.95, 80, ["bypass_block", "bypass_armor"],
        "Drops at max mass—shattering enemy Blocks and Armor.",
        traits=["+25% Posture & Armor Break scaling."],
    ),
    "bane_bane": _ab(
        "Spring Hopper", 40, 1.55, 22, ["momentum_10"],
        "Ricochets across walls (+10% stacking ATK).",
        "Sonic Spring Snipe", 105, 3, 2.85, 50, ["momentum_10", "disrupt_25"],
        "Compresses legs to bullet velocity, disrupting target stance.",
        traits=["+15% Base SPD & stacking +8% ATK per consecutive strike."],
    ),
    "awa_awa": _ab(
        "Golden Hour Soap", 40, 1.40, 16, ["weaken_25"],
        "Washes enemy ATK down by 25% for 2 rounds.",
        "Bubble Prison Cleanse", 100, 3, 2.50, 35, ["weaken_25", "strip_block"],
        "Encases target in soap—stripping active Blocks & buffs.",
        traits=["Applies [Soaped] (-15% ATK/ACC, stacks 2x)."],
    ),
    "bomu_bomu": _ab(
        "Nose Fancy Cannon", 45, 1.65, 28, ["burn_50", "bypass_armor"],
        "Explosive shot piercing 25% Armor + Burn.",
        "Breeze Breath Detonation", 115, 3, 2.95, 52, ["burn_50", "bypass_armor"],
        "Full-body blast scorching the arena for 3 rounds.",
        traits=["Immune to Explosion & Burn recoil; +15% Armor Penetration."],
    ),
    "doru_doru": _ab(
        "Candle Champion Fist", 45, 1.55, 26, ["armor_20"],
        "Strikes with steel wax & builds +20% Max HP Armor.",
        "Candelabra Bastion", 105, 3, 2.55, 42, ["armor_30", "block_1"],
        "Raises a steel-wax fortress (30% Armor + 1 Real Block).",
        traits=["Begins battle with 15% Wax Armor.", "Weakness: Fire & Magma shatter Wax Armor 2x faster!"],
    ),
    "ori_ori": _ab(
        "Awase Baori Shackles", 45, 1.50, 25, ["disrupt_25"],
        "Sweeps iron rings (25% Move Disruption + Bind).",
        "Iron Cage Execution", 110, 3, 2.65, 50, ["freeze_1"],
        "Drops an iron cage around target, locking them down 1 round.",
        traits=["20% chance per hit to shackle target & lock Flee."],
    ),
    "guru_guru": _ab(
        "Propeller Cyclone", 40, 1.55, 22, ["evade_30"],
        "High-RPM slash rising out of melee range (+30% Dodge).",
        "Tempest Rotor Dive", 105, 3, 2.75, 44, ["bypass_armor"],
        "Supersonic dive bomb piercing 25% Armor.",
        traits=["+12% Crit Rate & aerial lift dodge."],
    ),
    "supa_supa": _ab(
        "Atomic Spar", 45, 1.70, 32, ["bleed"],
        "Steel blade slash inflicting 4% HP Bleed.",
        "Spiral Hollow Shredder", 115, 3, 3.00, 58, ["bleed", "bypass_armor"],
        "Spinning buzzsaw lunge shredding Armor.",
        traits=["+15% DEF & reflects 15% melee DMG back on contact."],
    ),
    "mane_mane": _ab(
        "Mocking Mimic", 40, 1.55, 20, ["weaken_25"],
        "Copies enemy form (-25% Enemy ATK).",
        "Twin-Face Mirage", 100, 3, 2.60, 38, ["scramble_ui"],
        "Morphs into enemy's twin, scrambling PvP controls!",
        hijack="shambles_scramble",
        traits=["Mirrors +10% of enemy's ATK into basic Strikes."],
    ),
    "bari_bari": _ab(
        "Barrier Crash", 45, 1.60, 36, ["block_1"],
        "Slams crystal barrier forward & grants +1 Real Block.",
        "Bari Bari Pistol Dome", 115, 3, 2.80, 55, ["block_2", "armor_20"],
        "Conjures dome (+2 Real Blocks + 20% Barrier Armor).",
        traits=["Starts battle with 1 Real Block & 18% Barrier Armor.", "Bypassed only by Ryuo or Cataclysm Shockwaves."],
    ),

    # ==========================================
    # PARADISE & LOGIA / TACTICAL KITS
    # ==========================================
    "horo_horo": _ab(
        "Negative Hollow", 65, 1.65, 25, ["negative_hollow"],
        "Astral ghosts replace enemy PvP buttons with Despair!",
        "Toku Horo Detonation", 140, 4, 3.45, 55, ["negative_hollow", "disrupt_35"],
        "Exploding ghost shockwave draining Energy & disrupting actions.",
        mode_name="Astral Projection", mode_turns=3,
        sub1={"name": "Mini-Hollow Swarm", "energy": 45, "mult": 1.85, "tags": ["negative_hollow"]},
        sub2={"name": "Morale Drain", "energy": 35, "mult": 1.40, "tags": ["weaken_25"]},
        hijack="negative_hollow",
        traits=["(i) Negative Hollow forces self-drain buttons onto low-WILL foes.", "(ii) Astral form grants +20% Dodge while active."],
    ),
    "suna_suna": _ab(
        "Desert Spada", 70, 1.95, 35, ["bleed", "max_hp_15"],
        "Razor sand blade permanently shaving 15% of DMG dealt off enemy Max HP!",
        "Ground Death — Drought", 155, 4, 3.90, 68, ["max_hp_20", "bypass_armor"],
        "Mummifies the arena—shattering Armor & permanently cutting Max HP.",
        mode_name="Sandstorm Vortex", mode_turns=3,
        sub1={"name": "Barchan Crescent", "energy": 55, "mult": 2.10, "tags": ["max_hp_15"]},
        sub2={"name": "Sables Tornado", "energy": 70, "mult": 2.45, "tags": ["evade_30"]},
        traits=["(i) Logia: 80% Dodge vs non-Haki.", "(ii) Dehydration permanently trims enemy Max HP ceiling.", "(iii) Weakness: Water/Fish-Man hits solidify Sand for 2 turns!"],
    ),
    "moku_moku": _ab(
        "White Out Snare", 60, 1.75, 35, ["disrupt_25"],
        "Dense smoke tendrils choke & disrupt enemy next move (25%).",
        "White Launcher Thrust", 145, 4, 3.60, 65, ["freeze_1"],
        "Smoke-propelled strike pinning target for 1 round.",
        traits=["(i) Logia: 80% Dodge vs non-Haki.", "(ii) Smoke cloud lowers enemy Accuracy by 15%."],
    ),
    "doku_doku": _ab(
        "Hydra — Venom Dragons", 75, 1.90, 35, ["poison_stack"],
        "Applies stacking Hydra Venom (up to 3x) ignoring Armor & Blocks!",
        "Venom Demon: Hell's Judgment", 170, 4, 4.10, 72, ["poison_stack", "bypass_armor"],
        "Transforms into crimson toxin—melting shields & poisoning for 3x stacks.",
        mode_name="Venom Demon", mode_turns=4, limit=1,
        sub1={"name": "Chloro Cloud", "energy": 55, "mult": 2.05, "tags": ["weaken_25", "poison_stack"]},
        sub2={"name": "Venom Road", "energy": 65, "mult": 2.40, "tags": ["bypass_armor", "poison_stack"]},
        traits=["(i) Hydra Venom bypasses ALL Blocks and Armor.", "(ii) Demon Form lasts 4t (1 use/match); Cyborgs are immune to Poison."],
    ),
    "bisu_bisu": _ab(
        "Infinite Clapping", 65, 1.50, 25, ["summon_unit", "armor_15"],
        "Summons a Biscuit Soldier (own HP bar!) to absorb incoming attacks.",
        "Biscuit Armor Reforge", 150, 4, 3.30, 65, ["host_reforge", "summon_unit"],
        "Claps to rebuild a fresh 30% Biscuit Armor Host & summon reinforcement!",
        mode_name="Biscuit Host", mode_turns=4, limit=2,
        sub1={"name": "Pretzel Thrust", "energy": 55, "mult": 2.35, "tags": ["bypass_block"]},
        sub2={"name": "Soldier Wall", "energy": 45, "mult": 0.0, "tags": ["summon_unit", "block_1"]},
        summon={"name": "🍪 Biscuit Soldier", "hp_pct": 0.35, "perk": "Absorbs enemy hits before your Armor or HP drops."},
        traits=[
            "(i) Hidden Host: Enters battle inside Biscuit Armor (25% Max HP)—true HP stays protected until broken!",
            "(ii) Summoned Biscuit Soldiers carry separate HP bars & tank enemy strikes.",
            "(iii) Weakness: Water / Fish-Man hits deal 2x damage to Biscuit Armor!",
        ],
    ),
    "ito_ito": _ab(
        "Overheat Whip", 75, 2.00, 38, ["burn_50"],
        "Compressed blazing thread whip (+Burn).",
        "Birdcage & Parasite", 175, 4, 4.15, 78, ["parasite_lock", "summon_unit"],
        "Summons Black Knight Clone, drops Birdcage (locks Flee) & hijacks enemy Strike!",
        mode_name="Birdcage Domain", mode_turns=4, limit=1,
        sub1={"name": "Black Knight Slash", "energy": 60, "mult": 2.15, "tags": ["summon_unit"]},
        sub2={"name": "Self-Stitch Repair", "energy": 50, "mult": 0.0, "tags": ["heal_25"]},
        summon={"name": "🧵 Black Knight", "hp_pct": 0.30, "perk": "Intercepts attacks before Doflamingo's real HP is touched."},
        hijack="parasite_lock",
        traits=[
            "(i) Black Knight Clone fights with its own HP bar.",
            "(ii) Parasite forces enemy Strike button into Self-Hit for 1 round.",
            "(iii) Self-Stitch repairs 25% Max HP mid-fight.",
        ],
    ),
    "kage_kage": _ab(
        "Brick Bat Swarm", 65, 1.80, 30, ["summon_unit", "weaken_25"],
        "Summons Doppelman Shadow & weakens enemy ATK.",
        "Shadows Asgard", 160, 4, 3.85, 70, ["armor_25", "summon_unit"],
        "Absorbs shadows for +25% Armor & empowers Doppelman.",
        summon={"name": "👤 Doppelman", "hp_pct": 0.25, "perk": "Absorbs incoming damage before your real HP."},
        traits=["(i) Living Shadow Summon tanks damage independently."],
    ),
    "nikyu_nikyu": _ab(
        "Pad Cannon", 75, 2.05, 45, ["bypass_armor", "block_1"],
        "Light-speed air paw bypassing 40% Armor + grants 1 Real Block.",
        "Ursus Shock", 175, 4, 4.25, 88, ["bypass_block", "disrupt_35"],
        "Compresses giant Paw bomb—35% Move Disruption & Block shatter.",
        mode_name="Repel Stance", mode_turns=3,
        sub1={"name": "Pain Extraction", "energy": 60, "mult": 1.90, "tags": ["heal_20"]},
        sub2={"name": "Repel Deflect", "energy": 55, "mult": 2.30, "tags": ["block_1"]},
        traits=["(i) Palm Pads grant Real Block stacks.", "(ii) Pain Bubble restores 20% HP while blasting the enemy."],
    ),
    "jiki_jiki": _ab(
        "Punk Gibson", 75, 2.00, 48, ["armor_20"],
        "Crushes target under magnetized scrap (+20% Scrap Armor).",
        "Damned Punk — Railgun", 180, 4, 4.35, 85, ["bypass_armor", "disrupt_35"],
        "Electromagnetic cannon piercing Armor & +25% DMG vs metallic weapons!",
        mode_name="Punk Rotten Golem", mode_turns=3, limit=2,
        sub1={"name": "Repel Disarm", "energy": 55, "mult": 1.95, "tags": ["weaken_25"]},
        sub2={"name": "Assign: Magnet Pin", "energy": 65, "mult": 2.40, "tags": ["disrupt_35"]},
        traits=["(i) +25% Bonus DMG vs Steel Sword wielders.", "(ii) Punk Rotten builds Breakable Scrap Armor."],
    ),
    "mochi_mochi": _ab(
        "Power Mochi", 75, 2.05, 45, ["disrupt_25"],
        "Haki-hardened mochi slam disrupting enemy rhythm.",
        "Buzz Cut Mochi", 175, 4, 4.30, 82, ["evade_30", "bypass_block"],
        "Spins through mochi terrain, shattering Blocks (+40% Morph Dodge w/ Obs T3).",
        traits=["(i) Future Morph: +20% Dodge (+40% with Observation Haki T3!)."],
    ),
    "mera_mera": _ab(
        "Hiken — Fire Fist", 75, 2.05, 35, ["burn_50"],
        "Roaring fire pillar dealing 50% ATK Burn/round for 3t.",
        "Dai Enkai: Entei", 165, 4, 4.15, 72, ["burn_100", "bypass_block"],
        "Drops a miniature sun—100% ATK Burn/round & breaks Blocks!",
        traits=["(i) Logia: 85% Dodge vs non-Haki.", "(ii) Magu-Magu out-heats Mera (-15% DMG vs Magma)."],
    ),
    "hie_hie": _ab(
        "Ice Time", 80, 2.00, 42, ["freeze_1", "disrupt_25"],
        "Flash-freezes enemy (Freeze 1t or 25% Disruption).",
        "Ice Age — Absolute Zero", 180, 4, 4.30, 78, ["freeze_2", "armor_25"],
        "Freezes the battlefield solid—+25% Ice Armor & multi-round Freeze!",
        mode_name="Ice Age Domain", mode_turns=3,
        sub1={"name": "Ice Partisan", "energy": 60, "mult": 2.25, "tags": ["bleed"]},
        sub2={"name": "Pheasant Beak", "energy": 70, "mult": 2.60, "tags": ["freeze_1"]},
        traits=["(i) Logia: 85% Dodge vs non-Haki.", "(ii) Completely immune to Freeze effects."],
    ),

    # ==========================================
    # ADMIRAL / EMPEROR / GOD-MYTHIC KITS
    # ==========================================
    "goro_goro": _ab(
        "El Thor — Sky Judgment", 80, 2.15, 34, ["paralyze_guard", "disrupt_25"],
        "Orbital lightning disrupting Guard & paralyzing controls.",
        "200M Volt Amaru — Raigo", 180, 4, 4.45, 76, ["paralyze_guard", "bypass_armor"],
        "Thunder God black lightning sphere bypassing Armor.",
        hijack="paralyze_shock",
        traits=["(i) 1x Defibrillate Auto-Revive (20% HP).", "(ii) Steel blade attackers take 12% shock recoil.", "(iii) 0 DMG vs Rubber (Nika) without Armament Haki!"],
    ),
    "pika_pika": _ab(
        "Lightspeed Kick", 80, 2.15, 38, ["evade_30", "bypass_block"],
        "c-velocity kick piercing standard Blocks.",
        "Yasakani Sacred Jewel", 185, 4, 4.50, 80, ["bypass_block", "bypass_armor"],
        "Relentless laser volley bypassing Blocks & 40% Armor.",
        traits=["(i) +40% Base SPD (silent Turn-1 priority in PvP!)."],
    ),
    "magu_magu": _ab(
        "Dai Funka — Great Eruption", 85, 2.30, 52, ["burn_100", "max_hp_20"],
        "Molten fist inflicting 100% Burn & permanently cutting Max HP Cap by 20% of DMG!",
        "Ryusei Kazan — Meteor Volcano", 195, 5, 4.95, 95, ["burn_100", "max_hp_25", "bypass_block"],
        "Magma meteor storm bypassing Blocks & scarring Max HP permanently!",
        traits=["(i) +20% Base ATK & Burn Immunity.", "(ii) Permanently lowers enemy Max HP ceiling—heals cannot restore burned scars."],
    ),
    "zushi_zushi": _ab(
        "Gravito — Horizontal Crush", 80, 2.10, 58, ["gravity_pin", "bypass_armor"],
        "Crushes target into ground (0% Enemy Dodge!).",
        "Orbital Meteor Drop", 190, 5, 4.75, 105, ["gravity_pin", "bypass_block"],
        "Pulls a deep-space meteor onto a gravity-pinned target!",
        hijack="gravity_pin",
        traits=["(i) Gravity Pin suppresses enemy Dodge to 0%."],
    ),
    "ope_ope": _ab(
        "ROOM: Gamma Knife", 85, 2.20, 42, ["max_hp_20", "bypass_armor"],
        "Internal surgical blade bypassing Armor & shaving 20% Max HP Cap!",
        "K-ROOM: Puncture Wille", 195, 5, 4.90, 95, ["scramble_ui", "bypass_block", "bypass_armor"],
        "Deploys ROOM: scrambles enemy PvP buttons & pierces Blocks + 70% Armor!",
        mode_name="Surgical ROOM", mode_turns=4, limit=2,
        sub1={"name": "Mes — Heart Extract", "energy": 65, "mult": 2.30, "tags": ["bypass_armor", "bypass_block"]},
        sub2={"name": "Shambles Dodge", "energy": 55, "mult": 1.60, "tags": ["evade_30"]},
        hijack="shambles_scramble",
        traits=["(i) Mes & Gamma Knife bypass Armor/Blocks completely.", "(ii) ROOM scrambles opponent PvP buttons every round."],
    ),
    "yami_yami": _ab(
        "Kurouzu — Dark Vortex", 85, 2.00, 48, ["seal_fruit"],
        "Gravity pull sealing ALL enemy Devil Fruit abilities for 2 turns!",
        "Black Hole: Liberation", 190, 5, 4.55, 90, ["seal_fruit", "strip_block"],
        "Swallows arena in darkness—silencing Fruits 3t & stripping Blocks!",
        hijack="seal_fruit",
        traits=["(i) ONLY fruit able to hold a 2nd Devil Fruit simultaneously!", "(ii) Absorbs +15% extra incoming pain (no Logia dodge)."],
    ),
    "soru_soru": _ab(
        "Homie Summoning", 85, 2.05, 45, ["summon_unit", "burn_50"],
        "Summons Living Homie (Zeus/Prometheus) with its own HP bar!",
        "Soul Pocus — Life or Treat", 195, 5, 4.70, 88, ["soul_pocus", "summon_unit"],
        "Forces terrifying Life-or-Treat choice on enemy's Telegram keyboard!",
        mode_name="Misery Fusion", mode_turns=4, limit=1,
        sub1={"name": "Indra Bolt", "energy": 65, "mult": 2.45, "tags": ["paralyze_guard"]},
        sub2={"name": "Napoleon Cognac", "energy": 70, "mult": 2.75, "tags": ["burn_100"]},
        summon={"name": "🌩️🔥 Zeus & Prometheus", "hp_pct": 0.40, "perk": "Strikes back if enemy Dodges & scorches arena!"},
        hijack="soul_pocus",
        traits=["(i) Living Homie Summon fights with separate HP bar.", "(ii) Conqueror's Haki targets can Stand Firm against Soul Pocus!"],
    ),
    "gura_gura": _ab(
        "Kabutowari — Quake Orb", 90, 2.35, 70, ["bypass_block", "bypass_armor", "momentum_10"],
        "Cracks the air itself—shattering Blocks & Armor + +10% round momentum!",
        "Heaven & Earth Shatter", 205, 5, 5.25, 130, ["bypass_block", "bypass_armor", "strip_block"],
        "Tilts the ocean—cataclysmic shockwaves bypassing 60% Armor & Blocks! +25 Infamy.",
        traits=["(i) Bypasses standard Blocks & shatters Boss Posture.", "(ii) Damage escalates +10% per round."],
    ),
    "tori_phoenix": _ab(
        "Bluebird Talon", 80, 2.05, 40, ["heal_15"],
        "Supersonic azure talon strike restoring 15% Max HP.",
        "Undying Blue Flame Form", 185, 4, 4.10, 75, ["heal_25", "armor_25"],
        "Ignites full Phoenix flames (+25% Armor + 25% HP heal!).",
        mode_name="Phoenix Rebirth", mode_turns=4, limit=2,
        sub1={"name": "Crane Talon Blitz", "energy": 55, "mult": 2.30, "tags": ["bypass_armor"]},
        sub2={"name": "Undying Thistle", "energy": 60, "mult": 0.0, "tags": ["block_2", "heal_15"]},
        traits=["(i) 2 Blue Flame Stocks: lethal hits burn 1 Stock & revive at 35% HP!", "(ii) Immune to Burn & Poison; each lost Stock gives +12% ATK."],
        restrict="Seastone Jitte or Yami Darkness halts Flame Revival for 2 rounds!",
    ),
    "uo_uo_seiryu": _ab(
        "Bolo Breath", 90, 2.30, 52, ["burn_100", "bypass_armor"],
        "Superheated dragon beam inflicting 100% ATK Burn/round.",
        "Flame Bagua — Rising Dragon", 210, 5, 5.15, 100, ["burn_100", "armor_30", "bypass_block"],
        "Coats dragon body in magma Flame Clouds (+30% Armor & Block shatter!).",
        mode_name="Hybrid Azure Form", mode_turns=4, limit=2,
        sub1={"name": "Demolition Gust", "energy": 60, "mult": 2.35, "tags": ["bleed"]},
        sub2={"name": "Thunder Bagua", "energy": 85, "mult": 3.15, "tags": ["bypass_block"]},
        traits=["(i) Dragon Scales: +20% Max HP & -25% non-Ryuo DMG taken.", "(ii) Hybrid Mode boosts speed & unlocks Thunder Bagua."],
    ),
    "hito_hito_daibutsu": _ab(
        "Golden Shockwave Palm", 85, 2.20, 60, ["armor_25", "bypass_block"],
        "Giant Buddha shockwave granting 25% Golden Armor & breaking Blocks.",
        "Heavenly Buddha Judgment", 195, 5, 4.85, 110, ["bypass_block", "bypass_armor", "disrupt_35"],
        "Blinding golden burst shattering shields & disrupting enemy moves!",
        traits=["(i) +30% Base DEF & starts with 25% Golden Armor."],
    ),
    "hito_hito_nika": _ab(
        "White Star Gun", 85, 2.35, 62, ["disrupt_35", "heal_15"],
        "Warps target like rubber (+15% HP heal & 35% Move Disruption!).",
        "Bajrang Gun — Drums of Liberation", 215, 5, 5.45, 125, ["toon_rubber", "bypass_block", "bypass_armor"],
        "Island-sized fist bouncing 40% of enemy retaliation back (*BOING!*).",
        mode_name="Drums of Liberation", mode_turns=4, limit=2,
        sub1={"name": "Dawn Cymbal", "energy": 65, "mult": 2.55, "tags": ["disrupt_35"]},
        sub2={"name": "Gigant Bounce", "energy": 55, "mult": 2.10, "tags": ["block_1", "evade_30"]},
        hijack="toon_rubber",
        traits=["(i) Immune to Lightning w/o Armament Haki.", "(ii) Drums restore HP & bounce enemy bursts back."],
    ),
}

def format_fruit_ledger(fruit_id: str, current_tier: int = 1) -> str:
    f = DEVIL_FRUITS[fruit_id]
    ab = FRUIT_ABILITIES[fruit_id]
    s1, ult, mode, sum_info = ab["sig_1"], ab["ult"], ab["mode"], ab["summon"]
    ult_lock = "🔓 UNLOCKED" if current_tier >= ult["tier_req"] else f"🔒 Unlocks Tier {ult['tier_req']}"

    traits_str = "\n".join(f"({i+1}) {t}" for i, t in enumerate(ab["traits"])) if ab["traits"] else f"(1) {f['passive']}"
    extras = []
    if sum_info:
        extras.append(f"• <b>Field Summon:</b> {sum_info['name']} (<code>{int(sum_info['hp_pct']*100)}% HP</code>) — <i>{sum_info['perk']}</i>")
    if mode:
        extras.append(f"• <b>Active Form ({mode['turns']}t):</b> {mode['name']} → <code>{mode['sub_1']['name']}</code> • <code>{mode['sub_2']['name']}</code>")
    if ab["ui_hijack"]:
        extras.append(f"• <b>Control Hijack:</b> <code>{ab['ui_hijack'].replace('_',' ').upper()}</code>")
    extra_block = ("\n\n" + "\n".join(extras)) if extras else ""

    return (
        f"🍇 <b>{f['name'].upper()}</b> <i>({f['alias']})</i>\n"
        f"◈ <b>{f['type']}</b> • {f['grade']} • Destruction <code>{f['destruction_lv']}/10</code>\n"
        f"<blockquote><i>{f['desc']}</i></blockquote>\n\n"
        f"<b>Special Mechanics:</b>\n{traits_str}\n\n"
        f"▸ <b>1. {s1['name']}</b> (⚡{s1['energy']})\n   {s1['summary']}\n"
        f"▸ <b>2. {ult['name']}</b> [{ult_lock}] (⚡{ult['energy']} • 🔥{ult['charges']} • CD:{ult['cooldown']}t • Max:{ult['limit']})"
        f"\n   {ult['summary']}"
        f"{extra_block}\n\n"
        f"<blockquote expandable><b>Restrictions:</b> {ab['restrictions']}</blockquote>"
    )