import random
from datetime import datetime, timezone
from game.fruits import DEVIL_FRUITS

# 7 Original One Piece Pet Taming Tools
CATCH_TOOLS = {
    "sea_biscuit": {"name": "🍪 Sea Biscuit", "price": 35, "mult": 1.0, "desc": "1x Catch Rate multiplier."},
    "ship_snare": {"name": "🪢 Shipwright Snare", "price": 95, "mult": 2.0, "desc": "2x Catch Rate multiplier."},
    "spiced_meat": {"name": "🍖 Spiced Sea-Meat", "price": 260, "mult": 4.5, "desc": "4.5x Catch Rate multiplier."},
    "trawler_net": {"name": "🕸️ Iron Trawler Net", "price": 550, "mult": 7.5, "desc": "7.5x Catch Rate multiplier."},
    "tone_lure": {"name": "🐚 Skypiea Tone Lure", "price": 1100, "mult": 11.0, "desc": "11x Catch Rate multiplier."},
    "seastone_bolas": {"name": "⛓️ Kairoseki Bolas", "price": 2400, "mult": 15.0, "desc": "15x Catch Rate multiplier."},
    "poseidon_crest": {"name": "🔱 Ancient Sea Offering", "price": 45000, "mult": 999.0, "desc": "GUARANTEED pet capture!"},
}

SHOP_ITEMS = {
    "sea_meat": {"name": "🍖 Sea-King Meat", "type": "consumable", "price": 220, "desc": "Restores 35% Max HP mid-battle."},
    "super_cola": {"name": "🥤 Super Cola", "type": "consumable", "price": 300, "desc": "Restores 40% Energy mid-battle."},
    "impact_dial": {"name": "🐚 Impact Dial", "type": "consumable", "price": 1200, "desc": "Grants 1 True Block & shockwave rebound."},
    "whetstone": {"name": "🪨 Whetstone", "type": "material", "price": 1800, "desc": "Upgrades & repairs Weapons in /myweapon."},
    "tamahagane": {"name": "🔥 Wano Tamahagane", "type": "material", "price": 8500, "desc": "Forges Scarlet Heat-Cut onto blades."},
    "wapometal": {"name": "🛡️ Wapometal Ingot", "type": "material", "price": 7500, "desc": "Reinforces Durability & Armor-Shred."},
    "seastone_ore": {"name": "💠 Kairoseki Ore", "type": "material", "price": 14000, "desc": "Forges anti-Logia Seastone edge."},
    "vivre_card": {"name": "💳 Vivre Card", "type": "tool", "price": 5000, "desc": "Tracks target sea region or alerts Crew rescues."},
    "fruit_basket": {"name": "🍎 Sacred Fruit Basket", "type": "tool", "price": 150000, "desc": "Catches reincarnating Boss Devil Fruits!"},
}
for _tid, _tinfo in CATCH_TOOLS.items():
    SHOP_ITEMS[_tid] = {"name": _tinfo["name"], "type": "tool", "price": _tinfo["price"], "desc": _tinfo["desc"]}

SUNDAY_MARKET_FRUITS = [k for k, v in DEVIL_FRUITS.items() if v.get("sunday_price", 0) > 0]
SUNDAY_WEAPONS = {
    "wado_ichimonji": 6_500_000,
    "shusui": 14_000_000,
    "enma": 26_000_000,
    "yoru": 60_000_000,
    "murakumogiri": 58_000_000,
}

# Silent Daily Blacksmith Stock (rotates secretly at 00:00 UTC)
DAILY_WEAPON_POOL = [
    ("katana_iron", 12_000),
    ("nodachi_long", 28_000),
    ("kodachi_twin", 22_000),
    ("naval_sai", 19_000),
    ("naginata_steel", 35_000),
    ("sandai_kitetsu", 180_000),
    ("seastone_jitte", 320_000),
    ("clima_tact", 240_000),
]

def get_daily_shop_weapons() -> list[tuple[str, int]]:
    day_seed = int(datetime.now(timezone.utc).strftime("%Y%m%d"))
    rng = random.Random(day_seed)
    return rng.sample(DAILY_WEAPON_POOL, k=3)

def get_sunday_rotation() -> tuple[list[str], list[tuple[str, int]]]:
    """Secretly rotates ONLY 3 Fruits + 1 Weapon per Sunday UTC."""
    week_seed = int(datetime.now(timezone.utc).strftime("%Y%W")) + 777
    rng = random.Random(week_seed)
    fruits = rng.sample(SUNDAY_MARKET_FRUITS, k=min(3, len(SUNDAY_MARKET_FRUITS)))
    weap = rng.sample(list(SUNDAY_WEAPONS.items()), k=1)
    return fruits, weap

def is_sunday_utc() -> bool:
    return datetime.now(timezone.utc).weekday() == 6

def weapon_upgrade_cost(current_upg: int) -> tuple[int, int]:
    berries = int(1200 * ((current_upg + 1) ** 1.65))
    stones = 1 + (current_upg // 3)
    return berries, stones