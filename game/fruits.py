from game.fruits import DEVIL_FRUITS

# Each fruit has 2 core active combat abilities (Tier 1 Base + Tier 3/5 Awakening/Signature)
# UI Hijack tags:
#   - "paralyze_guard": replaces Guard / imposes shock fail
#   - "scramble_ui": scrambles enemy action order / weakens enemy next turn
#   - "seal_fruit": disables enemy fruit skills for 2 turns
#   - "negative_hollow": turns enemy action into self-drain / stunned morale
#   - "shatter_posture": massive bonus Posture damage on Bosses
#   - "rubber_toon": heals & reflects next hit

FRUIT_ABILITIES = {
    "bara_bara": {
        "sig_1": {
            "name": "Bara Bara Cannon",
            "tier_req": 1,
            "energy": 45,
            "charges": 0,
            "mult": 1.55,
            "posture_dmg": 18,
            "effect": None,
            "summary": "Launches detached fist at high speed; ignores front guard mitigation.",
            "tier_notes": "[Rookie] 1.55x ATK | [Mastery T4+] +20% Crit | [Awakened] Hits twice.",
        },
        "ult": {
            "name": "World Sever Festival",
            "tier_req": 3,
            "energy": 110,
            "charges": 3,
            "mult": 2.65,
            "posture_dmg": 40,
            "effect": "evade_buff",
            "summary": "Splits body into a whirling storm of blades while granting 60% Dodge for 2 turns.",
            "tier_notes": "[Base] 2.65x DMG + Dodge | [Awakened T5] Shreds ground footing (-25% Enemy DEF).",
        },
    },
    "sube_sube": {
        "sig_1": {
            "name": "Frictionless Tackle",
            "tier_req": 1,
            "energy": 40,
            "charges": 0,
            "mult": 1.45,
            "posture_dmg": 15,
            "effect": "evade_buff",
            "summary": "Slides forward at blinding speed (+25% Dodge for 1 turn).",
            "tier_notes": "[Base] 1.45x DMG + Dodge | [Mastery T3+] +15% SPD.",
        },
        "ult": {
            "name": "Zero-Grip Mirage",
            "tier_req": 3,
            "energy": 95,
            "charges": 3,
            "mult": 2.30,
            "posture_dmg": 30,
            "effect": "evade_buff",
            "summary": "Makes enemy footing frictionless—enemy misses next Heavy Strike unless Haki-locked.",
            "tier_notes": "[Non-Haki] Guaranteed miss on enemy next strike | [Haki] Reduces DMG by 50%.",
        },
    },
    "kilo_kilo": {
        "sig_1": {
            "name": "10,000 Kilo Guillotine",
            "tier_req": 1,
            "energy": 55,
            "charges": 0,
            "mult": 1.70,
            "posture_dmg": 38,
            "effect": "shatter_posture",
            "summary": "Sudden crushing drop that smashes Boss Posture shields.",
            "tier_notes": "[Base] +38 Posture Break | [Mastery T4+] Stuns Staggered targets.",
        },
        "ult": {
            "name": "Gravity Meteor Press",
            "tier_req": 3,
            "energy": 120,
            "charges": 3,
            "mult": 2.85,
            "posture_dmg": 65,
            "effect": "shatter_posture",
            "summary": "Drops at maximum mass; shatters Guard stances and deals bonus Stagger damage.",
            "tier_notes": "[Guarding Enemy] Breaks Guard completely | [Emperor] Massive Posture shred.",
        },
    },
    "bane_bane": {
        "sig_1": {
            "name": "Spring Hopper",
            "tier_req": 1,
            "energy": 45,
            "charges": 0,
            "mult": 1.55,
            "posture_dmg": 20,
            "effect": None,
            "summary": "Ricochets across the arena for a high-velocity ambush strike.",
            "tier_notes": "[Base] Scales partially with SPD | [Mastery] +20% Crit Rate.",
        },
        "ult": {
            "name": "Sonic Spring Snipe",
            "tier_req": 3,
            "energy": 105,
            "charges": 3,
            "mult": 2.75,
            "posture_dmg": 45,
            "effect": "stagger_bonus",
            "summary": "Compresses legs to maximum tension and erupts in an unstoppable bullet-punch.",
            "tier_notes": "[Base] 2.75x DMG | [Awakened T5] Arena walls become springs (2 turns +35% SPD).",
        },
    },
    "awa_awa": {
        "sig_1": {
            "name": "Golden Hour Soap",
            "tier_req": 1,
            "energy": 45,
            "charges": 0,
            "mult": 1.40,
            "posture_dmg": 15,
            "effect": "weaken_atk",
            "summary": "Coats target in slippery soap, cutting enemy ATK by 25% for 2 turns.",
            "tier_notes": "[Base] -25% Enemy ATK | [Mastery] Also reduces Enemy Accuracy.",
        },
        "ult": {
            "name": "Bubble Prison Cleanse",
            "tier_req": 3,
            "energy": 100,
            "charges": 3,
            "mult": 2.45,
            "posture_dmg": 35,
            "effect": "weaken_atk",
            "summary": "Encases target in giant soap bubble—strips buffs and weakens their next ultimate.",
            "tier_notes": "[Non-Haki] Halves enemy next hit | [Haki] Strips 20% DEF.",
        },
    },
    "bomu_bomu": {
        "sig_1": {
            "name": "Nose Fancy Cannon",
            "tier_req": 1,
            "energy": 50,
            "charges": 0,
            "mult": 1.65,
            "posture_dmg": 28,
            "effect": "burn",
            "summary": "Fires explosive blast that pierces 20% armor and scorches the enemy.",
            "tier_notes": "[Base] Armor-piercing blast | [Mastery] Applies Burn tick.",
        },
        "ult": {
            "name": "Breeze Breath Detonation",
            "tier_req": 3,
            "energy": 115,
            "charges": 3,
            "mult": 2.90,
            "posture_dmg": 50,
            "effect": "burn",
            "summary": "Full-body blast wave that shakes the island and burns for 3 turns.",
            "tier_notes": "[Base] 2.9x AoE Blast | [Awakened T5] Turns arena floor into landmines.",
        },
    },
    "doru_doru": {
        "sig_1": {
            "name": "Candle Champion Fist",
            "tier_req": 1,
            "energy": 50,
            "charges": 0,
            "mult": 1.55,
            "posture_dmg": 26,
            "effect": "shield",
            "summary": "Strikes with steel-hard wax gauntlets and grants a temporary Wax Shield.",
            "tier_notes": "[Base] DMG + Shield | [Weakness] Fire melts shield 2x faster.",
        },
        "ult": {
            "name": "Candelabra Bastion",
            "tier_req": 3,
            "energy": 105,
            "charges": 3,
            "mult": 2.50,
            "posture_dmg": 42,
            "effect": "shield",
            "summary": "Erects a fortress of iron-wax spikes that reflects 25% melee DMG.",
            "tier_notes": "[Base] Heavy Shield + Reflect | [Awakened T5] Entombs non-Haki foes for 1 turn.",
        },
    },
    "ori_ori": {
        "sig_1": {
            "name": "Awase Baori Shackles",
            "tier_req": 1,
            "energy": 45,
            "charges": 0,
            "mult": 1.50,
            "posture_dmg": 25,
            "effect": "stun_chance",
            "summary": "Sweeps iron rings through the target—35% chance to stun for 1 turn.",
            "tier_notes": "[Base] 35% Bind Stun | [Mastery] Locks target escape completely.",
        },
        "ult": {
            "name": "Iron Cage Execution",
            "tier_req": 3,
            "energy": 110,
            "charges": 3,
            "mult": 2.60,
            "posture_dmg": 48,
            "effect": "stun_chance",
            "summary": "Drops an inescapable iron cage around the enemy and crushes their Posture.",
            "tier_notes": "[Rookie/Elite] Guaranteed 1-turn Bind | [Emperor] -35% Enemy SPD.",
        },
    },
    "guru_guru": {
        "sig_1": {
            "name": "Propeller Cyclone",
            "tier_req": 1,
            "energy": 45,
            "charges": 0,
            "mult": 1.55,
            "posture_dmg": 22,
            "effect": "evade_buff",
            "summary": "Spins at lethal RPM, slashing with wind blades while rising out of melee range.",
            "tier_notes": "[Base] 1.55x DMG + Dodge | [Mastery] +15% Crit.",
        },
        "ult": {
            "name": "Tempest Rotor Dive",
            "tier_req": 3,
            "energy": 105,
            "charges": 3,
            "mult": 2.70,
            "posture_dmg": 42,
            "effect": None,
            "summary": "High-altitude supersonic dive bomb propelled by full-body rotors.",
            "tier_notes": "[Base] 2.7x High-Crit strike | [Awakened T5] Sweeps enemy buffs away.",
        },
    },

    # ==========================================
    # HIGH-TIER / MYTHICAL FRUITS
    # ==========================================
    "horo_horo": {
        "sig_1": {
            "name": "Negative Hollow",
            "tier_req": 1,
            "energy": 65,
            "charges": 0,
            "mult": 1.65,
            "posture_dmg": 25,
            "effect": "negative_hollow",
            "summary": "Sends ghostly hollows through the target's soul—crushing their willpower & draining Charges.",
            "tier_notes": "[Low WILL] Replaces next action with self-drain | [High WILL] -20% ATK.",
        },
        "ult": {
            "name": "Toku Horo — Soul Detonation",
            "tier_req": 3,
            "energy": 140,
            "charges": 4,
            "mult": 3.45,
            "posture_dmg": 55,
            "effect": "negative_hollow",
            "summary": "Giant phantom shockwave that drains enemy Energy and forces a Turn Skip if WILL is low.",
            "tier_notes": "[Non-Haki] Guaranteed Morale Collapse | [Emperor] Heavy Energy drain.",
        },
    },
    "mera_mera": {
        "sig_1": {
            "name": "Hiken — Fire Fist",
            "tier_req": 1,
            "energy": 75,
            "charges": 0,
            "mult": 2.05,
            "posture_dmg": 35,
            "effect": "burn",
            "summary": "Unleashes a roaring pillar of flame; scorches foe for 3 turns.",
            "tier_notes": "[Base] 2.05x + Burn | [Mastery T4+] Ignores 25% Guard.",
        },
        "ult": {
            "name": "Dai Enkai: Entei",
            "tier_req": 3,
            "energy": 160,
            "charges": 4,
            "mult": 4.10,
            "posture_dmg": 70,
            "effect": "burn",
            "summary": "Condenses a miniature sun above the sea and slams it down for massive thermal ruin.",
            "tier_notes": "[Non-Haki] Instant severe Burn | [Vs Magu-Magu] Elemental disadvantage (-15%).",
        },
    },
    "goro_goro": {
        "sig_1": {
            "name": "El Thor — Sky Judgment",
            "tier_req": 1,
            "energy": 80,
            "charges": 0,
            "mult": 2.15,
            "posture_dmg": 32,
            "effect": "paralyze_guard",
            "summary": "Orbital lightning beam; inflicts [Shocked] and disrupts enemy Guard.",
            "tier_notes": "[Rain/Sea] +35% DMG | [Vs Rubber] Nullified unless Haki-infused!",
        },
        "ult": {
            "name": "200M Volt Amaru — Raigo",
            "tier_req": 3,
            "energy": 175,
            "charges": 4,
            "mult": 4.35,
            "posture_dmg": 72,
            "effect": "paralyze_guard",
            "summary": "Transforms into a thunder god and drops a black lightning sphere capable of erasing islands.",
            "tier_notes": "[Rookie/Elite] Paralyzes enemy controls | [Emperor] Pierces 45% DEF.",
        },
    },
    "ope_ope": {
        "sig_1": {
            "name": "ROOM: Gamma Knife",
            "tier_req": 1,
            "energy": 85,
            "charges": 0,
            "mult": 2.20,
            "posture_dmg": 40,
            "effect": "scramble_ui",
            "summary": "Surgical energy blade that shreds internal organs (ignores 45% DEF) & scrambles enemy stance.",
            "tier_notes": "[Inside ROOM] Cuts healing | [Mastery] Scrambles opponent controls.",
        },
        "ult": {
            "name": "K-ROOM: Puncture Wille",
            "tier_req": 3,
            "energy": 190,
            "charges": 5,
            "mult": 4.85,
            "posture_dmg": 90,
            "effect": "scramble_ui",
            "summary": "Extends an awakening shockwave blade straight through the opponent and deep into the earth.",
            "tier_notes": "[Non-Haki] Locks Weapon & Scrambles UI | [Emperor] Ignores 70% Boss Armor!",
        },
    },
    "yami_yami": {
        "sig_1": {
            "name": "Kurouzu — Dark Vortex",
            "tier_req": 1,
            "energy": 85,
            "charges": 0,
            "mult": 2.00,
            "posture_dmg": 45,
            "effect": "seal_fruit",
            "summary": "Pulls enemy into pitch-black darkness and SEALS their Devil Fruit abilities for 2 turns!",
            "tier_notes": "[Vs DF User] Locks Fruit Skills | [Drawback] You take +15% counter pain.",
        },
        "ult": {
            "name": "Black Hole: Liberation",
            "tier_req": 3,
            "energy": 185,
            "charges": 5,
            "mult": 4.40,
            "posture_dmg": 85,
            "effect": "seal_fruit",
            "summary": "Swallows the arena in crushing gravity, deletes enemy buffs, and crushes all DF users.",
            "tier_notes": "[DF Target] 3-Turn Fruit Silence + 1.3x DMG | [Pure Haki Target] Normal DMG.",
        },
    },
    "gura_gura": {
        "sig_1": {
            "name": "Kabutowari — Quake Orb",
            "tier_req": 1,
            "energy": 90,
            "charges": 0,
            "mult": 2.35,
            "posture_dmg": 65,
            "effect": "shatter_posture",
            "summary": "Cracks the atmosphere in a concentrated tremor sphere; demolishes Boss Posture shields.",
            "tier_notes": "[Base] Massive Stagger | [High Stakes] Adds Infamy per cast!",
        },
        "ult": {
            "name": "Heaven & Earth Shatter",
            "tier_req": 3,
            "energy": 200,
            "charges": 5,
            "mult": 5.20,
            "posture_dmg": 120,
            "effect": "shatter_posture",
            "summary": "Seizes the air itself and flips the sea—triggers cataclysmic shockwaves bypassing 60% DEF.",
            "tier_notes": "[All Tiers] Auto-breaks Guard & Staggers! +25 Infamy on use.",
        },
    },
    "uo_uo_seiryu": {
        "sig_1": {
            "name": "Bolo Breath",
            "tier_req": 1,
            "energy": 90,
            "charges": 0,
            "mult": 2.30,
            "posture_dmg": 50,
            "effect": "burn",
            "summary": "Superheated dragon beam capable of vaporizing mountain peaks; applies heavy Burn.",
            "tier_notes": "[Dragon Scales] Active -25% non-Ryuo DMG taken.",
        },
        "ult": {
            "name": "Flame Bagua — Rising Dragon",
            "tier_req": 3,
            "energy": 210,
            "charges": 5,
            "mult": 5.10,
            "posture_dmg": 95,
            "effect": "burn",
            "summary": "Coats the giant dragon body in magma-hot flames and lunges at supersonic speed.",
            "tier_notes": "[Non-Ryuo] 45% Damage Reduction | [ACoC Clash] Triggers Sky-Split bonus!",
        },
    },
    "hito_hito_nika": {
        "sig_1": {
            "name": "Gum-Gum White Star Gun",
            "tier_req": 1,
            "energy": 85,
            "charges": 0,
            "mult": 2.35,
            "posture_dmg": 60,
            "effect": "rubber_toon",
            "summary": "Warps the opponent's head like cartoon rubber—high Stun chance & comic shockwaves.",
            "tier_notes": "[Tooned] Enemy loses next buff | [Vs Enel/Lightning] Complete immunity.",
        },
        "ult": {
            "name": "Bajrang Gun — Drums of Liberation",
            "tier_req": 3,
            "energy": 210,
            "charges": 5,
            "mult": 5.40,
            "posture_dmg": 115,
            "effect": "rubber_toon",
            "summary": "Island-sized rubber fist coated in Conqueror's lightning; bounces back 50% of enemy retaliation.",
            "tier_notes": "[Drums Active] Restores 12% HP + 50% Reflect for 1 turn!",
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