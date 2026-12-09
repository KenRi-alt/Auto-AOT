# Named weapons & cursed blades with active weapon arts + unique battle rules!

WEAPONS = {
    "rusty_cutlass": {
        "name": "Rusty Cutlass",
        "grade": "Common",
        "atk_bonus": 15,
        "skill_name": "Wild Crescent",
        "skill_mult": 1.35,
        "energy_cost": 25,
        "posture_dmg": 15,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": False,
        "desc": "A chipped pirate blade. Reliable enough for East Blue waters."
    },
    "navy_saber": {
        "name": "Standard Navy Saber",
        "grade": "Common",
        "atk_bonus": 18,
        "skill_name": "Justice Thrust",
        "skill_mult": 1.40,
        "energy_cost": 25,
        "posture_dmg": 18,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": False,
        "desc": "Regulation Marine officer blade built for clean thrusts."
    },
    "dragon_knuckles": {
        "name": "Iron Dragon Claws",
        "grade": "Common",
        "atk_bonus": 18,
        "skill_name": "Dragon Talon",
        "skill_mult": 1.42,
        "energy_cost": 28,
        "posture_dmg": 24,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": False,
        "desc": "Armored gauntlets designed to find the core of any barrier."
    },
    "hunter_rifle": {
        "name": "Flintlock Carbine",
        "grade": "Common",
        "atk_bonus": 17,
        "skill_name": "Deadeye Shot",
        "skill_mult": 1.45,
        "energy_cost": 28,
        "posture_dmg": 14,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": False,
        "desc": "High-accuracy carbine favored by Bounty Hunters."
    },
    "seastone_jitte": {
        "name": "Nanashaku Seastone Jitte",
        "grade": "Skillful Grade (Navy Tech)",
        "atk_bonus": 65,
        "skill_name": "Seastone Pin",
        "skill_mult": 1.75,
        "energy_cost": 55,
        "posture_dmg": 40,
        "curse": None,
        "seastone": True,  # Seals DF enemy abilities & hits Logia BEFORE Lv 60!
        "black_blade_eligible": False,
        "desc": "Tipped with pure Kairoseki. Bypasses Logia intangibility and weakens Devil Fruit users."
    },
    "wado_ichimonji": {
        "name": "Wado Ichimonji",
        "grade": "Great Grade (21 O Wazamono)",
        "atk_bonus": 115,
        "skill_name": "Oath of the Sword: Tiger Hunt",
        "skill_mult": 2.05,
        "energy_cost": 65,
        "posture_dmg": 42,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": True,
        "desc": "Pure white blade of unwavering resolve. +15% Crit Precision."
    },
    "shusui": {
        "name": "Shusui (Black Blade)",
        "grade": "Great Grade — Kokuto",
        "atk_bonus": 145,
        "skill_name": "1080 Pound Black Phoenix",
        "skill_mult": 2.25,
        "energy_cost": 75,
        "posture_dmg": 55,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": False,  # Already forged!
        "desc": "National treasure of Wano. Already permanently hardened into a heavy Black Blade."
    },
    "enma": {
        "name": "Enma",
        "grade": "Great Grade (Cursed / Demanding)",
        "atk_bonus": 195,
        "skill_name": "King of Hell: Dragon Damnation",
        "skill_mult": 2.75,
        "energy_cost": 95,
        "posture_dmg": 70,
        "curse": "enma_drain",  # Drains 12% Energy/Haki per strike; drains 12% HP if Energy empty!
        "seastone": False,
        "black_blade_eligible": True,
        "desc": "Drains the wielder's Haki/Energy forcibly to unleash monstrous purple-flame cuts."
    },
    "yoru": {
        "name": "Yoru (Night)",
        "grade": "Supreme Grade — Kokuto",
        "atk_bonus": 265,
        "skill_name": "World-Splitter Horizon",
        "skill_mult": 3.10,
        "energy_cost": 110,
        "posture_dmg": 85,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": False,
        "desc": "The strongest Black Blade in history. Cuts through mountains, icebergs, and weak wills."
    },
    "murakumogiri": {
        "name": "Murakumogiri",
        "grade": "Supreme Grade Naginata",
        "atk_bonus": 255,
        "skill_name": "Whitebeard Cleave",
        "skill_mult": 3.00,
        "energy_cost": 110,
        "posture_dmg": 90,
        "curse": None,
        "seastone": False,
        "black_blade_eligible": True,
        "desc": "A colossal Supreme naginata built to channel both Conqueror's Haki and Devil Fruit shockwaves."
    },
}

def get_weapon_atk(weapon_id: str, upgrade: int, is_black_blade: bool) -> int:
    w = WEAPONS.get(weapon_id, WEAPONS["rusty_cutlass"])
    base = w["atk_bonus"] + (upgrade * 12)
    if is_black_blade:
        base = int(base * 1.25)
    return base