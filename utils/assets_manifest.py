"""
PASTE YOUR CATBOX.MOE LINKS HERE!
Format: "asset_key": ("photo" | "animation", "https://files.catbox.moe/xxxxxx.jpg")

Leave "" empty until you upload that image — /syncassets automatically skips empty URLs
and caches every filled URL into STORAGE_CHANNEL_ID as an instant Telegram file_id!
"""

ASSETS_MANIFEST: dict[str, tuple[str, str]] = {
    # === REGION 1: EAST BLUE MONSTERS (9) ===
    "mob_sea_monkey": ("photo", "https://files.catbox.moe/thxvd6.jpg#RukaSarashina"),
    "mob_alvida_pirate": ("photo", "https://files.catbox.moe/9dcsro.jpg#RukaSarashina"),
    "mob_morgan_guard": ("photo", ""),
    "mob_buggy_juggler": ("photo", ""),
    "mob_kuro_assassin": ("photo", ""),
    "mob_krieg_shielder": ("photo", ""),
    "mob_arlong_officer": ("photo", ""),
    "mob_sea_king_pup": ("photo", ""),
    "gate_smoker": ("photo", ""),

    # === REGION 2: PARADISE MONSTERS (9) ===
    "mob_whiskey_hunter": ("photo", ""),
    "mob_lapahn": ("photo", ""),
    "mob_sandora_lizard": ("photo", ""),
    "mob_baroque_agent": ("photo", ""),
    "mob_sky_guard": ("photo", ""),
    "mob_cp9_assassin": ("photo", ""),
    "mob_general_zombie": ("photo", ""),
    "mob_pacifista": ("photo", ""),
    "gate_sentomaru": ("photo", ""),

    # === REGION 3: NEW WORLD MONSTERS (9) ===
    "mob_abyssal_seaking": ("photo", ""),
    "mob_frost_centaur": ("photo", ""),
    "mob_fighting_fish": ("photo", ""),
    "mob_chess_soldier": ("photo", ""),
    "mob_beast_gifter": ("photo", ""),
    "mob_wano_number": ("photo", ""),
    "mob_cp0_agent": ("photo", ""),
    "mob_seraphim": ("photo", ""),
    "gate_admiral_patrol": ("photo", ""),

    # === EMPERORS OF THE SEA (WORLD BOSSES - 4) ===
    "yonko_kaido": ("photo", ""),
    "yonko_bigmom": ("photo", ""),
    "yonko_shanks": ("photo", ""),
    "yonko_blackbeard": ("photo", ""),

    # === REGION BANNERS & SPECIAL LOCATIONS (5) ===
    "region_east_blue": ("photo", ""),
    "region_paradise": ("photo", ""),
    "region_new_world": ("photo", ""),
    "loc_impel_down": ("photo", ""),
    "loc_sunday_market": ("photo", ""),

    # === DEFAULT RACE AVATARS (Fallback if PFP hidden - 6) ===
    "race_human": ("photo", ""),
    "race_fishman": ("photo", ""),
    "race_mink": ("photo", ""),
    "race_skypiean": ("photo", ""),
    "race_cyborg": ("photo", ""),
    "race_buccaneer": ("photo", ""),

    # === GRIND PETS (5) ===
    "pet_news_coo": ("photo", ""),
    "pet_dugong": ("photo", ""),
    "pet_humandrill": ("photo", ""),
    "pet_zeus": ("photo", ""),
    "pet_sea_king": ("photo", ""),

    # === PILLOW TEMPLATES & UI BANNERS (4) ===
    "tpl_wanted_poster": ("photo", ""),
    "tpl_marine_dossier": ("photo", ""),
    "tpl_shop_shelf": ("photo", ""),
    "banner_newspaper": ("photo", ""),

    # === STORY & AWAKENING ANIMATIONS (GIF / MP4) ===
    "anim_start_voyage": ("animation", "https://files.catbox.moe/toepvg.mp4#RukaSarashina"),
    "anim_lv20_fruit": ("animation", ""),
    "anim_haki_clash": ("animation", ""),
    "anim_gear_awakening": ("animation", ""),
    "anim_story_alabasta": ("animation", ""),
    "anim_story_enies_lobby": ("animation", ""),
    "anim_story_marineford": ("animation", ""),
    "anim_story_wano": ("animation", ""),
}