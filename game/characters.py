RACES = {
    "human": {
        "name": "Human",
        "emoji": "🧑",
        "asset_key": "race_human",
        "title": "Prodigy of Will",
        "stat_bonus": {"str_stat": 1, "vit_stat": 1, "spd_stat": 1, "int_stat": 1, "acc_stat": 1, "will_stat": 2},
        "passive": "+15% Haki & Skill Mastery EXP • +2 Bonus Stat Points every 10 levels.",
        "lore": "No natural armor, no gills, no wings—yet Roger, Shanks, Mihawk, and Garp shook the world through sheer willpower."
    },
    "fishman": {
        "name": "Fish-Man",
        "emoji": "🦈",
        "asset_key": "race_fishman",
        "title": "Ruler of the Deep",
        "stat_bonus": {"str_stat": 3, "vit_stat": 2, "spd_stat": 1, "int_stat": 0, "acc_stat": 0, "will_stat": 1},
        "passive": "+35% ATK & SPD in Sea/Water fights • Immune to drowning even if holding a Devil Fruit.",
        "lore": "Born 10x stronger than ordinary men beneath the waves, mastering Fish-Man Karate water shockwaves."
    },
    "mink": {
        "name": "Mink",
        "emoji": "🐺",
        "asset_key": "race_mink",
        "title": "Warrior of Zou",
        "stat_bonus": {"str_stat": 1, "vit_stat": 0, "spd_stat": 4, "int_stat": 0, "acc_stat": 2, "will_stat": 0},
        "passive": "Basic strikes discharge Electro (+10% Shock DMG) • Unlocks SULONG (2x Stats) during Full Moon Newspaper days!",
        "lore": "Proud fur-tribe fighters of the phantom island Zou who channel static electricity into lethal speed."
    },
    "skypiean": {
        "name": "Skypiean",
        "emoji": "🪽",
        "asset_key": "race_skypiean",
        "title": "Child of White Sea",
        "stat_bonus": {"str_stat": 0, "vit_stat": 0, "spd_stat": 2, "int_stat": 2, "acc_stat": 2, "will_stat": 1},
        "passive": "Unlocks basic Mantra (Observation) at Lv. 40 instead of Lv. 60 • +12% Dodge & Dial Tech bonus.",
        "lore": "Winged dwellers above the clouds blessed with keen Mantra instincts and ancient Impact Dial warfare."
    },
    "cyborg": {
        "name": "Cyborg",
        "emoji": "🤖",
        "asset_key": "race_cyborg",
        "title": "Steel Weapon",
        "stat_bonus": {"str_stat": 2, "vit_stat": 3, "spd_stat": 0, "int_stat": 2, "acc_stat": 0, "will_stat": 0},
        "passive": "Built-in +25% Base Armor • Immune to Poison/Bleed • Uses Cola for Laser/Coup de Vent blasts.",
        "lore": "Reinforced with Wapometal and Vegapunk blueprints—a walking warship powered by Super Cola."
    },
    "buccaneer": {
        "name": "Buccaneer",
        "emoji": "🗿",
        "asset_key": "race_buccaneer",
        "title": "Titan Bloodline",
        "stat_bonus": {"str_stat": 4, "vit_stat": 4, "spd_stat": -2, "int_stat": 0, "acc_stat": 0, "will_stat": 2},
        "passive": "+40% Max HP & Heavy Guard Break • Immune to knockback/forced flee.",
        "lore": "Carriers of ancient giant-blood legends—monstrous endurance built to survive the Impossible."
    },
}

FACTIONS = {
    "pirate": {
        "name": "Pirate",
        "emoji": "🏴‍☠️",
        "ranks": ["Rookie", "Supernova", "Notorious Captain", "Warlord Candidate", "Emperor of the Sea"],
        "starting_weapon": "rusty_cutlass",
        "starting_weapon_name": "Rusty Cutlass",
        "perk": "+10% Berry loot • Bounty rises from Bosses & PvP • Can found a Pirate Crew at Lv. 30.",
        "rule": "High Bounty attracts Navy Ambushes & Bounty Hunters—lose a Navy fight and land in Impel Down!",
        "lore": "Reject the World Government. Chase the One Piece, build an infamous crew, and carve your name on the seas."
    },
    "marine": {
        "name": "Marine",
        "emoji": "⚓",
        "ranks": ["Chore Boy", "Ensign", "Captain", "Vice Admiral", "Admiral"],
        "starting_weapon": "navy_saber",
        "starting_weapon_name": "Standard Navy Saber",
        "perk": "Can capture high-bounty Pirates for 30% Bounty payouts • Unlocks Fleet Buster Calls & Sea Prism discount.",
        "rule": "NO Navy Salary until you join an official Marine Fleet! Join a Fleet to unlock 12h /salary paychecks.",
        "lore": "Uphold Justice across the Grand Line. Rise through Fleet ranks, hunt pirates, and command the seas."
    },
    "revolutionary": {
        "name": "Revolutionary",
        "emoji": "🐉",
        "ranks": ["Infiltrator", "Field Officer", "Army Commander", "Chief of Staff", "Supreme Rebel"],
        "starting_weapon": "dragon_knuckles",
        "starting_weapon_name": "Iron Dragon Claws",
        "perk": "+10% Crit & Evasion • Bonus loot when raiding Gov/Marine strongholds.",
        "rule": "Wanted by Cipher Pol & Admirals—high-risk stealth missions with rare Blueprint drops.",
        "lore": "Strike at the Celestial Dragons from the shadows and liberate oppressed islands across the world."
    },
    "bounty_hunter": {
        "name": "Bounty Hunter",
        "emoji": "🎯",
        "ranks": ["Tracker", "Mercenary", "Cross Guild Ace", "Grand Hunter", "Legend"],
        "starting_weapon": "hunter_rifle",
        "starting_weapon_name": "Flintlock Carbine",
        "perk": "+15% DMG against targets with active Bounties • Can accept Cross Guild contracts on ANY faction.",
        "rule": "Neutral to both Pirates & Marines—profit off everyone's head, but you earn no Navy salary.",
        "lore": "Loyalty belongs only to Berries. Track Wanted Posters, collect heads, and dominate the Underworld."
    },
}

REGION_NAMES = {
    "east_blue": "🌊 East Blue",
    "paradise": "🧭 Grand Line: Paradise",
    "new_world": "🔥 The New World",
}

def exp_needed(level: int) -> int:
    return int(100 * (level ** 2.15))

def get_faction_rank(faction: str, level: int) -> str:
    ranks = FACTIONS.get(faction, FACTIONS["pirate"])["ranks"]
    if level >= 100:
        return ranks[4]
    if level >= 60:
        return ranks[3]
    if level >= 35:
        return ranks[2]
    if level >= 15:
        return ranks[1]
    return ranks[0]

def compute_derived_stats(p: dict) -> dict:
    race = p["race"]
    lv = p["level"]
    vit = p["vit_stat"]
    str_s = p["str_stat"]
    spd = p["spd_stat"]
    intel = p["int_stat"]
    acc = p["acc_stat"]
    will = p["will_stat"]

    max_hp = 120 + (lv * 28) + (vit * 26)
    if race == "buccaneer":
        max_hp = int(max_hp * 1.40)

    max_energy = 100 + (lv * 10) + (intel * 18)
    atk = 18 + (lv * 3) + int(str_s * 4.5) + int(intel * 1.5)
    defense = 10 + (lv * 2) + int(vit * 2.2)
    if race == "cyborg":
        defense = int(defense * 1.25)

    speed = 15 + int(spd * 3.0)
    crit_pct = min(65.0, round(5.0 + (acc * 0.65) + (spd * 0.2), 1))
    dodge_pct = min(55.0, round(3.0 + (spd * 0.45) + (p.get("haki_observation", 0) * 1.5), 1))
    haki_pool = 0 if lv < 60 else (150 + (will * 25) + (lv * 5))

    return {
        "max_hp": max_hp,
        "max_energy": max_energy,
        "atk": atk,
        "def": defense,
        "speed": speed,
        "crit_pct": crit_pct,
        "dodge_pct": dodge_pct,
        "haki_pool": haki_pool,
    }