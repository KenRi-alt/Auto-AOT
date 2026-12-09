import random
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.abil_fruits import format_fruit_ledger
from game.fruits import DEVIL_FRUITS, FRUIT_TIER_EXP, STARTER_FRUIT_IDS
from game.pets import PETS
from utils.ui_helpers import btn, smart_edit

router = Router()

def get_shard_drop_rate(player: dict) -> float:
    base = 0.005  # 0.50%
    if player.get("active_pet_id") == "baby_sea_king":
        base *= PETS["baby_sea_king"]["base_buffs"]["shard_luck_mult"]
    return base

async def build_fruit_menu(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        shards = await conn.fetch(
            "SELECT item_id, quantity FROM inventory WHERE user_id = $1 AND item_type = 'shard' AND quantity > 0",
            uid,
        )

    rate_pct = get_shard_drop_rate(p) * 100
    focus = p["active_shard_focus"]
    focus_qty = 0
    if focus:
        for s in shards:
            if s["item_id"] == f"shard_{focus}":
                focus_qty = s["quantity"]
                break

    focus_name = DEVIL_FRUITS[focus]["name"] if focus and focus in DEVIL_FRUITS else None
    magnet_block = (
        f"🧲 <b>Active Shard Magnet:</b> {focus_name} (<code>{focus_qty}/50</code>)\n"
        f"📊 <b>Drop Rate:</b> <code>{rate_pct:.2f}%</code> <i>(Locks drops to this shard!)</i>"
        if focus_name
        else f"🧲 <b>Active Shard Magnet:</b> None (Will auto-lock onto your next Shard drop!)\n📊 <b>Base Shard Rate:</b> <code>{rate_pct:.2f}%</code>"
    )

    buttons = []

    # 1. If already ate a Devil Fruit
    if p["fruit_id"] and p["fruit_id"] in DEVIL_FRUITS:
        f = DEVIL_FRUITS[p["fruit_id"]]
        tier = max(1, p["fruit_tier"])
        next_exp = FRUIT_TIER_EXP.get(tier + 1, "MAX")
        text = (
            f"{format_fruit_ledger(p['fruit_id'], tier)}\n"
            f"✨ <b>Mastery Tier:</b> <code>{tier}/5</code> (EXP: <code>{p['fruit_exp']:,}/{next_exp}</code>)\n\n"
            f"{magnet_block}"
        )
    # 2. Level < 25
    elif p["level"] < 25:
        text = (
            f"🍇 <b>DEVIL FRUIT ENCYCLOPEDIA</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔒 Reach <b>Level 25</b> to trigger your <b>1-of-3 Starter Devil Fruit Draft</b>!\n\n"
            f"{magnet_block}"
        )
    # 3. Level 25+ & Rejected or Ready to Draft!
    else:
        draft = p["fruit_draft_options"]
        if not draft:
            draft = random.sample(STARTER_FRUIT_IDS, 3)
            async with db.pool.acquire() as conn:
                await conn.execute("UPDATE players SET fruit_draft_options = $1 WHERE user_id = $2", draft, uid)

        if p["refused_fruit"]:
            text = (
                f"🚫 <b>FRUITLESS PATH ACTIVE (+25% Pure Haki Bonus at Lv. 60)</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"You threw your draft overboard—but your 3 starter fruits remain available below if you ever change your mind.\n\n"
                f"{magnet_block}"
            )
        else:
            text = (
                f"🍇 <b>LV. 25 FATEFUL DRAFT — PICK 1 OF 3</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"Inspect each fruit below and consume <b>1</b>—or <b>Reject All</b> to walk the Fruitless Haki path!\n\n"
                f"{magnet_block}"
            )

        for fid in draft:
            buttons.append([btn(f"🍇 Inspect {DEVIL_FRUITS[fid]['name']}", callback_data=f"fruit:inspect:{fid}")])
        if not p["refused_fruit"]:
            buttons.append([btn("🌊 Reject All (Stay Fruitless)", callback_data="fruit:reject")])

    # Shard Magnet & Forge controls
    if focus_name:
        row = [btn("❌ Clear Shard Magnet", callback_data="fruit:clear_magnet")]
        if focus_qty >= 50:
            row.append(btn("⚒️ FORGE FRUIT (50/50)", callback_data=f"fruit:forge:{focus}", style="success"))
        buttons.append(row)

    if shards:
        shard_list = "\n".join(
            f"• {s['item_id'].replace('shard_','').replace('_',' ').title()}: <code>{s['quantity']}/50</code>"
            for s in shards
        )
        text += f"\n\n💎 <b>YOUR MYTHICAL SHARDS</b>\n{shard_list}"

    return text, InlineKeyboardMarkup(inline_keyboard=buttons)

@router.message(Command("fruit"))
async def cmd_fruit(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Manage your Devil Fruit & Shards in Private Chat.")
    text, kb = await build_fruit_menu(message.from_user.id)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("fruit:inspect:"))
async def cb_fruit_inspect(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    if fid not in DEVIL_FRUITS:
        return await callback.answer("Unknown fruit.", show_alert=True)
    text = format_fruit_ledger(fid, 1)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"🍽️ Eat {DEVIL_FRUITS[fid]['name']}", callback_data=f"fruit:eat:{fid}", style="success")],
        [btn("🔙 Back to Draft", callback_data="fruit:menu")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "fruit:menu")
async def cb_fruit_menu(callback: CallbackQuery):
    text, kb = await build_fruit_menu(callback.from_user.id)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("fruit:eat:"))
async def cb_fruit_eat(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT level, fruit_id, fruit_draft_options FROM players WHERE user_id = $1", uid)
        if not p or p["level"] < 25 or p["fruit_id"] is not None or fid not in (p["fruit_draft_options"] or []):
            return await callback.answer("❌ Cannot consume this fruit right now.", show_alert=True)

        await conn.execute(
            "UPDATE players SET fruit_id = $1, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE WHERE user_id = $2",
            fid, uid,
        )
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, f"🍽️ <b>You swallowed the {DEVIL_FRUITS[fid]['name']}!</b>\n\n{text}", reply_markup=kb)
    await callback.answer("🍇 Devil Fruit Power Awakened!")

@router.callback_query(F.data == "fruit:reject")
async def cb_fruit_reject(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET refused_fruit = TRUE WHERE user_id = $1 AND fruit_id IS NULL", uid)
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer("🌊 Pure Haki path selected! You can still reclaim in /fruit anytime.")

@router.callback_query(F.data == "fruit:clear_magnet")
async def cb_clear_magnet(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET active_shard_focus = NULL WHERE user_id = $1", uid)
    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer("🧲 Shard Magnet cleared! Next shard drop will roll randomly.")

@router.callback_query(F.data.startswith("fruit:forge:"))
async def cb_forge_shard_fruit(callback: CallbackQuery):
    fid = callback.data.split(":")[2]
    uid = callback.from_user.id
    if fid not in DEVIL_FRUITS:
        return await callback.answer("Invalid fruit.", show_alert=True)

    async with db.pool.acquire() as conn:
        qty = await conn.fetchval(
            "SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2",
            uid, f"shard_{fid}",
        ) or 0
        if qty < 50:
            return await callback.answer(f"Need 50 shards! You have {qty}/50.", show_alert=True)

        await conn.execute(
            "UPDATE inventory SET quantity = quantity - 50 WHERE user_id = $1 AND item_id = $2",
            uid, f"shard_{fid}",
        )
        await conn.execute(
            "UPDATE players SET fruit_id = $1, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE, active_shard_focus = NULL WHERE user_id = $2",
            fid, uid,
        )
        await conn.execute(
            "INSERT INTO world_news (category, headline) VALUES ('fruit', $1)",
            f"A player forged the legendary {DEVIL_FRUITS[fid]['name']} from 50 Shards!",
        )

    text, kb = await build_fruit_menu(uid)
    await smart_edit(callback, f"🌟 <b>MYTHICAL FORGE COMPLETE!</b>\nYou consumed <b>{DEVIL_FRUITS[fid]['name']}</b>!\n\n{text}", reply_markup=kb)
    await callback.answer("🌟 Mythical Fruit Forged!")