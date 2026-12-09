import random
import time
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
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

def battle_keyboard(b: dict) -> InlineKeyboardMarkup:
    fid = b["fruit_id"]
    w = b["weapon"]
    rows = [
        [
            btn("⚔️ Strike", callback_data="bat:act:strike"),
            btn(f"🗡️ {w['skill_name'][:18]}", callback_data="bat:act:weapon"),
        ]
    ]
    if fid and fid in FRUIT_ABILITIES and b["fruit_sealed_turns"] == 0:
        s1 = FRUIT_ABILITIES[fid]["sig_1"]
        ult = FRUIT_ABILITIES[fid]["ult"]
        ult_ready = (
            b["fruit_tier"] >= ult["tier_req"]
            and b["charges"] >= ult["charges"]
            and b["energy"] >= ult["energy"]
        )
        if ult_ready:
            ult_btn = btn(f"🔥 {ult['name'][:18]}", callback_data="bat:act:fruit_ult", style="danger")
        else:
            ult_btn = btn(
                f"🔒 {ult['name'][:14]} ({b['charges']}/{ult['charges']}🔥)",
                callback_data="bat:act:fruit_ult",
            )
        rows.append([btn(f"🍇 {s1['name'][:18]}", callback_data="bat:act:fruit_1"), ult_btn])

    rows.append([
        btn("🛡️ Guard & Breathe", callback_data="bat:act:guard"),
        btn("👁️ Parry / Read", callback_data="bat:act:counter"),
    ])
    rows.append([
        btn("🍖 Eat Meat", callback_data="bat:meat"),
        btn("🏳️ Flee", callback_data="bat:flee"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def encounter_text(m: dict, region_name: str) -> str:
    logia_note = "\n💨 <i>Logia Intangibility detected!</i>" if m["is_logia"] else ""
    return (
        f"<b>{region_name}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👹 <b>{m['name']}</b> (Lv. <code>{m['level']}</code>)\n"
        f"🏷️ Threat: <b>{m['tier']}</b>\n"
        f"❤️ HP: <code>{m['max_hp']:,}</code>  •  ⚔️ ATK: <code>{m['atk']}</code>{logia_note}\n\n"
        f"<i>{m['flavor']}</i>"
    )

def encounter_keyboard(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("⚔️ Fight", callback_data=f"exp:fight:{uid}", style="danger"),
            btn("🎁 Rewards", callback_data=f"exp:rewards:{uid}"),
        ],
        [btn("🏃 Flee", callback_data=f"exp:flee:{uid}")],
    ])

async def start_monster_encounter(bot, chat_id: int, player: dict, monster_id: str, spawn_lv: int):
    uid = player["user_id"]
    m = build_monster_instance(monster_id, spawn_lv)
    region_name = REGIONS.get(player["current_region"], REGIONS["east_blue"])["name"]
    PENDING_ENCOUNTERS[uid] = {"monster": m, "region_name": region_name}
    await send_with_optional_media(
        bot,
        chat_id,
        encounter_text(m, region_name),
        reply_markup=encounter_keyboard(uid),
        asset_key=m["asset_key"],
    )

@router.message(Command("explore"))
async def cmd_explore(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/explore</code> in Private Chat so groups stay clean!")

    uid = message.from_user.id
    if uid in ACTIVE_BATTLES and not ACTIVE_BATTLES[uid]["finished"]:
        b = ACTIVE_BATTLES[uid]
        return await message.answer(
            "⚔️ <b>You already have an active battle!</b>\nFinish or flee first:",
            reply_markup=battle_keyboard(b),
        )

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    if p["jail_level"] > 0:
        return await message.answer(
            f"⛓️ You are locked in <b>Impel Down Level {p['jail_level']}</b>!"
        )

    cd = 4.0
    if p["active_pet_id"] == "zeus_homie":
        cd *= (1.0 - PETS["zeus_homie"]["base_buffs"]["explore_cd_cut"])
    now = time.time()
    rem = EXPLORE_COOLDOWNS.get(uid, 0) - now
    if rem > 0:
        return await message.answer(f"⏳ Catch your breath! Wait <code>{rem:.1f}s</code> before exploring again.")
    EXPLORE_COOLDOWNS[uid] = now + cd

    region = p["current_region"]
    dealer_chance = 0.10
    if p["active_pet_id"] == "news_coo":
        dealer_chance += PETS["news_coo"]["base_buffs"]["dealer_luck"]

    roll = random.random()

    # 1. WANDERING UNDERGROUND DEALER
    if roll < dealer_chance:
        offers = DEALER_INVENTORIES.get(region, DEALER_INVENTORIES["east_blue"])
        ACTIVE_DEALERS[uid] = {"expires": now + 180, "offers": offers, "bought": set()}
        lines = "\n".join(f"• <b>{o['name']}</b> — <code>{o['price']:,} ฿</code>" for o in offers)
        rows = [
            [btn(f"💰 Buy {o['name']} ({o['price']:,}฿)", callback_data=f"exp:buy:{i}")]
            for i, o in enumerate(offers)
        ]
        rows.append([btn("👋 Sail Away", callback_data="exp:dealer_leave")])
        return await message.answer(
            f"🕵️ <b>WANDERING UNDERGROUND DEALER!</b>\n"
            f"<i>\"Psst... rare stock before the Navy spots my boat. You have 3 minutes.\"</i>\n\n"
            f"{lines}\n\n💰 Your Pocket: <code>{p['berries']:,} ฿</code>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )

    # 2. WILD GRIND PET ENCOUNTER
    if roll < dealer_chance + 0.12:
        pet_id = random.choice(REGION_PETS.get(region, ["news_coo"]))
        pet = PETS[pet_id]
        PENDING_ENCOUNTERS[uid] = {"pet_id": pet_id}
        bait_label = pet["bait_required"].replace("_", " ").title()
        text = (
            f"🐾 <b>WILD COMPANION SPOTTED!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"✨ <b>{pet['name']}</b> [{pet['rarity']}]\n"
            f"📖 <i>{pet['desc']}</i>\n\n"
            f"🕸️ Requires: <code>{bait_label}</code> (Buy in /shop)\n"
            f"🎯 Base Tame Rate: <code>{int(pet['catch_rate']*100)}%</code>"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn("🍖 Attempt Tame", callback_data=f"exp:tame:{pet_id}", style="success")],
            [btn("👋 Leave It", callback_data="exp:dealer_leave")],
        ])
        return await send_with_optional_media(
            message.bot, message.chat.id, text, reply_markup=kb, asset_key=pet["asset_key"]
        )

    # 3. REGIONAL MONSTER
    mid, spawn_lv = roll_region_monster(region, p["level"])
    await start_monster_encounter(message.bot, message.chat.id, p, mid, spawn_lv)

@router.callback_query(F.data.startswith("exp:rewards:"))
async def cb_rewards(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.get(uid)
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired. Run /explore again.", show_alert=True)
    m = enc["monster"]
    b_min, b_max = m["berries_range"]
    drop_lines = "\n".join(f"• {name} (<code>{chance*100:.1f}%</code>)" for _, name, chance in m["drops"])
    text = (
        f"🎁 <b>POTENTIAL REWARDS — {m['name']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"• 💰 Berries: <code>{b_min:,} – {b_max:,} ฿</code>\n"
        f"• ✨ EXP: <code>{m['exp']:,}</code>\n"
        f"{drop_lines or '• Materials & Gear'}"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("⚔️ Fight Now", callback_data=f"exp:fight:{uid}", style="danger"),
            btn("🔙 Back", callback_data=f"exp:back:{uid}"),
        ]
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("exp:back:"))
async def cb_back_encounter(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.get(uid)
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired.", show_alert=True)
    await smart_edit(
        callback,
        encounter_text(enc["monster"], enc["region_name"]),
        reply_markup=encounter_keyboard(uid),
    )
    await callback.answer()

@router.callback_query(F.data.startswith("exp:flee:"))
async def cb_flee_encounter(callback: CallbackQuery):
    PENDING_ENCOUNTERS.pop(callback.from_user.id, None)
    await smart_edit(callback, "🏃 <i>You slipped past the encounter unnoticed.</i>")
    await callback.answer("Escaped!")

@router.callback_query(F.data == "exp:dealer_leave")
async def cb_dealer_leave(callback: CallbackQuery):
    ACTIVE_DEALERS.pop(callback.from_user.id, None)
    PENDING_ENCOUNTERS.pop(callback.from_user.id, None)
    await smart_edit(callback, "⛵ <i>The boat drifted back into the mist.</i>")
    await callback.answer()

@router.callback_query(F.data.startswith("exp:buy:"))
async def cb_dealer_buy(callback: CallbackQuery):
    uid = callback.from_user.id
    idx = int(callback.data.split(":")[2])
    dealer = ACTIVE_DEALERS.get(uid)
    if not dealer or time.time() > dealer["expires"]:
        return await callback.answer("⌛ The Wandering Dealer already sailed away!", show_alert=True)
    if idx in dealer["bought"]:
        return await callback.answer("Already bought this item!", show_alert=True)

    offer = dealer["offers"][idx]
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "UPDATE players SET berries = berries - $1 WHERE user_id = $2 AND berries >= $1 "
            "RETURNING berries, active_shard_focus",
            offer["price"], uid,
        )
        if not row:
            return await callback.answer("💰 Not enough pocket Berries!", show_alert=True)

        item_id = offer["id"]
        item_type = offer["type"]
        if item_id == "random_shard":
            target_fid = row["active_shard_focus"] or random.choice(SHARD_FRUIT_IDS)
            item_id = f"shard_{target_fid}"
            if not row["active_shard_focus"]:
                await conn.execute(
                    "UPDATE players SET active_shard_focus = $1 WHERE user_id = $2",
                    target_fid, uid,
                )

        await conn.execute(
            """
            INSERT INTO inventory (user_id, item_id, item_type, quantity)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $4
            """,
            uid, item_id, item_type, offer["qty"],
        )

    dealer["bought"].add(idx)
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
        bait = await conn.fetchrow(
            "UPDATE inventory SET quantity = quantity - 1 "
            "WHERE user_id = $1 AND item_id = $2 AND quantity >= 1 RETURNING quantity",
            uid, bait_id,
        )
        if not bait:
            bait_label = bait_id.replace("_", " ").title()
            return await callback.answer(f"🕸️ You need 1x {bait_label} from /shop!", show_alert=True)

        success = random.random() < pet["catch_rate"]
        if success:
            await conn.execute("INSERT INTO player_pets (user_id, pet_id) VALUES ($1, $2)", uid, pet_id)
            await conn.execute(
                "UPDATE players SET active_pet_id = COALESCE(active_pet_id, $1) WHERE user_id = $2",
                pet_id, uid,
            )

    PENDING_ENCOUNTERS.pop(uid, None)
    if success:
        await smart_edit(
            callback,
            f"🎉 <b>TAMED: {pet['name'].upper()}!</b>\n"
            f"▸ <i>{pet['desc']}</i>\n"
            f"▸ Equipped automatically if you had no active pet!",
        )
        await callback.answer("🐾 Companion Caught!")
    else:
        await smart_edit(callback, f"💨 <b>{pet['name']}</b> ate your bait and escaped into the sea!")
        await callback.answer("Failed to tame!")

@router.callback_query(F.data.startswith("exp:fight:"))
async def cb_start_fight(callback: CallbackQuery):
    uid = callback.from_user.id
    enc = PENDING_ENCOUNTERS.pop(uid, None)
    if not enc or "monster" not in enc:
        return await callback.answer("Encounter expired. Run /explore.", show_alert=True)

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    pet_info = PETS.get(p["active_pet_id"]) if p.get("active_pet_id") else None
    b = create_battle_state(p, enc["monster"], pet_info=pet_info, region_name=enc["region_name"])
    await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))
    await callback.answer("⚔️ Battle Start!")

@router.callback_query(F.data.startswith("bat:"))
async def cb_battle_action(callback: CallbackQuery):
    uid = callback.from_user.id
    b = ACTIVE_BATTLES.get(uid)
    if not b or b["finished"]:
        return await callback.answer("No active battle. Use /explore.", show_alert=True)

    parts = callback.data.split(":")
    cmd = parts[1]

    if cmd == "flee":
        ACTIVE_BATTLES.pop(uid, None)
        await smart_edit(callback, "🏃 <i>You retreated safely from combat!</i>")
        return await callback.answer("Fled!")

    if cmd == "meat":
        async with db.pool.acquire() as conn:
            meat = await conn.fetchrow(
                "UPDATE inventory SET quantity = quantity - 1 "
                "WHERE user_id = $1 AND item_id = 'sea_meat' AND quantity >= 1 RETURNING quantity",
                uid,
            )
        if not meat:
            return await callback.answer("🍖 Out of Sea-King Meat! Buy in /shop.", show_alert=True)
        heal = int(b["max_hp"] * 0.35)
        b["hp"] = min(b["max_hp"], b["hp"] + heal)
        b["log"] = [f"🍖 Ate <b>Sea-King Meat</b> → Restored <code>+{heal} HP</code>!"]
        await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))
        return await callback.answer(f"+{heal} HP!")

    if cmd == "act":
        action = parts[2]
        res = execute_player_turn(b, action)
        if "error" in res:
            return await callback.answer(res["error"], show_alert=True)

    if not b["finished"]:
        await smart_edit(callback, format_battle_hud(b), reply_markup=battle_keyboard(b))
        return await callback.answer()

    ACTIVE_BATTLES.pop(uid, None)
    m = b["monster"]

    if not b["victory"]:
        async with db.pool.acquire() as conn:
            row = await conn.fetchrow(
                "UPDATE players SET berries = GREATEST(0, berries - (berries / 10)) "
                "WHERE user_id = $1 RETURNING berries",
                uid,
            )
        await smart_edit(
            callback,
            f"💀 <b>DEFEATED BY {m['name'].upper()}...</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"▸ Dropped <code>10%</code> pocket Berries washing ashore.\n"
            f"▸ Remaining Pocket: <code>{row['berries']:,} ฿</code>\n\n"
            f"<i>Tip: Watch enemy Telegraphs and use Guard or Observation Parry!</i>",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[btn("⚔️ Explore Again", callback_data="exp:again")]]
            ),
        )
        return await callback.answer("Defeated!")

    # === VICTORY REWARDS & PET BONUSES ===
    b_min, b_max = m["berries_range"]
    base_berries = random.randint(b_min, b_max)
    base_exp = m["exp"]
    pet = b["pet_info"]

    berry_mult = 1.10 if b["faction"] == "pirate" else 1.0
    exp_mult = 1.0
    drop_mult = 1.0
    shard_mult = 1.0

    if pet:
        buffs = pet["base_buffs"]
        berry_mult += buffs.get("berry_mult", 0.0)
        exp_mult += buffs.get("exp_mult", 0.0)
        drop_mult += buffs.get("drop_rate_mult", 0.0)
        shard_mult = buffs.get("shard_luck_mult", 1.0)

    final_berries = int(base_berries * berry_mult)
    final_exp = int(base_exp * exp_mult)
    bounty_add = m["bounty_gain"] if b["faction"] in ("pirate", "revolutionary") else 0

    dropped_msgs = []

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

        for item_id, item_name, chance in m["drops"]:
            if item_id == "fruit_shard_roll":
                eff_chance = chance * shard_mult
                if random.random() < eff_chance:
                    shard_drop_id = p["active_shard_focus"] or random.choice(SHARD_FRUIT_IDS)
                    if not p["active_shard_focus"]:
                        await conn.execute(
                            "UPDATE players SET active_shard_focus = $1 WHERE user_id = $2",
                            shard_drop_id, uid,
                        )
                    await conn.execute(
                        """
                        INSERT INTO inventory (user_id, item_id, item_type, quantity)
                        VALUES ($1, $2, 'shard', 1)
                        ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1
                        """,
                        uid, f"shard_{shard_drop_id}",
                    )
                    f_name = DEVIL_FRUITS[shard_drop_id]["name"]
                    dropped_msgs.append(f"💎 <b>SHARD DROP!</b> {f_name} (Magnet Locked!)")
            else:
                if random.random() < min(1.0, chance * drop_mult):
                    itype = "weapon" if item_id == "seastone_jitte" else "material"
                    await conn.execute(
                        """
                        INSERT INTO inventory (user_id, item_id, item_type, quantity)
                        VALUES ($1, $2, $3, 1)
                        ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1
                        """,
                        uid, item_id, itype,
                    )
                    dropped_msgs.append(item_name)

        new_lv = p["level"]
        new_exp = p["exp"] + final_exp
        gained_pts = 0
        lv_notes = []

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
                lv_notes.append("⚡ <b>NEW WORLD AWAKENING:</b> Level 60 reached! Haki unlocked!")

        unlocked = list(p["unlocked_regions"] or ["east_blue"])
        gate_note = ""
        if m["is_gate"]:
            for reg_id, reg_data in REGIONS.items():
                if reg_data["gate_boss"] == m["id"] and reg_data["next_region"]:
                    nxt = reg_data["next_region"]
                    if nxt not in unlocked:
                        unlocked.append(nxt)
                        nxt_name = REGIONS[nxt]["name"]
                        gate_note = f"\n🚪 <b>GATE CLEARED!</b> Unlocked <b>{nxt_name}</b>! Use <code>/travel</code>!"
                        headline = f"{p['epithet']} {p['character_name']} defeated {m['name']} and reached {nxt_name}!"
                        await conn.execute(
                            "INSERT INTO world_news (category, headline) VALUES ('gate', $1)",
                            headline,
                        )

        f_exp = p["fruit_exp"]
        f_tier = p["fruit_tier"]
        if p["fruit_id"]:
            pet_f_mult = 1.25 if p["active_pet_id"] == "zeus_homie" else 1.0
            f_exp += int((final_exp * 0.35) * pet_f_mult)
            while f_tier < 4 and f_exp >= FRUIT_TIER_EXP.get(f_tier + 1, 9999999):
                f_tier += 1
                lv_notes.append(f"🍇 <b>FRUIT TIER UP!</b> Mastery reached <b>Tier {f_tier}</b>!")

        await conn.execute(
            """
            UPDATE players
            SET level = $1, exp = $2, stat_points = stat_points + $3,
                berries = berries + $4, bounty = bounty + $5,
                unlocked_regions = $6, fruit_exp = $7, fruit_tier = $8
            WHERE user_id = $9
            """,
            new_lv, new_exp, gained_pts, final_berries, bounty_add, unlocked, f_exp, f_tier, uid,
        )

        await conn.execute(
            """
            INSERT INTO player_quests (user_id, quest_id, period_type, progress, target, reset_date)
            VALUES ($1, 'daily_hunts', 'daily', 1, 10, (NOW() AT TIME ZONE 'UTC')::DATE)
            ON CONFLICT (user_id, quest_id) DO UPDATE
            SET progress = CASE
                WHEN player_quests.reset_date < (NOW() AT TIME ZONE 'UTC')::DATE THEN 1
                ELSE LEAST(player_quests.target, player_quests.progress + 1)
            END,
            claimed = CASE
                WHEN player_quests.reset_date < (NOW() AT TIME ZONE 'UTC')::DATE THEN FALSE
                ELSE player_quests.claimed
            END,
            reset_date = (NOW() AT TIME ZONE 'UTC')::DATE
            """,
            uid,
        )

    pet_bonus_block = f"\n🐾 <b>PET ({pet['name']}):</b> Grind boosts applied!" if pet else ""
    loot_block = "\n📦 <b>LOOT:</b> " + ", ".join(dropped_msgs) if dropped_msgs else ""
    lv_block = ("\n\n" + "\n".join(lv_notes)) if lv_notes else ""
    bounty_line = f"  |  📜 Bounty: +{bounty_add:,}" if bounty_add else ""

    await smart_edit(
        callback,
        f"🏆 <b>VICTORY — {m['name'].upper()} DEFEATED!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"• 💰 Berries: <code>+{final_berries:,} ฿</code>\n"
        f"• ✨ EXP: <code>+{final_exp:,}</code>{bounty_line}"
        f"{pet_bonus_block}{loot_block}{gate_note}{lv_block}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[btn("⚔️ Explore Again", callback_data="exp:again", style="primary")]]
        ),
    )
    await callback.answer("🏆 Victory!")

@router.callback_query(F.data == "exp:again")
async def cb_explore_again(callback: CallbackQuery):
    uid = callback.from_user.id
    if uid in ACTIVE_BATTLES and not ACTIVE_BATTLES[uid]["finished"]:
        return await callback.answer("Finish your active battle first!", show_alert=True)
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
    mid, spawn_lv = roll_region_monster(p["current_region"], p["level"])
    await callback.message.delete()
    await start_monster_encounter(callback.bot, callback.message.chat.id, p, mid, spawn_lv)
    await callback.answer()