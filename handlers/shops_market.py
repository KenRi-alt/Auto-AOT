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
    CATCH_TOOLS,
    SHOP_ITEMS,
    get_daily_shop_weapons,
    get_sunday_rotation,
    is_sunday_utc,
    weapon_upgrade_cost,
)
from game.weapons import WEAPON_ORES, WEAPONS, get_weapon_atk
from utils.ui_helpers import btn, progress_bar, send_with_optional_media, smart_edit

router = Router()

SHOP_TABS = {
    "prov": ("🍖 Provisions", ["sea_meat", "super_cola", "impact_dial"]),
    "tame": ("🕸️ Taming Gear", list(CATCH_TOOLS.keys())),
    "ore": ("⚒️ Ores & Relics", ["whetstone", "tamahagane", "wapometal", "seastone_ore", "vivre_card", "fruit_basket"]),
}

def render_shop_tab(tab: str, berries: int) -> tuple[str, InlineKeyboardMarkup]:
    rows = []
    if tab == "armory":
        daily_weaps = get_daily_shop_weapons()
        lines = [
            "⚔️ <b>BLACKSMITH ARMORY</b>",
            f"💰 Pocket: <code>{berries:,} ฿</code>",
            "<blockquote><i>\"Steel tempered for the open seas. Inspect closely before buying.\"</i></blockquote>",
        ]
        for wid, price in daily_weaps:
            w = WEAPONS[wid]
            lines.append(f"▸ <b>{w['name']}</b> [{w['shape']}] — <code>{price:,} ฿</code>\n   <i>+{w['atk_bonus']} ATK • {w['durability_max']} Durability</i>")
            rows.append([btn(f"🗡️ {w['name']} ({price:,} ฿)", callback_data=f"shop:wview:{wid}")])
    else:
        title, item_ids = SHOP_TABS.get(tab, SHOP_TABS["prov"])
        lines = [
            f"🛒 <b>GRAND LINE MERCHANT — {title.upper()}</b>",
            f"💰 Pocket: <code>{berries:,} ฿</code>",
            "<blockquote><i>Use /buy &lt;name&gt; &lt;amount&gt; for bulk orders.</i></blockquote>",
        ]
        item_btns = []
        for iid in item_ids:
            it = SHOP_ITEMS[iid]
            lines.append(f"▸ <b>{it['name']}</b> — <code>{it['price']:,} ฿</code>\n   <i>{it['desc']}</i>")
            item_btns.append(btn(it["name"], callback_data=f"shop:view:{iid}:{tab}"))
        for i in range(0, len(item_btns), 2):
            rows.append(item_btns[i:i+2])

    rows.append([
        btn("🍖 Provisions", callback_data="shop:tab:prov"),
        btn("🕸️ Taming", callback_data="shop:tab:tame"),
    ])
    rows.append([
        btn("⚒️ Ores & Relics", callback_data="shop:tab:ore"),
        btn("🗡️ Armory", callback_data="shop:tab:armory"),
    ])
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("shop"))
async def cmd_shop(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Visit merchants in Private Chat.")
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", message.from_user.id) or 0
    text, kb = render_shop_tab("prov", berries)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data.startswith("shop:tab:"))
async def cb_shop_tab(callback: CallbackQuery):
    tab = callback.data.split(":")[2]
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
    text, kb = render_shop_tab(tab, berries)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("shop:view:"))
async def cb_shop_view(callback: CallbackQuery):
    _, _, item_id, tab = callback.data.split(":")
    item = SHOP_ITEMS.get(item_id)
    if not item:
        return await callback.answer("Unavailable.", show_alert=True)
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
        owned = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2", callback.from_user.id, item_id) or 0

    text = (
        f"📦 <b>{item['name']}</b>\n"
        f"<blockquote><i>{item['desc']}</i></blockquote>\n"
        f"▸ Price: <code>{item['price']:,} ฿</code>\n"
        f"▸ Owned: <code>{owned}</code>  |  Pocket: <code>{berries:,} ฿</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("💰 Buy x1", callback_data=f"shop:buy:{item_id}:1:{tab}", style="success"), btn("Buy x5", callback_data=f"shop:buy:{item_id}:5:{tab}")],
        [btn("🔙 Back", callback_data=f"shop:tab:{tab}")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("shop:buy:"))
async def cb_shop_buy(callback: CallbackQuery):
    _, _, item_id, qty_s, tab = callback.data.split(":")
    qty = int(qty_s)
    item = SHOP_ITEMS.get(item_id)
    if not item:
        return await callback.answer("Invalid item.", show_alert=True)
    total, uid = item["price"] * qty, callback.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING berries", total, uid)
        if not row:
            return await callback.answer(f"💰 Need {total:,} ฿!", show_alert=True)
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $4",
            uid, item_id, item["type"], qty,
        )
    await callback.answer(f"✅ Purchased {qty}x {item['name']}!", show_alert=True)
    callback.data = f"shop:view:{item_id}:{tab}"
    await cb_shop_view(callback)

@router.callback_query(F.data.startswith("shop:wview:"))
async def cb_shop_wview(callback: CallbackQuery):
    wid = callback.data.split(":")[2]
    daily_map = dict(get_daily_shop_weapons())
    if wid not in daily_map or wid not in WEAPONS:
        return await callback.answer("Out of stock.", show_alert=True)
    w, price = WEAPONS[wid], daily_map[wid]
    text = (
        f"⚔️ <b>{w['name']}</b> [{w['shape']}]\n"
        f"<blockquote><i>{w['desc']}</i></blockquote>\n"
        f"▸ Grade: <b>{w['grade']}</b>\n"
        f"▸ ATK: <code>+{w['atk_bonus']}</code> • Durability: <code>{w['durability_max']}</code>\n"
        f"▸ Art: <b>{w['skill_name']}</b> (<code>{w['skill_mult']}x</code>)\n\n"
        f"💰 <b>Price:</b> <code>{price:,} ฿</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"💰 Forge & Buy ({price:,} ฿)", callback_data=f"shop:wbuy:{wid}", style="success")],
        [btn("🔙 Armory", callback_data="shop:tab:armory")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("shop:wbuy:"))
async def cb_shop_wbuy(callback: CallbackQuery):
    wid = callback.data.split(":")[2]
    daily_map = dict(get_daily_shop_weapons())
    if wid not in daily_map:
        return await callback.answer("Unavailable.", show_alert=True)
    price, uid = daily_map[wid], callback.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING berries", price, uid)
        if not row:
            return await callback.answer(f"💰 Need {price:,} ฿!", show_alert=True)
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'weapon', 1) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
            uid, wid,
        )
    await callback.answer(f"⚔️ Purchased {WEAPONS[wid]['name']}! Equip in /inventory.", show_alert=True)

@router.message(Command("buy"))
async def cmd_buy(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/buy</code> in Private Chat.")
    parts = message.text.split()
    if len(parts) < 2:
        return await message.reply("Usage: <code>/buy &lt;item name&gt; [amount]</code>\nExample: <code>/buy sea biscuit 5</code>")

    qty = 1
    if len(parts) >= 3 and parts[-1].isdigit():
        qty = max(1, min(100, int(parts[-1])))
        query = " ".join(parts[1:-1]).lower()
    else:
        query = " ".join(parts[1:]).lower()

    q_slug = query.replace(" ", "_")
    matched_id = None
    for iid, it in SHOP_ITEMS.items():
        if q_slug == iid or query in it["name"].lower() or q_slug in iid:
            matched_id = iid
            break

    if not matched_id:
        return await message.reply(f"❌ No shop item matching <code>{html.escape(query)}</code>.")

    item = SHOP_ITEMS[matched_id]
    total, uid = item["price"] * qty, message.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING berries", total, uid)
        if not row:
            return await message.reply(f"💰 Need <code>{total:,} ฿</code> for {qty}x {item['name']}.")
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $4",
            uid, matched_id, item["type"], qty,
        )
    await message.answer(f"✅ Bought <code>{qty}x</code> <b>{item['name']}</b> for <code>{total:,} ฿</code>!")

# ==========================
# SECRET 3-4 ITEM /sundayshop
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
        return await message.reply("🔒 Enter the Underworld Broker in Private Chat.")
    if not await is_sunday_open():
        return await message.answer(
            "🃏 <b>UNDERWORLD MARKET SEALED</b>\n"
            "<blockquote><i>\"Only on Sundays (00:00–23:59 UTC) do the curtains open for true high rollers.\"</i></blockquote>"
        )
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", uid) or 0

    fruits, weaps = get_sunday_rotation()
    rows = [[btn(f"🍇 {DEVIL_FRUITS[fid]['name']} ({DEVIL_FRUITS[fid]['sunday_price']:,} ฿)", callback_data=f"sun:fruit:{fid}")] for fid in fruits]
    for wid, price in weaps:
        rows.append([btn(f"🗡️ {WEAPONS[wid]['name']} ({price:,} ฿)", callback_data=f"sun:weap:{wid}")])

    text = (
        f"🃏 <b>JOKER'S SUNDAY AUCTION</b>\n"
        f"<blockquote><i>\"Four prized rarities smuggled across the New World. Take your pick.\"</i></blockquote>\n"
        f"💰 Pocket: <code>{berries:,} ฿</code>"
    )
    await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), asset_key="loc_sunday_market")

@router.callback_query(F.data.startswith("sun:fruit:"))
async def cb_sun_fruit(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market sealed!", show_alert=True)
    fid = callback.data.split(":")[2]
    f = DEVIL_FRUITS[fid]
    text = f"{format_fruit_ledger(fid, 1)}\n\n💰 <b>Broker Price:</b> <code>{f['sunday_price']:,} ฿</code>"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"💰 Acquire {f['name']}", callback_data=f"sun:buy_f:{fid}", style="success")],
        [btn("🔙 Back", callback_data="sun:back")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("sun:weap:"))
async def cb_sun_weap(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market sealed!", show_alert=True)
    wid = callback.data.split(":")[2]
    weap_map = dict(get_sunday_rotation()[1])
    if wid not in weap_map:
        return await callback.answer("Unavailable.", show_alert=True)
    w, price = WEAPONS[wid], weap_map[wid]
    text = (
        f"🗡️ <b>{w['name']}</b> [{w['grade']}]\n"
        f"<blockquote><i>{w['desc']}</i></blockquote>\n"
        f"▸ ATK: <code>+{w['atk_bonus']}</code> • Art: <b>{w['skill_name']}</b>\n\n💰 <b>Price:</b> <code>{price:,} ฿</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"💰 Acquire {w['name']}", callback_data=f"sun:buy_w:{wid}", style="success")],
        [btn("🔙 Back", callback_data="sun:back")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "sun:back")
async def cb_sun_back(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market sealed.", show_alert=True)
    async with db.pool.acquire() as conn:
        berries = await conn.fetchval("SELECT berries FROM players WHERE user_id = $1", callback.from_user.id) or 0
    fruits, weaps = get_sunday_rotation()
    rows = [[btn(f"🍇 {DEVIL_FRUITS[fid]['name']} ({DEVIL_FRUITS[fid]['sunday_price']:,} ฿)", callback_data=f"sun:fruit:{fid}")] for fid in fruits]
    for wid, price in weaps:
        rows.append([btn(f"🗡️ {WEAPONS[wid]['name']} ({price:,} ฿)", callback_data=f"sun:weap:{wid}")])
    await smart_edit(callback, f"🃏 <b>JOKER'S SUNDAY AUCTION</b>\n💰 Pocket: <code>{berries:,} ฿</code>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()

@router.callback_query(F.data.startswith("sun:buy_f:"))
async def cb_sun_buy_fruit(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market sealed!", show_alert=True)
    fid = callback.data.split(":")[2]
    price = DEVIL_FRUITS[fid]["sunday_price"]
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT berries, fruit_id, fruit_id_2, character_name, epithet FROM players WHERE user_id = $1", uid)
        if p["berries"] < price:
            return await callback.answer(f"💰 Need {price:,} ฿!", show_alert=True)
        if p["fruit_id"] and not (p["fruit_id"] == "yami_yami" and p["fruit_id_2"] is None):
            return await callback.answer("⚠️ You already hold a Devil Fruit! Visit /purgefruit first or stash in Bag.", show_alert=True)
        col_set = "fruit_id_2 = $2, fruit_tier_2 = 1, fruit_exp_2 = 0" if p["fruit_id"] == "yami_yami" else "fruit_id = $2, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE"
        await conn.execute(f"UPDATE players SET berries = berries - $1, {col_set} WHERE user_id = $3", price, fid, uid)
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('market', $1)", f"UNDERWORLD DEAL: {p['epithet']} {p['character_name']} acquired {DEVIL_FRUITS[fid]['name']}!")
    await smart_edit(callback, f"🃏 <b>DEAL SEALED!</b> Consumed <b>{DEVIL_FRUITS[fid]['name']}</b>!")
    await callback.answer("🍇 Fruit Consumed!", show_alert=True)

@router.callback_query(F.data.startswith("sun:buy_w:"))
async def cb_sun_buy_weapon(callback: CallbackQuery):
    if not await is_sunday_open():
        return await callback.answer("Market sealed!", show_alert=True)
    wid = callback.data.split(":")[2]
    weap_map = dict(get_sunday_rotation()[1])
    if wid not in weap_map:
        return await callback.answer("Unavailable.", show_alert=True)
    price, uid = weap_map[wid], callback.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING character_name", price, uid)
        if not row:
            return await callback.answer(f"💰 Need {price:,} ฿!", show_alert=True)
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'weapon', 1) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
            uid, wid,
        )
    await smart_edit(callback, f"🗡️ <b>ACQUIRED:</b> {WEAPONS[wid]['name']}! Equip it in <code>/inventory</code>.")
    await callback.answer("🗡️ Acquired!", show_alert=True)

# ==========================
# /myweapon & /forge (Durability, Repair & Ore Infusion)
# ==========================
def render_myweapon(p: dict, stones: int) -> tuple[str, InlineKeyboardMarkup]:
    wid = p["weapon_id"]
    w = WEAPONS.get(wid, WEAPONS["rusty_cutlass"])
    upg, dur, mdur = p["weapon_upgrade"], p["weapon_durability"], p["weapon_max_durability"]
    is_bb = p["is_black_blade"] or ("Kokuto" in w["grade"])
    atk = get_weapon_atk(wid, upg, is_bb, dur, mdur)
    ore = WEAPON_ORES.get(p.get("weapon_ore"))
    dur_txt = "∞ (Unbreakable Kokuto)" if is_bb else f"[{progress_bar(dur, mdur, 8, '▓', '░')}] <code>{dur}/{mdur}</code>"

    rows = []
    if upg < 15:
        b_cost, s_cost = weapon_upgrade_cost(upg)
        upg_line = f"▸ Next Upgrade (<code>+{upg+1}</code>): <code>{b_cost:,} ฿</code> + <code>{s_cost}x Whetstone</code>"
        rows.append([btn(f"⚒️ Sharpen +{upg+1}", callback_data="frg:up", style="success")])
    else:
        upg_line = "▸ Upgrade: <b>MAX (+15)</b>"

    if not is_bb and dur < mdur:
        rep_cost = max(200, (mdur - dur) * 25)
        rows.append([btn(f"🔧 Repair Blade ({rep_cost:,} ฿)", callback_data="frg:repair")])

    if not p.get("weapon_ore"):
        rows.append([
            btn("🔥 Infuse Tamahagane", callback_data="frg:ore:tamahagane"),
            btn("🛡️ Wapometal", callback_data="frg:ore:wapometal"),
            btn("💠 Kairoseki", callback_data="frg:ore:seastone_ore"),
        ])

    ore_block = f"▸ <b>Infused Ore:</b> {ore['name']}\n   <i>{ore['perk']}</i>" if ore else "▸ <b>Infused Ore:</b> None <i>(Infuse rare ores below!)</i>"
    bb_line = f"\n🖤 <b>Black Blade Forging:</b> <code>{p.get('weapon_kills', 0)}/500</code> Kills" if (w.get("black_blade_eligible") and not is_bb) else ""

    text = (
        f"⚔️ <b>MY WEAPON — {w['name'].upper()}</b>\n"
        f"<blockquote><i>{w['desc']}</i></blockquote>\n"
        f"▸ Shape: <b>{w['shape']}</b> • Grade: <b>{w['grade']}</b>\n"
        f"▸ Power: <code>+{atk} ATK</code> (+{upg}) • Art: <b>{w['skill_name']}</b>\n"
        f"▸ Durability: {dur_txt}{bb_line}\n"
        f"{ore_block}\n"
        f"{upg_line} (Whetstones: <code>{stones}</code>)"
    )
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("myweapon", "forge"))
async def cmd_myweapon(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Inspect & repair your weapon in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
    text, kb = render_myweapon(p, stones)
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "frg:up")
async def cb_forge_up(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        upg = p["weapon_upgrade"]
        if upg >= 15:
            return await callback.answer("Already +15 MAX!", show_alert=True)
        b_cost, s_cost = weapon_upgrade_cost(upg)
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
        if p["berries"] < b_cost or stones < s_cost:
            return await callback.answer(f"Need {b_cost:,} ฿ & {s_cost}x Whetstones!", show_alert=True)
        async with conn.transaction():
            await conn.execute("UPDATE players SET berries = berries - $1, weapon_upgrade = weapon_upgrade + 1 WHERE user_id = $2", b_cost, uid)
            await conn.execute("UPDATE inventory SET quantity = quantity - $1 WHERE user_id = $2 AND item_id = 'whetstone'", s_cost, uid)
        p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        stones_new = stones - s_cost
    text, kb = render_myweapon(p_new, stones_new)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer(f"✨ Sharpened to +{upg+1}!")

@router.callback_query(F.data == "frg:repair")
async def cb_forge_repair(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p["weapon_durability"] >= p["weapon_max_durability"]:
            return await callback.answer("Already at full durability!", show_alert=True)
        cost = max(200, (p["weapon_max_durability"] - p["weapon_durability"]) * 25)
        res = await conn.execute("UPDATE players SET berries = berries - $1, weapon_durability = weapon_max_durability WHERE user_id = $2 AND berries >= $1", cost, uid)
        if res == "UPDATE 0":
            return await callback.answer(f"💰 Need {cost:,} ฿!", show_alert=True)
        p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
    text, kb = render_myweapon(p_new, stones)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer("🔧 Blade Repaired!")

@router.callback_query(F.data.startswith("frg:ore:"))
async def cb_forge_ore(callback: CallbackQuery):
    ore_id = callback.data.split(":")[2]
    ore = WEAPON_ORES.get(ore_id)
    if not ore:
        return await callback.answer("Invalid ore.", show_alert=True)
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p.get("weapon_ore"):
            return await callback.answer("Weapon already has an infused Ore!", show_alert=True)
        qty = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2", uid, ore_id) or 0
        if qty < 1 or p["berries"] < ore["fee"]:
            return await callback.answer(f"Need 1x {ore['name']} & {ore['fee']:,} ฿ fee!", show_alert=True)
        dur_bonus = 25 if ore_id == "wapometal" else 0
        async with conn.transaction():
            await conn.execute("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = $2", uid, ore_id)
            await conn.execute(
                "UPDATE players SET berries = berries - $1, weapon_ore = $2, "
                "weapon_max_durability = weapon_max_durability + $3, weapon_durability = weapon_durability + $3 WHERE user_id = $4",
                ore["fee"], ore_id, dur_bonus, uid,
            )
        p_new = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        stones = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'whetstone'", uid) or 0
    text, kb = render_myweapon(p_new, stones)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer(f"✨ Infused {ore['name']}!")

# ==========================
# TABBED /inventory & /purgefruit
# ==========================
async def render_inventory_tab(uid: int, tab: str, is_dm: bool) -> tuple[str, InlineKeyboardMarkup]:
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        items = await conn.fetch("SELECT item_id, item_type, quantity FROM inventory WHERE user_id = $1 AND quantity > 0", uid)
        pets = await conn.fetch("SELECT pet_id, level FROM player_pets WHERE user_id = $1", uid)

    header = f"🎒 <b>{html.escape(p['character_name'])}'S INVENTORY</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n"
    rows = []

    if tab == "weap":
        w = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])
        owned_w = [it for it in items if it["item_type"] == "weapon" and it["item_id"] in WEAPONS]
        lines = [f"▸ <b>Equipped:</b> {w['name']} (+{p['weapon_upgrade']})\n"] + [f"• {WEAPONS[it['item_id']]['name']} (x{it['quantity']})" for it in owned_w]
        if is_dm:
            eq_btns = [btn(f"Equip {WEAPONS[it['item_id']]['name'][:14]}", callback_data=f"inv:eq_w:{it['item_id']}") for it in owned_w if it["item_id"] != p["weapon_id"]]
            for i in range(0, len(eq_btns), 2):
                rows.append(eq_btns[i:i+2])
    elif tab == "shard":
        shards = [it for it in items if it["item_type"] == "shard"]
        lines = [f"• 💎 {it['item_id'].replace('shard_','').replace('_',' ').title()}: <code>{it['quantity']}/50</code>" for it in shards] or ["• No Shards found yet."]
    elif tab == "fruit":
        wholes = [it for it in items if it["item_type"] == "whole_fruit"]
        lines = [f"• 🍇 {DEVIL_FRUITS[it['item_id'].replace('whole_','')]['name']} (x{it['quantity']})" for it in wholes if it["item_id"].replace("whole_", "") in DEVIL_FRUITS] or ["• No Whole Devil Fruits stored."]
        if is_dm and wholes:
            for it in wholes[:3]:
                fid = it["item_id"].replace("whole_", "")
                if fid in DEVIL_FRUITS:
                    rows.append([btn(f"🍽️ Eat {DEVIL_FRUITS[fid]['name']}", callback_data=f"inv:eat_w:{fid}", style="success")])
    elif tab == "pet":
        cur_pet = PETS[p["active_pet_id"]]["name"] if p.get("active_pet_id") in PETS else "None"
        lines = [f"▸ <b>Active:</b> {cur_pet}\n"] + [f"• 🐾 {PETS[pt['pet_id']]['name']} (Lv.{pt['level']})" for pt in pets if pt["pet_id"] in PETS] or ["• No companions yet."]
        if is_dm:
            p_btns = [btn(f"🐾 {PETS[pt['pet_id']]['name'][:14]}", callback_data=f"inv:eq_p:{pt['pet_id']}") for pt in pets if pt["pet_id"] in PETS and pt["pet_id"] != p.get("active_pet_id")]
            for i in range(0, len(p_btns), 2):
                rows.append(p_btns[i:i+2])
    else:
        bag = [it for it in items if it["item_type"] in ("consumable", "tool", "material", "refund")]
        lines = [f"• {it['item_id'].replace('_',' ').title()}: <code>x{it['quantity']}</code>" for it in bag[:14]] or ["• Bag is empty."]

    rows.append([
        btn("🎒 Bag", callback_data=f"inv:tab:{uid}:bag"),
        btn("🗡️ Weapons", callback_data=f"inv:tab:{uid}:weap"),
        btn("💎 Shards", callback_data=f"inv:tab:{uid}:shard"),
    ])
    rows.append([
        btn("🍇 Fruits", callback_data=f"inv:tab:{uid}:fruit"),
        btn("🐾 Pets", callback_data=f"inv:tab:{uid}:pet"),
    ])
    return header + "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)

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
    wid, uid = callback.data.split(":")[2], callback.from_user.id
    if wid not in WEAPONS:
        return await callback.answer("Invalid weapon.", show_alert=True)
    max_d = WEAPONS[wid]["durability_max"]
    async with db.pool.acquire() as conn:
        has_it = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2", uid, wid)
        if not has_it:
            return await callback.answer("Not in inventory.", show_alert=True)
        await conn.execute(
            "UPDATE players SET weapon_id = $1, weapon_upgrade = 0, weapon_durability = $2, weapon_max_durability = $2, weapon_ore = NULL, is_black_blade = FALSE WHERE user_id = $3",
            wid, max_d, uid,
        )
    await callback.answer(f"🗡️ Equipped {WEAPONS[wid]['name']}!", show_alert=True)
    text, kb = await render_inventory_tab(uid, "weap", True)
    await smart_edit(callback, text, reply_markup=kb)

@router.callback_query(F.data.startswith("inv:eq_p:"))
async def cb_equip_pet(callback: CallbackQuery):
    pid, uid = callback.data.split(":")[2], callback.from_user.id
    async with db.pool.acquire() as conn:
        await conn.execute("UPDATE players SET active_pet_id = $1 WHERE user_id = $2", pid, uid)
    await callback.answer(f"🐾 Equipped {PETS[pid]['name']}!", show_alert=True)
    text, kb = await render_inventory_tab(uid, "pet", True)
    await smart_edit(callback, text, reply_markup=kb)

@router.callback_query(F.data.startswith("inv:eat_w:"))
async def cb_eat_whole_fruit(callback: CallbackQuery):
    fid, uid = callback.data.split(":")[2], callback.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT fruit_id, fruit_id_2 FROM players WHERE user_id = $1", uid)
        qty = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = $2", uid, f"whole_{fid}") or 0
        if qty < 1:
            return await callback.answer("Fruit not found.", show_alert=True)
        if p["fruit_id"] and not (p["fruit_id"] == "yami_yami" and p["fruit_id_2"] is None):
            return await callback.answer("⚠️ Eating a 2nd fruit kills you! Use /purgefruit first.", show_alert=True)

        col_sql = "fruit_id_2 = $1, fruit_tier_2 = 1, fruit_exp_2 = 0" if p["fruit_id"] == "yami_yami" else "fruit_id = $1, fruit_tier = 1, fruit_exp = 0, refused_fruit = FALSE"
        async with conn.transaction():
            await conn.execute("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = $2", uid, f"whole_{fid}")
            await conn.execute(f"UPDATE players SET {col_sql} WHERE user_id = $2", fid, uid)
    await smart_edit(callback, f"🍽️ <b>POWER CONSUMED!</b> You ate <b>{DEVIL_FRUITS[fid]['name']}</b>!")
    await callback.answer("🍇 Devil Fruit Gained!", show_alert=True)

@router.message(Command("purgefruit"))
async def cmd_purge_fruit(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Visit Vegapunk's Extraction Lab in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = await conn.fetchrow("SELECT fruit_id, berries FROM players WHERE user_id = $1", uid)
    if not p or not p["fruit_id"]:
        return await message.answer("🔬 You don't currently have a Devil Fruit to extract.")
    cost = 500_000
    text = (
        f"🔬 <b>VEGAPUNK EXTRACTION LAB</b>\n"
        f"<blockquote><i>\"Lineage Factor surgery safely removes your current Devil Fruit so your body can survive a new one.\"</i></blockquote>\n"
        f"▸ Current Fruit: <b>{DEVIL_FRUITS[p['fruit_id']]['name']}</b>\n"
        f"▸ Fee: <code>{cost:,} ฿</code> (Pocket: <code>{p['berries']:,} ฿</code>)"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("💉 Extract Fruit (500,000 ฿)", callback_data="frg:purge", style="danger")]])
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "frg:purge")
async def cb_purge_fruit(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        res = await conn.execute(
            "UPDATE players SET berries = berries - 500000, fruit_id = NULL, fruit_tier = 0, fruit_exp = 0, "
            "fruit_id_2 = NULL, fruit_tier_2 = 0, fruit_exp_2 = 0 WHERE user_id = $1 AND berries >= 500000 AND fruit_id IS NOT NULL",
            uid,
        )
        if res == "UPDATE 0":
            return await callback.answer("💰 Need 500,000 ฿ and an active Devil Fruit!", show_alert=True)
    await smart_edit(callback, "🧬 <b>EXTRACTION COMPLETE!</b> Your Lineage Factor is clean—ready for a new Devil Fruit.")
    await callback.answer("🧬 Extracted!")