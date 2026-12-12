HAKI_LORE_LOCKED = (
    "⚡ <b>THE NEW WORLD WALL — WHY LV. 60?</b>\n"
    "<blockquote><i>\"In Paradise, blades and Devil Fruits decide battles. In the New World, "
    "Logia Admirals are untouchable and Dragon Scales shatter ordinary steel. Your body "
    "must survive 60 levels of bloodshed before awakening true Haki without collapsing!\"</i></blockquote>\n\n"
    "▸ <b>Busoshoku (Armament):</b> Hardens limbs in obsidian steel to strike Logia bodies & pierce Boss Scales.\n"
    "▸ <b>Kenbunshoku (Observation):</b> Reads enemy intent, exposes hidden hosts & unlocks Future Sight.\n"
    "▸ <b>Haoshoku (Conqueror's):</b> King's lightning—triggers Sky-Split Clashes & kills enemy Future Sight!\n\n"
    "<i>(Skypieans awaken Observation Tier 1 early at Lv. 40 via innate Mantra!)</i>"
)

HAKI_BRANCHES = {
    "armament": {
        "name": "Busoshoku (Armament)",
        "emoji": "🛡️",
        "req_lv": {1: 60, 2: 75, 3: 92},
        "cost": {1: 500_000, 2: 1_500_000, 3: 4_500_000},
        "tiers": {
            1: "<b>Koka (Black Hardening):</b> Coats strikes in obsidian steel. Pierces ALL Logia intangibility, +15% Armor Pen & +10% DEF.",
            2: "<b>Emission (No-Touch Flow):</b> Projects Haki outward—ignores contact recoil (Goro/Doku/Magu) & pierces 28% Armor.",
            3: "<b>Ryuo (Internal Destruction):</b> Shatters targets from the inside! Bypasses 55% Armor, Dragon Scales & breaks Guard Blocks.",
        },
    },
    "observation": {
        "name": "Kenbunshoku (Observation)",
        "emoji": "👁️",
        "req_lv": {1: 60, 2: 75, 3: 94},
        "cost": {1: 500_000, 2: 1_500_000, 3: 4_800_000},
        "tiers": {
            1: "<b>Aura Sense:</b> +8% Dodge, +10% Accuracy & unmasks hidden Biscuit/Armor Host HP.",
            2: "<b>Intent Read:</b> +14% Dodge; warns early before lethal Boss Heavy/Ultimate turns.",
            3: "<b>Future Sight (10s Foresight):</b> Every 3 rounds, automatically evades a non-AoE strike & counters!",
        },
    },
    "conqueror": {
        "name": "Haoshoku (Conqueror's)",
        "emoji": "👑",
        "req_lv": {1: 70, 2: 86, 3: 102},
        "cost": {1: 2_500_000, 2: 5_500_000, 3: 9_500_000},
        "tiers": {
            1: "<b>King's Presence:</b> Weakens non-Conqueror foes (-15% ATK Turn 1) & boosts Second Wind survival.",
            2: "<b>Sky-Splitting Pressure:</b> Triggers Haki Clashes in PvP/Bosses & +25% Clash dominance.",
            3: "<b>Haoshoku Infusion (ACoC):</b> Black-red lightning (+38% DMG), suppresses enemy Future Sight & cuts Phoenix heals by 40%!",
        },
    },
}

BLACK_BLADE_COST = 2_500_000
BLACK_BLADE_MIN_LV = 80
BLACK_BLADE_REQ_KILLS = 500

def get_haki_cost(branch: str, next_tier: int, refused_fruit: bool) -> int:
    base = HAKI_BRANCHES[branch]["cost"][next_tier]
    return int(base * 0.75) if refused_fruit else base

def get_req_level(branch: str, next_tier: int, race: str) -> int:
    req = HAKI_BRANCHES[branch]["req_lv"][next_tier]
    if branch == "observation" and next_tier == 1 and race == "skypiean":
        return 40
    return req