from datetime import datetime, timezone
from game.fruits import DEVIL_FRUITS

SHOP_ITEMS = {
    "sea_meat": {
        "name": "🍖 Sea-King Meat",
        "type": "consumable",
        "price": 220,
        "desc": "Restores 35% Max HP mid-battle.",
    },
    "super_cola": {
        "name": "🥤 Super Cola",
        "type": "consumable",
        "price": 300,
        "desc": "Cyborg fuel & energy tonic.",
    },
    "beast_lure": {
        "name": "🕸️ Beast Lure",
        "type": "tool",
        "price": 600,
        "desc": "Tame News Coo & Kung-Fu Dugong pets in /explore.",
    },
    "prime_bait": {
        "name": "🍖 Prime Bait",
        "type": "tool",
        "price": 2200,
        "desc": "Tame Rare Kuraigana Humandrill pets in /explore.",
    },
    "soul_treat": {
        "name": "🍬 Soul Treat",
        "type": "tool",
        "price": 6500,
        "desc": "Tame Epic Homie pets in New World /explore.",
    },
    "seastone_cage": {
        "name": "⛓️ Seastone Cage",
        "type": "tool",
        "price": 30000,
        "desc": "Tame Mythic Baby Sea King (+1.5x Shard Luck!).",
    },
    "whetstone": {
        "name": "🪨 Whetstone",
        "type": "material",
        "price": 1800,
        "desc": "Used in /forge to upgrade weapons (+1 to +15).",
    },
    "fruit_basket": {
        "name": "🍎 Sacred Fruit Basket",
        "type": "tool",
        "price": 150000,
        "desc": "Required in inventory to catch Devil Fruit Reincarnation drops from Bosses!",
    },
}

# Sunday-Only Underworld Stock (High-Stakes Berry Drain!)
SUNDAY_MARKET_FRUITS = [k for k, v in DEVIL_FRUITS.items() if v.get("sunday_price", 0) > 0]

SUNDAY_WEAPONS = {
    "wado_ichimonji": 6_500_000,
    "shusui": 14_000_000,
    "enma": 26_000_000,
    "yoru": 60_000_000,
    "murakumogiri": 58_000_000,
}

def is_sunday_utc() -> bool:
    return datetime.now(timezone.utc).weekday() == 6  # 6 = Sunday

def weapon_upgrade_cost(current_upg: int) -> tuple[int, int]:
    """Returns (berries_cost, whetstones_needed) for next +1."""
    berries = int(1200 * ((current_upg + 1) ** 1.65))
    stones = 1 + (current_upg // 3)
    return berries, stones