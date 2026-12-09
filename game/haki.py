# True One Piece Haki System (Unlocks at Lv 60, Skypiean Mantra at Lv 40!)
# Fruitless players (refused_fruit=True) get a 25% Berry discount & stronger Haki!

HAKI_BRANCHES = {
    "armament": {
        "name": "Busoshoku (Armament)",
        "emoji": "🛡️",
        "req_lv": {1: 60, 2: 75, 3: 90},
        "cost": {1: 500_000, 2: 1_500_000, 3: 4_000_000},
        "tiers": {
            1: "Hardening (Black Coating) — Pierces ALL Logia intangibility + +10% Armor Pen.",
            2: "Emission (No-Touch Flow) — +20% Armor Pen & ignores contact burn/thorns.",
            3: "Ryuo (Internal Destruction) — +40% Armor Pen; shatters Dragon & Seraphim scales!",
        },
    },
    "observation": {
        "name": "Kenbunshoku (Observation)",
        "emoji": "👁️",
        "req_lv": {1: 60, 2: 75, 3: 92},  # Tier 1 is Lv 40 for Skypieans!
        "cost": {1: 500_000, 2: 1_500_000, 3: 4_500_000},
        "tiers": {
            1: "Mantra Aura Sense — +4% Dodge & reveals true enemy threat data.",
            2: "Presence Read — +10% Dodge & sharpens Observation Parry counters.",
            3: "Future Sight — +18% Dodge & reveals lethal Boss turns early!",
        },
    },
    "conqueror": {
        "name": "Haoshoku (Conqueror's)",
        "emoji": "👑",
        "req_lv": {1: 70, 2: 85, 3: 100},
        "cost": {1: 2_500_000, 2: 5_000_000, 3: 8_500_000},
        "tiers": {
            1: "King's Presence — Awakened via Rare Trial! +15% WILL Clash & Second Wind boost.",
            2: "Sky-Splitting Pressure — Auto-weakens low-tier foes & +20% Clash dominance.",
            3: "ACoC (Conqueror's Infusion) — Black lightning coating (+35% multiplicative DMG!).",
        },
    },
}

BLACK_BLADE_COST = 5_000_000
BLACK_BLADE_MIN_LV = 80

def get_haki_cost(branch: str, next_tier: int, refused_fruit: bool) -> int:
    base = HAKI_BRANCHES[branch]["cost"][next_tier]
    return int(base * 0.75) if refused_fruit else base

def get_req_level(branch: str, next_tier: int, race: str) -> int:
    req = HAKI_BRANCHES[branch]["req_lv"][next_tier]
    if branch == "observation" and next_tier == 1 and race == "skypiean":
        return 40
    return req