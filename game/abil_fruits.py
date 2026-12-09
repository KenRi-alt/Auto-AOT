from game.fruits import DEVIL_FRUITS

FRUIT_ABILITIES = {
    "bara_bara": {
        "sig_1": {
            "name": "Bara Bara Cannon",
            "tier_req": 1, "energy": 45, "charges": 0, "mult": 1.55, "posture_dmg": 18,
            "effect": None,
            "summary": "Launches detached fist at high speed; ignores front guard mitigation.",
            "tier_notes": "[Rookie] 1.55x ATK | [Mastery T4+] +20% Crit | [Awakened] Hits twice.",
        },
        "ult": {
            "name": "World Sever Festival",
            "tier_req": 3, "energy": 110, "charges": 3, "mult": 2.65, "posture_dmg": 40,
            "effect": "evade_buff",
            "summary": "Splits body into a whirling blade storm while granting +35% Dodge for 2 turns.",
            "tier_notes": "[Base] 2.65x DMG + Dodge | [Awakened T5] Shreds ground footing (-25% DEF).",
        },
    },
    "sube_sube": {
        "sig_1": {
            "name": "Frictionless Tackle",
            "tier_req": 1, "energy": 40, "charges": 0, "mult": 1.45, "posture_dmg": 15,
            "effect": "evade_buff",
            "summary": "Slides forward at blinding speed (+35% Dodge for 2 turns).",
            "tier_notes": "[Base] 1.45x DMG + Dodge | [Mastery T3+] +15% SPD.",
        },
        "ult": {
            "name": "Zero-Grip Mirage",
            "tier_req": 3, "energy": 95, "charges": 3, "mult": 2.30, "posture_dmg": 30,
            "effect": "evade_buff",
            "summary": "Makes enemy footing frictionless—enemy misses heavy strikes unless Haki-locked.",
            "tier_notes": "[Non-Haki] High dodge window | [Haki] Reduces incoming DMG.",
        },
    },
    "kilo_kilo": {
        "sig_1": {
            "name": "10,000 Kilo Guillotine",
            "tier_req": 1, "energy": 55, "charges": 0, "mult": 1.70, "posture_dmg": 38,
            "effect": "shatter_posture",
            "summary": "Sudden crushing drop that smashes Boss Posture shields.",
            "tier_notes": "[Base] +38 Posture Break | [Mastery T4+] Stuns Staggered targets.",
        },
        "ult": {
            "name": "Gravity Meteor Press",
            "tier_req": 3, "energy": 120, "charges": 3, "mult": 2.85, "posture_dmg": 65,
            "effect": "shatter_posture",
            "summary": "Drops at maximum mass; shatters Guard stances and deals heavy Stagger damage.",
            "tier_notes": "[Guarding Enemy] Breaks Guard | [Emperor] Massive Posture shred.",
        },
    },
    "bane_bane": {
        "sig_1": {
            "name": "Spring Hopper",
            "tier_req": 1, "energy": 45, "charges": 0, "mult": 1.55, "posture_dmg": 20,
            "effect": None,
            "summary": "Ricochets across the arena for a high-velocity ambush strike.",
            "tier_notes": "[Base] Fast strike | [Mastery] +20% Crit Rate.",
        },
        "ult": {
            "name": "Sonic Spring Snipe",
            "tier_req": 3, "energy": 105, "charges": 3, "mult": 2.75, "posture_dmg": 45,
            "effect": "stagger_bonus",
            "summary": "Compresses legs to maximum tension and erupts in a bullet-punch.",
            "tier_notes": "[Base] 2.75x DMG | [Awakened T5] +35% SPD surge.",
        },
    },
    "awa_awa": {
        "sig_1": {
            "name": "Golden Hour Soap",
            "tier_req": 1, "energy": 45, "charges": 0, "mult": 1.40, "posture_dmg": 15,
            "effect": "weaken_atk",
            "summary": "Coats target in slippery soap, cutting enemy ATK by 25% for 2 turns.",
            "tier_notes": "[Base] -25% Enemy ATK | [Mastery] Reduces Enemy Accuracy.",
        },
        "ult": {
            "name": "Bubble Prison Cleanse",
            "tier_req": 3, "energy": 100, "charges": 3, "mult": 2.45, "posture_dmg": 35,
            "effect": "weaken_atk",
            "summary": "Encases target in giant soap bubble—strips buffs and weakens their ultimate.",
            "tier_notes": "[Non-Haki] Halves enemy next hit | [Haki] Strips 20% DEF.",
        },
    },
    "bomu_bomu": {
        "sig_1": {
            "name": "Nose Fancy Cannon",
            "tier_req": 1, "energy": 50, "charges": 0, "mult": 1.65, "posture_dmg": 28,
            "effect": "burn",
            "summary": "Fires explosive blast that pierces armor and scorches the enemy.",
            "tier_notes": "[Base] Armor-piercing blast | [Mastery] Applies Burn tick.",
        },
        "ult": {
            "name": "Breeze Breath Detonation",
            "tier_req": 3, "energy": 115, "charges": 3, "mult": 2.90, "posture_dmg": 50,
            "effect": "burn",
            "summary": "Full-body blast wave that shakes the island and burns for 3 turns.",
            "tier_notes": "[Base] 2.9x Blast | [Awakened T5] Heavy burn damage.",
        },
    },
    "doru_doru": {
        "sig_1": {
            "name": "Candle Champion Fist",
            "tier_req": 1, "energy": 50, "charges": 0, "mult": 1.55, "posture_dmg": 26,
            "effect": "shield",
            "summary": "Strikes with steel-hard wax gauntlets and grants a Wax Shield.",
            "tier_notes": "[Base] DMG + Shield | [Weakness] Fire melts shield faster.",
        },
        "ult": {
            "name": "Candelabra Bastion",
            "tier_req": 3, "energy": 105, "charges": 3, "mult": 2.50, "posture_dmg": 42,
            "effect": "shield",
            "summary": "Erects a fortress of iron-wax spikes and shields 20% Max HP.",
            "tier_notes": "[Base] Heavy Shield | [Awakened T5] Entombs non-Haki foes.",
        },
    },
    "ori_ori": {
        "sig_1": {
            "name": "Awase Baori Shackles",
            "tier_req": 1, "energy": 45, "charges": 0, "mult": 1.50, "posture_dmg": 25,
            "effect": "stun_chance",
            "summary": "Sweeps iron rings through the target—chance to stun for 1 turn.",
            "tier_notes": "[Base] Bind Stun | [Mastery] Locks target escape.",
        },
        "ult": {
            "name": "Iron Cage Execution",
            "tier_req": 3, "energy": 110, "charges": 3, "mult": 2.60, "posture_dmg": 48,
            "effect": "stun_chance",
            "summary": "Drops an inescapable iron cage around the enemy and crushes Posture.",
            "tier_notes": "[Rookie/Elite] Bind Stun | [Emperor] -35% Enemy SPD.",
        },
    },
    "guru_guru": {
        "sig_1": {
            "name": "Propeller Cyclone",
            "tier_req": 1, "energy": 45, "charges": 0, "mult": 1.55, "posture_dmg": 22,
            "effect": "evade_buff",
            "summary": "Spins at lethal RPM, slashing while rising out of melee range.",
            "tier_notes": "[Base] 1.55x DMG + Dodge | [Mastery] +15% Crit.",
        },
        "ult": {
            "name": "Tempest Rotor Dive",
            "tier_req": 3, "energy": 105, "charges": 3, "mult": 2.70, "posture_dmg": 42,
            "effect": None,
            "summary": "High-altitude supersonic dive bomb propelled by full-body rotors.",
            "tier_notes": "[Base] 2.7x High-Crit strike | [Awakened T5] Sweeps buffs.",
        },
    },
    "horo_horo": {
        "sig_1": {
            "name": "Negative Hollow",
            "tier_req": 1, "energy": 65, "charges": 0, "mult": 1.65, "posture_dmg": 25,
            "effect": "negative_hollow",
            "summary": "Sends astral ghosts through the target—crushing morale and stunning.",
            "tier_notes": "[Low WILL] Morale Collapse | [High WILL] -25% ATK.",
        },
        "ult": {
            "name": "Toku Horo — Soul Detonation",
            "tier_req": 3, "energy": 140, "charges": 4, "mult": 3.45, "posture_dmg": 55,
            "effect": "negative_hollow",
            "summary": "Giant phantom shockwave that drains willpower and forces despair.",
            "tier_notes": "[Non-Haki] Guaranteed Morale Collapse | [Emperor] Heavy drain.",
        },
    },
    "mera_mera": {
        "sig_1": {
            "name": "Hiken — Fire Fist",
            "tier_req": 1, "energy": 75, "charges": 0, "mult": 2.05, "posture_dmg": 35,
            "effect": "burn",
            "summary": "Unleashes a roaring pillar of flame; scorches foe for 3 turns.",
            "tier_notes": "[Base] 2.05x + Burn | [Mastery T4+] Ignores 25% Guard.",
        },
        "ult": {
            "name": "Dai Enkai: Entei",
            "tier_req": 3, "energy": 160, "charges": 4, "mult": 4.10, "posture_dmg": 70,
            "effect": "burn",
            "summary": "Condenses a miniature sun above the sea and slams it down.",
            "tier_notes": "[Non-Haki] Severe Burn | [Vs Magu] Elemental clash.",
        },
    },
    "goro_goro": {
        "sig_1": {
            "name": "El Thor — Sky Judgment",
            "tier_req": 1, "energy": 80, "charges": 0, "mult": 2.15, "posture_dmg": 32,
            "effect": "paralyze_guard",
            "summary": "Orbital lightning beam; inflicts [Shocked] and disrupts Guard.",
            "tier_notes": "[Rain/Sea] +35% DMG | [Vs Rubber] Nullified without Haki.",
        },
        "ult": {
            "name": "200M Volt Amaru — Raigo",
            "tier_req": 3, "energy": 175, "charges": 4, "mult": 4.35, "posture_dmg": 72,
            "effect": "paralyze_guard",
            "summary": "Drops a colossal black lightning sphere capable of erasing islands.",
            "tier_notes": "[Rookie/Elite] Paralyzes enemy | [Emperor] Pierces 45% DEF.",
        },
    },
    "ope_ope": {
        "sig_1": {
            "name": "ROOM: Gamma Knife",
            "tier_req": 1, "energy": 85, "charges": 0, "mult": 2.20, "posture_dmg": 40,
            "effect": "scramble_ui",
            "summary": "Surgical blade shredding internal organs (ignores 45% DEF).",
            "tier_notes": "[Inside ROOM] Cuts healing | [Mastery] Scrambles stance.",
        },
        "ult": {
            "name": "K-ROOM: Puncture Wille",
            "tier_req": 3, "energy": 190, "charges": 5, "mult": 4.85, "posture_dmg": 90,
            "effect": "scramble_ui",
            "summary": "Extends an awakening shockwave blade deep into the earth.",
            "tier_notes": "[Non-Haki] Locks Weapon | [Emperor] Ignores 70% Boss Armor.",
        },
    },
    "yami_yami": {
        "sig_1": {
            "name": "Kurouzu — Dark Vortex",
            "tier_req": 1, "energy": 85, "charges": 0, "mult": 2.00, "posture_dmg": 45,
            "effect": "seal_fruit",
            "summary": "Pulls enemy into darkness and SEALS their Devil Fruit abilities!",
            "tier_notes": "[Vs DF User] Locks Fruit Skills | [Drawback] Extra pain.",
        },
        "ult": {
            "name": "Black Hole: Liberation",
            "tier_req": 3, "energy": 185, "charges": 5, "mult": 4.40, "posture_dmg": 85,
            "effect": "seal_fruit",
            "summary": "Swallows the arena in crushing gravity and shuts down all DF powers.",
            "tier_notes": "[DF Target] 3-Turn Fruit Silence | [Haki Target] Normal DMG.",
        },
    },
    "gura_gura": {
        "sig_1": {
            "name": "Kabutowari — Quake Orb",
            "tier_req": 1, "energy": 90, "charges": 0, "mult": 2.35, "posture_dmg": 65,
            "effect": "shatter_posture",
            "summary": "Cracks the atmosphere; demolishes Boss Posture shields.",
            "tier_notes": "[Base] Massive Stagger | [High Stakes] Adds Infamy.",
        },
        "ult": {
            "name": "Heaven & Earth Shatter",
            "tier_req": 3, "energy": 200, "charges": 5, "mult": 5.20, "posture_dmg": 120,
            "effect": "shatter_posture",
            "summary": "Seizes the air itself and flips the sea—bypassing 60% DEF.",
            "tier_notes": "[All Tiers] Breaks Guard & Staggers! +25 Infamy on use.",
        },
    },
    "uo_uo_seiryu": {
        "sig_1": {
            "name": "Bolo Breath",
            "tier_req": 1, "energy": 90, "charges": 0, "mult": 2.30, "posture_dmg": 50,
            "effect": "burn",
            "summary": "Superheated dragon beam; applies heavy Burn for 3 turns.",
            "tier_notes": "[Dragon Scales] Active -25% non-Ryuo DMG taken.",
        },
        "ult": {
            "name": "Flame Bagua — Rising Dragon",
            "tier_req": 3, "energy": 210, "charges": 5, "mult": 5.10, "posture_dmg": 95,
            "effect": "burn",
            "summary": "Coats giant dragon form in magma flames and lunges forward.",
            "tier_notes": "[Non-Ryuo] 45% Damage Reduction | [ACoC] Sky-Split Clash!",
        },
    },
    "hito_hito_nika": {
        "sig_1": {
            "name": "White Star Gun",
            "tier_req": 1, "energy": 85, "charges": 0, "mult": 2.35, "posture_dmg": 60,
            "effect": "rubber_toon",
            "summary": "Warps enemy like cartoon rubber—heals 12% HP and staggers.",
            "tier_notes": "[Tooned] Strips buff | [Vs Lightning] Complete immunity.",
        },
        "ult": {
            "name": "Bajrang Gun — Drums of Liberation",
            "tier_req": 3, "energy": 210, "charges": 5, "mult": 5.40, "posture_dmg": 115,
            "effect": "rubber_toon",
            "summary": "Island-sized rubber fist coated in Conqueror's lightning.",
            "tier_notes": "[Drums Active] Restores 12% HP + massive Posture shatter!",
        },
    },
}

def format_fruit_ledger(fruit_id: str, current_tier: int = 1) -> str:
    f = DEVIL_FRUITS[fruit_id]
    abil = FRUIT_ABILITIES[fruit_id]
    s1 = abil["sig_1"]
    ult = abil["ult"]
    ult_lock = "🔓 UNLOCKED" if current_tier >= ult["tier_req"] else f"🔒 Unlocks at Tier {ult['tier_req']}"

    return (
        f"┏━━ 🍇 <b>{f['name'].upper()}</b> ━━┓\n"
        f"◈ <i>{f['alias']}</i> • <b>{f['type']}</b>\n"
        f"◈ Grade: <b>{f['grade']}</b>  |  Destruction Lv: <code>{f['destruction_lv']}/10</code>\n\n"
        f"▸ <b>PASSIVE TRAIT</b>\n{f['passive']}\n\n"
        f"▸ <b>1. {s1['name']}</b> (⚡{s1['energy']} • 🔥0)\n"
        f"{s1['summary']}\n"
        f"<i>Scale: {s1['tier_notes']}</i>\n\n"
        f"▸ <b>2. {ult['name']}</b> [{ult_lock}] (⚡{ult['energy']} • 🔥{ult['charges']})\n"
        f"{ult['summary']}\n"
        f"<blockquote expandable>Power Tier Notes: {ult['tier_notes']}</blockquote>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )