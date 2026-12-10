import random
import time
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from database import db
from game.abil_fruits import FRUIT_ABILITIES
from game.characters import exp_needed
from game.combat import (
    ACTIVE_BATTLES,
    create_battle_state,
    execute_player_turn,
    format_battle_hud,
)
from game.fruits import DEVIL_FRUITS, FRUIT_TIER_EXP, SHARD_FRUIT_IDS
from game.monsters import REGIONS, build_monster_instance, roll_region_monster
from game.pets import PETS
from handlers.start import dm_dock_keyboard
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()

PENDING_ENCOUNTERS: dict[int, dict] = {}
ACTIVE_DEALERS: dict[int, dict] = {}
EXPLORE_COOLDOWNS: dict[int, float] = {}

REGION_PETS = {
    "east_blue": ["news_coo", "kung_fu_dugong"],
    "paradise": ["news_coo", "kung_fu_dugong", "humandrill"],
    "new_world": ["humandrill", "zeus_homie", "baby_sea_king"],
}

DEALER_INVENTORIES = {
    "east_blue": [
        {"id": "sea_meat", "type": "consumable", "name": "🍖 Sea-King Meat (x3)", "qty": 3, "price": 450},
        {"id": "beast_lure", "type": "tool", "name": "🕸️ Beast Lure (x2)", "qty": 2, "price": 900},
        {"id": "whetstone", "type": "material", "name": "🪨 Whetstone", "qty": 1, "price": 1200},
    ],
    "paradise": [
        {"id": "prime_bait", "type": "tool", "name": "🍖 Prime Bait (x2)", "qty": 2, "price": 3200},
        {"id": "fruit_basket", "type": "tool", "name": "🍎 Sacred Fruit Basket", "qty": 1, "price": 120000},
        {"id": "seastone_shard", "type": "material", "name": "💠 Seastone Fragment (x2)", "qty": 2, "price": 4500},
    ],
    "new_world": [
        {"id": "seastone_cage", "type": "tool", "name": "⛓️ Seastone Cage", "qty": 1, "price": 25000},
        {"id": "fruit_basket", "type": "tool", "name": "🍎 Sacred Fruit Basket", "qty": 1, "price": 115000},
        {"id": "random_shard", "type": "shard", "name": "✨ Smuggled Mythical Shard (x1)", "qty": 1, "price": 650000},
    ],
}

def grind_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="/explore")]], resize_keyboard=True, is_persistent=True)

@router.message(Command("open"))
async def cmd_open_grind(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/open</code> in Private Chat.")
    await message.answer("⚔️ <b>Grind Deck Opened!</b> Tap <code>/explore</code> below.\n<i>Use /close to restore full deck.</i>", reply_markup=grind_keyboard())

@router.message(Command("close"))
async def cmd_close_grind(message: Message):
    if message.chat.type == "private":
        await message.answer("🧭 <b>Restored Captain's Dock.</b>", reply_markup=dm_dock_keyboard())

def battle_keyboard(b: dict) -> InlineKeyboardMarkup:
    fid = b["fruit_id"]
    w = b["weapon"]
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
                b["fruit_tier"] >= ult["tier_req"]
                and b["charges"] >= ult["charges"]
                and b["energy"] >= ult["energy"]
                and b.get("ult_cd", 0) == 0
                and b.get("ult_uses", 0) < ult["limit"]
            )
            if ult_ok:
                ubtn = btn(f"🔥 {ult['name'][:18]}", callback_data="bat:act:fruit_ult", style="danger")
            elif b.get("ult_cd", 0) > 0:
                ubtn = btn(f"⏳ {ult['name'][:13]} ({b['ult_cd']}t)", callback_data="bat:act:fruit_ult")
            else:
                ubtn = btn(f"🔒 {ult['name'][:14]} ({b['charges']}/{ult['charges']})", callback_data="bat:act:fruit_ult")
            rows.append([btn(f"🍇 {s1['name'][:18]}", callback_data="bat:act:fruit_1"), ubtn])

    rows.append([btn("🛡️ Guard & Breathe", callback_data="bat:act:guard"), btn("👁️ Parry / Read", callback_data="bat:act:counter")])
    rows.append([btn("🍖 Eat Meat", callback_data="bat:meat"), btn("🏳️ Flee", callback_data="bat:flee")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def encounter_text(m: dict, region_name: str) -> str:
    logia_note = "\n💨 <i>Logia Intangibility detected!</i>" if m["is_logia"] else ""
    return (
        f"<b>{region_name}</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"👹 <b>{m['name']}</b> (Lv. <code>{m['level']}</code>)\n"
        f"🏷️ Threat: <b>{m['tier']}</b>\n"
        f"❤️ HP: <code>{m['max_hp']:,}</code>  •  ⚔️ ATK: <code>{m['atk']}</code>{logia_note}\n\n"
        f"<i>{m['flavor']}</i>"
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
        if b:
            ACTIVE_BATTLES[uid] = b
    return b

async def start_monster_encounter(bot, chat_id: int, player: dict, monster_id: str, spawn_lv: int):
    uid = player["user_id"]
    m = build_monster_instance(monster_id, spawn_lv)
    region_name = REGIONS.get(player["current_region"], REGIONS["east_blue"])["name"]
    enc = {"monster": m, "region_name": region_name}
    PENDING_ENCOUNTERS[uid] = enc
    await db.save_session(f"enc:{uid}", enc)
    await send_with_optional_media(bot, chat_id, encounter_text(m, region_name), reply_markup=encounter_keyboard(uid), asset_key=m["asset_key"])

@router.message(Command("explore"))
async def cmd_explore(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/explore</code> in Private Chat!")

    uid = message.from_user.id
    b = await get_active_battle(uid)
    if b and not b["finished"]:
        return await message.answer(
            f"⚔️ <b>Resuming Active Battle!</b>\n\n{format_battle_hud(b)}",
            reply_markup=battle_keyboard(b),
        )

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    if p["jail_level"] > 0:
        return await message.answer(f"⛓️ Locked in <b>Impel Down Level {p['jail_level']}</b>! Use /impeldown.")

    cd = 3.5 * (1.0 - PETS["zeus_homie"]["base_buffs"]["explore_cd_cut"] if p["active_pet_id"] == "zeus_homie" else 1.0)
    now = time.time()
    rem = EXPLORE_COOLDOWNS.get(uid, 0) - now
    if rem > 0:
        return await message.answer(f"⏳ Wait <code>{rem:.1f}s</code> before exploring again.")
    EXPLORE_COOLDOWNS[uid] = now + cd

    region = p["current_region"]
    dealer_chance = 0.10 + (PETS["news_coo"]["base_buffs"]["dealer_luck"] if p["active_pet_id"] == "news_coo" else 0.0)
    roll = random.random()

    if roll < dealer_chance:
        offers = DEALER_INVENTORIES.get(region, DEALER_INVENTORIES["east_blue"])
        dealer = {"expires": now + 180, "offers": offers, "bought": []}
        ACTIVE_DEALERS[uid] = dealer
        await db.save_session(f"dlr:{uid}", dealer)
        lines = "\n".join(f"• <b>{o['name']}</b> — <code>{o['price']:,} ฿</code>" for o in offers)
        rows = [[btn(f"💰 Buy {o['name']} ({o['price']:,}฿)", callback_data=f"exp:buy:{i}")] for i, o in enumerate(offers)]
        rows.append([btn("👋 Sail Away", callback_data="exp:dealer_leave")])
        return await message.answer(
            f"🕵️ <b>WANDERING UNDERGROUND DEALER!</b>\n<i>\"3 minutes before the Navy spots me.\"</i>\n\n{lines}\n\n💰 Pocket: <code>{p['berries']:,} ฿</code>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )

    if roll < dealer_chance + 0.12:
        pet_id = random.choice(REGION_PETS.get(region, ["news_coo"]))
        pet = PETS[pet_id]
        PENDING_ENCOUNTERS[uid] = {"pet_id": pet_id}
        text = (
            f"🐾 <b>WILD COMPANION SPOTTED!</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
            f"✨ <b>{pet['name']}</b> [{pet['rarity']}]\n📖 <i>{pet['desc']}</i>\n\n"
            f"🕸️ Needs: <code>{pet['bait_required'].replace('_',' ').title()}</code> (Buy in /shop)\n"
            f"🎯 Base Tame Rate: <code>{int(pet['catch_rate']*100)}%</code>"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn("🍖 Attempt Tame", callback_data=f"exp:tame:{pet_id}", style="success")],
            [btn("👋 Leave It", callback_data="exp:dealer_leave")],
        ])
        return await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key=pet["asset_key"])

    mid, spawn_lv = roll_region_monster(region, p["level"])
    await start_monster_encounter(message.bot, message.chat.id, p, mid, spawn_lv)

@router.callback_query(F.data.startswith("exp:rewards:"))
async def cb_rewards(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.get(uid) or await db.load_session(f"enc:{uid}")
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired.", show_alert=True)
    PENDING_ENCOUNTERS[uid] = enc
    m = enc["monster"]
    b_min, b_max = m["berries_range"]
    drop_lines = "\n".join(f"• {name} (<code>{chance*100:.1f}%</code>)" for _, name, chance in m["drops"])
    text = f"🎁 <b>REWARDS — {m['name']}</b>\n━━━━━━━━━━━━━━━━━━━━━\n• 💰 <code>{b_min:,}–{b_max:,} ฿</code>\n• ✨ <code>{m['exp']:,} EXP</code>\n{drop_lines}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("⚔️ Fight", callback_data=f"exp:fight:{uid}", style="danger"), btn("🔙 Back", callback_data=f"exp:back:{uid}")]])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("exp:back:"))
async def cb_back_encounter(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.get(uid) or await db.load_session(f"enc:{uid}")
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired.", show_alert=True)
    await smart_edit(callback, encounter_text(enc["monster"], enc["region_name"]), reply_markup=encounter_keyboard(uid))
    await callback.answer()

@router.callback_query(F.data.startswith("exp:flee:"))
async def cb_flee_encounter(callback: CallbackQuery):
    uid = callback.from_user.id
    PENDING_ENCOUNTERS.pop(uid, None)
    await db.delete_session(f"enc:{uid}")
    await smart_edit(callback, "🏃 <i>You slipped past the encounter unnoticed.</i>")
    await callback.answer("Escaped!")

@router.callback_query(F.data == "exp:dealer_leave")
async def cb_dealer_leave(callback: CallbackQuery):
    uid = callback.from_user.id
    ACTIVE_DEALERS.pop(uid, None)
    PENDING_ENCOUNTERS.pop(uid, None)
    await db.delete_session(f"dlr:{uid}")
    await smart_edit(callback, "⛵ <i>The boat drifted back into the mist.</i>")
    await callback.answer()

@router.callback_query(F.data.startswith("exp:buy:"))
async def cb_dealer_buy(callback: CallbackQuery):
    uid = callback.from_user.id
    idx = int(callback.data.split(":")[2])
    dealer = ACTIVE_DEALERS.get(uid) or await db.load_session(f"dlr:{uid}")
    if not dealer or time.time() > dealer["expires"]:
        return await callback.answer("⌛ Dealer sailed away!", show_alert=True)
    if idx in dealer["bought"]:
        return await callback.answer("Already bought!", show_alert=True)

    offer = dealer["offers"][idx]
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 RETURNING berries, active_shard_focus", offer["price"], uid)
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
    await db.save_session(f"dlr:{uid}", dealer)
    await callback.answer(f"✅ Bought {offer['name']}!", show_alert=True)

@router.callback_query(F.data.startswith("exp:tame:"))
async def cb_tame_pet(callback: CallbackQuery):
    uid = callback.from_user.id
    pet_id = callback.data.split(":")[2]
    pet = PETS.get(pet_id)
    if not pet:
        return await callback.answer("Pet fled.", show_alert=True)
    bait_id = pet["bait_required"]
    async with db.pool.acquire() as conn:
        bait = await conn.fetchrow("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = $2 AND quantity >= 1 RETURNING quantity", uid, bait_id)
        if not bait:
            return await callback.answer(f"🕸️ Need 1x {bait_id.replace('_',' ').title()} from /shop!", show_alert=True)
        success = random.random() < pet["catch_rate"]
        if success:
            await conn.execute("INSERT INTO player_pets (user_id, pet_id) VALUES ($1, $2)", uid, pet_id)
            await conn.execute("UPDATE players SET active_pet_id = COALESCE(active_pet_id, $1) WHERE user_id = $2", pet_id, uid)
    PENDING_ENCOUNTERS.pop(uid, None)
    await smart_edit(callback, f"🎉 <b>TAMED: {pet['name'].upper()}!</b>\n<i>{pet['desc']}</i>" if success else f"💨 <b>{pet['name']}</b> escaped!")
    await callback.answer("🐾 Tamed!" if success else "Escaped!")

@router.callback_query(F.data.startswith("exp:fight:"))
async def cb_start_fight(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.pop(uid, None) or await db.load_session(f"enc:{uid}")
    await db.delete_session(f"enc:{uid}")
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired. Run /explore.", show_alert=True)
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
    pet_info = PETS.get(p["active_pet_id"]) if p.get("active_pet_id") else None
    b = create_battle_state(p, enc["monster"], pet_info=pet_info, region_name=enc["region_name"])
    await db.save_session(f"pve:{uid}", b)
    await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))
    await callback.answer("⚔️ Fight!")

@router.callback_query(F.data.startswith("bat:"))
async def cb_battle_action(callback: CallbackQuery):
    uid = callback.from_user.id
    b = await get_active_battle(uid)
    if not b or b["finished"]:
        return await callback.answer("No active battle. Use /explore.", show_alert=True)

    parts = callback.data.split(":")
    cmd = parts[1]

    if cmd == "flee":
        ACTIVE_BATTLES.pop(uid, None)
        await db.delete_session(f"pve:{uid}")
        await smart_edit(callback, "🏃 <i>You retreated safely!</i>")
        return await callback.answer("Fled!")

    if cmd == "meat":
        async with db.pool.acquire() as conn:
            meat = await conn.fetchrow("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'sea_meat' AND quantity >= 1 RETURNING quantity", uid)
        if not meat:
            return await callback.answer("🍖 Out of Sea-King Meat! Buy in /shop.", show_alert=True)
        heal = int(b["max_hp"] * 0.35)
        b["hp"] = min(b["max_hp"], b["hp"] + heal)
        b["log"] = [f"🍖 Ate <b>Sea-King Meat</b> → <code>+{heal} HP</code>!"]
        await db.save_session(f"pve:{uid}", b)
        await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))
        return await callback.answer(f"+{heal} HP!")

    if cmd == "act":
        res = execute_player_turn(b, parts[2])
        if "error" in res:
            return await callback.answer(res["error"], show_alert=True)

    if not b["finished"]:
        await db.save_session(f"pve:{uid}", b)
        await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))
        return await callback.answer()

    ACTIVE_BATTLES.pop(uid, None)
    await db.delete_session(f"pve:{uid}")
    m = b["monster"]

    if not b["victory"]:
        async with db.pool.acquire() as conn:
            row = await conn.fetchrow("UPDATE players SET berries = GREATEST(0, berries - (berries / 10)) WHERE user_id = $1 RETURNING berries", uid)
        await smart_edit(
            callback,
            f"💀 <b>DEFEATED BY {m['name'].upper()}...</b>\n▸ Dropped <code>10%</code> pocket Berries (Left: <code>{row['berries']:,} ฿</code>)",
        )
        return await callback.answer("Defeated!")

    b_min, b_max = m["berries_range"]
    pet = b["pet_info"]
    berry_mult = 1.10 if b["faction"] == "pirate" else 1.0
    exp_mult, drop_mult, shard_mult = 1.0, 1.0, 1.0
    if pet:
        buffs = pet["base_buffs"]
        berry_mult += buffs.get("berry_mult", 0.0)
        exp_mult += buffs.get("exp_mult", 0.0)
        drop_mult += buffs.get("drop_rate_mult", 0.0)
        shard_mult = buffs.get("shard_luck_mult", 1.0)

    final_berries = int(random.randint(b_min, b_max) * berry_mult)
    final_exp = int(m["exp"] * exp_mult)
    bounty_add = m["bounty_gain"] if b["faction"] in ("pirate", "revolutionary") else 0
    infamy_add = 15 if b["fruit_id"] in ("gura_gura", "magu_magu", "uo_uo_seiryu") else 0
    dropped_msgs = []

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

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
                    dropped_msgs.append(f"💎 <b>SHARD:</b> {DEVIL_FRUITS[sfid]['name']}")
            elif random.random() < min(1.0, chance * drop_mult):
                itype = "weapon" if item_id == "seastone_jitte" else "material"
                await conn.execute(
                    "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, $3, 1) "
                    "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
                    uid, item_id, itype,
                )
                dropped_msgs.append(item_name)

        # Sacred Fruit Basket Reincarnation on Gate/Logia Bosses!
        if m["is_gate"]:
            basket = await conn.fetchval("SELECT quantity FROM inventory WHERE user_id = $1 AND item_id = 'fruit_basket'", uid) or 0
            if basket > 0 and random.random() < 0.12:
                reinc_fid = "moku_moku" if m["id"] == "gate_smoker" else random.choice(SHARD_FRUIT_IDS)
                await conn.execute("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'fruit_basket'", uid)
                await conn.execute(
                    "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'whole_fruit', 1) "
                    "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
                    uid, f"whole_{reinc_fid}",
                )
                dropped_msgs.append(f"🍎🍇 <b>REINCARNATED:</b> {DEVIL_FRUITS[reinc_fid]['name']}!")
                await conn.execute("INSERT INTO world_news (category, headline) VALUES ('fruit', $1)", f"REINCARNATION: {p['character_name']} caught {DEVIL_FRUITS[reinc_fid]['name']} inside a Fruit Basket!")

        new_lv, new_exp, gained_pts, lv_notes = p["level"], p["exp"] + final_exp, 0, []
        while new_exp >= exp_needed(new_lv):
            new_exp -= exp_needed(new_lv)
            new_lv += 1
            pts = 15 if new_lv in (20, 40, 60, 80, 100) else 5
            if p["race"] == "human" and new_lv % 10 == 0:
                pts += 2
            gained_pts += pts

        if new_lv > p["level"]:
            old_lv = p["level"]
            lv_notes.append(f"🆙 <b>LEVEL UP!</b> Lv.{old_lv} → <b>Lv.{new_lv}</b> (+{gained_pts} Pts)")
            if old_lv < 25 <= new_lv:
                lv_notes.append("🍇 <b>UNLOCKED:</b> Type <code>/fruit</code> for your 1-of-3 Draft!")
            if old_lv < 60 <= new_lv:
                lv_notes.append("⚡ <b>NEW WORLD AWAKENING:</b> Level 60 reached! /haki unlocked!")

        unlocked = list(p["unlocked_regions"] or ["east_blue"])
        gate_note = ""
        if m["is_gate"]:
            for reg_data in REGIONS.values():
                if reg_data["gate_boss"] == m["id"] and reg_data["next_region"]:
                    nxt = reg_data["next_region"]
                    if nxt not in unlocked:
                        unlocked.append(nxt)
                        gate_note = f"\n🚪 <b>GATE CLEARED!</b> Unlocked <b>{REGIONS[nxt]['name']}</b> (/travel)!"
                        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('gate', $1)", f"{p['epithet']} {p['character_name']} defeated {m['name']}!")

        f_exp, f_tier = p["fruit_exp"], p["fruit_tier"]
        if p["fruit_id"]:
            f_exp += int((final_exp * 0.35) * (1.25 if p["active_pet_id"] == "zeus_homie" else 1.0))
            while f_tier < 4 and f_exp >= FRUIT_TIER_EXP.get(f_tier + 1, 9999999):
                f_tier += 1
                lv_notes.append(f"🍇 <b>FRUIT TIER UP!</b> Tier {f_tier}!")

        await conn.execute(
            """
            UPDATE players
            SET level = $1, exp = $2, stat_points = stat_points + $3,
                berries = berries + $4, bounty = bounty + $5, criminality = criminality + $6,
                unlocked_regions = $7, fruit_exp = $8, fruit_tier = $9
            WHERE user_id = $10
            """,
            new_lv, new_exp, gained_pts, final_berries, bounty_add, infamy_add, unlocked, f_exp, f_tier, uid,
        )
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

    pet_block = f"\n🐾 <b>PET ({pet['name']}):</b> Grind boosts applied!" if pet else ""
    loot_block = "\n📦 <b>LOOT:</b> " + ", ".join(dropped_msgs) if dropped_msgs else ""
    lv_block = ("\n\n" + "\n".join(lv_notes)) if lv_notes else ""
    await smart_edit(
        callback,
        f"🏆 <b>VICTORY — {m['name'].upper()}!</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
        f"• 💰 Berries: <code>+{final_berries:,} ฿</code>  |  ✨ EXP: <code>+{final_exp:,}</code>"
        f"{f'  |  📜 +{bounty_add:,}' if bounty_add else ''}"
        f"{pet_block}{loot_block}{gate_note}{lv_block}",
    )
    await callback.answer("🏆 Victory!")