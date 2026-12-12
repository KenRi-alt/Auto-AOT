def pet_exp_needed(level: int) -> int:
    return int(400 * (level ** 2.1))

def get_pet_scaled_bonuses(pet_id: str, pet_lv: int) -> dict:
    p = PETS.get(pet_id)
    if not p:
        return {}
    scale = 1.0 + max(0, pet_lv - 1) * 0.08
    b = p["base_buffs"]
    return {
        "berry_flat": int(b.get("berry_flat", 0) * scale),
        "exp_flat": int(b.get("exp_flat", 0) * scale),
        "berry_mult": round(b.get("berry_mult", 0.0) * (1.0 + (pet_lv - 1) * 0.02), 3),
        "exp_mult": round(b.get("exp_mult", 0.0) * (1.0 + (pet_lv - 1) * 0.02), 3),
        "shard_luck_mult": round(b.get("shard_luck_mult", 1.0) + max(0, pet_lv - 1) * 0.03, 2),
        "drop_rate_mult": round(b.get("drop_rate_mult", 0.0), 2),
        "travel_cd_cut": b.get("travel_cd_cut", 0.0),
        "explore_cd_cut": b.get("explore_cd_cut", 0.0),
        "dealer_luck": b.get("dealer_luck", 0.0),
    }

PETS = {
    "news_coo": {
        "name": "News Coo", "rarity": "Common", "asset_key": "pet_news_coo",
        "spawn_weight": 52, "catch_rate": 0.35,
        "base_buffs": {"berry_flat": 14, "exp_flat": 12, "berry_mult": 0.08, "travel_cd_cut": 0.25, "dealer_luck": 0.05},
        "desc": "Scouts drifting Berries, speeds up /travel, and spots hidden Merchants.",
    },
    "kung_fu_dugong": {
        "name": "Kung-Fu Dugong", "rarity": "Uncommon", "asset_key": "pet_dugong",
        "spawn_weight": 26, "catch_rate": 0.25,
        "base_buffs": {"berry_flat": 20, "exp_flat": 28, "exp_mult": 0.12},
        "desc": "Disciplined sea-martial companion that accelerates Player EXP gain.",
    },
    "humandrill": {
        "name": "Kuraigana Humandrill", "rarity": "Rare", "asset_key": "pet_humandrill",
        "spawn_weight": 14, "catch_rate": 0.16,
        "base_buffs": {"berry_flat": 35, "exp_flat": 45, "drop_rate_mult": 0.15},
        "desc": "Keen scavenger that raises rare material & ore drop rates.",
    },
    "zeus_homie": {
        "name": "Thunder Cloud Homie", "rarity": "Epic", "asset_key": "pet_zeus",
        "spawn_weight": 6, "catch_rate": 0.09,
        "base_buffs": {"berry_flat": 60, "exp_flat": 75, "berry_mult": 0.15, "explore_cd_cut": 0.20},
        "desc": "Crackling sky companion granting rich Berry finds.",
    },
    "baby_sea_king": {
        "name": "Baby Sea King", "rarity": "Mythic", "asset_key": "pet_sea_king",
        "spawn_weight": 2, "catch_rate": 0.04,
        "base_buffs": {"berry_flat": 110, "exp_flat": 140, "shard_luck_mult": 1.50, "drop_rate_mult": 0.25},
        "desc": "Apex ocean scavenger. Multiplies 0.5% Mythical Shard luck by 1.5x+!",
    },
}