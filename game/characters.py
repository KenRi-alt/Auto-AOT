RACES = {
    "human": {
        "name": "Human", "emoji": "🧑", "asset_key": "race_human", "title": "Prodigy of Will",
        "stat_bonus": {"str_stat": 1, "vit_stat": 1, "spd_stat": 1, "int_stat": 1, "acc_stat": 1, "will_stat": 2},
        "passive": "+15% Haki & Skill Mastery EXP • +2 Bonus Stat Points every 10 levels.",
        "lore": "No natural armor, no gills, no wings—yet Roger, Shanks, Mihawk, and Garp shook the world through sheer willpower.",
    },
    "fishman": {
        "name": "Fish-Man", "emoji": "🦈", "asset_key": "race_fishman", "title": "Ruler of the Deep",
        "stat_bonus": {"str_stat": 3, "vit_stat": 2, "spd_stat": 1, "int_stat": 0, "acc_stat": 0, "will_stat": 1},
        "passive": "+35% ATK & SPD in Sea zones • Water hits break Sand/Biscuit Armor • Immune to drowning.",
        "lore": "Born 10x stronger beneath the waves, wielding water shockwaves that bypass surface defenses.",
    },
    "mink": {
        "name": "Mink", "emoji": "🐺", "asset_key": "race_mink", "title": "Warrior of Zou",
        "stat_bonus": {"str_stat": 1, "vit_stat": 0, "spd_stat": 4, "int_stat": 0, "acc_stat": 2, "will_stat": 0},
        "passive": "Basic strikes discharge Electro • SULONG (+35% ATK/SPD) on Full Moon days!",
        "lore": "Proud fur-tribe fighters of Zou who channel static electricity into blinding speed.",
    },
    "skypiean": {
        "name": "Skypiean", "emoji": "🪽", "asset_key": "race_skypiean", "title": "Child of White Sea",
        "stat_bonus": {"str_stat": 0, "vit_stat": 0, "spd_stat": 2, "int_stat": 2, "acc_stat": 2, "will_stat": 1},
        "passive": "Unlocks Observation Haki at Lv. 40 instead of Lv. 60 • +12% Dodge & Dial bonus.",
        "lore": "Winged dwellers above the clouds blessed with keen Mantra instincts and Dial mastery.",
    },
    "cyborg": {
        "name": "Cyborg", "emoji": "🤖", "asset_key": "race_cyborg", "title": "Steel Weapon",
        "stat_bonus": {"str_stat": 2, "vit_stat": 3, "spd_stat": 0, "int_stat": 2, "acc_stat": 0, "will_stat": 0},
        "passive": "Built-in +25% Base Armor • Immune to Poison & Bleed • Cola boosts Stamina recovery.",
        "lore": "Reinforced with Wapometal plating—a walking battleship powered by Super Cola.",
    },
    "buccaneer": {
        "name": "Buccaneer", "emoji": "🗿", "asset_key": "race_buccaneer", "title": "Titan Bloodline",
        "stat_bonus": {"str_stat": 4, "vit_stat": 4, "spd_stat": -2, "int_stat": 0, "acc_stat": 0, "will_stat": 2},
        "passive": "+40% Max HP & Heavy Armor Shred • Immune to knockback.",
        "lore": "Carriers of ancient giant-blood legends—monstrous endurance built to survive the Impossible.",
    },
}

FACTIONS = {
    "pirate": {
        "name": "Pirate", "emoji": "🏴‍☠️",
        "ranks": ["Rookie", "Supernova", "Notorious Captain", "Warlord Candidate", "Emperor"],
        "starting_weapon": "rusty_cutlass", "starting_weapon_name": "Rusty Cutlass",
        "perk": "+10% Berry loot • Crew Convoy /heist • Eligible to usurp the 5 Emperor Seats!",
        "rule": "High Bounty attracts Navy Ambushes, /targets Hunters, & Impel Down capture!",
        "lore": "Reject the World Government. Build an infamous crew, seize Emperor territory, and chase the One Piece.",
    },
    "marine": {
        "name": "Marine", "emoji": "⚓",
        "ranks": ["Chore Boy", "Ensign", "Captain", "Vice Admiral", "Admiral"],
        "starting_weapon": "navy_saber", "starting_weapon_name": "Standard Navy Saber",
        "perk": "Access /targets Pirate Hunt • Arrest Pirates to Impel Down for 30% Bounty + Merit!",
        "rule": "NO Navy Salary until you join an official Marine Fleet! Join a Fleet to unlock 12h /salary.",
        "lore": "Uphold Justice across the Grand Line. Climb Fleet ranks and lead Buster Calls.",
    },
    "revolutionary": {
        "name": "Revolutionary", "emoji": "🐉",
        "ranks": ["Infiltrator", "Field Officer", "Army Commander", "Chief of Staff", "Supreme Rebel"],
        "starting_weapon": "dragon_knuckles", "starting_weapon_name": "Iron Dragon Claws",
        "perk": "Cell Gov Sabotage /heist • +10% Crit & Dodge • Island Liberation Shop Discounts!",
        "rule": "Hunted by Cipher Pol CP9/CP0 Agents instead of ordinary Marine patrols.",
        "lore": "Strike the Celestial Dragons from the shadows and liberate oppressed kingdoms.",
    },
    "bounty_hunter": {
        "name": "Bounty Hunter", "emoji": "🎯",
        "ranks": ["Tracker", "Mercenary", "Cross Guild Ace", "Grand Hunter", "Legend"],
        "starting_weapon": "hunter_rifle", "starting_weapon_name": "Flintlock Carbine",
        "perk": "Access /targets on BOTH Pirates & Marines • Fulfill player /hire Contracts • +20% Bounty Payout!",
        "rule": "Neutral mercenary—no Navy salary, profits off everyone's head via Cross Guild.",
        "lore": "Loyalty belongs strictly to Berries. Track Wanted Posters and collect player-funded hits.",
    },
}

REGION_NAMES = {
    "east_blue": "🌊 East Blue",
    "paradise": "🧭 Paradise: Alabasta & Sky",
    "paradise_2": "⚓ Paradise: Water 7 & Sabaody",
    "new_world": "🔱 New World: Yonko Seas",
    "new_world_2": "🏯 New World: Wano & Egghead",
    "final_sea": "🗝️ Final Sea: Laugh Tale Route",
}

REGION_SECTORS = {
    "east_blue": {
        "foosha_reef": "「 Foosha Village Reef 」",
        "shells_pier": "「 Shells Town Pier 」",
        "orange_ruins": "「 Orange Town Ruins 」",
        "syrup_cliff": "「 Syrup Village Cliffs 」",
        "baratie_waters": "「 Baratie Deck 」",
        "arlong_cove": "「 Arlong Park Cove 」",
        "loguetown_bay": "「 Loguetown Plaza 」",
    },
    "paradise": {
        "reverse_twin": "「 Reverse Mountain 」",
        "whiskey_rocks": "「 Whiskey Peak 」",
        "little_garden": "「 Little Garden *(Map)* 」",
        "drum_peaks": "「 Drum Rockies 」",
        "alabasta_coast": "「 Alabasta Dunes 」",
        "jaya_mock": "「 Jaya Mock Town *(Map)* 」",
        "skypiea_sea": "「 Skypiea Upper Yard 」",
    },
    "paradise_2": {
        "long_ring": "「 Long Ring Long Land 」",
        "water7_canal": "「 Water 7 Canals 」",
        "enies_tower": "「 Enies Lobby Bridge 」",
        "thriller_mist": "「 Thriller Bark Mist 」",
        "sabaody_mangrove": "「 Sabaody Grove 13 」",
    },
    "new_world": {
        "fishman_depth": "「 Fish-Man Island 」",
        "punk_hazard": "「 Punk Hazard Wastes 」",
        "dressrosa_straits": "「 Dressrosa Colosseum 」",
        "zou_eleph": "「 Zou: Mokomo Dukedom *(Map)* 」",
        "totto_waters": "「 Whole Cake Totto Land 」",
    },
    "new_world_2": {
        "wano_waterfall": "「 Wano Kuri Coast 」",
        "onigashima_skull": "「 Onigashima Rooftop 」",
        "egghead_perimeter": "「 Egghead Labophase 」",
        "elbaf_shores": "「 Elbaf Warland 」",
    },
    "final_sea": {
        "lodestar_end": "「 Lodestar Island 」",
        "abyss_trench": "「 Red Line Abyss 」",
        "laugh_tale": "「 Laugh Tale *(End)* 」",
    },
}

def exp_needed(level: int) -> int:
    return int(64 * (level ** 2))

def get_faction_rank(faction: str, level: int) -> str:
    ranks = FACTIONS.get(faction, FACTIONS["pirate"])["ranks"]
    if level >= 100: return ranks[4]
    if level >= 60: return ranks[3]
    if level >= 35: return ranks[2]
    if level >= 15: return ranks[1]
    return ranks[0]

def compute_derived_stats(p: dict) -> dict:
    """4x-5x HP Scaling for long tactical battles + Fixed 200 Max Stamina (+15/round)."""
    race, lv = p["race"], p["level"]
    vit, str_s, spd, intel, acc, will = p["vit_stat"], p["str_stat"], p["spd_stat"], p["int_stat"], p["acc_stat"], p["will_stat"]

    max_hp = 550 + (lv * 85) + (vit * 65)
    if race == "buccaneer":
        max_hp = int(max_hp * 1.40)

    # Fixed 200 Tactical Stamina! INT increases Skill Power & cuts Stamina Cost instead of bloating pool!
    max_stamina = 200
    sta_discount = min(0.25, round(intel * 0.004, 3))
    atk = 22 + (lv * 4) + int(str_s * 5.2) + int(intel * 2.4)
    defense = 14 + (lv * 2.5) + int(vit * 2.4)
    if race == "cyborg":
        defense = int(defense * 1.25)

    speed = 18 + int(spd * 3.0)
    crit_pct = min(65.0, round(6.0 + (acc * 0.65) + (spd * 0.2), 1))
    dodge_pct = min(55.0, round(4.0 + (spd * 0.45) + (p.get("haki_observation", 0) * 1.5), 1))

    return {
        "max_hp": max_hp,
        "max_energy": max_stamina,
        "sta_discount": sta_discount,
        "atk": atk,
        "def": int(defense),
        "speed": speed,
        "crit_pct": crit_pct,
        "dodge_pct": dodge_pct,
    }