import random
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.abil_fruits import format_fruit_ledger
from game.fruits import DEVIL_FRUITS, FRUIT_TIER_EXP, SHARD_FRUIT_IDS, STARTER_FRUIT_IDS
from game.pets import PETS, get_pet_scaled_bonuses
from utils.ui_helpers import btn, smart_edit

router = Router()

def get_shard_drop_rate(player: dict, pet_lv: int = 1) -> float:
    base = 0.005  # 0.50%
    if player.get("active_pet_id") == "baby_sea_king":
        buffs = get_pet_scaled_bonuses("baby_sea_king", pet_lv)
        base *= buffs.get("shard_luck_mult", 1.50)
    return base

async def build_fruit_menu(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        shards = await conn.fetch(
            "SELECT item_id, quantity FROM inventory WHERE user_id = $1 AND item_type = 'shard' AND quantity > 0",
            uid,
        )
        cores = await conn.fetchval(
            "SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'awakening_core'",
            uid,
        ) or 0
        pet_lv = 1
        if p.get("active_pet_id"):
            pet_lv = await conn.fetchval(
                "SELECT level FROM player_pets WHERE user_id = $1 AND pet_id = $2 LIMIT 1",
                uid, p["active_pet_id"],
            ) or 1

    rate_pct = get_shard_drop_rate(p, pet_lv) * 100
    focus = p["active_shard_focus"]
    focus_qty = next((s["quantity"] for s in shards if s["item_id"] == f"shard_{focus}"), 0) if focus else 0
    focus_name = DEVIL_FRUITS[focus]["name"] if focus and focus in DEVIL_FRUITS else None

    magnet_block = (
        f"🧲 <b>Active Shard Magnet:</b> {focus_name} (<code>{focus_qty}/50</code>)\n"
        f"📊 <b>Effective Rate:</b> <code>{rate_pct:.2f}%</code>"
        if focus_name
        else f"🧲 <b>Active Shard Magnet:</b> None <i>(Auto-locks onto your next Shard drop)</i>\n📊 <b>Base Rate:</b> <code>{rate_pct:.2f}%</code>"
    )
    buttons = []

    if p["fruit_id"] and p["fruit_id"] in DEVIL_FRUITS:
        tier = max(1, p["fruit_tier"])
        next_exp = FRUIT_TIER_EXP.get(tier + 1, "MAX")
        text = (
            f"{format_fruit_ledger(p['fruit_id'], tier)}\n\n"
            f"✨ <b>Mastery:</b> Tier <code>{tier}/5</code> (EXP: <code>{p['fruit_exp']:,}/{next_exp}</code>) • 💎 Cores: <code>{cores}</code>"
        )
        if p.get("fruit_id_2") and p["fruit_id_2"] in DEVIL_FRUITS:
            f2 = DEVIL_FRUITS[p["fruit_id_2"]]
            text += f"\n🌑 <b>2nd Fruit (Dual Anomaly):</b> {f2['name']} (Tier <code>{p['fruit_tier_2']}/5</code>)"

        text += f"\n\n{magnet_block}"
        if tier == 4 and p["fruit_exp"] >= FRUIT_TIER_EXP[5]:
            buttons.append([btn("🌟 AWAKEN TIER 5 (1 Core + 1M ฿)", callback_data="fruit:awaken5", style="danger")])
    elif p["level"] < 25:
        text = (
            f"🍇 <b>DEVIL FRUIT ENCYCLOPEDIA</b>\n"
            f"<blockquote><i>Reach Level 25 to unlock your fateful 1-of-3 Starter Fruit Draft.</i></blockquote>\n\n"
            f"{magnet_block}"
        )
    else:
        draft = p["fruit_draft_options"]
        if not draft:
            draft = random.sample(STARTER_FRUIT_IDS, 3)
            async with db.pool.acquire() as conn:
                await conn.execute("UPDATE players SET fruit_draft_options = $1 WHERE user_id = $2", draft, uid)

        if p["refused_fruit"]:
            text = (
                f"🚫 <b>PURE HAKI PATH ACTIVE</b>\n"
                f"<blockquote><i>100% Guaranteed Conqueror's Haki & 25% Haki Discount! You may still reclaim one of your 3 starter fruits below anytime.</i></blockquote>\n\n"
                f"{magnet_block}"
            )
        else:
            text = (
                f"🍇 <b>LV. 25 FATEFUL DRAFT — CHOOSE 1 OF 3</b>\n"
                f"<blockquote><i>Inspect each fruit and eat ONE—or Reject All for a guaranteed Conqueror's Haki path!</i></blockquote>\n\n"
                f"{magnet_block}"
            )

        for fid in draft:
            buttons.append([btn(f"🍇 Inspect {DEVIL_FRUITS[fid]['name']}", callback_data=f"fruit:inspect:{fid}")])
        if not p["refused_fruit"]:
            buttons.append([btn("🌊 Reject All (Pure Haki)", callback_data="fruit:reject")])

    if focus_name:
        row = [btn("❌ Clear Magnet", callback_data="fruit:clear_magnet")]
        if focus_qty >= 50:
            row.append(btn("⚒️ FORGE FRUIT (50/50)", callback_data=f"fruit:forge:{focus}", style="success"))
        buttons.append(row)

    if shards:
        shard_list = "\n".join(f"• {s['item_id'].replace('shard_','').replace('_',' ').title()}: <code>{s['quantity']}/50</code>" for s in shards)
        text += f"\n\n💎 <b>MYTHICAL SHARDS</b>\n{shard_list}"

    return text, InlineKeyboardMarkup(inline_keyboard=buttons)

@router.message(Command("fruit"))
async def cmd_fruit(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Manage your Devil Fruit in Private Chat.")
    text, kb = await build_fruit_menu(message.from_user.id)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("fruit:inspect:"))
async def cb_fruit_inspect(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    if fid not in DEVIL_FRUITS:
        return await callback.answer("Unknown fruit.", show_alert=True)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"🍽️ Eat {DEVIL_FRUITS[fid]['name']}", callback_data=f"fruit:eat:{fid}", style="success")],
        [btn("🔙 Back", callback_data="fruit:menu")],
    ])
    await smart_edit(callback, format_fruit_ledger(fid, 1), reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "fruit:menu")
async def cb_fruit_menu(callback: CallbackQuery):
    text, kb = await build_fruit_menu(callback.from_user.id)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("fruit:eat:"))
async def cb_fruit_eat(callback: CallbackQuery):
    fid, uid = callback.data.split(":")[2], callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT level, fruit_id, fruit_draft_options FROM players WHERE user_id = $1", uid)
        if not p or p["level"] < 25 or p["fruit_id"] is not None or fid not in (p["fruit_draft_options"] or []):
            return await callback.answer("❌ Cannot consume this fruit.", show_alert=True)
        await conn.execute(
            "UPDATE players SET fruit_id = $1, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE WHERE user_id = $2",
            fid, uid,
        )
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, f"🍽️ <b>Swallowed {DEVIL_FRUITS[fid]['name']}!</b>\n\n{text}", reply_markup=kb)
    await callback.answer("🍇 Fruit Power Awakened!")

@router.callback_query(F.data == "fruit:reject")
async def cb_fruit_reject(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET refused_fruit = TRUE WHERE user_id = $1 AND fruit_id IS NULL", uid)
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer("🌊 Pure Haki path selected!")

@router.callback_query(F.data == "fruit:clear_magnet")
async def cb_clear_magnet(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET active_shard_focus = NULL WHERE user_id = $1", uid)
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer("🧲 Magnet cleared!")

@router.callback_query(F.data == "fruit:awaken5")
async def cb_awaken_tier5(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT berries, fruit_id, fruit_tier, fruit_exp, character_name FROM players WHERE user_id = $1", uid)
        cores = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'awakening_core'", uid) or 0
        if not p or p["fruit_tier"] != 4 or p["fruit_exp"] < FRUIT_TIER_EXP[5]:
            return await callback.answer("🔒 Requires Tier 4 & 32,000 Fruit EXP!", show_alert=True)
        if cores < 1 or p["berries"] < 1_000_000:
            return await callback.answer("💎 Need 1x Awakening Core & 1,000,000 ฿!", show_alert=True)
        async with conn.transaction():
            await conn.execute("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'awakening_core'", uid)
            await conn.execute("UPDATE players SET berries = berries - 1000000, fruit_tier = 5 WHERE user_id = $1", uid)
            await conn.execute(
                "INSERT INTO world_news (category, headline) VALUES ('fruit', $1)",
                f"AWAKENING: {p['character_name']} achieved Tier 5 Awakening on {DEVIL_FRUITS[p['fruit_id']]['name']}!",
            )
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, f"🌟 <b>TIER 5 AWAKENING ACHIEVED!</b>\n\n{text}", reply_markup=kb, asset_key="anim_gear_awakening")
    await callback.answer("🌟 AWAKENED!", show_alert=True)

@router.callback_query(F.data.startswith("fruit:forge:"))
async def cb_forge_shard_fruit(callback: CallbackQuery):
    fid, uid = callback.data.split(":")[2], callback.from_user.id
    if fid not in DEVIL_FRUITS:
        return await callback.answer("Invalid fruit.", show_alert=True)

    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT fruit_id, fruit_id_2, character_name FROM players WHERE user_id = $1", uid)
        qty = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2", uid, f"shard_{fid}") or 0
        if qty < 50:
            return await callback.answer(f"Need 50 shards! ({qty}/50)", show_alert=True)
        if p["fruit_id"] and not (p["fruit_id"] == "yami_yami" and p["fruit_id_2"] is None):
            return await callback.answer("⚠️ Use /purgefruit first before eating a forged fruit!", show_alert=True)

        col_sql = "fruit_id_2 = $1, fruit_tier_2 = 1, fruit_exp_2 = 0" if p["fruit_id"] == "yami_yami" else "fruit_id = $1, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE"
        async with conn.transaction():
            await conn.execute("UPDATE inventory SET quantity = quantity - 50 WHERE user_id = $1 AND item_id = $2", uid, f"shard_{fid}")
            await conn.execute(f"UPDATE players SET {col_sql}, active_shard_focus = NULL WHERE user_id = $2", fid, uid)
            await conn.execute("INSERT INTO world_news (category, headline) VALUES ('fruit', $1)", f"MYTHIC FORGE: {p['character_name']} forged {DEVIL_FRUITS[fid]['name']} from 50 Shards!")

    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, f"🌟 <b>FORGED & CONSUMED: {DEVIL_FRUITS[fid]['name']}!</b>\n\n{text}", reply_markup=kb)
    await callback.answer("🌟 Mythical Fruit Forged!")