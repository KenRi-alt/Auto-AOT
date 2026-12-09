import html
import json
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.abil_fruits import format_fruit_ledger
from game.fruits import DEVIL_FRUITS
from game.pets import PETS
from game.shops import (
    SHOP_ITEMS,
    SUNDAY_MARKET_FRUITS,
    SUNDAY_WEAPONS,
    is_sunday_utc,
    weapon_upgrade_cost,
)
from game.weapons import WEAPONS, get_weapon_atk
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()

# ==========================
# /shop — REGULAR UTILITY SHOP
# ==========================
def shop_list_kb() -> InlineKeyboardMarkup:
    rows = []
    keys = list(SHOP_ITEMS.keys())
    for i in range(0, len(keys), 2):
        row = [btn(SHOP_ITEMS[k]["name"], callback_data=f"shop:view:{k}") for k in keys[i:i+2]]
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("shop"))
async def cmd_shop(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Visit the merchant in Private Chat: <code>/shop</code>")
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", message.from_user.id) or 0
    text = (
        f"🛒 <b>GRAND LINE MERCHANT</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 Your Pocket: <code>{berries:,} ฿</code>\n\n"
        f"Select an item below to inspect or purchase:"
    )
    await message.answer(text, reply_markup=shop_list_kb())

@router.callback_query(F.data == "shop:list")
async def cb_shop_list(callback: CallbackQuery):
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
    text = (
        f"🛒 <b>GRAND LINE MERCHANT</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 Your Pocket: <code>{berries:,} ฿</code>\n\n"
        f"Select an item below:"
    )
    await smart_edit(callback, text, reply_markup=shop_list_kb())
    await callback.answer()

@router.callback_query(F.data.startswith("shop:view:"))
async def cb_shop_view(callback: CallbackQuery):
    item_id = callback.data.split(":")[2]
    item = SHOP_ITEMS.get(item_id)
    if not item:
        return await callback.answer("Item unavailable.", show_alert=True)
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
        owned = await conn.fetchval(
            "SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2",
            callback.from_user.id, item_id,
        ) or 0

    text = (
        f"📦 <b>{item['name']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ Price: <code>{item['price']:,} ฿</code> each\n"
        f"▸ Owned: <code>{owned}</code>  |  Pocket: <code>{berries:,} ฿</code>\n\n"
        f"<i>{item['desc']}</i>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("💰 Buy x1", callback_data=f"shop:buy:{item_id}:1", style="success"),
            btn("Buy x5", callback_data=f"shop:buy:{item_id}:5"),
        ],
        [btn("🔙 Back to Shop", callback_data="shop:list")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("shop:buy:"))
async def cb_shop_buy(callback: CallbackQuery):
    _, _, item_id, qty_s = callback.data.split(":")
    qty = int(qty_s)
    item = SHOP_ITEMS.get(item_id)
    if not item:
        return await callback.answer("Invalid item.", show_alert=True)
    total = item["price"] * qty
    uid = callback.from_user.id

    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING berries",
            total, uid,
        )
        if not row:
            return await callback.answer(f"💰 Need {total:,} ฿!", show_alert=True)
        await conn.execute(
            """
            INSERT INTO inventory (user_id, item_id, item_type, quantity)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $4
            """,
            uid, item_id, item["type"], qty,
        )
    await callback.answer(f"✅ Purchased {qty}x {item['name']}!", show_alert=True)
    await cb_shop_view(callback)

# ==========================
# /sundayshop — JOKER'S SUNDAY BLACK MARKET
# ==========================
async def is_sunday_open() -> bool:
    if is_sunday_utc():
        return True
    async with db.pool.acquire() as conn:
        val = await conn.fetchval("SELECT value FROM world_state WHERE key = 'sunday_override'")
    if val:
        data = json.loads(val) if isinstance(val, str) else val
        return bool(data.get("open"))
    return False

@router.message(Command("sundayshop"))
async def cmd_sundayshop(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Enter JOKER's Black Market in Private Chat: <code>/sundayshop</code>")

    if not await is_sunday_open():
        return await message.answer(
            "🃏 <b>UNDERWORLD MARKET CLOSED</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "<i>\"Hehehe... come back on SUNDAY (00:00–23:59 UTC) with millions of Berries!\"</i>\n\n"
            "• Sells Logias, Mythical Zoans & Supreme Grade Weapons."
        )

    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", uid) or 0

    rows = []
    for fid in SUNDAY_MARKET_FRUITS:
        f = DEVIL_FRUITS[fid]
        rows.append([btn(f"🍇 {f['name']} ({f['sunday_price']:,} ฿)", callback_data=f"sun:fruit:{fid}")])
    for wid, price in SUNDAY_WEAPONS.items():
        w = WEAPONS[wid]
        rows.append([btn(f"🗡️ {w['name']} ({price:,} ฿)", callback_data=f"sun:weap:{wid}")])

    text = (
        f"🃏 <b>JOKER'S SUNDAY BLACK MARKET</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 Your Pocket: <code>{berries:,} ฿</code>\n"
        f"⚠️ <i>Buying a new Devil Fruit overwrites your current fruit!</i>"
    )
    await send_with_optional_media(
        message.bot,
        message.chat.id,
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        asset_key="loc_sunday_market",
    )

@router.callback_query(F.data.startswith("sun:fruit:"))
async def cb_sun_fruit(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("🃏 Market closed!", show_alert=True)
    fid = callback.data.split(":")[2]
    f = DEVIL_FRUITS[fid]
    text = f"{format_fruit_ledger(fid, 1)}\n\n💰 <b>Black Market Price:</b> <code>{f['sunday_price']:,} ฿</code>"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"💰 BUY {f['name']}", callback_data=f"sun:buy_f:{fid}", style="success")],
        [btn("🔙 Back", callback_data="sun:back")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("sun:weap:"))
async def cb_sun_weap(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("🃏 Market closed!", show_alert=True)
    wid = callback.data.split(":")[2]
    w = WEAPONS[wid]
    price = SUNDAY_WEAPONS[wid]
    text = (
        f"🗡️ <b>{w['name']}</b> [{w['grade']}]\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ Base ATK: <code>+{w['atk_bonus']}</code>\n"
        f"▸ Skill: <b>{w['skill_name']}</b> ({w['skill_mult']}x)\n"
        f"▸ <i>{w['desc']}</i>\n\n"
        f"💰 <b>Price:</b> <code>{price:,} ฿</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"💰 BUY {w['name']}", callback_data=f"sun:buy_w:{wid}", style="success")],
        [btn("🔙 Back", callback_data="sun:back")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "sun:back")
async def cb_sun_back(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market closed.", show_alert=True)
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", uid) or 0
    rows = [
        [btn(f"🍇 {DEVIL_FRUITS[fid]['name']} ({DEVIL_FRUITS[fid]['sunday_price']:,} ฿)", callback_data=f"sun:fruit:{fid}")]
        for fid in SUNDAY_MARKET_FRUITS
    ] + [
        [btn(f"🗡️ {WEAPONS[wid]['name']} ({price:,} ฿)", callback_data=f"sun:weap:{wid}")]
        for wid, price in SUNDAY_WEAPONS.items()
    ]
    await smart_edit(
        callback,
        f"🃏 <b>JOKER'S SUNDAY BLACK MARKET</b>\n━━━━━━━━━━━━━━━━━━━━━\n💰 Pocket: <code>{berries:,} ฿</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()

@router.callback_query(F.data.startswith("sun:buy_f:"))
async def cb_sun_buy_fruit(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("🃏 Market closed!", show_alert=True)
    fid = callback.data.split(":")[2]
    price = DEVIL_FRUITS[fid]["sunday_price"]
    uid = callback.from_user.id

    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "UPDATE players SET berries = berries - $1, fruit_id = $2, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE "
            "WHERE user_id = $3 AND berries >= $1 RETURNING character_name, epithet",
            price, fid, uid,
        )
        if not row:
            return await callback.answer(f"💰 Need {price:,} ฿!", show_alert=True)
        await conn.execute(
            "INSERT INTO world_news (category, headline) VALUES ('market', $1)",
            f"JOKER'S DEAL: {row['epithet']} {row['character_name']} bought {DEVIL_FRUITS[fid]['name']} for {price:,} ฿!",
        )

    await smart_edit(callback, f"🃏 <b>DEAL SEALED!</b>\nYou consumed <b>{DEVIL_FRUITS[fid]['name']}</b>!")
    await callback.answer("🍇 Fruit Acquired!", show_alert=True)

@router.callback_query(F.data.startswith("sun:buy_w:"))
async def cb_sun_buy_weapon(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("🃏 Market closed!", show_alert=True)
    wid = callback.data.split(":")[2]
    price = SUNDAY_WEAPONS[wid]
    uid = callback.from_user.id

    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING character_name",
            price, uid,
        )
        if not row:
            return await callback.answer(f"💰 Need {price:,} ฿!", show_alert=True)
        await conn.execute(
            """
            INSERT INTO inventory (user_id, item_id, item_type, quantity)
            VALUES ($1, $2, 'weapon', 1)
            ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1
            """,
            uid, wid,
        )
        await conn.execute("UPDATE players SET weapon_id = $1, weapon_upgrade = 0 WHERE user_id = $2", wid, uid)

    await smart_edit(callback, f"🗡️ <b>LEGENDARY BLADE PURCHASED & EQUIPPED!</b>\n▸ <b>{WEAPONS[wid]['name']}</b>")
    await callback.answer("🗡️ Weapon Equipped!", show_alert=True)

# ==========================
# /inventory & /forge (Groups + DM)
# ==========================
@router.message(Command("inventory"))
async def cmd_inventory(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        items = await conn.fetch("SELECT item_id, item_type, quantity FROM inventory WHERE user_id = $1 AND quantity > 0", uid)
        pets = await conn.fetch("SELECT pet_id, level FROM player_pets WHERE user_id = $1", uid)

    w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
    w_atk = get_weapon_atk(p["weapon_id"], p["weapon_upgrade"], p["is_black_blade"])
    pet_str = PETS[p["active_pet_id"]]["name"] if p.get("active_pet_id") in PETS else "None"

    grouped = {"weapon": [], "shard": [], "tool": [], "consumable": [], "material": []}
    for it in items:
        grouped.setdefault(it["item_type"], []).append(
            f"• {it['item_id'].replace('_', ' ').title()}: <code>x{it['quantity']}</code>"
        )

    pet_lines = [f"• {PETS[pt['pet_id']]['name']} (Lv.{pt['level']})" for pt in pets if pt["pet_id"] in PETS]
    text = (
        f"🎒 <b>{html.escape(p['character_name'])}'S INVENTORY</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🗡️ <b>Equipped Weapon:</b> {w['name']} (+{p['weapon_upgrade']} • +{w_atk} ATK)\n"
        f"🐾 <b>Active Grind Pet:</b> {pet_str}\n\n"
        f"▸ <b>CONSUMABLES & TOOLS</b>\n" + ("\n".join(grouped["consumable"] + grouped["tool"]) or "• Empty") + "\n\n"
        f"▸ <b>WEAPONS & MATERIALS</b>\n" + ("\n".join(grouped["weapon"] + grouped["material"]) or "• Empty") + "\n\n"
        f"▸ <b>SHARDS</b>\n" + ("\n".join(grouped["shard"]) or "• None yet") + "\n\n"
        f"▸ <b>COMPANION PETS</b>\n" + ("\n".join(pet_lines) or "• None yet (Tame in /explore!)")
    )

    kb = None
    if message.chat.type == "private":
        rows = []
        w_btns = [
            btn(f"Equip {WEAPONS[it['item_id']]['name'][:16]}", callback_data=f"inv:eq_w:{it['item_id']}")
            for it in items if it["item_type"] == "weapon" and it["item_id"] in WEAPONS and it["item_id"] != p["weapon_id"]
        ]
        if w_btns:
            rows.append(w_btns[:2])
        p_btns = [
            btn(f"🐾 {PETS[pt['pet_id']]['name'][:14]}", callback_data=f"inv:eq_p:{pt['pet_id']}")
            for pt in pets if pt["pet_id"] in PETS and pt["pet_id"] != p.get("active_pet_id")
        ]
        if p_btns:
            rows.append(p_btns[:2])
        if rows:
            kb = InlineKeyboardMarkup(inline_keyboard=rows)

    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("inv:eq_w:"))
async def cb_equip_weapon(callback: CallbackQuery):
    wid = callback.data.split(":")[2]
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        has_it = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2", uid, wid)
        if not has_it:
            return await callback.answer("Not in inventory.", show_alert=True)
        await conn.execute("UPDATE players SET weapon_id = $1, weapon_upgrade = 0 WHERE user_id = $2", wid, uid)
    await callback.answer(f"🗡️ Equipped {WEAPONS[wid]['name']}!", show_alert=True)

@router.callback_query(F.data.startswith("inv:eq_p:"))
async def cb_equip_pet(callback: CallbackQuery):
    pid = callback.data.split(":")[2]
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET active_pet_id = $1 WHERE user_id = $2", pid, uid)
    await callback.answer(f"🐾 {PETS[pid]['name']} set as active grind companion!", show_alert=True)

@router.message(Command("forge"))
async def cmd_forge(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Upgrade your weapons in Private Chat: <code>/forge</code>")

    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0

    w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
    upg = p["weapon_upgrade"]
    if upg >= 15:
        return await message.answer(f"⚒️ <b>{w['name']}</b> is already at MAX upgrade (<code>+15</code>)!")

    b_cost, s_cost = weapon_upgrade_cost(upg)
    cur_atk = get_weapon_atk(p["weapon_id"], upg, p["is_black_blade"])
    nxt_atk = get_weapon_atk(p["weapon_id"], upg + 1, p["is_black_blade"])

    text = (
        f"⚒️ <b>BLACKSMITH FORGE</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🗡️ Weapon: <b>{w['name']}</b> (<code>+{upg} → +{upg+1}</code>)\n"
        f"⚔️ Bonus ATK: <code>+{cur_atk} → +{nxt_atk}</code>\n\n"
        f"▸ Cost: <code>{b_cost:,} ฿</code> + <code>{s_cost}x Whetstone</code>\n"
        f"▸ Owned: <code>{p['berries']:,} ฿</code> | <code>{stones}x Whetstones</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"⚒️ Upgrade to +{upg+1}", callback_data="frg:up", style="success")]
    ])
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "frg:up")
async def cb_forge_up(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        upg = p["weapon_upgrade"]
        if upg >= 15:
            return await callback.answer("Already MAX +15!", show_alert=True)
        b_cost, s_cost = weapon_upgrade_cost(upg)
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
        if p["berries"] < b_cost or stones < s_cost:
            return await callback.answer(f"Need {b_cost:,} ฿ & {s_cost}x Whetstones!", show_alert=True)

        async with conn.transaction():
            await conn.execute("UPDATE players SET berries = berries - $1, weapon_upgrade = weapon_upgrade + 1 WHERE user_id = $2", b_cost, uid)
            await conn.execute("UPDATE inventory SET quantity = quantity - $1 WHERE user_id = $2 AND item_id = 'whetstone'", s_cost, uid)

    await smart_edit(callback, f"✨ <b>FORGE SUCCESS!</b> Your weapon is now <code>+{upg + 1}</code>!")
    await callback.answer("⚒️ Upgraded!")