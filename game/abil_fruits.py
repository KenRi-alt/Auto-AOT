from game.fruits import DEVIL_FRUITS

def _mv(name, sta, cd, mult, post, tier=1, *, tags=None, desc="", hits=1, domain=None, channel=False, limit=99):
    return {
        "name": name, "stamina": sta, "cd": cd, "mult": mult, "posture": post,
        "tier_req": tier, "tags": tags or [], "desc": desc, "hits": hits,
        "domain": domain, "channel": channel, "limit": limit,
    }

def _kit(m1, m2, m3, m4, m5, *, passives=None, summon=None, hijack=None, restrict=None, combo=""):
    return {
        "moves": [m1, m2, m3, m4, m5],
        "passives": passives or [],
        "summon": summon,
        "ui_hijack": hijack,
        "restrict": restrict or "Armament Haki pierces Logia; Seastone/Darkness seals active abilities.",
        "combo": combo,
    }

def _std(n1, t1, d1, n2, t2, d2, n3, t3, d3, n4, t4, d4, n5, t5, d5, pas, *, hijack=None, summon=None, dom=None, ch=False, combo=""):
    return _kit(
        _mv(n1, 14, 0, 1.05, 18, 1, tags=t1, desc=d1),
        _mv(n2, 28, 2, 1.40, 28, 1, tags=t2, desc=d2, summon=summon),
        _mv(n3, 38, 3, 1.55, 36, 2, tags=t3, desc=d3),
        _mv(n4, 46, 3, 1.80, 48, 3, tags=t4, desc=d4),
        _mv(n5, 68, 5, 2.25, 75, 4, tags=t5, desc=d5, domain=dom, channel=ch, limit=2),
        passives=pas, hijack=hijack, summon=summon, combo=combo,
    )

FRUIT_ABILITIES = {
    # ==========================================
    # ADMIRAL / EMPEROR / SIGNATURE 5-MOVE KITS
    # ==========================================
    "hie_hie": _kit(
        _mv("Ice Saber", 16, 0, 1.08, 20, 1, tags=["lad_hypo_1", "brittle_bleed"], desc="1.08x cryo slash +1 Hypothermia; +35% Crit & Frost-Bleed vs Stage 2+."),
        _mv("Ice Block: Partisan", 32, 2, 1.44, 34, 1, hits=3, tags=["lad_hypo_1", "shatter_hypo"], desc="3-spear volley; +1 Hypothermia & Shatters Deep-Frozen foes (+40% Pen)."),
        _mv("Ice Time", 44, 3, 0.90, 30, 2, tags=["instant_freeze_check", "drain_sta_20"], desc="Direct touch: if target has 1+ Hypothermia → Instant Stage 3 Deep-Frozen! Else Stage 2."),
        _mv("Ice Block: Pheasant Beak", 52, 3, 1.85, 52, 3, tags=["lad_hypo_1", "blind_1", "clash_steam"], desc="1.85x glacial blast +1 Hypothermia + Blinding Blizzard (-35% ACC)."),
        _mv("Ice Age — Permafrost", 75, 5, 1.65, 70, 4, tags=["freeze_if_2"], domain="permafrost", limit=2, desc="1.65x arena AoE + 3r Absolute Permafrost (-25% your Stamina cost, +1 Hypothermia/r to foe!)."),
        passives=["Logia Cryo-Body: 10⚡ Reform vs non-Haki + Counter-Mist (+1 Hypothermia).", "Permafrost Aura: -10% Enemy Stamina Regen & passive Frost tick."],
        restrict="Fire/Magma melts 1 Hypothermia/r (1.3x DMG). Haki Flare (35⚡ + 3% HP) shatters Deep-Frozen early.",
        combo="Ice Age (Domain) → Ice Time (Instant Deep-Freeze) → Partisan / Pheasant Beak (Brittle Shatter +65% Crit!).",
    ),
    "mera_mera": _kit(
        _mv("Fire Gun (Higan)", 16, 0, 1.05, 16, 1, hits=2, tags=["lad_scorch_1"], desc="Twin fingertip flame shots +1 Solar Scorch."),
        _mv("Fire Pillar (Hibashira)", 32, 2, 1.42, 30, 1, tags=["lad_scorch_1", "melt_armor"], desc="Defensive & offensive flame vortex—melts Wax/Ice Armor 2x."),
        _mv("Cross Fire (Jujika)", 44, 3, 1.65, 42, 2, tags=["lad_scorch_1", "shatter_scorch"], desc="Focused cross-flame piercing 30% DEF."),
        _mv("Hiken — Fire Fist", 52, 3, 1.90, 55, 3, tags=["lad_scorch_2", "bypass_block"], desc="Roaring flame fist shattering standard Blocks +2 Scorch!"),
        _mv("Dai Enkai: Entei", 78, 5, 2.55, 85, 4, tags=["lad_scorch_2", "destroy_summons"], channel=True, domain="inferno", limit=2, desc="1-Turn Channel → Miniature sun vaporizes Summons, sets 3r Inferno & hits for 2.55x!"),
        passives=["Logia Flame Body: 10⚡ Reform + Flame Flare (+1 Scorch).", "Thermal Supremacy: Automatically melts 1 Hypothermia stack/round."],
        combo="Fire Pillar → Hiken (+2 Scorch) → Channel Entei (Vaporize Summons!).",
    ),
    "magu_magu": _kit(
        _mv("Magma Fang", 18, 0, 1.15, 22, 1, tags=["lad_scorch_1", "shave_15"], desc="Molten slash +1 Scorch & permanently shaves 15% DMG off Max HP Cap!"),
        _mv("Eruption Shield", 34, 2, 1.30, 30, 1, tags=["thorns_25", "lad_scorch_1"], desc="Boiling magma cloak reflecting 25% melee hits back as burn."),
        _mv("Dai Funka — Great Eruption", 48, 3, 1.95, 58, 2, tags=["lad_scorch_2", "melt_armor", "shave_20"], desc="Colossal molten fist melting Armor & shaving 20% Max HP Cap!"),
        _mv("Meigo — Hell Hound", 56, 3, 2.10, 62, 3, tags=["bypass_block", "bypass_armor", "shave_25"], desc="Lethal magma thrust bypassing Blocks & scarring Max HP permanently!"),
        _mv("Ryusei Kazan — Meteor Volcano", 82, 5, 2.65, 95, 4, tags=["lad_scorch_2", "bypass_block"], channel=True, domain="magma_field", limit=2, desc="1-Turn Channel → Rains magma meteors leaving a 3r molten sea!"),
        passives=["Supreme Logia AP: +20% Base ATK & Immune to Burn.", "Permanent Cauterize: Cuts enemy Max HP ceiling on heavy hits."],
        combo="Dai Funka → Meigo (Max HP Shave) → Ryusei Kazan.",
    ),
    "goro_goro": _kit(
        _mv("Vari — 20M Volts", 16, 0, 1.08, 18, 1, tags=["lad_volt_1"], desc="Close-range discharge +1 Voltage Overload (2x vs Metal Swords!)."),
        _mv("Kiten — Thunder Beast", 32, 2, 1.45, 30, 1, tags=["lad_volt_1", "evade_25"], desc="Lightning wolf rush (+25% Dodge 2r)."),
        _mv("El Thor — Sky Pillar", 46, 3, 1.85, 44, 2, tags=["lad_volt_2", "paralyze_guard"], desc="Orbital lightning (+2 Voltage) paralyzing enemy stance!"),
        _mv("Hino & Jamboree", 52, 3, 1.95, 52, 3, hits=2, tags=["lad_volt_1", "shatter_volt"], desc="Dual thunder beasts; detonates Stage 3 Cardiac Arrest for massive Crit!"),
        _mv("Raigo — Mamaragan Sphere", 80, 5, 2.60, 90, 4, tags=["lad_volt_2", "destroy_summons"], channel=True, limit=2, desc="1-Turn Channel → Black storm sphere erasing Summons & inflicting Cardiac Arrest!"),
        passives=["Logia Lightning: +25% SPD, 10⚡ Reform & 1x Heart Restart (20% HP on KO).", "Rubber Immunity: Deals 0 DMG to Gomu/Nika unless coated in Armament Haki!"],
        hijack="paralyze_shock",
    ),
    "ope_ope": _kit(
        _mv("Radio Knife", 18, 0, 1.12, 24, 1, tags=["bypass_armor", "trauma_2"], desc="Electrified surgical slice causing 2t Internal Trauma (-30% Heal)."),
        _mv("ROOM — Deploy Sphere", 36, 3, 0.0, 0, 1, domain="room", tags=["scramble_ui"], desc="Deploys 4r Surgical ROOM: +25% ACC, scrambles enemy PvP buttons & unlocks ROOM bonuses!"),
        _mv("Shambles — Spatial Swap", 30, 2, 1.25, 22, 2, tags=["evade_40", "confusion_2"], desc="Instant spatial swap (+40% Dodge 1r & inflicts Spatial Confusion!)."),
        _mv("Mes — Heart Extraction", 50, 3, 1.95, 55, 3, tags=["bypass_armor", "bypass_block", "shave_20"], desc="Rips out enemy Heart Token—ignoring 100% Armor & Blocks!"),
        _mv("K-ROOM: Puncture Wille", 78, 5, 2.70, 95, 4, tags=["bypass_armor", "bypass_block", "shave_30"], channel=True, limit=2, desc="1-Turn Channel → Extends awakening blade deep into earth (70% Pen + 30% Max HP Shave!)."),
        passives=["Surgical Precision: +20% Armor Penetration inside ROOM.", "Spatial Scramble: Confuses enemy targeting."],
        hijack="shambles_scramble",
        combo="Deploy ROOM → Shambles (Evade) → Mes (Heart Lock) → Puncture Wille!",
    ),
    "bisu_bisu": _kit(
        _mv("Hard Biscuit Bash", 16, 0, 1.05, 24, 1, tags=["armor_10"], desc="Hard-baked shield slam (+10% Armor)."),
        _mv("Infinite Clapping", 34, 2, 1.20, 22, 1, tags=["summon_unit"], desc="Claps to summon a Biscuit Soldier (35% HP bar!) absorbing enemy hits."),
        _mv("Pretzel Thrust", 42, 3, 1.85, 48, 2, tags=["bypass_block"], desc="High-speed spiral thrust bypassing standard Blocks."),
        _mv("Biscuit Wall Formation", 46, 3, 0.0, 0, 3, tags=["block_2", "armor_20"], desc="Raises twin soldiers (+2 Real Blocks & +20% Armor!)."),
        _mv("Armor Host Reforge", 65, 5, 1.90, 60, 4, tags=["host_reforge", "summon_unit"], limit=2, desc="Rebuilds a fresh 30% Hidden Biscuit Armor Host + Soldier!"),
        passives=["Hidden Armor Host: Starts inside 25% Biscuit Armor (hides real HP until broken!).", "Water Weakness: Water/Fish-Man hits deal 2x Armor damage!"],
        summon={"name": "🍪 Biscuit Soldier", "hp_pct": 0.35, "perk": "Absorbs incoming damage before Armor or HP."},
    ),
    "doku_doku": _kit(
        _mv("Poison Gas Puff", 16, 0, 0.95, 15, 1, tags=["lad_toxin_1", "blind_1"], desc="Toxic cloud (+1 Neurotoxin & Smokescreen -35% ACC)."),
        _mv("Chloro Ball", 30, 2, 1.38, 26, 1, tags=["lad_toxin_1", "weaken_25"], desc="Exploding tear-gas orb cutting enemy ATK 25%."),
        _mv("Hydra — Venom Dragons", 46, 3, 1.75, 40, 2, hits=3, tags=["lad_toxin_2", "bypass_armor"], desc="Triple venom heads applying +2 Neurotoxin (ignores Armor!)."),
        _mv("Venom Road Rush", 50, 3, 1.90, 48, 3, tags=["lad_toxin_1", "evade_25"], desc="Surfs through toxin channels (+25% Dodge 1r)."),
        _mv("Venom Demon: Hell's Judgment", 76, 5, 2.40, 82, 4, tags=["lad_toxin_2", "bypass_armor"], domain="venom_hell", limit=1, desc="3r Crimson Toxin Form: spreads corrosive poison melting Armor every round!"),
        passives=["Neurotoxin Ladder: Poison ignores ALL Armor & Blocks.", "Cyborg Immunity: Steel Cyborgs are immune to Poison!"],
    ),
    "yami_yami": _kit(
        _mv("Dark Matter Grasp", 18, 0, 1.10, 24, 1, tags=["drain_sta_15"], desc="Gravity crush draining 15 Enemy Stamina."),
        _mv("Black Hole", 36, 3, 1.35, 38, 1, tags=["gravity_2", "destroy_summons"], desc="Swallows Summons into darkness & inflicts Gravity Pin (0% Dodge!)."),
        _mv("Kurouzu — Dark Vortex", 44, 3, 1.65, 46, 2, tags=["silence_3", "strip_block"], desc="Pulls target in—SEALS Devil Fruit moves for 3 rounds & strips Blocks!"),
        _mv("Liberation", 54, 3, 2.05, 60, 3, tags=["bypass_armor", "silence_2"], desc="Fires crushed debris outward for massive impact."),
        _mv("Abyssal Dark Singularity", 78, 5, 2.45, 92, 4, tags=["silence_3", "drain_sta_30", "bypass_block"], channel=True, limit=2, desc="1-Turn Channel → Nullifies ALL buffs/Fruits 3r & drains 30 Stamina!"),
        passives=["Dual-Fruit Anomaly: ONLY fruit able to hold a 2nd Devil Fruit simultaneously!", "Pain Amplification: Takes +15% extra incoming damage (cannot Logia-dodge)."],
        hijack="seal_fruit",
    ),
    "soru_soru": _kit(
        _mv("Prometheus Flare", 16, 0, 1.08, 18, 1, tags=["lad_scorch_1"], desc="Sun Homie fire strike (+1 Scorch)."),
        _mv("Summon Living Homies", 36, 3, 0.0, 0, 1, tags=["summon_unit", "thorns_20"], desc="Manifests Zeus & Prometheus (40% HP bar!) who burn & punish enemy dodges!"),
        _mv("Indra — Storm Bolt", 46, 3, 1.85, 42, 2, tags=["lad_volt_2", "bypass_armor"], desc="Lightning bolt from Zeus (+2 Voltage)."),
        _mv("Napoleon: Cognac", 54, 3, 2.05, 58, 3, tags=["lad_scorch_2", "bypass_block"], desc="Blazing giant-sword cleave shattering Blocks."),
        _mv("Soul Pocus — Life or Treat!", 76, 5, 2.35, 85, 4, tags=["soul_pocus", "terror_2"], limit=2, desc="Hijacks enemy PvP screen with Life-or-Treat! Conqueror's Haki targets can Stand Firm!"),
        passives=["Homie Guardian: Living Homie tanks hits & zaps dodgers.", "Soul Harvest: Inflicts Soul Terror (-30% ATK)."],
        summon={"name": "🌩️🔥 Zeus & Prometheus", "hp_pct": 0.40, "perk": "Zaps enemies who Dodge & scorches arena."},
        hijack="soul_pocus",
    ),
    "gura_gura": _kit(
        _mv("Quake Knuckle", 18, 0, 1.15, 32, 1, tags=["bypass_block", "momentum_10"], desc="Air-cracking punch bypassing Blocks (+10% Momentum)."),
        _mv("Kabutowari — Helm Breaker", 36, 2, 1.60, 58, 1, tags=["bypass_armor", "bypass_block"], desc="Focused tremor sphere shattering Posture shields!"),
        _mv("Raging Tsunami", 48, 3, 1.85, 65, 2, tags=["dehydrate_0", "stun_1"], desc="Tidal wave smashing target (-30% SPD) & soaking Sand/Biscuit!"),
        _mv("Island Tilt", 58, 4, 2.20, 85, 3, tags=["bypass_armor", "bypass_block", "destroy_summons"], desc="Tilts the sea itself—wipes Summons & destroys Armor!"),
        _mv("Heaven & Earth Shatter", 84, 5, 2.85, 130, 4, tags=["bypass_armor", "bypass_block", "stun_1"], channel=True, limit=2, desc="1-Turn Channel → Cataclysmic 2.85x Shockwave (+25 Infamy)!"),
        passives=["Cataclysmic Impact: Bypasses standard Blocks & shreds Boss Posture.", "Escalating Quakes: +10% Momentum per consecutive strike."],
    ),
    "tori_phoenix": _kit(
        _mv("Bluebird — Azure Talon", 16, 0, 1.08, 22, 1, tags=["heal_10"], desc="Supersonic talon strike healing 10% Max HP."),
        _mv("Undying Thistle", 32, 2, 0.0, 0, 1, tags=["block_2", "regen_3"], desc="Spreads flame wings (+2 Real Blocks & +8% HP/round Regen for 3r!)."),
        _mv("Crane Talon Blitz", 44, 3, 1.80, 42, 2, tags=["bypass_armor"], desc="Piercing aerial kick bypassing 40% Armor."),
        _mv("Phoenix Brand", 50, 3, 1.95, 50, 3, tags=["lad_scorch_1", "heal_15"], desc="Explosive blue shockwave healing 15% HP."),
        _mv("Eternal Rebirth Flames", 74, 5, 2.25, 70, 4, tags=["heal_25", "armor_25", "regen_3"], domain="phoenix_form", limit=2, desc="Full Phoenix Rebirth: +25% Armor, +25% HP & 3r Flame Regeneration!"),
        passives=["2 Blue Flame Revival Stocks: Lethal hits burn 1 Stock & revive at 35% HP!", "Immune to Burn & Neurotoxin; Seastone/Yami locks Revival 2t!"],
    ),
    "uo_uo_seiryu": _kit(
        _mv("Dragon Claw Slash", 18, 0, 1.12, 26, 1, tags=["lad_bleed_1"], desc="Scale-hardened slash (+1 Hemorrhage)."),
        _mv("Kaifuu — Demolition Gust", 34, 2, 1.50, 38, 1, hits=3, tags=["lad_bleed_1", "bypass_block"], desc="Razor wind blades slicing past Blocks!"),
        _mv("Bolo Breath", 48, 3, 1.95, 55, 2, tags=["lad_scorch_2", "bypass_armor"], desc="Superheated dragon beam scorching Armor (+2 Scorch)."),
        _mv("Hybrid Thunder Bagua", 58, 3, 2.25, 75, 3, tags=["bypass_block", "stun_1"], desc="Blitzing Conqueror-charged kanabo rush!"),
        _mv("Flame Bagua — Rising Dragon", 84, 5, 2.75, 110, 4, tags=["lad_scorch_2", "armor_30", "bypass_block"], channel=True, limit=2, desc="1-Turn Channel → Giant magma-flame dragon obliterating everything in its path!"),
        passives=["Azure Dragon Scales: +20% Max HP & -25% non-Ryuo DMG taken.", "Conqueror Resilience: Shrugs off weak chip damage."],
    ),
    "hito_hito_nika": _kit(
        _mv("Gum-Gum Pistol", 16, 0, 1.08, 22, 1, tags=["momentum_10"], desc="Elastic bullet punch building Momentum."),
        _mv("Gear 2 / Giant Balloon", 34, 2, 1.35, 30, 1, tags=["evade_30", "block_1"], desc="Pumps speed (+30% Dodge 2r) & rubber bounce (+1 Block)."),
        _mv("Red Roc", 48, 3, 1.90, 58, 2, tags=["lad_scorch_1", "bypass_armor"], desc="Haki-ignited giant fist shattering Armor!"),
        _mv("Dawn White Star Gun", 56, 3, 2.15, 70, 3, tags=["stun_1", "confusion_2"], desc="Warps enemy head like cartoon rubber (Stun + Confusion!)."),
        _mv("Bajrang Gun — Drums of Liberation", 84, 5, 2.90, 125, 4, tags=["toon_bounce", "bypass_block", "bypass_armor", "heal_15"], channel=True, domain="drums", limit=2, desc="1-Turn Channel → Island-sized fist bouncing 40% enemy bursts back!"),
        passives=["Rubber God Body: 100% Immune to Lightning w/o Busoshoku Haki.", "Drums of Liberation: Restores HP & warps PvP controls."],
        hijack="toon_rubber",
    ),
}

# Cleanly populate remaining 32 Fruits with full 5-Move 200-Stamina Kits!
_EXTRA_DEFS = {
    "bara_bara": ("Chop-Chop Cannon", ["bypass_block"], "Floating hand past Blocks.", "Split Dodge", ["evade_30"], "+30% Dodge 2r.", "Chop-Chop Car", ["lad_bleed_1"], "Whirling blade ambush.", "Festival Shred", ["lad_bleed_2"], "360-degree blade swarm.", "World Sever Awakening", ["bypass_armor", "evade_30"], "Ground splits into razor shards!", ["Immune to non-Haki Slashes."], None, None),
    "sube_sube": ("Slip Slide", ["evade_25"], "Frictionless tackle.", "Zero-Grip Stance", ["evade_30"], "+30% Dodge 2r.", "Slippery Counter", ["confusion_2"], "Enemy footing fails.", "Mirage Rush", ["bypass_block"], "Glides past Blocks.", "Frictionless Arena", ["evade_30", "terror_2"], "3r Frictionless Dominion!", ["+18% Base Evasion."], None, None),
    "kilo_kilo": ("1,000 Kilo Drop", ["bypass_armor"], "Crushing plunge.", "10,000 Kilo Guard", ["armor_20"], "Heavy defensive mass.", "Kilo Guillotine", ["bypass_block"], "Breaks Blocks.", "Aerial Meteor Slam", ["stun_1"], "Shocks target 1r.", "Infinite Mass Extinction", ["bypass_armor", "bypass_block"], "Shatters all defenses!", ["+25% Posture Break."], None, None),
    "bane_bane": ("Spring Fist", ["momentum_10"], "Coiled punch.", "Spring Hopper", ["evade_25"], "Arena bounce (+25% Dodge).", "Ricochet Ambush", ["confusion_2"], "Unpredictable angle.", "Spring Snipe", ["bypass_block"], "High-speed bullet punch.", "Sonic Overdrive", ["momentum_10", "stun_1"], "Supersonic wall-bounce barrage!", ["+15% SPD & Momentum."], None, None),
    "awa_awa": ("Soap Splash", ["blind_1"], "Blinding suds (-35% ACC).", "Golden Hour Wash", ["weaken_25"], "Cuts Enemy ATK 25%.", "Bubble Shield", ["armor_20"], "Smooth defensive foam.", "Cleanse Strip", ["strip_block"], "Washes away Blocks.", "Tidal Soap Prison", ["weaken_25", "stun_1"], "Incased inside giant bubble!", ["Applies [Soaped] debuff."], None, None),
    "bomu_bomu": ("Nose Cannon", ["lad_scorch_1"], "Explosive snot blast.", "Minefield Step", ["thorns_20"], "Detonates melee attackers.", "Kick Bomb", ["bypass_armor"], "Blasts through Armor.", "Full-Body Detonation", ["lad_scorch_2"], "Heavy blast +2 Scorch.", "Breeze Breath Nova", ["lad_scorch_2", "bypass_block"], "Massive explosive nova!", ["Immune to Burn recoil."], None, None),
    "doru_doru": ("Wax Whip", ["lad_bleed_1"], "Hardened wax cut.", "Candle Armor", ["armor_25"], "Builds +25% Steel-Wax Armor.", "Wax Shackle", ["stun_1"], "Locks target limbs.", "Candle Champion", ["armor_30", "block_1"], "Full Wax Mech +1 Block!", "Candelabra Execution", ["petrify_1", "bypass_armor"], "Encases target in solid wax!", ["Starts with 15% Wax Armor; 2x weak to Fire."], None, None),
    "ori_ori": ("Iron Cuff", ["confusion_2"], "Shackles wrists.", "Cage Wall", ["block_1"], "Iron bar guard (+1 Block).", "Awase Baori", ["stun_1"], "Binds target 1r.", "Prison Crush", ["bypass_armor"], "Tightens iron cage.", "Impel Iron Execution", ["stun_1", "silence_2"], "Suppresses target in Seastone-hard cuffs!", ["20% bind chance per hit."], None, None),
    "guru_guru": ("Rotor Kick", ["evade_25"], "Propeller lift.", "Gale Spin", ["blind_1"], "Dust wind (-35% ACC).", "Tornado Slash", ["lad_bleed_1"], "Wind-blade cut.", "Rotor Dive", ["bypass_block"], "High-altitude dive.", "Tempest Cyclone", ["bypass_armor", "evade_30"], "Arena-wide rotor storm!", ["+12% Crit Rate."], None, None),
    "supa_supa": ("Blade Forearm", ["lad_bleed_1"], "Sharp steel cut.", "Iron Blade Guard", ["thorns_25"], "Reflects 25% melee DMG.", "Sparkling Daisy", ["lad_bleed_2"], "Cross-slash (+2 Bleed).", "Atomic Spar", ["bypass_armor"], "Rips through Armor.", "Spiral Hollow", ["lad_bleed_2", "bypass_block"], "Spinning steel saw execution!", ["+15% DEF & 15% Melee Reflect."], None, None),
    "mane_mane": ("Twin Jab", ["confusion_2"], "Confusing feint.", "Stance Copy", ["weaken_25"], "Mirrors enemy ATK down.", "Face Mirage", ["evade_25"], "+25% Dodge.", "Deceptive Counter", ["bypass_block"], "Strikes from blindspot.", "Perfect Doppleganger", ["scramble_ui", "confusion_2"], "Scrambles PvP buttons!", ["Copies +10% Enemy ATK."], "shambles_scramble", None),
    "bari_bari": ("Barrier Push", ["block_1"], "Grants +1 Real Block.", "Crystal Wall", ["armor_25"], "+25% Barrier Armor.", "Bari Crash", ["bypass_armor"], "Slams solid wall.", "Expanding Cage", ["stun_1", "block_1"], "Crushes & traps foe.", "Bari Bari Pistol Dome", ["block_2", "armor_30"], "+2 Blocks & +30% Armor!", ["Starts with 1 Block & 18% Armor."], None, None),
    "tori_falcon": ("Talon Slash", ["lad_bleed_1"], "Razor claw dive.", "Sky Lift", ["evade_30"], "+30% Dodge 2r.", "Sonic Wing", ["blind_1"], "Wind gust (-35% ACC).", "Guardian Dive", ["bypass_block"], "Supersonic strike.", "Alubarna Sky Judgment", ["lad_bleed_2", "bypass_armor"], "High-altitude supersonic impact!", ["+20% SPD & +12% Dodge."], None, None),
    "pamu_pamu": ("Pop Marble", ["trauma_2"], "Explosive blast + Trauma.", "Swell Guard", ["thorns_20"], "Explodes on melee hit.", "Rupture Fist", ["bypass_armor"], "Shatters Armor.", "Landmine Burst", ["lad_scorch_1"], "Arena blast +Burn.", "Punk Pop Supernova", ["trauma_2", "bypass_block"], "Catastrophic rupture wave!", ["Inflicts Internal Trauma."], None, None),
    "horo_horo": ("Mini Hollow", ["terror_2"], "Inflicts Soul Terror.", "Astral Veil", ["evade_30"], "+30% Dodge 2r.", "Negative Hollow", ["negative_hollow"], "Hijacks PvP buttons!", "Soul Drain", ["drain_sta_25"], "Siphons 25 Stamina.", "Toku Horo Detonation", ["negative_hollow", "terror_2"], "Massive spiritual explosion!", ["Ghost hits shatter willpower."], "negative_hollow", None),
    "yuki_yuki": ("Snow Lance", ["lad_hypo_1"], "Piercing snow +1 Hypo.", "Kamakura Igloo", ["armor_25"], "+25% Snow Armor.", "Tabira Yuki", ["lad_bleed_1", "lad_hypo_1"], "Ice-snow saber cut.", "Yuki Rabi Swarm", ["blind_1", "lad_hypo_1"], "Blizzard rabbits (-35% ACC).", "Fubuki — Whiteout Hell", ["lad_hypo_2", "freeze_if_2"], "Freezing whiteout domain!", ["Logia 10⚡ Reform + Snow Armor."], None, None),
    "numa_numa": ("Mud Shot", ["drain_sta_15"], "Sticky swamp (-15⚡).", "Bottomless Bog", ["gravity_2"], "Pins enemy Dodge to 0%.", "Swamp Snare", ["stun_1"], "Sinks limbs 1r.", "Gatling Absorb", ["heal_15"], "Absorbs & heals 15%.", "Endless Swamp Maw", ["drain_sta_30", "silence_2"], "Swallows enemy into mud!", ["Logia 10⚡ Reform + Swamp trap."], None, None),
    "gasu_gasu": ("Gas Robe", ["lad_toxin_1"], "Toxic gas +1 Toxin.", "Karakuni (Zero O2)", ["dehydrate_2", "drain_sta_25"], "Strips oxygen (-50% Regen & -25⚡)!", "Gastanet", ["lad_scorch_1", "lad_toxin_1"], "Explosive toxic spark.", "Blue Sword", ["lad_scorch_2"], "Plasma oxygen torch cut!", "Shinokuni — Land of Death", ["lad_toxin_2", "petrify_1"], "Petrifying lethal gas cloud!", ["Logia 10⚡ Reform + Suffocates arena."], None, None),
    "suna_suna": ("Desert Girasole", ["dehydrate_2"], "Dehydrates (-50% Heal/Regen).", "Sandstorm", ["blind_1", "evade_25"], "Blinds (-35% ACC) & Dodge.", "Barchan Crescent", ["shave_15", "dehydrate_2"], "Dries flesh & shaves Max HP.", "Desert Spada", ["lad_bleed_2", "bypass_armor"], "Razor sand splits earth!", "Ground Death", ["dehydrate_2", "shave_25", "bypass_armor"], "Mummifies everything!", ["Logia 10⚡ Reform; 2x weak to Water."], None, None),
    "moku_moku": ("Smoke Punch", ["blind_1"], "Engulfs in Smoke (-35% ACC).", "White Vine", ["stun_1"], "Smoke tendrils bind foe.", "White Out", ["evade_25", "blind_1"], "+25% Dodge + Blind.", "White Snake", ["bypass_block"], "Dense smoke strike.", "White Launcher Blitz", ["stun_1", "bypass_armor"], "Supersonic smoke impact!", ["Logia 10⚡ Reform + Smoke cover."], None, None),
    "neko_leopard": ("Shigan — Madara", ["lad_bleed_1"], "Rapid finger thrusts.", "Tekkai Gou", ["armor_20"], "Steel muscle guard.", "Rankyaku Gaicho", ["bypass_block", "lad_bleed_1"], "Flying slash breaks Blocks.", "Kamisori Soru", ["evade_30", "lad_bleed_2"], "Blinding speed +2 Bleed.", "Sai Dai Rin: Rokuogan", ["bypass_armor", "bypass_block", "stun_1"], "Internal shockwave blast!", ["+25% SPD & +15% Crit."], None, None),
    "mero_mero": ("Pistol Kiss", ["terror_2"], "Heart-bullet strike.", "Slave Arrow", ["petrify_1", "lad_bleed_1"], "Turns struck limbs to stone!", "Perfume Femur", ["petrify_1", "bypass_armor"], "Petrifying kick shatters Armor!", "Mero Mero Mellow", ["petrify_1"], "Turns target completely to Stone (Skip 1t)!", "Aphrodite Sovereign", ["petrify_1", "bypass_block"], "Massive Petrification + Shatter burst!", ["Petrified foes take 1.65x next hit!"], None, None),
    "ito_ito": ("Five-Color String", ["lad_bleed_1"], "Razor thread slash.", "Black Knight Clone", ["armor_20"], "Summons Thread Clone!", "Overheat Whip", ["lad_scorch_1", "bypass_armor"], "Blazing string whip.", "Self-Stitch Repair", ["heal_25"], "Stitches organs (+25% HP).", "Birdcage & God Thread", ["parasite_lock", "lad_bleed_2"], "Parasite Self-Hit + Birdcage!", ["Living Clone + Parasite UI Hijack!"], "parasite_lock", {"name": "🧵 Black Knight", "hp_pct": 0.30, "perk": "Tanks hits independently."}),
    "kage_kage": ("Brick Bat", ["terror_2"], "Shadow bat swarm.", "Doppelman Swap", ["evade_30"], "Swaps with Shadow Clone!", "Black Box", ["stun_1"], "Traps target in shadow box.", "Tsuno-Tokage", ["bypass_armor"], "Shadow spear impale.", "Shadows Asgard", ["armor_30", "bypass_block"], "Absorbs 1,000 shadows!", ["Living Shadow Summon tanks hits."], None, {"name": "👤 Doppelman", "hp_pct": 0.25, "perk": "Swaps & absorbs blows."}),
    "nikyu_nikyu": ("Pad Repel", ["block_1"], "Deflects attacks (+1 Block).", "Pain Bubble", ["death_mark"], "Plants delayed Pain Bomb!", "Tsuppari Pad Cannon", ["bypass_armor"], "Light-speed air volley.", "Self-Pain Purge", ["heal_20"], "Pushes exhaustion out (+20% HP).", "Ursus Shock", ["bypass_block", "stun_1"], "Giant compressed Paw bomb!", ["+1 Starting Block & Pain Bomb."], None, None),
    "jiki_jiki": ("Punk Gibson", ["armor_20"], "Magnetic scrap slam.", "Repel Disarm", ["weaken_25"], "Pulls metal weapons (-25% ATK).", "Punk Vise", ["stun_1", "bypass_armor"], "Crushes between scrap jaws.", "Assign: North/South", ["gravity_2"], "Pins target down!", "Damned Punk — Railgun", ["bypass_armor", "bypass_block"], "Electromagnetic railgun!", ["+25% DMG vs Steel Swords."], None, None),
    "mochi_mochi": ("Grilled Mochi", ["lad_scorch_1"], "Ignited mochi rocket.", "Future Shape Morph", ["evade_30"], "+30% Morph Dodge.", "Peerless Donuts", ["bypass_armor"], "Multi-fist Haki barrage.", "Chestnut Mochi", ["stun_1"], "Sticky immobilize.", "Buzz Cut Mochi", ["bypass_block", "lad_bleed_2"], "Spiked mochi wheel crush!", ["+20% Dodge (+40% w/ Obs T3)."], None, None),
    "pika_pika": ("Light Kick", ["evade_25"], "c-speed kick.", "Yata no Kagami", ["evade_30", "blind_1"], "Light reflection (+30% Dodge & Blind).", "Ama no Murakumo", ["lad_bleed_1", "bypass_armor"], "Light-saber slash.", "Yasakani Jewel", ["bypass_block"], "Laser volley past Blocks.", "Sacred Light Barrage", ["bypass_block", "bypass_armor", "blind_1"], "Overwhelming light devastation!", ["+40% SPD & 10⚡ Logia Reform."], None, None),
    "zushi_zushi": ("Horizontal Gravity", ["gravity_2"], "Pins Dodge to 0%!", "Gravity Repel", ["block_1"], "Repels incoming blows.", "Raging Tiger", ["bypass_block", "bypass_armor"], "Sideways gravity blast!", "Crushing Pit", ["stun_1", "gravity_2"], "Slams target underground.", "Orbital Meteor Drop", ["bypass_block", "bypass_armor"], "Drags asteroid from space!", ["Forces Enemy Dodge to 0%."], None, None),
    "fuwa_fuwa": ("Lion: Cut", ["lad_bleed_1"], "Flying sword-leg slash.", "Sky Levitation", ["evade_30"], "+30% Aerial Dodge.", "Shishi Odoshi", ["bypass_armor"], "Drops earth-lion spikes.", "Fleet Levitate", ["gravity_2"], "Controls arena mass.", "Floating Island Crash", ["bypass_block", "stun_1"], "Smashes a sky-island down!", ["+25% Dodge."], None, None),
    "inu_okuchi": ("Glacier Fang", ["lad_hypo_1"], "Freezing wolf bite +1 Hypo.", "Mirror Mountain", ["armor_25", "block_1"], "Ice mirror armor (+1 Block).", "Namuji Glacier", ["lad_hypo_2"], "Freezing breath (+2 Hypo).", "White Serpent Rush", ["evade_25", "lad_hypo_1"], "Speed lunge.", "Makami Guardian Wrath", ["freeze_if_2", "bypass_armor"], "Ancient Wano deity frost!", ["+20% Armor & Hypothermia."], None, None),
    "hito_hito_daibutsu": ("Golden Palm", ["armor_20"], "Radiant shockwave (+20% Armor).", "Enlightened Guard", ["block_2"], "+2 Real Blocks.", "Buddha Impact", ["bypass_block"], "Shockwave through Blocks.", "Titan Slam", ["stun_1", "bypass_armor"], "Crushes Armor.", "Heavenly Buddha Judgment", ["bypass_block", "bypass_armor", "blind_1"], "Blinding golden shockwaves!", ["+30% DEF & 25% Golden Armor."], None, None),
}

for _fk, _vals in _EXTRA_DEFS.items():
    n1, t1, d1, n2, t2, d2, n3, t3, d3, n4, t4, d4, n5, t5, d5, pas, hj, sm = _vals
    FRUIT_ABILITIES[_fk] = _std(n1, t1, d1, n2, t2, d2, n3, t3, d3, n4, t4, d4, n5, t5, d5, pas, hijack=hj, summon=sm)

def format_fruit_ledger(fruit_id: str, current_tier: int = 1) -> str:
    f = DEVIL_FRUITS[fruit_id]
    ab = FRUIT_ABILITIES[fruit_id]
    nums = ["①", "②", "③", "④", "⑤"]
    move_lines = []
    for idx, mv in enumerate(ab["moves"]):
        lock = "" if current_tier >= mv["tier_req"] else f" 🔒T{mv['tier_req']}"
        cd_s = f"{mv['cd']}t CD" if mv["cd"] > 0 else "0 CD"
        ch_s = " • ⏳Channel" if mv["channel"] else ""
        move_lines.append(f"{'╰' if idx==4 else '├'} {nums[idx]} <b>{mv['name']}</b> — <code>{mv['stamina']}⚡</code> | {cd_s}{ch_s}{lock}\n   <i>{mv['desc']}</i>")

    pas_lines = "\n".join(f"{'╰' if i==len(ab['passives'])-1 else '├'} {p}" for i, p in enumerate(ab["passives"])) or f"╰ {f['passive']}"
    combo_blk = f"\n\n╭─ <b>Signature Combo</b>\n╰ <i>{ab['combo']}</i>" if ab.get("combo") else ""

    return (
        f"🍇 <b>{f['name'].upper()}</b> • <i>{f['type']}</i> ({f['grade']})\n"
        f"───────────────\n"
        f"▸ Destruction: <code>{f['destruction_lv']}/10</code>  |  Pool: <code>200⚡ (+15/r)</code>\n"
        f"<blockquote><i>{f['desc']}</i></blockquote>\n\n"
        f"╭─ <b>Passives</b>\n{pas_lines}\n\n"
        f"╭─ <b>5-Move Arsenal</b>\n" + "\n".join(move_lines) +
        f"{combo_blk}\n\n"
        f"<blockquote expandable><b>Counters &amp; Limits:</b> {ab['restrict']}</blockquote>"
    )