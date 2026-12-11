def _w(name, shape, grade, atk, dur, s_name, s_mult, cost, post, *,
       spd=0, crit=0.0, curse=None, seastone=False, bb=False, desc=""):
    return {
        "name": name, "shape": shape, "grade": grade,
        "atk_bonus": atk, "durability_max": dur,
        "skill_name": s_name, "skill_mult": s_mult,
        "energy_cost": cost, "posture_dmg": post,
        "spd_bonus": spd, "crit_bonus": crit,
        "curse": curse, "seastone": seastone,
        "black_blade_eligible": bb, "desc": desc,
    }

WEAPON_ORES = {
    "tamahagane": {
        "name": "🔥 Wano Tamahagane",
        "perk": "Scarlet Heat-Cut: Ignites target (Burn 3t) & deals +25% DMG when your HP is below 30%!",
        "fee": 25_000,
    },
    "wapometal": {
        "name": "🛡️ Wapometal Ingot",
        "perk": "Shape-Memory Alloy: +25 Max Durability & pierces 20% Enemy Armor!",
        "fee": 22_000,
    },
    "seastone_ore": {
        "name": "💠 Kairoseki Ore",
        "perk": "Seastone Edge: Bypasses Logia intangibility & suppresses Enemy DF 1 round!",
        "fee": 45_000,
    },
}

WEAPONS = {
    # === STARTERS ===
    "rusty_cutlass": _w("Rusty Cutlass", "Cutlass", "Common", 15, 45, "Wild Crescent", 1.35, 22, 16,
        desc="A chipped East Blue pirate blade built for rough deck brawls."),
    "navy_saber": _w("Standard Navy Saber", "Saber", "Common", 18, 50, "Justice Thrust", 1.40, 24, 18,
        desc="Regulation Marine officer sword balanced for clean lunges."),
    "dragon_knuckles": _w("Iron Dragon Claws", "Gauntlets", "Common", 18, 55, "Dragon Talon", 1.42, 26, 24, crit=3.0,
        desc="Armored iron claws forged to crack surface barriers."),
    "hunter_rifle": _w("Flintlock Carbine", "Rifle", "Common", 17, 45, "Deadeye Shot", 1.45, 25, 14, crit=6.0,
        desc="Long-barrel Bounty Hunter carbine with crisp muzzle velocity."),

    # === BLACKSMITH SHAPES & SILENT DAILY SHOP WEAPONS ===
    "katana_iron": _w("Wano Iron Katana", "Katana", "Uncommon", 36, 60, "Iai: Flash Draw", 1.55, 36, 24, spd=4, crit=5.0,
        desc="Curved single-edged blade prized for fast draw slashes."),
    "nodachi_long": _w("Great Sea Nodachi", "Nodachi", "Uncommon", 52, 55, "Deck Cleaver", 1.70, 48, 38, spd=-3,
        desc="Oversized long-blade with devastating reach and Posture break."),
    "kodachi_twin": _w("Twin Corsair Kodachi", "Kodachi", "Uncommon", 42, 65, "Cross Fang Flurry", 1.60, 40, 22, spd=8, crit=7.0,
        desc="Compact twin short-blades built for blinding attack speed."),
    "naval_sai": _w("Tide-Breaker Sai", "Sai", "Uncommon", 38, 70, "Trident Disarm", 1.52, 34, 34, crit=4.0,
        desc="Three-pronged iron parrying daggers built to trap heavy weapons."),
    "naginata_steel": _w("Tempest Naginata", "Naginata", "Rare", 60, 65, "Gale Halberd Sweep", 1.75, 52, 40, spd=2,
        desc="Long-hafted polearm controlling wide ocean deck space."),
    "flintlock_dual": _w("Twin Sea-Dog Pistols", "Dual Pistols", "Rare", 56, 60, "Crossfire Volley", 1.72, 46, 26, spd=5, crit=10.0,
        desc="High-crit twin flintlocks loaded with armor-piercing lead."),
    "iron_kanabo": _w("Spiked Oni Kanabo", "Kanabo", "Rare", 72, 80, "Thunder Smash", 1.85, 60, 58, spd=-5,
        desc="Colossal iron war-club built to shatter Shields and Armor."),
    "kabuto_slingshot": _w("Kuro Kabuto", "Slingshot", "Skillful Grade", 68, 75, "Impact Star Volley", 1.82, 55, 32, crit=14.0,
        desc="Five-band sniper staff firing explosive Pop-Green & Dial shots."),
    "clima_tact": _w("Sorcery Clima-Tact", "Weather Staff", "Skillful Grade", 74, 70, "Thunderbolt Tempo", 1.90, 58, 30, spd=4,
        desc="Weather-forged staff conjuring lightning squalls & heat mirages."),
    "yubashiri": _w("Yubashiri (Snow Step)", "Katana", "Skillful Grade (50 Ryo Wazamono)", 92, 75, "Snow-Mist Flash", 1.95, 62, 36, spd=10, crit=9.0, bb=True,
        desc="Featherlight black-hilted katana—cuts almost effortlessly."),
    "sandai_kitetsu": _w("Sandai Kitetsu", "Katana", "Skillful Grade (Cursed)", 105, 70, "Demon Blood Draw", 2.15, 68, 44, crit=15.0, curse="kitetsu_gamble", bb=True,
        desc="Bloodthirsty cursed blade. Insane Crit rate, but bites reckless hands."),
    "seastone_jitte": _w("Nanashaku Seastone Jitte", "Jitte", "Skillful Grade (Navy)", 88, 90, "Kairoseki Pin", 1.80, 55, 46, seastone=True,
        desc="Tipped with solid Seastone—cuts Logia immunity & suppresses DF powers."),

    # === GREAT & SUPREME GRADE LEGENDS ===
    "wado_ichimonji": _w("Wado Ichimonji", "Katana", "Great Grade (21 O Wazamono)", 130, 90, "Oath: Tiger Hunt", 2.15, 72, 52, crit=12.0, bb=True,
        desc="Pure white masterpiece blade of unbreakable resolve."),
    "shusui": _w("Shusui", "Katana", "Great Grade — Kokuto", 160, 999, "1080 Pound Black Phoenix", 2.35, 80, 64, crit=10.0,
        desc="National treasure of Wano—already tempered into an indestructible Black Blade."),
    "enma": _w("Enma", "Katana", "Great Grade (Cursed / Haki Eater)", 205, 100, "King of Hell: Dragon Damnation", 2.80, 95, 78, crit=14.0, curse="enma_drain", bb=True,
        desc="Drains the wielder's Energy forcibly to unleash purple-flame annihilation."),
    "ace_cutlass": _w("Ace", "Cutlass", "Supreme Grade (12 Saijo)", 255, 120, "Divine Departure", 3.05, 105, 88, spd=6, crit=12.0, bb=True,
        desc="Roger's legendary blade—built to channel Supreme Conqueror's shockwaves."),
    "murakumogiri": _w("Murakumogiri", "Naginata", "Supreme Grade (12 Saijo)", 260, 120, "World-Shaker Cleave", 3.05, 110, 94, bb=True,
        desc="Colossal Supreme naginata forged to withstand tremor-shockwaves."),
    "yoru": _w("Yoru (Night)", "Greatsword", "Supreme Grade — Kokuto", 280, 999, "World-Splitter Horizon", 3.20, 115, 96, crit=15.0,
        desc="The strongest Black Blade in history. Slices mountains, glaciers, and fleets."),
}

def get_weapon_atk(weapon_id: str, upgrade: int, is_black_blade: bool, durability: int = 50, max_dur: int = 50) -> int:
    w = WEAPONS.get(weapon_id, WEAPONS["rusty_cutlass"])
    base = w["atk_bonus"] + (upgrade * 14)
    if is_black_blade or "Kokuto" in w["grade"]:
        return int(base * 1.25)
    # Dull edge penalty if durability falls <= 15%
    if max_dur > 0 and (durability / max_dur) <= 0.15:
        base = int(base * 0.85)
    return base