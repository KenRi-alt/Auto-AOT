from game.abil_haki import ACTIVE_HAKI_MOVES

HAKI_LORE_LOCKED = (
    "⚡ <b>𝓣𝓱𝓮 𝓝𝓮𝔀 𝓦𝓸𝓻𝓵𝓭 𝓦𝓪𝓵𝓵 — 𝓦𝓱𝔂 𝓛𝓿. 60?</b>\n"
    "───────────────\n"
    "<blockquote><i>\"In Paradise, blades and Devil Fruits decide battles. In the New World, "
    "Logia Admirals are untouchable and Dragon Scales shatter ordinary steel. Your body "
    "must endure 60 levels of combat before channeling Haki without collapsing!\"</i></blockquote>\n\n"
    "╭─ <b>Three Sovereign Realms</b>\n"
    "├ 🛡️ <b>Busoshoku:</b> Hardens limbs in obsidian steel to strike Logias &amp; pierce Armor.\n"
    "├ 👁️ <b>Kenbunshoku:</b> Senses hidden Host HP &amp; unlocks 10-Second Future Sight.\n"
    "╰ 👑 <b>Haoshoku:</b> King's lightning—triggers Sky-Splits &amp; cancels enemy Future Sight!\n\n"
    "<i>(Skypieans awaken Observation Realm 1 early at Lv. 40 via innate Mantra. Tap below to study every Haki ability!)</i>"
)

HAKI_BRANCHES = {
    "armament": {
        "name": "Busoshoku (Armament)",
        "emoji": "🛡️",
        "req_lv": {1: 60, 2: 75, 3: 92},
        "cost": {1: 500_000, 2: 1_500_000, 3: 4_500_000},
        "tiers": {
            1: (
                "<b>Realm 1 — Koka (Black Hardening):</b>\n"
                "   • <i>Passive:</i> All Strikes &amp; Weapon Arts bypass Logia 10⚡ Reformation and deal full HP damage.\n"
                "   • <i>Unlocks Active:</i> <b>Busoshoku: Koka</b> &amp; <b>Haki Flare Escape</b>."
            ),
            2: (
                "<b>Realm 2 — Emission (No-Touch Flow):</b>\n"
                "   • <i>Passive:</i> Projects Haki slightly ahead of your fist/blade—ignoring close-range Logia Counter-Mist, Flame Flare, &amp; Goro metal recoil.\n"
                "   • <i>Unlocks Active:</i> <b>Busoshoku: Emission</b> (30% Armor Pierce)."
            ),
            3: (
                "<b>Realm 3 — Ryuo (Internal Destruction):</b>\n"
                "   • <i>Passive:</i> Required to forge a permanent <b>Black Blade (Kokuto)</b> at Lv. 80+ (500 Kills).\n"
                "   • <i>Unlocks Active:</i> <b>Busoshoku: Ryuo</b> (100% Armor/Scale Bypass + Block Shatter!)."
            ),
        },
    },
    "observation": {
        "name": "Kenbunshoku (Observation)",
        "emoji": "👁️",
        "req_lv": {1: 60, 2: 75, 3: 94},
        "cost": {1: 500_000, 2: 1_500_000, 3: 4_800_000},
        "tiers": {
            1: (
                "<b>Realm 1 — Aura Sense:</b>\n"
                "   • <i>Passive:</i> +5% Dodge, +8% Accuracy, &amp; senses true HP even behind hidden Biscuit/Armor Hosts."
            ),
            2: (
                "<b>Realm 2 — Intent Read:</b>\n"
                "   • <i>Passive:</i> +10% Dodge &amp; sharpens reads on Boss telegraphs and enemy Heavy windups."
            ),
            3: (
                "<b>Realm 3 — Future Sight (10s Foresight):</b>\n"
                "   • <i>Passive:</i> +15% Dodge (Total). Boosts Mochi-Mochi Morph Dodge to +40%.\n"
                "   • <i>Unlocks Active:</i> <b>Future Sight</b> (2r auto-evade + 1.15x counterstrike!)."
            ),
        },
    },
    "conqueror": {
        "name": "Haoshoku (Conqueror's)",
        "emoji": "👑",
        "req_lv": {1: 70, 2: 86, 3: 102},
        "cost": {1: 2_500_000, 2: 5_500_000, 3: 9_500_000},
        "tiers": {
            1: (
                "<b>Realm 1 — King's Presence:</b>\n"
                "   • <i>Passive:</i> Unlocks Second Wind 1-HP clutch survival &amp; lets you <b>Stand Firm</b> against Big Mom's Soul Pocus.\n"
                "   • <i>Unlocks Active:</i> <b>Haoshoku Blast</b> (Soul Terror + 1.25x AoE)."
            ),
            2: (
                "<b>Realm 2 — Sky-Splitting Pressure:</b>\n"
                "   • <i>Passive:</i> +25% Clash dominance &amp; stronger pressure against lower-WILL foes."
            ),
            3: (
                "<b>Realm 3 — Haoshoku Infusion (ACoC):</b>\n"
                "   • <i>Passive:</i> Black-red lightning mastery.\n"
                "   • <i>Unlocks Active:</i> <b>Haoshoku Infusion</b> (3r: +40% DMG, suppresses enemy Future Sight, &amp; cuts heals by 40%)."
            ),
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

def format_haki_realm_detail(branch: str) -> str:
    h = HAKI_BRANCHES[branch]
    lines = [
        f"{h['emoji']} <b>{h['name'].upper()} — 𝓓𝓮𝓽𝓪𝓲𝓵𝓮𝓭 𝓖𝓾𝓲𝓭𝓮</b>",
        "───────────────",
    ]
    for t in (1, 2, 3):
        lines.append(f"▸ <b>Lv.{h['req_lv'][t]}+ • Cost: <code>{h['cost'][t]:,} ฿</code></b>\n{h['tiers'][t]}\n")

    moves = [m for m in ACTIVE_HAKI_MOVES.values() if m["branch"] == branch]
    if moves:
        lines.append("╭─ <b>Combat Skills Unlocked</b>")
        for i, mv in enumerate(moves):
            pre = "╰" if i == len(moves) - 1 else "├"
            mult_s = f" | {mv['mult']}x DMG" if mv.get("mult") else ""
            dur_s = f" | {mv['duration']}r" if mv.get("duration") else ""
            lines.append(f"{pre} <b>{mv['name']}</b> (T{mv['req_tier']} • <code>{mv['stamina']}⚡</code> • {mv['cooldown']}t CD{dur_s}{mult_s})\n   <i>{mv['desc']}</i>")

    if branch == "conqueror":
        lines.append("\n<blockquote>👑 <i>Pure Haki builds (refused Starter Fruit) get 100% Awakening Odds &amp; 25% Berry Discount!</i></blockquote>")
    return "\n".join(lines)

def format_active_haki_guide() -> str:
    lines = [
        "⚔️ <b>𝓐𝓬𝓽𝓲𝓿𝓮 𝓑𝓪𝓽𝓽𝓵𝓮 𝓗𝓪𝓴𝓲 — 𝓕𝓾𝓵𝓵 𝓜𝓸𝓿𝓮𝓼𝓮𝓽</b>",
        "───────────────",
        "<blockquote><i>All Haki skills draw from your 200⚡ Stamina pool. Dropping to 0⚡ triggers 1-round Exhaustion!</i></blockquote>\n",
    ]
    for hk in ACTIVE_HAKI_MOVES.values():
        mult_s = f" • <b>{hk['mult']}x</b>" if hk.get("mult") else ""
        dur_s = f" • <b>{hk['duration']}r Active</b>" if hk.get("duration") else ""
        lines.append(
            f"▸ <b>{hk['name']}</b> [<i>{hk['branch'].title()} R{hk['req_tier']}</i>]\n"
            f"   Cost: <code>{hk['stamina']}⚡</code> • CD: <code>{hk['cooldown']}t</code>{dur_s}{mult_s}\n"
            f"   <i>{hk['desc']}</i>"
        )
    return "\n".join(lines)