import random

REGIONS = {
    "east_blue": {
        "name": "🌊 East Blue", "min_lv": 1, "max_lv": 25,
        "banner_key": "region_east_blue", "gate_boss": "gate_smoker",
        "next_region": "paradise", "next_req_lv": 25,
        "sectors": ["foosha_reef", "shells_pier", "orange_ruins", "syrup_cliff", "baratie_waters", "arlong_cove", "loguetown_bay"],
    },
    "paradise": {
        "name": "🧭 Paradise: Alabasta & Sky", "min_lv": 26, "max_lv": 44,
        "banner_key": "region_paradise", "gate_boss": "gate_enel",
        "next_region": "paradise_2", "next_req_lv": 44,
        "sectors": ["reverse_twin", "whiskey_rocks", "drum_peaks", "alabasta_coast", "skypiea_sea"],
        "secret_sectors": ["little_garden", "jaya_mock"],
    },
    "paradise_2": {
        "name": "⚓ Paradise: Water 7 & Sabaody", "min_lv": 45, "max_lv": 59,
        "banner_key": "region_paradise", "gate_boss": "gate_sentomaru",
        "next_region": "new_world", "next_req_lv": 59,
        "sectors": ["long_ring", "water7_canal", "enies_tower", "thriller_mist", "sabaody_mangrove"],
    },
    "new_world": {
        "name": "🔱 New World: Yonko Seas", "min_lv": 60, "max_lv": 95,
        "banner_key": "region_new_world", "gate_boss": "gate_doffy",
        "next_region": "new_world_2", "next_req_lv": 95,
        "sectors": ["fishman_depth", "punk_hazard", "dressrosa_straits", "totto_waters"],
        "secret_sectors": ["zou_eleph"],
    },
    "new_world_2": {
        "name": "🏯 New World: Wano & Egghead", "min_lv": 96, "max_lv": 130,
        "banner_key": "region_new_world", "gate_boss": "gate_admiral_patrol",
        "next_region": "final_sea", "next_req_lv": 130,
        "sectors": ["wano_waterfall", "onigashima_skull", "egghead_perimeter", "elbaf_shores"],
    },
    "final_sea": {
        "name": "🗝️ Final Sea: Laugh Tale", "min_lv": 131, "max_lv": 999,
        "banner_key": "region_new_world", "gate_boss": "gate_gorosei",
        "next_region": None, "next_req_lv": 160,
        "sectors": ["lodestar_end", "abyss_trench", "laugh_tale"],
    },
}

def _m(name, reg, key, tier, lmin, lmax, wt, hp, atk, df, spd, exp, bmin, bmax, bty, flv, hmv, drops, *, logia=False, phases=1, gate=False, yonko=False):
    return {
        "name": name, "region": reg, "asset_key": key, "tier": tier,
        "lv_min": lmin, "lv_max": lmax, "weight": wt,
        "hp_base": hp, "atk_base": atk, "def_base": df, "spd_base": spd, "posture": max(60, hp // 4),
        "exp": exp, "berries": (bmin, bmax), "bounty_gain": bty,
        "flavor": flv, "heavy_move": hmv, "is_logia": logia,
        "phases": phases, "is_gate": gate, "is_yonko": yonko, "drops": drops,
    }

MONSTERS = {
    # === EAST BLUE (14 Mobs — Broad Lv.1-25 pool so you never get stuck on 3 mobs!) ===
    "mob_sea_monkey": _m("Wild Sea Monkey", "east_blue", "mob_sea_monkey", "Common Beast", 1, 8, 45, 360, 22, 8, 16, 20, 12, 26, 0, "A screeching reef monkey leaps from the surf!", "Feral Leap Bite", [("sea_meat", "🍖 Sea-King Meat", 0.20), ("sea_biscuit", "🍪 Sea Biscuit", 0.12)]),
    "mob_higuma_bandit": _m("Higuma Mountain Bandit", "east_blue", "mob_alvida_pirate", "Common", 1, 9, 42, 410, 26, 10, 14, 24, 15, 30, 50, "A cocky mountain outlaw flashes a stolen sword!", "Smoke-Bomb Slash", [("sea_meat", "🍖 Sea-King Meat", 0.18), ("ship_snare", "🪢 Shipwright Snare", 0.08)]),
    "mob_alvida_pirate": _m("Alvida Iron-Club Pirate", "east_blue", "mob_alvida_pirate", "Common", 1, 10, 40, 480, 30, 12, 13, 30, 18, 36, 90, "A heavy spiked iron club slams onto the deck!", "Crushing Club Slam", [("whetstone", "🪨 Whetstone", 0.09), ("sea_meat", "🍖 Sea-King Meat", 0.15)]),
    "mob_morgan_guard": _m("Morgan's Marine Guard", "east_blue", "mob_morgan_guard", "Common", 2, 12, 38, 560, 34, 15, 16, 40, 24, 48, 180, "Corrupt Shells Town patrols march forward with bayonets!", "Bayonet Volley", [("ship_snare", "🪢 Shipwright Snare", 0.10), ("sea_meat", "🍖 Sea-King Meat", 0.15)]),
    "mob_cabaji_acrobat": _m("Cabaji Acrobatic Blade", "east_blue", "mob_buggy_juggler", "Uncommon", 4, 14, 30, 620, 40, 14, 24, 52, 30, 56, 280, "A unicycle pirate charges with flaming breath & steel!", "Spinning Top Slash", [("super_cola", "🥤 Super Cola", 0.12), ("whetstone", "🪨 Whetstone", 0.10)]),
    "mob_buggy_juggler": _m("Buggy Carnival Gunner", "east_blue", "mob_buggy_juggler", "Uncommon", 5, 15, 28, 690, 44, 16, 22, 60, 34, 62, 350, "Carnival laughter echoes as Muggy Balls fly!", "Muggy Ball Toss", [("super_cola", "🥤 Super Cola", 0.14), ("whetstone", "🪨 Whetstone", 0.10)]),
    "mob_mohji_richie": _m("Mohji & Lion Richie", "east_blue", "mob_sea_monkey", "Uncommon", 7, 17, 24, 820, 48, 18, 21, 72, 38, 68, 450, "A giant mane-toothed lion roars behind its tamer!", "Richie Claw Maul", [("spiced_meat", "🍖 Spiced Sea-Meat", 0.10), ("sea_meat", "🍖 Sea-King Meat", 0.22)]),
    "mob_kuro_assassin": _m("Black Cat Assassin", "east_blue", "mob_kuro_assassin", "Uncommon", 8, 18, 25, 780, 54, 18, 32, 82, 42, 74, 600, "Footsteps vanish—ten razor cat-claws glint in the fog!", "Silent Shakushi Slash", [("wapometal", "🛡️ Wapometal Ingot", 0.04), ("spiced_meat", "🍖 Spiced Sea-Meat", 0.08)]),
    "mob_gin_demon": _m("Gin — Man-Demon Tonfa", "east_blue", "mob_krieg_shielder", "Elite", 11, 21, 18, 1050, 62, 24, 28, 105, 50, 86, 850, "Steel ball-tipped tonfas spin at lethal speed across Baratie!", "Demon Tonfa Barrage", [("whetstone", "🪨 Whetstone", 0.18), ("wapometal", "🛡️ Wapometal Ingot", 0.05)]),
    "mob_krieg_shielder": _m("Krieg Iron Shielder", "east_blue", "mob_krieg_shielder", "Elite", 12, 22, 16, 1280, 56, 38, 15, 115, 52, 88, 950, "Heavy Wootz-steel plates slam down onto the hull!", "MH5 Spike Charge", [("whetstone", "🪨 Whetstone", 0.20), ("wapometal", "🛡️ Wapometal Ingot", 0.06)]),
    "mob_chew_sniper": _m("Chew — Water Bullet", "east_blue", "mob_arlong_officer", "Elite", 14, 24, 15, 1180, 68, 22, 26, 125, 58, 95, 1200, "A Kiss-Fishman draws ocean water and fires lethal bullets!", "Hyappatsu Mizudeppo", [("trawler_net", "🕸️ Iron Trawler Net", 0.08), ("tamahagane", "🔥 Wano Tamahagane", 0.04)]),
    "mob_arlong_officer": _m("Arlong Saw-Shark Officer", "east_blue", "mob_arlong_officer", "Elite", 15, 25, 14, 1450, 74, 28, 26, 145, 65, 108, 1600, "The sea turns crimson as a Fish-Man Officer charges out!", "Shark On Darts", [("trawler_net", "🕸️ Iron Trawler Net", 0.08), ("tamahagane", "🔥 Wano Tamahagane", 0.05)]),
    "mob_sea_king_pup": _m("Rogue Sea King Pup", "east_blue", "mob_sea_king_pup", "Rare Beast", 18, 25, 8, 1800, 82, 32, 26, 180, 80, 125, 0, "A colossal shadow rises beneath your hull—jaws snapping!", "Tidal Tail Crush", [("seastone_ore", "💠 Kairoseki Ore", 0.06), ("tone_lure", "🐚 Skypiea Tone Lure", 0.07)]),
    "gate_smoker": _m("Captain Smoker — White Chase", "east_blue", "gate_smoker", "Gatekeeper Boss", 25, 25, 0, 5200, 110, 42, 36, 1400, 900, 1500, 12000, "Thick white smoke blankets Loguetown Square!", "White Blow — Seastone Thrust", [("seastone_jitte", "🔱 Seastone Jitte", 0.20), ("seastone_ore", "💠 Kairoseki Ore", 0.50)], logia=True, phases=2, gate=True),

    # === PARADISE I: ALABASTA & SKY (Lv. 26-44) ===
    "mob_whiskey_hunter": _m("Whiskey Peak Bounty Hunter", "paradise", "mob_whiskey_hunter", "Common", 26, 33, 45, 2300, 98, 36, 32, 210, 110, 175, 2000, "Smiles vanish as hidden blades slip out behind cacti.", "Ambush Crossfire", [("whetstone", "🪨 Whetstone", 0.22), ("spiced_meat", "🍖 Spiced Sea-Meat", 0.10)]),
    "mob_lapahn": _m("Drum Island Lapahn", "paradise", "mob_lapahn", "Uncommon", 28, 36, 34, 2700, 115, 42, 36, 260, 135, 210, 0, "Snow trembles as a giant muscular pack alpha charges!", "Avalanche Dropkick", [("sea_meat", "🍖 Sea-King Meat", 0.30), ("trawler_net", "🕸️ Iron Trawler Net", 0.09)]),
    "mob_sandora_lizard": _m("Sandora Giant Lizard", "paradise", "mob_sandora_lizard", "Uncommon", 31, 40, 28, 3200, 128, 48, 38, 310, 165, 250, 0, "Alabasta dunes erupt—massive scales shimmer in heat!", "Dune Crusher Jaw", [("tamahagane", "🔥 Wano Tamahagane", 0.07), ("whetstone", "🪨 Whetstone", 0.25)]),
    "mob_baroque_agent": _m("Baroque Works Officer", "paradise", "mob_baroque_agent", "Elite", 34, 43, 18, 3800, 148, 55, 44, 375, 195, 295, 3800, "A numbered Frontier Assassin steps through sandstorms.", "Crimson Spiral Slash", [("wapometal", "🛡️ Wapometal Ingot", 0.09), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_sky_guard": _m("Skypiea Holy Dial Guard", "paradise", "mob_sky_guard", "Elite", 37, 44, 15, 4400, 165, 60, 50, 440, 225, 340, 4800, "Winged priests glide down with Impact Dials strapped!", "Impact Dial Burst", [("impact_dial", "🐚 Impact Dial", 0.16), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "gate_enel": _m("God Enel — 200M Volt Ark", "paradise", "mob_sky_guard", "Gatekeeper Boss", 44, 44, 0, 9500, 210, 68, 66, 3200, 2000, 3200, 30000, "Drums thunder across Upper Yard—lightning scorches the clouds!", "El Thor Judgment", [("tone_lure", "🐚 Skypiea Tone Lure", 0.80), ("fruit_shard_roll", "✨ 3% Mythical Shard", 0.03)], logia=True, phases=2, gate=True),

    # === PARADISE II: WATER 7 & SABAODY (Lv. 45-59) ===
    "mob_cp9_assassin": _m("CP9 Rokushiki Agent", "paradise_2", "mob_cp9_assassin", "Rare", 45, 53, 35, 5200, 195, 72, 62, 510, 270, 400, 8000, "A masked figure vanishes with Soru—Tempest Kicks slice stone!", "Rokuogan Shockwave", [("seastone_ore", "💠 Kairoseki Ore", 0.09), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_general_zombie": _m("Thriller Bark General Zombie", "paradise_2", "mob_general_zombie", "Rare", 48, 56, 30, 6100, 210, 84, 48, 580, 300, 440, 6500, "Ancient samurai armor clanks through Florian Triangle mist.", "Cursed Shadow Cleave", [("tone_lure", "🐚 Skypiea Tone Lure", 0.10), ("whetstone", "🪨 Whetstone", 0.30)]),
    "mob_pacifista": _m("Pacifista PX-4 Cyborg", "paradise_2", "mob_pacifista", "Danger Elite", 52, 58, 18, 7400, 240, 102, 54, 680, 350, 500, 14000, "TARGET LOCKED. A yellow laser charges inside its iron palm!", "Pika-Laser Beam", [("wapometal", "🛡️ Wapometal Ingot", 0.15), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "gate_sentomaru": _m("Sentomaru — World's Tightest Guard", "paradise_2", "gate_sentomaru", "Gatekeeper Boss", 59, 59, 0, 14500, 290, 130, 64, 5200, 3500, 5500, 50000, "A colossal battle-axe blocks Sabaody Pier!", "Ashigara Dokkoi", [("awakening_core", "💎 Awakening Core", 0.15), ("fruit_shard_roll", "✨ 5% Mythical Shard", 0.05)], phases=2, gate=True),

    # === NEW WORLD I: YONKO SEAS (Lv. 60-95) ===
    "mob_abyssal_seaking": _m("Abyssal Sea King", "new_world", "mob_abyssal_seaking", "Danger Beast", 60, 72, 42, 9500, 305, 115, 66, 820, 460, 680, 0, "Ten thousand meters below, glowing eyes pierce the abyss!", "Abyssal Maelstrom", [("seastone_bolas", "⛓️ Kairoseki Bolas", 0.08), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_frost_centaur": _m("Punk Hazard Frost Centaur", "new_world", "mob_frost_centaur", "Uncommon", 66, 78, 32, 11000, 340, 125, 72, 980, 540, 790, 12000, "Blizzard winds howl across frozen steel labs!", "Cryo Halberd Charge", [("sea_meat", "🍖 Sea-King Meat", 0.35), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_fighting_fish": _m("Dressrosa Fighting Fish", "new_world", "mob_fighting_fish", "Elite", 72, 84, 24, 13000, 385, 135, 78, 1180, 640, 920, 0, "Iron horns slice Green Bit waters—a colossal Bull-Fish rams!", "Colosseum Horn Ram", [("tamahagane", "🔥 Wano Tamahagane", 0.14), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_chess_soldier": _m("Totto Land Chess Knight", "new_world", "mob_chess_soldier", "Elite", 78, 92, 20, 15200, 430, 155, 80, 1420, 760, 1080, 22000, "Animated biscuit-steel Homies march across Whole Cake shores!", "Soul-Infused Halberd", [("seastone_ore", "💠 Kairoseki Ore", 0.14), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "gate_doffy": _m("Donquixote Doflamingo — Joker", "new_world", "mob_fighting_fish", "Gatekeeper Boss", 95, 95, 0, 32000, 560, 195, 105, 12000, 6000, 10000, 150000, "Fuffuffu! Razor threads tighten the Birdcage across Dressrosa!", "Sixteen Holy Bullets: God Thread", [("awakening_core", "💎 Awakening Core", 0.25), ("fruit_shard_roll", "✨ 8% Mythical Shard", 0.08)], phases=2, gate=True),

    # === NEW WORLD II: WANO & EGGHEAD (Lv. 96-130) ===
    "mob_beast_gifter": _m("Beast Pirates Headliner", "new_world_2", "mob_beast_gifter", "Rare", 96, 106, 35, 18500, 500, 180, 92, 1800, 920, 1300, 35000, "SMILE horns and Busoshoku gauntlets block Onigashima!", "Beast Fang Smash", [("awakening_core", "💎 Awakening Core", 0.012), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_wano_number": _m("Onigashima Ancient Number", "new_world_2", "mob_wano_number", "Danger Elite", 102, 114, 24, 22500, 560, 210, 82, 2150, 1080, 1520, 48000, "A 60-meter horned giant swings a spiked kanabo!", "Titan Kanabo Swing", [("awakening_core", "💎 Awakening Core", 0.016), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_cp0_agent": _m("CP0 Masked Enforcer", "new_world_2", "mob_cp0_agent", "Master", 108, 122, 16, 25000, 620, 220, 115, 2500, 1220, 1700, 68000, "White robes drift silently—the Govt's deadliest shadow strikes!", "Max Shigan — Piercing Point", [("awakening_core", "💎 Awakening Core", 0.025), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)]),
    "mob_seraphim": _m("Egghead Seraphim Unit", "new_world_2", "mob_seraphim", "Mythic Mini-Boss", 115, 129, 10, 30000, 690, 260, 120, 3000, 1450, 2000, 95000, "Black wings ignite with Lunarian fire!", "Lunarian Flame Laser", [("awakening_core", "💎 Awakening Core", 0.04), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005)], phases=2),
    "gate_admiral_patrol": _m("Navy Admiral Strike Force", "new_world_2", "gate_admiral_patrol", "Endgame Gate Boss", 130, 130, 0, 52000, 820, 300, 135, 22000, 12000, 18000, 350000, "Absolute Justice descends—golden light & magma tear the sky!", "Meteor Volcano Barrage", [("awakening_core", "💎 Awakening Core", 0.35), ("fruit_shard_roll", "✨ 12% Mythical Shard", 0.12)], logia=True, phases=2, gate=True),

    # === FINAL SEA: LAUGH TALE (Lv. 131+ Infinite Scaling!) ===
    "mob_abyss_warden": _m("Red Line Abyss Leviathan", "final_sea", "mob_abyssal_seaking", "Abyssal Beast", 131, 999, 40, 38000, 780, 270, 130, 3800, 1800, 2600, 120000, "An ancient leviathan guarding the final Road Poneglyph currents!", "Void Abyss Crush", [("awakening_core", "💎 Awakening Core", 0.05), ("fruit_shard_roll", "✨ 0.8% Mythical Shard", 0.008)]),
    "gate_gorosei": _m("Elder Star — Awakened Yokai", "final_sea", "mob_seraphim", "World Apex Boss", 160, 999, 0, 75000, 1050, 340, 150, 45000, 25000, 40000, 800000, "Dark Conqueror lightning and eldritch regeneration shake the Red Line!", "Void Century Obliteration", [("awakening_core", "💎 Awakening Core", 0.60), ("fruit_shard_roll", "✨ 20% Mythical Shard", 0.20)], phases=2, gate=True),

    # === 5 LIVING EMPERORS OF THE SEA ===
    "yonko_kaido": _m("Kaido of the Beasts", "new_world_2", "yonko_kaido", "👑 EMPEROR OF THE SEA", 120, 135, 0, 62000, 920, 360, 135, 35000, 25000, 45000, 1500000, "Worororo! Azure lightning coils above Onigashima!", "Destroyer of Death: Thunder Bagua", [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)], phases=2, yonko=True),
    "yonko_shanks": _m("Red-Haired Shanks", "new_world", "yonko_shanks", "👑 EMPEROR OF THE SEA", 115, 135, 0, 56000, 990, 310, 165, 35000, 25000, 45000, 1500000, "Black Conqueror's lightning cracks the Red Force deck!", "Divine Departure (Kamusari)", [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)], phases=2, yonko=True),
    "yonko_bigmom": _m("Charlotte Linlin (Big Mom)", "new_world", "yonko_bigmom", "👑 EMPEROR OF THE SEA", 115, 135, 0, 66000, 880, 350, 115, 35000, 25000, 45000, 1500000, "Ma-ma-ma-ma! Prometheus & Zeus blaze across Totto Land!", "Ikoku Sovereignty", [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)], phases=2, yonko=True),
    "yonko_blackbeard": _m("Marshall D. Teach (Blackbeard)", "new_world_2", "yonko_blackbeard", "👑 EMPEROR OF THE SEA", 120, 135, 0, 59000, 950, 290, 120, 35000, 25000, 45000, 1500000, "Zehahahaha! Darkness & Tremors tear the sky!", "Black Vortex + Quake Crush", [("awakening_core", "💎 Awakening Core", 0.50), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)], phases=2, yonko=True),
    "yonko_fifth": _m("Fifth Emperor of Liberation", "final_sea", "yonko_fifth", "👑 EMPEROR OF THE SEA", 130, 150, 0, 60000, 970, 320, 155, 42000, 30000, 50000, 1800000, "Drums of Liberation thunder across the horizon!", "Dawn Bajrang Stamp", [("awakening_core", "💎 Awakening Core", 0.60), ("fruit_shard_roll", "✨ 25% Mythical Shard", 0.25)], phases=2, yonko=True),
}

def register_custom_mob(row: dict):
    mid = row["mob_id"]
    MONSTERS[mid] = _m(
        row["name"], row["region"], mid, row["tier"],
        row["lv_min"], row["lv_max"], row.get("weight", 25),
        row["hp_base"], row["atk_base"], row["def_base"], row.get("spd_base", 20),
        row["exp"], row["b_min"], row["b_max"], row["exp"] * 4,
        row.get("flavor") or f"{row['name']} emerges across the waves!",
        row.get("heavy_move") or "Crushing Strike",
        [("whetstone", "🪨 Whetstone", 0.15), ("fruit_shard_roll", "✨ 0.5% Mythical Shard", 0.005 if row["region"] != "east_blue" else 0.0)],
    )

def roll_region_monster(region_id: str, player_lv: int, route: str = "calm") -> tuple[str, int]:
    if region_id in ("new_world", "new_world_2", "final_sea") and player_lv >= 95 and route == "storm" and random.random() < 0.04:
        y_id = random.choice(["yonko_kaido", "yonko_shanks", "yonko_bigmom", "yonko_blackbeard", "yonko_fifth"])
        return y_id, max(120, player_lv)

    candidates = [
        (mid, m) for mid, m in MONSTERS.items()
        if m["region"] == region_id and not m["is_gate"] and not m["is_yonko"] and m.get("weight", 1) > 0
    ]
    # Broad range so Lv. 1-10 players see rich variety (never stuck on 3 mobs!)
    fitting = [
        (mid, m) for mid, m in candidates
        if m["lv_min"] - 10 <= player_lv <= m["lv_max"] + 12
    ]
    pool = fitting if fitting else candidates
    weights = [
        max(1, int(m.get("weight", 20) * (1.5 if route == "storm" and m["lv_min"] >= player_lv else 1.0)))
        for _, m in pool
    ]
    mid, m = random.choices(pool, weights=weights, k=1)[0]
    offset = random.randint(0, 3) if route == "storm" else random.randint(-2, 2)
    max_cap = max(m["lv_max"], player_lv + 4) if region_id == "final_sea" else m["lv_max"]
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
        "ladders": {}, "cc_immunity": {}, "dehydration_turns": 0, "blind_turns": 0,
        "gravity_turns": 0, "petrify_turns": 0, "silence_turns": 0, "terror_turns": 0,
        "confusion_turns": 0, "trauma_turns": 0, "weaken_turns": 0, "intent": "normal",
    }