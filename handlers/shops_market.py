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

SHOP_CATEGORIES = {
    "cons": ("🍖 Consumables", ["sea_meat", "super_cola"]),
    "bait": ("🕸️ Pet Bait", ["beast_lure", "prime_bait", "soul_treat", "seastone_cage"]),
    "gear": ("⚒️ Gear & Baskets", ["whetstone", "fruit_basket"]),
}

# ==========================
# TABBED /shop
# ==========================
def render_shop_tab(cat: str, berries: int) -> tuple[str, InlineKeyboardMarkup]:
    title, item_ids = SHOP_CATEGORIES.get(cat, SHOP_CATEGORIES["cons"])
    lines = [
        f"┏━━ 🛒 <b>GRAND LINE MERCHANT — {title.upper()}</b> ━━┓",
        f"◈ <b>Pocket:</b> <code>{berries:,} ฿</code>\n",
    ]
    rows = []
    item_btns = []
    for iid in item_ids:
        it = SHOP_ITEMS[iid]
        lines.append(f"• <b>{it['name']}</b> — <code>{it['price']:,} ฿</code>\n  <i>{it['desc']}</i>")
        item_btns.append(btn(it["name"], callback_data=f"shop:view:{iid}:{cat}"))

    for i in range(0, len(item_btns), 2):
        rows.append(item_btns[i:i+2])

    rows.append([
        btn("🍖 Consumables", callback_data="shop:tab:cons"),
        btn("🕸️ Pet Bait", callback_data="shop:tab:bait"),
        btn("⚒️ Gear", callback_data="shop:tab:gear"),
    ])
    lines.append("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("shop"))
async def cmd_shop(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Visit the merchant in Private Chat: <code>/shop</code>")
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", message.from_user.id) or 0
    text, kb = render_shop_tab("cons", berries)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("shop:tab:"))
async def cb_shop_tab(callback: CallbackQuery):
    cat = callback.data.split(":")[2]
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
    text, kb = render_shop_tab(cat, berries)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("shop:view:"))
async def cb_shop_view(callback: CallbackQuery):
    _, _, item_id, cat = callback.data.split(":")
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
        f"┏━━ 📦 <b>{item['name'].upper()}</b> ━━┓\n"
        f"◈ Price: <code>{item['price']:,} ฿</code> each\n"
        f"◈ Owned: <code>{owned}</code>  |  Pocket: <code>{berries:,} ฿</code>\n\n"
        f"<i>{item['desc']}</i>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("💰 Buy x1", callback_data=f"shop:buy:{item_id}:1:{cat}", style="success"),
            btn("Buy x5", callback_data=f"shop:buy:{item_id}:5:{cat}"),
        ],
        [btn("🔙 Back to Category", callback_data=f"shop:tab:{cat}")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("shop:buy:"))
async def cb_shop_buy(callback: CallbackQuery):
    _, _, item_id, qty_s, cat = callback.data.split(":")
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
    callback.data = f"shop:view:{item_id}:{cat}"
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
            "<i>\"Come back on SUNDAY (00:00–23:59 UTC) with millions of Berries!\"</i>"
        )
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", uid) or 0

    rows = [
        [btn(f"🍇 {DEVIL_FRUITS[fid]['name']} ({DEVIL_FRUITS[fid]['sunday_price']:,} ฿)", callback_data=f"sun:fruit:{fid}")]
        for fid in SUNDAY_MARKET_FRUITS
    ] + [
        [btn(f"🗡️ {WEAPONS[wid]['name']} ({price:,} ฿)", callback_data=f"sun:weap:{wid}")]
        for wid, price in SUNDAY_WEAPONS.items()
    ]
    text = (
        f"🃏 <b>JOKER'S SUNDAY BLACK MARKET</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 Pocket: <code>{berries:,} ฿</code>\n"
        f"⚠️ <i>Buying a new Fruit overwrites your current Fruit!</i>"
    )
    await send_with_optional_media(
        message.bot, message.chat.id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), asset_key="loc_sunday_market"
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
    w, price = WEAPONS[wid], SUNDAY_WEAPONS[wid]
    text = (
        f"🗡️ <b>{w['name']}</b> [{w['grade']}]\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ ATK: <code>+{w['atk_bonus']}</code> | Skill: <b>{w['skill_name']}</b> ({w['skill_mult']}x)\n"
        f"▸ <i>{w['desc']}</i>\n\n💰 <b>Price:</b> <code>{price:,} ฿</code>"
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
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
    rows = [
        [btn(f"🍇 {DEVIL_FRUITS[fid]['name']} ({DEVIL_FRUITS[fid]['sunday_price']:,} ฿)", callback_data=f"sun:fruit:{fid}")]
        for fid in SUNDAY_MARKET_FRUITS
    ] + [
        [btn(f"🗡️ {WEAPONS[wid]['name']} ({price:,} ฿)", callback_data=f"sun:weap:{wid}")]
        for wid, price in SUNDAY_WEAPONS.items()
    ]
    await smart_edit(callback, f"🃏 <b>JOKER'S SUNDAY BLACK MARKET</b>\n💰 Pocket: <code>{berries:,} ฿</code>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()

@router.callback_query(F.data.startswith("sun:buy_f:"))
async def cb_sun_buy_fruit(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market closed!", show_alert=True)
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
            f"JOKER'S DEAL: {row['epithet']} {row['character_name']} bought {DEVIL_FRUITS[fid]['name']}!",
        )
    await smart_edit(callback, f"🃏 <b>DEAL SEALED!</b> You consumed <b>{DEVIL_FRUITS[fid]['name']}</b>!")
    await callback.answer("🍇 Fruit Acquired!", show_alert=True)

@router.callback_query(F.data.startswith("sun:buy_w:"))
async def cb_sun_buy_weapon(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market closed!", show_alert=True)
    wid = callback.data.split(":")[2]
    price, uid = SUNDAY_WEAPONS[wid], callback.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING character_name", price, uid)
        if not row:
            return await callback.answer(f"💰 Need {price:,} ฿!", show_alert=True)
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'weapon', 1) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
            uid, wid,
        )
        await conn.execute("UPDATE players SET weapon_id = $1, weapon_upgrade = 0 WHERE user_id = $2", wid, uid)
    await smart_edit(callback, f"🗡️ <b>PURCHASED & EQUIPPED:</b> {WEAPONS[wid]['name']}!")
    await callback.answer("🗡️ Equipped!", show_alert=True)

# ==========================
# TABBED /inventory
# ==========================
async def render_inventory_tab(uid: int, tab: str, is_dm: bool) -> tuple[str, InlineKeyboardMarkup]:
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        items = await conn.fetch("SELECT item_id, item_type, quantity FROM inventory WHERE user_id = $1 AND quantity > 0", uid)
        pets = await conn.fetch("SELECT pet_id, level FROM player_pets WHERE user_id = $1", uid)

    header = f"┏━━ 🎒 <b>{html.escape(p['character_name'].upper())}'S BAG</b> ━━┓\n"
    rows = []

    if tab == "weap":
        w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
        w_atk = get_weapon_atk(p["weapon_id"], p["weapon_upgrade"], p["is_black_blade"])
        owned_w = [it for it in items if it["item_type"] == "weapon" and it["item_id"] in WEAPONS]
        lines = [f"◈ <b>Equipped:</b> {w['name']} (+{p['weapon_upgrade']} • +{w_atk} ATK)\n"]
        lines += [f"• <b>{WEAPONS[it['item_id']]['name']}</b> (x{it['quantity']})" for it in owned_w] or ["• Only starter weapon."]
        if is_dm:
            eq_btns = [btn(f"Equip {WEAPONS[it['item_id']]['name'][:14]}", callback_data=f"inv:eq_w:{it['item_id']}") for it in owned_w if it["item_id"] != p["weapon_id"]]
            for i in range(0, len(eq_btns), 2):
                rows.append(eq_btns[i:i+2])
    elif tab == "shard":
        shards = [it for it in items if it["item_type"] == "shard"]
        focus = p["active_shard_focus"]
        lines = [f"◈ <b>Shard Magnet:</b> {DEVIL_FRUITS[focus]['name'] if focus in DEVIL_FRUITS else 'None'}\n"]
        lines += [f"• 💎 {it['item_id'].replace('shard_','').replace('_',' ').title()}: <code>{it['quantity']}/50</code>" for it in shards] or ["• No Shards found yet (0.5% in Paradise/New World!)."]
    elif tab == "pet":
        cur_pet = PETS[p["active_pet_id"]]["name"] if p.get("active_pet_id") in PETS else "None"
        lines = [f"◈ <b>Active Grind Pet:</b> {cur_pet}\n"]
        lines += [f"• 🐾 {PETS[pt['pet_id']]['name']} (Lv.{pt['level']})" for pt in pets if pt["pet_id"] in PETS] or ["• None yet! Tame wild pets in /explore."]
        if is_dm:
            p_btns = [btn(f"🐾 {PETS[pt['pet_id']]['name'][:14]}", callback_data=f"inv:eq_p:{pt['pet_id']}") for pt in pets if pt["pet_id"] in PETS and pt["pet_id"] != p.get("active_pet_id")]
            for i in range(0, len(p_btns), 2):
                rows.append(p_btns[i:i+2])
    else:  # 'bag' consumables, tools, materials
        bag_items = [it for it in items if it["item_type"] in ("consumable", "tool", "material", "refund")]
        lines = [f"• <b>{it['item_id'].replace('_',' ').title()}</b>: <code>x{it['quantity']}</code>" for it in bag_items[:12]] or ["• Bag is empty. Visit /shop!"]

    rows.append([
        btn("🎒 Items", callback_data=f"inv:tab:{uid}:bag"),
        btn("🗡️ Weapons", callback_data=f"inv:tab:{uid}:weap"),
        btn("💎 Shards", callback_data=f"inv:tab:{uid}:shard"),
        btn("🐾 Pets", callback_data=f"inv:tab:{uid}:pet"),
    ])
    text = header + "\n".join(lines) + "\n┗━━━━━━━━━━━━━━━━━━━━━━┛"
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("inventory"))
async def cmd_inventory(message: Message):
    text, kb = await render_inventory_tab(message.from_user.id, "bag", message.chat.type == "private")
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("inv:tab:"))
async def cb_inv_tab(callback: CallbackQuery):
    _, _, uid_s, tab = callback.data.split(":")
    uid = int(uid_s)
    if callback.from_user.id != uid:
        return await callback.answer("Open your own /inventory!", show_alert=True)
    text, kb = await render_inventory_tab(uid, tab, callback.message.chat.type == "private")
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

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
    text, kb = await render_inventory_tab(uid, "weap", True)
    await smart_edit(callback, text, reply_markup=kb)

@router.callback_query(F.data.startswith("inv:eq_p:"))
async def cb_equip_pet(callback: CallbackQuery):
    pid = callback.data.split(":")[2]
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET active_pet_id = $1 WHERE user_id = $2", pid, uid)
    await callback.answer(f"🐾 {PETS[pid]['name']} equipped!", show_alert=True)
    text, kb = await render_inventory_tab(uid, "pet", True)
    await smart_edit(callback, text, reply_markup=kb)

@router.message(Command("forge"))
async def cmd_forge(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Upgrade weapons in Private Chat: <code>/forge</code>")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
    w, upg = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"]), p["weapon_upgrade"]
    if upg >= 15:
        return await message.answer(f"⚒️ <b>{w['name']}</b> is at MAX (<code>+15</code>)!")
    b_cost, s_cost = weapon_upgrade_cost(upg)
    text = (
        f"⚒️ <b>BLACKSMITH FORGE</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"🗡️ <b>{w['name']}</b> (<code>+{upg} → +{upg+1}</code>) • ATK: <code>+{get_weapon_atk(p['weapon_id'], upg, p['is_black_blade'])} → +{get_weapon_atk(p['weapon_id'], upg+1, p['is_black_blade'])}</code>\n"
        f"▸ Cost: <code>{b_cost:,} ฿</code> + <code>{s_cost}x Whetstone</code> (Have: <code>{stones}</code>)"
    )
    await message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn(f"⚒️ Upgrade +{upg+1}", callback_data="frg:up", style="success")]]))

@router.callback_query(F.data == "frg:up")
async def cb_forge_up(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        upg = p["weapon_upgrade"]
        if upg >= 15:
            return await callback.answer("Already MAX!", show_alert=True)
        b_cost, s_cost = weapon_upgrade_cost(upg)
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
        if p["berries"] < b_cost or stones < s_cost:
            return await callback.answer(f"Need {b_cost:,} ฿ & {s_cost}x Whetstones!", show_alert=True)
        async with conn.transaction():
            await conn.execute("UPDATE players SET berries = berries - $1, weapon_upgrade = weapon_upgrade + 1 WHERE user_id = $2", b_cost, uid)
            await conn.execute("UPDATE inventory SET quantity = quantity - $1 WHERE user_id = $2 AND item_id = 'whetstone'", s_cost, uid)
    await smart_edit(callback, f"✨ <b>FORGE SUCCESS!</b> Weapon upgraded to <code>+{upg + 1}</code>!")
    await callback.answer("⚒️ Upgraded!")