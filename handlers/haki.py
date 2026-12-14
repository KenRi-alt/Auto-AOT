import random
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.haki import (
    BLACK_BLADE_COST,
    BLACK_BLADE_MIN_LV,
    BLACK_BLADE_REQ_KILLS,
    HAKI_BRANCHES,
    HAKI_LORE_LOCKED,
    format_active_haki_guide,
    format_haki_realm_detail,
    get_haki_cost,
    get_req_level,
)
from game.weapons import WEAPONS
from utils.ui_helpers import btn, smart_edit

router = Router()

def haki_guide_kb(is_unlocked: bool) -> InlineKeyboardMarkup:
    rows = [
        [btn("🛡️ Busoshoku", callback_data="haki:det:armament"), btn("👁️ Kenbunshoku", callback_data="haki:det:observation")],
        [btn("👑 Haoshoku", callback_data="haki:det:conqueror"), btn("⚔️ Battle Moves", callback_data="haki:det:active")],
    ]
    if is_unlocked:
        rows.append([btn("🔙 Back to Haki Temple", callback_data="haki:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def haki_menu_data(p: dict) -> tuple[str, InlineKeyboardMarkup]:
    lv, race, refused = p["level"], p["race"], p["refused_fruit"]

    if lv < 60 and not (race == "skypiean" and lv >= 40):
        return f"{HAKI_LORE_LOCKED}\n\n🔒 <b>Your Level:</b> <code>{lv}/60</code>", haki_guide_kb(False)

    discount = "\n<blockquote>🔥 <i>Pure Haki Path: 25% Discount &amp; 100% Conqueror's Guarantee!</i></blockquote>" if refused else ""
    lines = [
        "⚡ <b>𝓗𝓪𝓴𝓲 𝓜𝓪𝓼𝓽𝓮𝓻𝔂 𝓣𝓮𝓶𝓹𝓵𝓮</b>",
        "───────────────",
        f"▸ Pocket: <code>{p['berries']:,} ฿</code>  |  Lv.<code>{lv}</code>{discount}\n",
    ]
    rows = []
    col_map = {"armament": "haki_armament", "observation": "haki_observation", "conqueror": "haki_conqueror"}

    for key, info in HAKI_BRANCHES.items():
        cur = p[col_map[key]]
        lines.append(f"╭─ {info['emoji']} <b>{info['name']}</b> (Realm <code>{cur}/3</code>)")
        if cur > 0:
            lines.append(f"├ {info['tiers'][cur]}")
        if cur < 3:
            nxt = cur + 1
            req = get_req_level(key, nxt, race)
            cost = get_haki_cost(key, nxt, refused)
            if key == "conqueror" and nxt == 1:
                odds = 100 if refused else min(100, 15 + (p.get("conq_pity", 0) * 15))
                lines.append(f"╰ <i>Unlock Realm 1 (Lv.{req}+):</i> <code>{cost:,} ฿</code> (Odds: <code>{odds}%</code>)")
                rows.append([btn(f"👑 Conqueror Trial ({cost:,} ฿)", callback_data="haki:up:conqueror", style="danger")])
            else:
                lines.append(f"╰ <i>Next Realm {nxt} (Lv.{req}+):</i> <code>{cost:,} ฿</code>")
                rows.append([btn(f"{info['emoji']} Train {key.title()} R{nxt}", callback_data=f"haki:up:{key}")])
        else:
            lines.append("╰ <i>MAX REALM MASTERED</i>")
        lines.append("")

    w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
    if w.get("black_blade_eligible") and not p["is_black_blade"]:
        wk = p.get("weapon_kills", 0)
        lines.append(f"🖤 <b>Kokuto Forge ({w['name']}):</b> Lv.{BLACK_BLADE_MIN_LV}+ • Arm R2+ • Kills <code>{wk}/{BLACK_BLADE_REQ_KILLS}</code> • <code>{BLACK_BLADE_COST:,} ฿</code>")
        rows.append([btn("🖤 Forge Black Blade", callback_data="haki:blackblade")])

    rows.append([btn("📖 Detailed Ability Guide", callback_data="haki:det:active")])
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("haki"))
async def cmd_haki(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Train Haki in Private Chat.")
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", message.from_user.id))
    text, kb = haki_menu_data(p)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "haki:menu")
async def cb_haki_menu(callback: CallbackQuery):
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", callback.from_user.id))
    text, kb = haki_menu_data(p)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("haki:det:"))
async def cb_haki_detail(callback: CallbackQuery):
    topic = callback.data.split(":")[2]
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT level, race FROM players WHERE user_id = $1", callback.from_user.id)
    unlocked = bool(p and (p["level"] >= 60 or (p["race"] == "skypiean" and p["level"] >= 40)))
    text = format_active_haki_guide() if topic == "active" else format_haki_realm_detail(topic)
    await smart_edit(callback, text, reply_markup=haki_guide_kb(unlocked))
    await callback.answer()

@router.callback_query(F.data.startswith("haki:up:"))
async def cb_haki_up(callback: CallbackQuery):
    branch, uid = callback.data.split(":")[2], callback.from_user.id
    col_map = {"armament": "haki_armament", "observation": "haki_observation", "conqueror": "haki_conqueror"}
    col = col_map.get(branch)
    if not col:
        return await callback.answer("Invalid branch.", show_alert=True)

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        cur = p[col]
        if cur >= 3:
            return await callback.answer("Already MAX Realm 3!", show_alert=True)
        nxt = cur + 1
        req = get_req_level(branch, nxt, p["race"])
        if p["level"] < req:
            return await callback.answer(f"🔒 Requires Level {req}!", show_alert=True)
        cost = get_haki_cost(branch, nxt, p["refused_fruit"])
        if p["berries"] < cost:
            return await callback.answer(f"💰 Need {cost:,} ฿!", show_alert=True)

        await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", cost, uid)

        if branch == "conqueror" and nxt == 1:
            odds = 100 if p["refused_fruit"] else min(100, 15 + (p.get("conq_pity", 0) * 15))
            if odds < 100 and random.random() * 100 >= odds:
                await conn.execute("UPDATE players SET conq_pity = conq_pity + 1 WHERE user_id = $1", uid)
                p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
                text, kb = haki_menu_data(p_new)
                await smart_edit(callback, f"💨 <b>Your King's Will slumbers...</b> (+15% Odds next attempt!)\n\n{text}", reply_markup=kb)
                return await callback.answer("Trial failed — odds increased!")

            await conn.execute("UPDATE players SET haki_conqueror = 1, conq_pity = 0 WHERE user_id = $1", uid)
            await conn.execute("INSERT INTO world_news (category, headline) VALUES ('haki', $1)", f"SUPREME KING: {p['character_name']} awakened Conqueror's Haki!")
            p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
            text, kb = haki_menu_data(p_new)
            await smart_edit(callback, f"👑⚡ <b>CONQUEROR'S HAKI AWAKENED!</b>\n\n{text}", reply_markup=kb, asset_key="anim_haki_clash")
            return await callback.answer("👑 Haoshoku Awakened!")

        await conn.execute(f"UPDATE players SET {col} = $1 WHERE user_id = $2", nxt, uid)
        p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    text, kb = haki_menu_data(p_new)
    await smart_edit(callback, f"⚡ <b>{HAKI_BRANCHES[branch]['name']} mastered to Realm {nxt}!</b>\n\n{text}", reply_markup=kb)
    await callback.answer(f"Realm {nxt} Unlocked!")

@router.callback_query(F.data == "haki:blackblade")
async def cb_black_blade(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
        if not w.get("black_blade_eligible") or p["is_black_blade"]:
            return await callback.answer("Ineligible.", show_alert=True)
        if p["level"] < BLACK_BLADE_MIN_LV or p["haki_armament"] < 2:
            return await callback.answer(f"🔒 Need Lv.{BLACK_BLADE_MIN_LV}+ & Armament R2+!", show_alert=True)
        if p.get("weapon_kills", 0) < BLACK_BLADE_REQ_KILLS:
            return await callback.answer(f"⚔️ Need {BLACK_BLADE_REQ_KILLS} kills! ({p.get('weapon_kills',0)}/500)", show_alert=True)
        if p["berries"] < BLACK_BLADE_COST:
            return await callback.answer(f"💰 Need {BLACK_BLADE_COST:,} ฿!", show_alert=True)

        await conn.execute("UPDATE players SET berries = berries - $1, is_black_blade = TRUE WHERE user_id = $2", BLACK_BLADE_COST, uid)
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('weapon', $1)", f"KOKUTO FORGED: {p['character_name']} turned {w['name']} into a permanent Black Blade!")
        p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    text, kb = haki_menu_data(p_new)
    await smart_edit(callback, f"🖤⚔️ <b>BLACK BLADE FORGED! {w['name']} is now Unbreakable (+25% ATK)!</b>\n\n{text}", reply_markup=kb)
    await callback.answer("🖤 Kokuto Forged!")