import asyncio
import html
import json
import random
import time
from datetime import datetime, timezone
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, KeyboardButton, Message, ReplyKeyboardMarkup
from database import db
from game.abil_fruits import FRUIT_ABILITIES
from game.characters import REGION_SECTORS, exp_needed
from game.combat import ACTIVE_BATTLES, create_battle_state, execute_player_turn, format_battle_hud
from game.fruits import DEVIL_FRUITS, FRUIT_TIER_EXP, SHARD_FRUIT_IDS
from game.monsters import REGIONS, build_monster_instance, roll_region_monster
from game.pets import PETS, get_pet_scaled_bonuses, pet_exp_needed
from game.shops import CATCH_TOOLS
from handlers.start import dm_dock_keyboard
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()
PENDING_ENCOUNTERS: dict[int, dict] = {}
ACTIVE_DEALERS: dict[int, dict] = {}

REGION_PETS = {
    "east_blue": ["news_coo", "kung_fu_dugong"],
    "paradise": ["news_coo", "kung_fu_dugong", "humandrill"],
    "new_world": ["humandrill", "zeus_homie", "baby_sea_king"],
}

# 5 Distinct Wandering Merchant Archetypes (each rolls 3 random unique offers!)
MERCHANT_ARCHETYPES = [
    {
        "title": "🗡️ Wano Traveling Swordsmith",
        "quote": "\"Freshly folded steel and mountain ores—only while my forge barge floats nearby.\"",
        "pool": [
            {"id": "whetstone", "type": "material", "name": "🪨 Whetstone (x2)", "qty": 2, "price": 2600},
            {"id": "tamahagane", "type": "material", "name": "🔥 Wano Tamahagane", "qty": 1, "price": 7400},
            {"id": "wapometal", "type": "material", "name": "🛡️ Wapometal Ingot", "qty": 1, "price": 6600},
            {"id": "katana_iron", "type": "weapon", "name": "🗡️ Wano Iron Katana", "qty": 1, "price": 10500},
            {"id": "kodachi_twin", "type": "weapon", "name": "⚔️ Twin Corsair Kodachi", "qty": 1, "price": 19000},
        ],
    },
    {
        "title": "🐾 Grand Line Beast Peddler",
        "quote": "\"You won't tame Sea Kings with deck crumbs. Inspect my snares and lures.\"",
        "pool": [
            {"id": "spiced_meat", "type": "tool", "name": "🍖 Spiced Sea-Meat (x3)", "qty": 3, "price": 620},
            {"id": "trawler_net", "type": "tool", "name": "🕸️ Iron Trawler Net (x2)", "qty": 2, "price": 920},
            {"id": "tone_lure", "type": "tool", "name": "🐚 Skypiea Tone Lure", "qty": 1, "price": 950},
            {"id": "seastone_bolas", "type": "tool", "name": "⛓️ Kairoseki Bolas", "qty": 1, "price": 2100},
        ],
    },
    {
        "title": "🍇 Underworld Fruit Smuggler",
        "quote": "\"No names, no questions. Keep your Berries ready.\"",
        "pool": [
            {"id": "fruit_basket", "type": "tool", "name": "🍎 Sacred Fruit Basket", "qty": 1, "price": 128000},
            {"id": "random_shard", "type": "shard", "name": "✨ Smuggled Mythical Shard", "qty": 1, "price": 580000},
            {"id": "impact_dial", "type": "consumable", "name": "🐚 Impact Dial (x2)", "qty": 2, "price": 2000},
            {"id": "seastone_ore", "type": "material", "name": "💠 Kairoseki Ore", "qty": 1, "price": 12200},
        ],
    },
    {
        "title": "👨‍🍳 Floating Baratie Skiff",
        "quote": "\"Starving pirates sink fast! Stock up on hot provisions.\"",
        "pool": [
            {"id": "sea_meat", "type": "consumable", "name": "🍖 Sea-King Meat (x4)", "qty": 4, "price": 720},
            {"id": "super_cola", "type": "consumable", "name": "🥤 Super Cola (x3)", "qty": 3, "price": 760},
            {"id": "sea_biscuit", "type": "tool", "name": "🍪 Sea Biscuit (x5)", "qty": 5, "price": 140},
            {"id": "spiced_meat", "type": "tool", "name": "🍖 Spiced Sea-Meat (x2)", "qty": 2, "price": 440},
        ],
    },
    {
        "title": "🕵️ Cross Guild Broker",
        "quote": "\"Contracts, Vivre Cards, and Kairoseki—name your need.\"",
        "pool": [
            {"id": "vivre_card", "type": "tool", "name": "💳 Vivre Card", "qty": 1, "price": 4200},
            {"id": "seastone_ore", "type": "material", "name": "💠 Kairoseki Ore", "qty": 1, "price": 12800},
            {"id": "whetstone", "type": "material", "name": "🪨 Whetstone (x3)", "qty": 3, "price": 4500},
            {"id": "impact_dial", "type": "consumable", "name": "🐚 Impact Dial", "qty": 1, "price": 1050},
        ],
    },
]

def bg_save_session(key: str, payload: dict):
    asyncio.create_task(db.save_session(key, payload))

def bg_delete_session(key: str):
    asyncio.create_task(db.delete_session(key))

def grind_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="/explore")]], resize_keyboard=True, is_persistent=True)

@router.message(Command("open"))
async def cmd_open_grind(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/open</code> in Private Chat.")
    await message.answer("⚔️ <b>Grind Deck Opened!</b> Tap <code>/explore</code> below.\n<i>Use /close to restore Captain's Dock.</i>", reply_markup=grind_keyboard())

@router.message(Command("close"))
async def cmd_close_grind(message: Message):
    if message.chat.type == "private":
        await message.answer("🧭 <b>Restored Captain's Dock.</b>", reply_markup=dm_dock_keyboard())

def battle_keyboard(b: dict) -> InlineKeyboardMarkup:
    fid, fid2, w = b["fruit_id"], b.get("fruit_id_2"), b["weapon"]
    rows = [[btn("⚔️ Strike", callback_data="bat:act:strike"), btn(f"🗡️ {w['skill_name'][:18]}", callback_data="bat:act:weapon")]]

    if fid and fid in FRUIT_ABILITIES and b["fruit_sealed_turns"] == 0:
        ab = FRUIT_ABILITIES[fid]
        s1, ult, mode = ab["sig_1"], ab["ult"], ab["mode"]
        if b.get("mode_turns", 0) > 0 and mode:
            rows.append([
                btn(f"🌀 {mode['sub_1']['name'][:17]}", callback_data="bat:act:sub_1", style="primary"),
                btn(f"🌀 {mode['sub_2']['name'][:17]}", callback_data="bat:act:sub_2", style="primary"),
            ])
        else:
            ult_ok = (
                b["fruit_tier"] >= ult["tier_req"] and b["charges"] >= ult["charges"]
                and b["energy"] >= ult["energy"] and b.get("ult_cd", 0) == 0 and b.get("ult_uses", 0) < ult["limit"]
            )
            ubtn = btn(f"🔥 {ult['name'][:18]}", callback_data="bat:act:fruit_ult", style="danger") if ult_ok else (
                btn(f"⏳ {ult['name'][:13]} ({b['ult_cd']}t)", callback_data="bat:act:fruit_ult") if b.get("ult_cd", 0) > 0
                else btn(f"🔒 {ult['name'][:14]} ({b['charges']}/{ult['charges']})", callback_data="bat:act:fruit_ult")
            )
            rows.append([btn(f"🍇 {s1['name'][:18]}", callback_data="bat:act:fruit_1"), ubtn])

    if fid2 and fid2 in FRUIT_ABILITIES and b["fruit_sealed_turns"] == 0:
        rows.append([btn(f"🌑 {FRUIT_ABILITIES[fid2]['sig_1']['name'][:22]}", callback_data="bat:act:fruit2_1")])

    rows.append([btn("🌬️ Catch Breath", callback_data="bat:act:breathe"), btn("🍖 Eat Meat", callback_data="bat:meat")])
    rows.append([btn("🐚 Impact Dial", callback_data="bat:dial"), btn("🏳️ Flee", callback_data="bat:flee")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def encounter_text(m: dict, sector_label: str) -> str:
    logia_note = "\n💨 <i>Logia Intangibility detected!</i>" if m["is_logia"] else ""
    return (
        f"📍 <b>{sector_label}</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n"
        f"👹 <b>{html.escape(m['name'])}</b> (Lv. <code>{m['level']}</code>) • <b>{html.escape(m['tier'])}</b>\n"
        f"❤️ HP: <code>{m['max_hp']:,}</code> • ⚔️ ATK: <code>{m['atk']}</code>{logia_note}\n"
        f"<blockquote><i>{html.escape(m['flavor'])}</i></blockquote>"
    )

def encounter_keyboard(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("⚔️ Fight", callback_data=f"exp:fight:{uid}", style="danger"), btn("🎁 Rewards", callback_data=f"exp:rewards:{uid}")],
        [btn("🏃 Flee", callback_data=f"exp:flee:{uid}")],
    ])

async def get_active_battle(uid: int) -> dict | None:
    b = ACTIVE_BATTLES.get(uid)
    if not b:
        b = await db.load_session(f"pve:{uid}")
        if b: ACTIVE_BATTLES[uid] = b
    return b

async def get_today_weather() -> str:
    async with db.pool.acquire() as conn:
        raw = await conn.fetchval("SELECT value FROM world_state WHERE key = 'daily_edition'")
    if not raw: return ""
    data = json.loads(raw) if isinstance(raw, str) else raw
    return data.get("weather", "")

async def start_monster_encounter(bot, chat_id: int, player: dict, monster_id: str, spawn_lv: int, gauntlet_wave: int = 0):
    uid = player["user_id"]
    m = build_monster_instance(monster_id, spawn_lv)
    reg = player.get("current_region", "east_blue")
    sec = player.get("current_sector", "foosha_reef")
    sec_label = REGION_SECTORS.get(reg, {}).get(sec, REGIONS[reg]["name"])
    enc = {"monster": m, "region_name": sec_label, "gauntlet_wave": gauntlet_wave}
    PENDING_ENCOUNTERS[uid] = enc
    bg_save_session(f"enc:{uid}", enc)
    await send_with_optional_media(bot, chat_id, encounter_text(m, sec_label), reply_markup=encounter_keyboard(uid), asset_key=m["asset_key"])

@router.message(Command("explore"))
async def cmd_explore(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/explore</code> in Private Chat!")

    uid = message.from_user.id
    b = await get_active_battle(uid)
    if b and not b["finished"]:
        return await message.answer(f"⚔️ <b>Resuming Battle!</b>\n\n{format_battle_hud(b)}", reply_markup=battle_keyboard(b))

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        tools = await conn.fetch("SELECT item_id, quantity FROM inventory WHERE user_id = $1 AND item_type = 'tool' AND quantity > 0", uid)

    if p["jail_level"] > 0:
        return await message.answer(f"⛓️ Imprisoned in <b>Impel Down Lv.{p['jail_level']}</b>! Use /impeldown.")

    # ZERO explore second-timer! Weighted Encounter Table (82% Mob / 6% Pet / 5% Merchant / 4% Gauntlet / 3% Fork)
    region = p["current_region"]
    dealer_chance = 0.05 + (PETS["news_coo"]["base_buffs"]["dealer_luck"] if p["active_pet_id"] == "news_coo" else 0.0)
    roll = random.random()

    # 1. UNIQUE WANDERING MERCHANT (See Offer button — clean!)
    if roll < dealer_chance:
        arch = random.choice(MERCHANT_ARCHETYPES)
        offers = random.sample(arch["pool"], k=min(3, len(arch["pool"])))
        dealer = {"title": arch["title"], "quote": arch["quote"], "expires": time.time() + 180, "offers": offers, "bought": []}
        ACTIVE_DEALERS[uid] = dealer
        bg_save_session(f"dlr:{uid}", dealer)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn("👁️ See Offer", callback_data="exp:see_offer", style="primary")],
            [btn("⛵ Sail Away", callback_data="exp:dealer_leave")],
        ])
        return await message.answer(
            f"<b>{arch['title']}</b>\n<blockquote><i>{arch['quote']}</i></blockquote>\n"
            f"💰 Your Pocket: <code>{p['berries']:,} ฿</code>",
            reply_markup=kb,
        )

    # 2. RARITY-WEIGHTED WILD PET ENCOUNTER (6%)
    if roll < dealer_chance + 0.06:
        reg_pet_ids = REGION_PETS.get(region, ["news_coo"])
        p_weights = [PETS[pid]["spawn_weight"] for pid in reg_pet_ids]
        pet_id = random.choices(reg_pet_ids, weights=p_weights, k=1)[0]
        pet = PETS[pet_id]
        PENDING_ENCOUNTERS[uid] = {"pet_id": pet_id}
        tool_map = {t["item_id"]: t["quantity"] for t in tools if t["item_id"] in CATCH_TOOLS}
        rows = [[btn(f"{CATCH_TOOLS[tid]['name']} (x{qty})", callback_data=f"exp:tame:{pet_id}:{tid}", style="success")] for tid, qty in tool_map.items()]
        rows.append([btn("👋 Leave It", callback_data="exp:dealer_leave")])
        tool_hint = "Choose a Taming Tool below:" if tool_map else "❌ <i>No Taming Tools! Buy in /shop.</i>"
        text = f"🐾 <b>WILD COMPANION: {pet['name']}</b> [{pet['rarity']}]\n<blockquote><i>{pet['desc']}</i></blockquote>\n{tool_hint}"
        return await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), asset_key=pet["asset_key"])

    # 3. ISLAND 3-WAVE GAUNTLET (4%)
    if roll < dealer_chance + 0.10:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn("⚔️ Enter 3-Wave Gauntlet", callback_data="exp:gauntlet", style="danger")],
            [btn("⛵ Sail Past", callback_data="exp:dealer_leave")],
        ])
        return await message.answer(
            "🏟️ <b>ISLAND GAUNTLET ARENA!</b>\n<blockquote><i>Defeat 3 consecutive foes without fleeing for guaranteed Blacksmith Ores!</i></blockquote>",
            reply_markup=kb,
        )

    # 4. TWO-CURRENT SEA FORK (3% — Rare tactical choice!)
    if roll < dealer_chance + 0.13:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn("🌊 Calm Channel", callback_data="exp:route:calm"), btn("⛈️ Storm Reef (Elites)", callback_data="exp:route:storm", style="danger")]
        ])
        return await message.answer(
            "🧭 <b>TWO CURRENTS SPLIT AHEAD</b>\n<blockquote><i>Storm Reefs attract deadlier foes, rare shards, &amp; Emperor sightings.</i></blockquote>",
            reply_markup=kb,
        )

    # 5. WEIGHTED MONSTER HUNT (~82%)
    mid, spawn_lv = roll_region_monster(region, p["level"], route="calm")
    await start_monster_encounter(message.bot, message.chat.id, p, mid, spawn_lv)

@router.callback_query(F.data == "exp:see_offer")
async def cb_see_offer(callback: CallbackQuery):
    uid = callback.from_user.id
    dealer = ACTIVE_DEALERS.get(uid) or await db.load_session(f"dlr:{uid}")
    if not dealer or time.time() > dealer["expires"]:
        return await callback.answer("⌛ Merchant sailed away!", show_alert=True)
    ACTIVE_DEALERS[uid] = dealer
    offers = dealer["offers"]
    lines = "\n".join(
        f"▸ <b>{o['name']}</b> — <code>{o['price']:,} ฿</code>" + (" ✅" if i in dealer["bought"] else "")
        for i, o in enumerate(offers)
    )
    rows = [[btn(f"💰 {o['name']} ({o['price']:,}฿)", callback_data=f"exp:buy:{i}")] for i, o in enumerate(offers) if i not in dealer["bought"]]
    rows.append([btn("⛵ Sail Away", callback_data="exp:dealer_leave")])
    await smart_edit(callback, f"<b>{dealer['title']}</b>\n<blockquote><i>{dealer['quote']}</i></blockquote>\n{lines}", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()

@router.callback_query(F.data.startswith("exp:route:"))
async def cb_sea_route(callback: CallbackQuery):
    await callback.answer()
    route, uid = callback.data.split(":")[2], callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        new_sec = random.choice(REGIONS.get(p["current_region"], REGIONS["east_blue"])["sectors"])
        await conn.execute("UPDATE players SET current_sector = $1 WHERE user_id = $2", new_sec, uid)
        p["current_sector"] = new_sec
    await callback.message.delete()
    mid, spawn_lv = roll_region_monster(p["current_region"], p["level"], route=route)
    await start_monster_encounter(callback.bot, callback.message.chat.id, p, mid, spawn_lv)

@router.callback_query(F.data == "exp:gauntlet")
async def cb_start_gauntlet(callback: CallbackQuery):
    await callback.answer("🏟️ Wave 1/3!")
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
    await callback.message.delete()
    mid, spawn_lv = roll_region_monster(p["current_region"], p["level"], route="storm")
    await start_monster_encounter(callback.bot, callback.message.chat.id, p, mid, spawn_lv, gauntlet_wave=1)

@router.callback_query(F.data.startswith("exp:rewards:"))
async def cb_rewards_popup(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.get(uid) or await db.load_session(f"enc:{uid}")
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired.", show_alert=True)
    m = enc["monster"]
    b_min, b_max = m["berries_range"]
    drops_str = "\n".join(f"• {name} ({chance*100:.1f}%)" for _, name, chance in m["drops"])
    await callback.answer(f"🎁 {m['name']}\n💰 {b_min:,}–{b_max:,} ฿\n✨ {m['exp']:,} EXP\n{drops_str}"[:195], show_alert=True)

@router.callback_query(F.data.startswith("exp:flee:"))
async def cb_flee_encounter(callback: CallbackQuery):
    await callback.answer("Escaped!")
    uid = callback.from_user.id
    PENDING_ENCOUNTERS.pop(uid, None)
    bg_delete_session(f"enc:{uid}")
    await smart_edit(callback, "🏃 <i>You slipped past unnoticed.</i>")

@router.callback_query(F.data == "exp:dealer_leave")
async def cb_dealer_leave(callback: CallbackQuery):
    await callback.answer()
    uid = callback.from_user.id
    ACTIVE_DEALERS.pop(uid, None)
    PENDING_ENCOUNTERS.pop(uid, None)
    bg_delete_session(f"dlr:{uid}")
    await smart_edit(callback, "⛵ <i>The horizon cleared.</i>")

@router.callback_query(F.data.startswith("exp:buy:"))
async def cb_dealer_buy(callback: CallbackQuery):
    uid, idx = callback.from_user.id, int(callback.data.split(":")[2])
    dealer = ACTIVE_DEALERS.get(uid) or await db.load_session(f"dlr:{uid}")
    if not dealer or time.time() > dealer["expires"]:
        return await callback.answer("⌛ Merchant sailed away!", show_alert=True)
    if idx in dealer["bought"]:
        return await callback.answer("Already bought!", show_alert=True)
    offer = dealer["offers"][idx]
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING active_shard_focus", offer["price"], uid)
        if not row:
            return await callback.answer("💰 Not enough pocket Berries!", show_alert=True)
        item_id, item_type = offer["id"], offer["type"]
        if item_id == "random_shard":
            target_fid = row["active_shard_focus"] or random.choice(SHARD_FRUIT_IDS)
            item_id = f"shard_{target_fid}"
            if not row["active_shard_focus"]:
                await conn.execute("UPDATE players SET active_shard_focus = $1 WHERE user_id = $2", target_fid, uid)
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $4",
            uid, item_id, item_type, offer["qty"],
        )
    dealer["bought"].append(idx)
    ACTIVE_DEALERS[uid] = dealer
    bg_save_session(f"dlr:{uid}", dealer)
    await callback.answer(f"✅ Bought {offer['name']}!", show_alert=True)
    await cb_see_offer(callback)

@router.callback_query(F.data.startswith("exp:tame:"))
async def cb_tame_pet(callback: CallbackQuery):
    _, _, pet_id, tool_id = callback.data.split(":")
    uid = callback.from_user.id
    pet, tool = PETS.get(pet_id), CATCH_TOOLS.get(tool_id)
    if not pet or not tool:
        return await callback.answer("Expired.", show_alert=True)
    async with db.pool.acquire() as conn:
        used = await conn.fetchrow("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = $2 AND quantity >= 1 RETURNING quantity", uid, tool_id)
        if not used:
            return await callback.answer(f"❌ Out of {tool['name']}!", show_alert=True)
        success = random.random() < min(1.0, pet["catch_rate"] * tool["mult"])
        if success:
            await conn.execute("INSERT INTO player_pets (user_id, pet_id) VALUES ($1, $2)", uid, pet_id)
            await conn.execute("UPDATE players SET active_pet_id = COALESCE(active_pet_id, $1) WHERE user_id = $2", pet_id, uid)
    PENDING_ENCOUNTERS.pop(uid, None)
    await smart_edit(callback, f"🎉 <b>TAMED: {pet['name'].upper()}!</b>\n<blockquote><i>{pet['desc']}</i></blockquote>" if success else f"💨 <b>{pet['name']}</b> broke free from {tool['name']}!")
    await callback.answer("🐾 Companion Caught!" if success else "Escaped!")

@router.callback_query(F.data.startswith("exp:fight:"))
async def cb_start_fight(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.pop(uid, None) or await db.load_session(f"enc:{uid}")
    bg_delete_session(f"enc:{uid}")
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired.", show_alert=True)
    await callback.answer()
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
    pet_info = PETS.get(p["active_pet_id"]) if p.get("active_pet_id") else None
    weather = await get_today_weather()
    b = create_battle_state(p, enc["monster"], pet_info=pet_info, region_name=enc["region_name"], weather=weather, gauntlet_wave=enc.get("gauntlet_wave", 0))
    bg_save_session(f"pve:{uid}", b)
    await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))

@router.callback_query(F.data.startswith("bat:"))
async def cb_battle_action(callback: CallbackQuery):
    uid = callback.from_user.id
    b = await get_active_battle(uid)
    if not b or b["finished"]:
        return await callback.answer("No active battle.", show_alert=True)

    parts = callback.data.split(":")
    cmd = parts[1]

    if cmd == "flee":
        await callback.answer("Fled!")
        ACTIVE_BATTLES.pop(uid, None)
        bg_delete_session(f"pve:{uid}")
        return await smart_edit(callback, "🏃 <i>Retreated safely!</i>")

    if cmd == "meat":
        async with db.pool.acquire() as conn:
            meat = await conn.fetchrow("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'sea_meat' AND quantity >= 1 RETURNING quantity", uid)
        if not meat:
            return await callback.answer("🍖 Out of Sea-King Meat!", show_alert=True)
        heal = int(b["max_hp"] * 0.35)
        b["hp"] = min(b["max_hp"], b["hp"] + heal)
        b["log"] = [f"🍖 Ate <b>Sea-King Meat</b> → <code>+{heal:,} HP</code>!"]
        await callback.answer(f"+{heal} HP!")
        bg_save_session(f"pve:{uid}", b)
        return await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))

    if cmd == "dial":
        async with db.pool.acquire() as conn:
            dial = await conn.fetchrow("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'impact_dial' AND quantity >= 1 RETURNING quantity", uid)
        if not dial:
            return await callback.answer("🐚 Out of Impact Dials!", show_alert=True)
        b["blocks"] = min(4, b["blocks"] + 1)
        b["log"] = ["🐚 Readied <b>Impact Dial</b> (+1 Real Block)!"]
        await callback.answer("🐚 +1 Block!")
        bg_save_session(f"pve:{uid}", b)
        return await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))

    if cmd == "act":
        res = execute_player_turn(b, parts[2])
        if "error" in res:
            return await callback.answer(res["error"], show_alert=True)

    if not b["finished"]:
        await callback.answer()  # Instant ACK so Telegram stops spinning immediately!
        bg_save_session(f"pve:{uid}", b)
        return await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))

    await callback.answer("⚔️ Match Ended!")
    ACTIVE_BATTLES.pop(uid, None)
    bg_delete_session(f"pve:{uid}")
    m = b["monster"]

    if not b["victory"]:
        async with db.pool.acquire() as conn:
            row = await conn.fetchrow("UPDATE players SET berries = GREATEST(0, berries - (berries / 10)), weapon_durability = GREATEST(0, weapon_durability - 1) WHERE user_id = $1 RETURNING berries", uid)
        return await smart_edit(callback, f"💀 <b>DEFEATED BY {html.escape(m['name'].upper())}...</b>\n▸ Lost <code>10%</code> pocket Berries (Left: <code>{row['berries']:,} ฿</code>)")

    b_min, b_max = m["berries_range"]
    base_berries, base_exp = random.randint(b_min, b_max), m["exp"]
    pet_line, drop_mult, shard_mult = "", 1.0, 1.0
    pet_bonus_b, pet_bonus_e = 0, 0
    berry_mult = 1.10 if b["faction"] == "pirate" else 1.0
    exp_mult = 1.0

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if p.get("active_pet_id") and p["active_pet_id"] in PETS:
            pt_row = await conn.fetchrow("SELECT id, level, exp FROM player_pets WHERE user_id = $1 AND pet_id = $2 LIMIT 1", uid, p["active_pet_id"])
            pt_lv = pt_row["level"] if pt_row else 1
            pb = get_pet_scaled_bonuses(p["active_pet_id"], pt_lv)
            pet_bonus_b, pet_bonus_e = pb.get("berry_flat", 0), pb.get("exp_flat", 0)
            berry_mult += pb.get("berry_mult", 0.0)
            exp_mult += pb.get("exp_mult", 0.0)
            drop_mult += pb.get("drop_rate_mult", 0.0)
            shard_mult = pb.get("shard_luck_mult", 1.0)
            if pt_row:
                new_p_exp = pt_row["exp"] + 15
                new_p_lv = pt_lv + (1 if new_p_exp >= pet_exp_needed(pt_lv) else 0)
                await conn.execute("UPDATE player_pets SET exp = $1, level = $2 WHERE id = $3", new_p_exp % pet_exp_needed(pt_lv), new_p_lv, pt_row["id"])
            pet_line = f"\n🐾 <b>{PETS[p['active_pet_id']]['name']}</b> found <code>+{pet_bonus_b} ฿</code> &amp; granted <code>+{pet_bonus_e} EXP</code> to you!"

        final_berries = int(base_berries * berry_mult) + pet_bonus_b
        final_exp = int(base_exp * exp_mult) + pet_bonus_e
        bounty_add = m["bounty_gain"] if b["faction"] in ("pirate", "revolutionary") else 0
        infamy_add = 15 if b["fruit_id"] in ("gura_gura", "magu_magu", "uo_uo_seiryu") else 0
        dropped_msgs = []

        for item_id, item_name, chance in m["drops"]:
            if item_id == "fruit_shard_roll":
                if random.random() < (chance * shard_mult):
                    sfid = p["active_shard_focus"] or random.choice(SHARD_FRUIT_IDS)
                    if not p["active_shard_focus"]:
                        await conn.execute("UPDATE players SET active_shard_focus = $1 WHERE user_id = $2", sfid, uid)
                    await conn.execute(
                        "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'shard', 1) "
                        "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
                        uid, f"shard_{sfid}",
                    )
                    dropped_msgs.append(f"💎 {DEVIL_FRUITS[sfid]['name']} Shard")
            elif random.random() < min(1.0, chance * drop_mult):
                itype = "weapon" if item_id == "seastone_jitte" else ("tool" if item_id in CATCH_TOOLS else "material")
                await conn.execute(
                    "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, 1) "
                    "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
                    uid, item_id, itype,
                )
                dropped_msgs.append(item_name)

        g_wave = b.get("gauntlet_wave", 0)
        if g_wave == 3:
            ore = random.choice(["tamahagane", "wapometal", "whetstone"])
            await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'material', 1) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1", uid, ore)
            dropped_msgs.append(f"🏟️ Gauntlet: {ore.title()}")

        if m["is_gate"] or m["is_yonko"]:
            basket = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'fruit_basket'", uid) or 0
            if basket > 0 and random.random() < (0.25 if m["is_yonko"] else 0.12):
                reinc_fid = "moku_moku" if m["id"] == "gate_smoker" else random.choice(SHARD_FRUIT_IDS)
                await conn.execute("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'fruit_basket'", uid)
                await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'whole_fruit', 1) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1", uid, f"whole_{reinc_fid}")
                dropped_msgs.append(f"🍎🍇 <b>REINCARNATED: {DEVIL_FRUITS[reinc_fid]['name']}!</b>")

        seat_note = ""
        if m["is_yonko"] and p["faction"] == "pirate":
            seat = await conn.fetchrow("SELECT seat_key, title FROM world_seats WHERE npc_boss_id = $1", m["id"])
            if seat:
                await conn.execute("UPDATE world_seats SET holder_user_id = $1, updated_at = NOW() WHERE seat_key = $2", uid, seat["seat_key"])
                await conn.execute("INSERT INTO world_news (category, headline) VALUES ('emperor', $1)", f"NEW EMPEROR: {p['character_name']} defeated {m['name']} for {seat['title']}!")
                seat_note = f"\n👑 <b>SEAT CLAIMED:</b> {seat['title']}!"

        new_lv, new_exp, gained_pts, lv_notes = p["level"], p["exp"] + final_exp, 0, []
        while new_exp >= exp_needed(new_lv):
            new_exp -= exp_needed(new_lv)
            new_lv += 1
            pts = 15 if new_lv in (20, 40, 60, 80, 100) else 5
            if p["race"] == "human" and new_lv % 10 == 0: pts += 2
            gained_pts += pts
        if new_lv > p["level"]:
            lv_notes.append(f"🆙 <b>LEVEL UP!</b> Lv.{p['level']} → <b>Lv.{new_lv}</b> (+{gained_pts} Pts)")

        today_utc = datetime.now(timezone.utc).date()
        k_today = (p.get("kills_today", 0) + 1) if p.get("kills_date") == today_utc else 1
        w_dur_new = p["weapon_durability"] if p["is_black_blade"] else max(0, p["weapon_durability"] - 1)

        unlocked = list(p["unlocked_regions"] or ["east_blue"])
        gate_note = ""
        if m["is_gate"]:
            for reg_data in REGIONS.values():
                if reg_data["gate_boss"] == m["id"] and reg_data["next_region"] and reg_data["next_region"] not in unlocked:
                    nxt = reg_data["next_region"]
                    unlocked.append(nxt)
                    gate_note = f"\n🚪 <b>GATE CLEARED!</b> Unlocked <b>{REGIONS[nxt]['name']}</b> (/travel)!"

        f_exp, f_tier = p["fruit_exp"], p["fruit_tier"]
        if p["fruit_id"]:
            f_exp += int(final_exp * 0.35)
            while f_tier < 4 and f_exp >= FRUIT_TIER_EXP.get(f_tier + 1, 9999999):
                f_tier += 1
                lv_notes.append(f"🍇 <b>FRUIT TIER UP!</b> Tier {f_tier}!")

        await conn.execute(
            """
            UPDATE players
            SET level = $1, exp = $2, stat_points = stat_points + $3, berries = berries + $4,
                bounty = bounty + $5, criminality = criminality + $6, unlocked_regions = $7,
                fruit_exp = $8, fruit_tier = $9, kills_total = kills_total + 1,
                kills_today = $10, kills_date = $11, weapon_durability = $12,
                weapon_kills = weapon_kills + 1, crew_contribution = crew_contribution + 25
            WHERE user_id = $13
            """,
            new_lv, new_exp, gained_pts, final_berries, bounty_add, infamy_add, unlocked,
            f_exp, f_tier, k_today, today_utc, w_dur_new, uid,
        )
        if p.get("crew_id"):
            await conn.execute("UPDATE crews SET renown = renown + 25 WHERE crew_id = $1", p["crew_id"])
        await conn.execute(
            """
            INSERT INTO player_quests (user_id, quest_id, period_type, progress, target, reset_date)
            VALUES ($1, 'daily_hunts', 'daily', 1, 10, (NOW() AT TIME ZONE 'UTC')::DATE)
            ON CONFLICT (user_id, quest_id) DO UPDATE
            SET progress = CASE WHEN player_quests.reset_date < (NOW() AT TIME ZONE 'UTC')::DATE THEN 1 ELSE LEAST(player_quests.target, player_quests.progress + 1) END,
            claimed = CASE WHEN player_quests.reset_date < (NOW() AT TIME ZONE 'UTC')::DATE THEN FALSE ELSE player_quests.claimed END,
            reset_date = (NOW() AT TIME ZONE 'UTC')::DATE
            """,
            uid,
        )

    loot_block = "\n📦 <b>Loot:</b> " + ", ".join(dropped_msgs) if dropped_msgs else ""
    lv_block = ("\n\n" + "\n".join(lv_notes)) if lv_notes else ""
    await smart_edit(
        callback,
        f"🏆 <b>VICTORY — {html.escape(m['name'].upper())}!</b>\n"
        f"▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n"
        f"▸ 💰 Berries: <code>+{final_berries:,} ฿</code>  |  ✨ EXP: <code>+{final_exp:,}</code>"
        f"{f'  |  📜 +{bounty_add:,}' if bounty_add else ''}"
        f"{pet_line}{loot_block}{seat_note}{gate_note}{lv_block}",
    )
    if g_wave in (1, 2):
        nxt_mid, nxt_lv = roll_region_monster(p["current_region"], new_lv, route="storm")
        await start_monster_encounter(callback.bot, callback.message.chat.id, p, nxt_mid, nxt_lv, gauntlet_wave=g_wave + 1)