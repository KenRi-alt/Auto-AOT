import random

REGIONS = {
    "east_blue": {
        "name": "🌊 East Blue", "min_lv": 1, "max_lv": 25,
        "banner_key": "region_east_blue", "gate_boss": "gate_smoker",
        "next_region": "paradise", "next_req_lv": 25,
        "sectors": ["foosha_reef", "shells_pier", "baratie_waters", "arlong_cove", "loguetown_bay"],
    },
    "paradise": {
        "name": "🧭 Grand Line: Paradise", "min_lv": 26, "max_lv": 59,
        "banner_key": "region_paradise", "gate_boss": "gate_sentomaru",
        "next_region": "new_world", "next_req_lv": 59,
        "sectors": ["whiskey_rocks", "alabasta_coast", "skypiea_sea", "water7_canal", "sabaody_mangrove"],
    },
    "new_world": {
        "name": "🔥 The New World", "min_lv": 60, "max_lv": 999,
        "banner_key": "region_new_world", "gate_boss": "gate_admiral_patrol",
        "next_region": None, "next_req_lv": 110,
        "sectors": ["vast_ocean", "dressrosa_straits", "totto_waters", "wano_waterfall", "egghead_perimeter"],
    },
}

MONSTERS = {
    # === REGION 1: EAST BLUE (9) ===
    "mob_sea_monkey": {
        "name": "Wild Sea Monkey", "region": "east_blue", "asset_key": "mob_sea_monkey",
        "tier": "Common Beast", "lv_min": 1, "lv_max": 5, "weight": 55,
        "hp_base": 95, "atk_base": 14, "def_base": 6, "spd_base": 14, "posture": 40,
        "exp": 18, "berries": (12, 26), "bounty_gain": 0,
        "flavor": "Waves crash softly around the reef... something agile leaps from the rocks!",
        "heavy_move": "Feral Leap Bite", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("sea_meat", "🍖 Sea-King Meat", 0.18), ("sea_biscuit", "🍪 Sea Biscuit", 0.10)],
    },
    "mob_alvida_pirate": {
        "name": "Alvida Iron-Club Pirate", "region": "east_blue", "asset_key": "mob_alvida_pirate",
        "tier": "Common", "lv_min": 3, "lv_max": 8, "weight": 50,
        "hp_base": 145, "atk_base": 19, "def_base": 10, "spd_base": 12, "posture": 55,
        "exp": 28, "berries": (18, 36), "bounty_gain": 80,
        "flavor": "A rowdy deckhand swings an iron club across the merchant pier.",
        "heavy_move": "Crushing Club Slam", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("whetstone", "🪨 Whetstone", 0.08), ("sea_meat", "🍖 Sea-King Meat", 0.15)],
    },
    "mob_morgan_guard": {
        "name": "Morgan's Marine Guard", "region": "east_blue", "asset_key": "mob_morgan_guard",
        "tier": "Common", "lv_min": 6, "lv_max": 11, "weight": 45,
        "hp_base": 190, "atk_base": 23, "def_base": 14, "spd_base": 14, "posture": 65,
        "exp": 40, "berries": (24, 48), "bounty_gain": 180,
        "flavor": "Corrupt Shells Town patrols march forward with bayonets drawn.",
        "heavy_move": "Bayonet Volley", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("ship_snare", "🪢 Shipwright Snare", 0.08), ("sea_meat", "🍖 Sea-King Meat", 0.15)],
    },
    "mob_buggy_juggler": {
        "name": "Buggy Acrobatic Juggler", "region": "east_blue", "asset_key": "mob_buggy_juggler",
        "tier": "Uncommon", "lv_min": 9, "lv_max": 14, "weight": 28,
        "hp_base": 240, "atk_base": 29, "def_base": 14, "spd_base": 20, "posture": 70,
        "exp": 56, "berries": (34, 62), "bounty_gain": 350,
        "flavor": "Carnival laughter echoes down the alley as knives spin through the air!",
        "heavy_move": "Muggy Ball Toss", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("super_cola", "🥤 Super Cola", 0.12), ("whetstone", "🪨 Whetstone", 0.10)],
    },
    "mob_kuro_assassin": {
        "name": "Black Cat Assassin", "region": "east_blue", "asset_key": "mob_kuro_assassin",
        "tier": "Uncommon", "lv_min": 12, "lv_max": 17, "weight": 25,
        "hp_base": 275, "atk_base": 36, "def_base": 16, "spd_base": 28, "posture": 75,
        "exp": 74, "berries": (42, 72), "bounty_gain": 600,
        "flavor": "Footsteps vanish in the fog—cat-claws glint from the dark!",
        "heavy_move": "Silent Shakushi Slash", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("wapometal", "🛡️ Wapometal Ingot", 0.03), ("spiced_meat", "🍖 Spiced Sea-Meat", 0.06)],
    },
    "mob_krieg_shielder": {
        "name": "Krieg Iron Shielder", "region": "east_blue", "asset_key": "mob_krieg_shielder",
        "tier": "Elite", "lv_min": 15, "lv_max": 20, "weight": 14,
        "hp_base": 400, "atk_base": 38, "def_base": 34, "spd_base": 14, "posture": 115,
        "exp": 95, "berries": (52, 85), "bounty_gain": 900,
        "flavor": "Heavy Wootz-steel plates slam down onto the Baratie deck!",
        "heavy_move": "MH5 Spike Charge", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("whetstone", "🪨 Whetstone", 0.18), ("wapometal", "🛡️ Wapometal Ingot", 0.04)],
    },
    "mob_arlong_officer": {
        "name": "Arlong Saw-Shark Officer", "region": "east_blue", "asset_key": "mob_arlong_officer",
        "tier": "Elite", "lv_min": 18, "lv_max": 23, "weight": 12,
        "hp_base": 470, "atk_base": 48, "def_base": 26, "spd_base": 24, "posture": 120,
        "exp": 118, "berries": (60, 98), "bounty_gain": 1500,
        "flavor": "The sea turns crimson as a Fish-Man Officer charges out of the surf!",
        "heavy_move": "Shark On Darts", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("trawler_net", "🕸️ Iron Trawler Net", 0.06), ("tamahagane", "🔥 Wano Tamahagane", 0.03)],
    },
    "mob_sea_king_pup": {
        "name": "Rogue Sea King Pup", "region": "east_blue", "asset_key": "mob_sea_king_pup",
        "tier": "Rare Beast", "lv_min": 21, "lv_max": 25, "weight": 6,
        "hp_base": 580, "atk_base": 54, "def_base": 28, "spd_base": 24, "posture": 135,
        "exp": 145, "berries": (75, 115), "bounty_gain": 0,
        "flavor": "A colossal shadow rises beneath your hull—jaws snapping open!",
        "heavy_move": "Tidal Tail Crush", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("seastone_ore", "💠 Kairoseki Ore", 0.04), ("tone_lure", "🐚 Skypiea Tone Lure", 0.05)],
    },
    "gate_smoker": {
        "name": "Captain Smoker — White Chase", "region": "east_blue", "asset_key": "gate_smoker",
        "tier": "Gatekeeper Boss", "lv_min": 25, "lv_max": 25, "weight": 0,
        "hp_base": 1550, "atk_base": 70, "def_base": 36, "spd_base": 32, "posture": 180,
        "exp": 1200, "berries": (850, 1400), "bounty_gain": 12000,
        "flavor": "Thick white smoke blankets Loguetown Square. A Seastone Jitte hums in the mist!",
        "heavy_move": "White Blow — Seastone Thrust", "is_logia": True, "phases": 2, "is_gate": True, "is_yonko": False,
        "drops": [("seastone_jitte", "🔱 Seastone Jitte", 0.18), ("seastone_ore", "💠 Kairoseki Ore", 0.45)],
    },

    # === REGION 2: PARADISE (9) ===
    "mob_whiskey_hunter": {
        "name": "Whiskey Peak Bounty Hunter", "region": "paradise", "asset_key": "mob_whiskey_hunter",
        "tier": "Common", "lv_min": 26, "lv_max": 31, "weight": 50,
        "hp_base": 700, "atk_base": 65, "def_base": 32, "spd_base": 30, "posture": 140,
        "exp": 165, "berries": (105, 165), "bounty_gain": 1800,
        "flavor": "Their friendly banquet smile vanishes as blades slip out from behind cacti.",
        "heavy_move": "Ambush Crossfire", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("whetstone", "🪨 Whetstone", 0.22), ("spiced_meat", "🍖 Spiced Sea-Meat", 0.09)],
    },
    "mob_lapahn": {
        "name": "Drum Island Lapahn", "region": "paradise", "asset_key": "mob_lapahn",
        "tier": "Uncommon", "lv_min": 30, "lv_max": 35, "weight": 30,
        "hp_base": 850, "atk_base": 76, "def_base": 38, "spd_base": 34, "posture": 160,
        "exp": 215, "berries": (130, 200), "bounty_gain": 0,
        "flavor": "Snow trembles down the mountain peak as a pack alpha charges straight at you!",
        "heavy_move": "Avalanche Dropkick", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("sea_meat", "🍖 Sea-King Meat", 0.30), ("trawler_net", "🕸️ Iron Trawler Net", 0.08)],
    },
    "mob_sandora_lizard": {
        "name": "Sandora Giant Lizard", "region": "paradise", "asset_key": "mob_sandora_lizard",
        "tier": "Uncommon", "lv_min": 34, "lv_max": 39, "weight": 26,
        "hp_base": 990, "atk_base": 86, "def_base": 44, "spd_base": 36, "posture": 175,
        "exp": 265, "berries": (160, 240), "bounty_gain": 0,
        "flavor": "The Alabasta dunes erupt—giant scales shimmer through blinding heat.",
        "heavy_move": "Dune Crusher Jaw", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("tamahagane", "🔥 Wano Tamahagane", 0.06), ("whetstone", "🪨 Whetstone", 0.25)],
    },
    "mob_baroque_agent": {
        "name": "Baroque Works Officer", "region": "paradise", "asset_key": "mob_baroque_agent",
        "tier": "Elite", "lv_min": 38, "lv_max": 43, "weight": 15,
        "hp_base": 1180, "atk_base": 100, "def_base": 50, "spd_base": 42, "posture": 200,
        "exp": 325, "berries": (195, 290), "bounty_gain": 3500,
        "flavor": "A numbered Frontier Assassin steps forward, concealing lethal tricks.",
        "heavy_move": "Crimson Spiral Slash", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("wapometal", "🛡️ Wapometal Ingot", 0.08), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_sky_guard": {
        "name": "Skypiea Holy Dial Guard", "region": "paradise", "asset_key": "mob_sky_guard",
        "tier": "Elite", "lv_min": 42, "lv_max": 47, "weight": 14,
        "hp_base": 1380, "atk_base": 114, "def_base": 55, "spd_base": 48, "posture": 210,
        "exp": 385, "berries": (225, 330), "bounty_gain": 4500,
        "flavor": "Winged warriors glide above Upper Yard with Impact Dials strapped to their palms!",
        "heavy_move": "Impact Dial Burst", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("impact_dial", "🐚 Impact Dial", 0.14), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_cp9_assassin": {
        "name": "CP9 Rokushiki Agent", "region": "paradise", "asset_key": "mob_cp9_assassin",
        "tier": "Rare", "lv_min": 46, "lv_max": 51, "weight": 8,
        "hp_base": 1640, "atk_base": 135, "def_base": 66, "spd_base": 58, "posture": 240,
        "exp": 450, "berries": (260, 380), "bounty_gain": 7500,
        "flavor": "A masked figure vanishes with Soru—Tempest Kick shockwaves slice stone!",
        "heavy_move": "Rokuogan Shockwave", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("seastone_ore", "💠 Kairoseki Ore", 0.08), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_general_zombie": {
        "name": "Thriller Bark General Zombie", "region": "paradise", "asset_key": "mob_general_zombie",
        "tier": "Rare", "lv_min": 50, "lv_max": 55, "weight": 8,
        "hp_base": 1950, "atk_base": 146, "def_base": 78, "spd_base": 46, "posture": 270,
        "exp": 510, "berries": (290, 420), "bounty_gain": 6000,
        "flavor": "Ancient samurai armor clanks through the cursed mist of Florian Triangle.",
        "heavy_move": "Cursed Shadow Cleave", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("tone_lure", "🐚 Skypiea Tone Lure", 0.09), ("whetstone", "🪨 Whetstone", 0.30)],
    },
    "mob_pacifista": {
        "name": "Pacifista PX-4 Cyborg", "region": "paradise", "asset_key": "mob_pacifista",
        "tier": "Danger Elite", "lv_min": 54, "lv_max": 58, "weight": 5,
        "hp_base": 2400, "atk_base": 168, "def_base": 95, "spd_base": 52, "posture": 310,
        "exp": 580, "berries": (340, 480), "bounty_gain": 12000,
        "flavor": "TARGET LOCKED. A yellow laser charges inside its iron palm!",
        "heavy_move": "Pika-Laser Beam", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("wapometal", "🛡️ Wapometal Ingot", 0.14), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "gate_sentomaru": {
        "name": "Sentomaru — World's Tightest Guard", "region": "paradise", "asset_key": "gate_sentomaru",
        "tier": "Gatekeeper Boss", "lv_min": 59, "lv_max": 59, "weight": 0,
        "hp_base": 4600, "atk_base": 198, "def_base": 120, "spd_base": 60, "posture": 420,
        "exp": 4500, "berries": (3200, 5200), "bounty_gain": 45000,
        "flavor": "A colossal battle-axe blocks Sabaody Pier. 'My guard is absolute!'",
        "heavy_move": "Ashigara Dokkoi", "is_logia": False, "phases": 2, "is_gate": True, "is_yonko": False,
        "drops": [("awakening_core", "💎 Awakening Core", 0.12), ("fruit_shard_roll", "✨ 5% Mythical Shard", 0.05)],
    },

    # === REGION 3: NEW WORLD (9) ===
    "mob_abyssal_seaking": {
        "name": "Abyssal Sea King", "region": "new_world", "asset_key": "mob_abyssal_seaking",
        "tier": "Danger Beast", "lv_min": 60, "lv_max": 66, "weight": 45,
        "hp_base": 3000, "atk_base": 212, "def_base": 105, "spd_base": 62, "posture": 350,
        "exp": 720, "berries": (460, 680), "bounty_gain": 0,
        "flavor": "Ten thousand meters beneath the Red Line, glowing eyes pierce the abyss!",
        "heavy_move": "Abyssal Maelstrom", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("seastone_bolas", "⛓️ Kairoseki Bolas", 0.06), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_frost_centaur": {
        "name": "Punk Hazard Frost Centaur", "region": "new_world", "asset_key": "mob_frost_centaur",
        "tier": "Uncommon", "lv_min": 66, "lv_max": 72, "weight": 32,
        "hp_base": 3350, "atk_base": 238, "def_base": 115, "spd_base": 68, "posture": 360,
        "exp": 860, "berries": (540, 790), "bounty_gain": 12000,
        "flavor": "Blizzard winds howl across frozen steel labs as armed centaurs gallop in!",
        "heavy_move": "Cryo Halberd Charge", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("sea_meat", "🍖 Sea-King Meat", 0.35), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_fighting_fish": {
        "name": "Dressrosa Fighting Fish", "region": "new_world", "asset_key": "mob_fighting_fish",
        "tier": "Elite", "lv_min": 72, "lv_max": 78, "weight": 22,
        "hp_base": 3900, "atk_base": 268, "def_base": 125, "spd_base": 74, "posture": 390,
        "exp": 1050, "berries": (640, 920), "bounty_gain": 0,
        "flavor": "Iron horns slice Green Bit waters—a colossal Bull-Fish rams your ship!",
        "heavy_move": "Colosseum Horn Ram", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("tamahagane", "🔥 Wano Tamahagane", 0.12), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_chess_soldier": {
        "name": "Totto Land Chess Knight", "region": "new_world", "asset_key": "mob_chess_soldier",
        "tier": "Elite", "lv_min": 78, "lv_max": 84, "weight": 18,
        "hp_base": 4500, "atk_base": 298, "def_base": 145, "spd_base": 76, "posture": 420,
        "exp": 1250, "berries": (760, 1080), "bounty_gain": 20000,
        "flavor": "Animated biscuit-steel Homies march across Whole Cake shores!",
        "heavy_move": "Soul-Infused Halberd", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("seastone_ore", "💠 Kairoseki Ore", 0.12), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_beast_gifter": {
        "name": "Beast Pirates Headliner", "region": "new_world", "asset_key": "mob_beast_gifter",
        "tier": "Rare", "lv_min": 84, "lv_max": 90, "weight": 12,
        "hp_base": 5200, "atk_base": 335, "def_base": 160, "spd_base": 82, "posture": 460,
        "exp": 1480, "berries": (890, 1250), "bounty_gain": 32000,
        "flavor": "SMILE-mutated horns and Busoshoku gauntlets block the Onigashima gate!",
        "heavy_move": "Beast Fang Smash", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("awakening_core", "💎 Awakening Core", 0.008), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_wano_number": {
        "name": "Onigashima Ancient Number", "region": "new_world", "asset_key": "mob_wano_number",
        "tier": "Danger Elite", "lv_min": 90, "lv_max": 96, "weight": 8,
        "hp_base": 6300, "atk_base": 375, "def_base": 185, "spd_base": 70, "posture": 540,
        "exp": 1750, "berries": (1020, 1450), "bounty_gain": 45000,
        "flavor": "The mountain shakes—an ancient 60-meter giant swings a spiked kanabo!",
        "heavy_move": "Titan Kanabo Swing", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("awakening_core", "💎 Awakening Core", 0.012), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_cp0_agent": {
        "name": "CP0 Masked Enforcer", "region": "new_world", "asset_key": "mob_cp0_agent",
        "tier": "Master", "lv_min": 96, "lv_max": 102, "weight": 6,
        "hp_base": 7000, "atk_base": 420, "def_base": 195, "spd_base": 105, "posture": 560,
        "exp": 2050, "berries": (1180, 1620), "bounty_gain": 65000,
        "flavor": "White robes drift silently—the World Government's deadliest shadow strikes!",
        "heavy_move": "Max Shigan — Piercing Point", "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("awakening_core", "💎 Awakening Core", 0.02), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "mob_seraphim": {
        "name": "Egghead Seraphim Unit", "region": "new_world", "asset_key": "mob_seraphim",
        "tier": "Mythic Mini-Boss", "lv_min": 102, "lv_max": 115, "weight": 4,
        "hp_base": 8300, "atk_base": 465, "def_base": 240, "spd_base": 110, "posture": 640,
        "exp": 2400, "berries": (1350, 1850), "bounty_gain": 90000,
        "flavor": "Black wings ignite with Lunarian fire—green blood surges through steel!",
        "heavy_move": "Lunarian Flame Laser", "is_logia": False, "phases": 2, "is_gate": False, "is_yonko": False,
        "drops": [("awakening_core", "💎 Awakening Core", 0.03), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)],
    },
    "gate_admiral_patrol": {
        "name": "Navy Admiral Strike Force", "region": "new_world", "asset_key": "gate_admiral_patrol",
        "tier": "Endgame Gate Boss", "lv_min": 110, "lv_max": 120, "weight": 0,
        "hp_base": 15000, "atk_base": 545, "def_base": 280, "spd_base": 120, "posture": 850,
        "exp": 8500, "berries": (6500, 11000), "bounty_gain": 250000,
        "flavor": "Absolute Justice descends—golden light and magma tear the sky apart!",
        "heavy_move": "Meteor Volcano Barrage", "is_logia": True, "phases": 2, "is_gate": True, "is_yonko": False,
        "drops": [("awakening_core", "💎 Awakening Core", 0.20), ("fruit_shard_roll", "✨ 10% Mythical Shard", 0.10)],
    },

    # === 5 LIVING EMPERORS OF THE SEA ===
    "yonko_kaido": {
        "name": "Kaido of the Beasts", "region": "new_world", "asset_key": "yonko_kaido",
        "tier": "👑 EMPEROR OF THE SEA", "lv_min": 115, "lv_max": 125, "weight": 0,
        "hp_base": 24000, "atk_base": 660, "def_base": 350, "spd_base": 125, "posture": 1100,
        "exp": 28000, "berries": (25000, 45000), "bounty_gain": 1500000,
        "flavor": "Worororo! Azure lightning coils above Onigashima's skull dome!",
        "heavy_move": "Destroyer of Death: Thunder Bagua", "is_logia": False, "phases": 2, "is_gate": False, "is_yonko": True,
        "drops": [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)],
    },
    "yonko_shanks": {
        "name": "Red-Haired Shanks", "region": "new_world", "asset_key": "yonko_shanks",
        "tier": "👑 EMPEROR OF THE SEA", "lv_min": 115, "lv_max": 125, "weight": 0,
        "hp_base": 21000, "atk_base": 740, "def_base": 290, "spd_base": 155, "posture": 980,
        "exp": 28000, "berries": (25000, 45000), "bounty_gain": 1500000,
        "flavor": "Black Conqueror's lightning cracks the Red Force deck!",
        "heavy_move": "Divine Departure (Kamusari)", "is_logia": False, "phases": 2, "is_gate": False, "is_yonko": True,
        "drops": [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)],
    },
    "yonko_bigmom": {
        "name": "Charlotte Linlin (Big Mom)", "region": "new_world", "asset_key": "yonko_bigmom",
        "tier": "👑 EMPEROR OF THE SEA", "lv_min": 115, "lv_max": 125, "weight": 0,
        "hp_base": 26000, "atk_base": 640, "def_base": 340, "spd_base": 110, "posture": 1050,
        "exp": 28000, "berries": (25000, 45000), "bounty_gain": 1500000,
        "flavor": "Ma-ma-ma-ma! Prometheus & Zeus blaze across Totto Land!",
        "heavy_move": "Ikoku Sovereignty", "is_logia": False, "phases": 2, "is_gate": False, "is_yonko": True,
        "drops": [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)],
    },
    "yonko_blackbeard": {
        "name": "Marshall D. Teach (Blackbeard)", "region": "new_world", "asset_key": "yonko_blackbeard",
        "tier": "👑 EMPEROR OF THE SEA", "lv_min": 115, "lv_max": 125, "weight": 0,
        "hp_base": 23000, "atk_base": 700, "def_base": 280, "spd_base": 115, "posture": 1000,
        "exp": 28000, "berries": (25000, 45000), "bounty_gain": 1500000,
        "flavor": "Zehahahaha! Darkness swallows the deck as Tremor orbs crack the air!",
        "heavy_move": "Black Vortex + Quake Crush", "is_logia": False, "phases": 2, "is_gate": False, "is_yonko": True,
        "drops": [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)],
    },
    "yonko_fifth": {
        "name": "Fifth Emperor of Liberation", "region": "new_world", "asset_key": "yonko_fifth",
        "tier": "👑 EMPEROR OF THE SEA", "lv_min": 115, "lv_max": 125, "weight": 0,
        "hp_base": 22500, "atk_base": 710, "def_base": 300, "spd_base": 145, "posture": 1020,
        "exp": 28000, "berries": (25000, 45000), "bounty_gain": 1500000,
        "flavor": "Drums of Liberation thunder across the horizon—white clouds swirl!",
        "heavy_move": "Dawn Bajrang Stamp", "is_logia": False, "phases": 2, "is_gate": False, "is_yonko": True,
        "drops": [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)],
    },
}

def register_custom_mob(row: dict):
    """Loads a DB-stored custom mob (with any long display name) cleanly into MONSTERS."""
    mid = row["mob_id"]
    MONSTERS[mid] = {
        "name": row["name"], "region": row["region"], "asset_key": mid,
        "tier": row["tier"], "lv_min": row["lv_min"], "lv_max": row["lv_max"],
        "weight": row.get("weight", 25),
        "hp_base": row["hp_base"], "atk_base": row["atk_base"], "def_base": row["def_base"],
        "spd_base": row.get("spd_base", 20), "posture": max(40, row["hp_base"] // 4),
        "exp": row["exp"], "berries": (row["b_min"], row["b_max"]), "bounty_gain": row["exp"] * 4,
        "flavor": row.get("flavor") or f"{row['name']} emerges across the waves!",
        "heavy_move": row.get("heavy_move") or "Crushing Strike",
        "is_logia": False, "phases": 1, "is_gate": False, "is_yonko": False,
        "drops": [("whetstone", "🪨 Whetstone", 0.15), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005 if row["region"] != "east_blue" else 0.0)],
    }

def roll_region_monster(region_id: str, player_lv: int, route: str = "calm") -> tuple[str, int]:
    if region_id == "new_world" and player_lv >= 95 and route == "storm" and random.random() < 0.04:
        y_id = random.choice(["yonko_kaido", "yonko_shanks", "yonko_bigmom", "yonko_blackbeard", "yonko_fifth"])
        return y_id, max(115, player_lv)

    candidates = [
        (mid, m) for mid, m in MONSTERS.items()
        if m["region"] == region_id and not m["is_gate"] and not m["is_yonko"] and m.get("weight", 1) > 0
    ]
    fitting = [
        (mid, m) for mid, m in candidates
        if m["lv_min"] - 4 <= player_lv <= m["lv_max"] + 8
    ]
    pool = fitting if fitting else candidates
    weights = [
        max(1, int(m.get("weight", 20) * (1.5 if route == "storm" and m["lv_min"] >= player_lv else 1.0)))
        for _, m in pool
    ]
    mid, m = random.choices(pool, weights=weights, k=1)[0]
    offset = random.randint(0, 3) if route == "storm" else random.randint(-2, 2)
    max_cap = max(m["lv_max"], player_lv + 3) if region_id == "new_world" and player_lv > 105 else m["lv_max"]
    spawn_lv = max(m["lv_min"], min(max_cap, player_lv + offset))
    return mid, spawn_lv

def build_monster_instance(monster_id: str, level: int) -> dict:
    m = MONSTERS[monster_id]
    scale = 1.0 + max(0, level - m["lv_min"]) * 0.09
    max_hp = int(m["hp_base"] * scale)
    return {
        "id": monster_id, "name": m["name"], "tier": m["tier"], "level": level, "asset_key": m["asset_key"],
        "hp": max_hp, "max_hp": max_hp, "atk": int(m["atk_base"] * scale), "def": int(m["def_base"] * scale),
        "spd": int(m["spd_base"] * (1.0 + max(0, level - m["lv_min"]) * 0.03)),
        "posture": m["posture"], "posture_max": m["posture"], "stagger_turns": 0,
        "is_logia": m["is_logia"], "phases_left": m["phases"] - 1, "is_gate": m["is_gate"], "is_yonko": m["is_yonko"],
        "heavy_move": m["heavy_move"], "flavor": m["flavor"], "exp": int(m["exp"] * scale),
        "berries_range": m["berries"], "bounty_gain": m["bounty_gain"], "drops": m["drops"],
        "burn_turns": 0, "bleed_turns": 0, "poison_stacks": 0, "weaken_turns": 0, "stun_turns": 0,
        "intent": "normal",
    }