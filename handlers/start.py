import html
import random
import re
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
import config
from database import db
from game.characters import FACTIONS, RACES, REGION_NAMES, compute_derived_stats, exp_needed, get_faction_rank
from game.fruits import SHARD_FRUIT_IDS
from middlewares.registration import REGISTERED_CACHE
from utils.ui_helpers import btn, progress_bar, send_with_optional_media, smart_edit

router = Router()

class OnboardingStates(StatesGroup):
    entering_name = State()
    choosing_race = State()
    choosing_faction = State()
    confirming = State()

def dm_dock_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="/explore"), KeyboardButton(text="/travel"), KeyboardButton(text="/fruit")],
            [KeyboardButton(text="/profile"), KeyboardButton(text="/gate"), KeyboardButton(text="/referral")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )

def races_keyboard() -> InlineKeyboardMarkup:
    keys = list(RACES.keys())
    rows = []
    for i in range(0, len(keys), 2):
        row = [btn(f"{RACES[k]['emoji']} {RACES[k]['name']}", callback_data=f"reg:race_view:{k}") for k in keys[i:i+2]]
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)

def factions_keyboard() -> InlineKeyboardMarkup:
    keys = list(FACTIONS.keys())
    rows = []
    for i in range(0, len(keys), 2):
        row = [btn(f"{FACTIONS[k]['emoji']} {FACTIONS[k]['name']}", callback_data=f"reg:fac_view:{k}") for k in keys[i:i+2]]
        rows.append(row)
    rows.append([btn("🔙 Change Bloodline", callback_data="reg:back_races")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def build_summary_text(data: dict) -> str:
    r = RACES[data["race"]]
    f = FACTIONS[data["faction"]]
    b = r["stat_bonus"]
    ref_line = "\n🎁 <i>Referral Bonus Ready: +1,500 ฿ & 2x Sea-King Meat!</i>" if data.get("referred_by") else ""
    return (
        f"┏━━ 📜 <b>VOYAGER LEDGER PREVIEW</b> ━━┓\n"
        f"◈ <b>Name:</b> {html.escape(data['name'])}\n"
        f"◈ <b>Bloodline:</b> {r['emoji']} {r['name']} <i>({r['title']})</i>\n"
        f"◈ <b>Allegiance:</b> {f['emoji']} {f['name']} <i>({f['ranks'][0]})</i>\n"
        f"◈ <b>Origin Sea:</b> 🌊 East Blue — Foosha Village\n\n"
        f"▸ <b>STARTING ATTRIBUTES</b>\n"
        f"<code>STR {5+b['str_stat']:<2} • VIT {5+b['vit_stat']:<2} • SPD {5+b['spd_stat']:<2}</code>\n"
        f"<code>INT {5+b['int_stat']:<2} • ACC {5+b['acc_stat']:<2} • WILL {5+b['will_stat']:<2}</code>\n\n"
        f"▸ <b>GEAR & COFFERS</b>\n"
        f"• 🗡️ {f['starting_weapon_name']}  |  💰 500 ฿{ref_line}\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"<i>Ready to carve your name into the Grand Line?</i>"
    )

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    uid = message.from_user.id

    async with db.pool.acquire() as conn:
        player = await conn.fetchrow(
            "SELECT * FROM players WHERE user_id = $1 AND character_name != 'Banned User'",
            uid,
        )

    if message.chat.type != "private":
        if player:
            r = RACES.get(player["race"], RACES["human"])
            f = FACTIONS.get(player["faction"], FACTIONS["pirate"])
            return await message.reply(
                f"{f['emoji']} <b>{html.escape(player['epithet'])} {html.escape(player['character_name'])}</b> "
                f"({r['emoji']} Lv.{player['level']})\n"
                f"▸ Group Commands: <code>/profile</code> • <code>/give</code> • <code>/referral</code>"
            )
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            btn("🏴‍☠️ Begin Voyage in DM", url=f"https://t.me/{config.BOT_USERNAME}?start=register", style="primary")
        ]])
        return await message.reply(
            "⚓ <b>The Grand Line Calls!</b>\nCreate your character in Private Chat first to unlock all bot features.",
            reply_markup=kb,
        )

    if player:
        await state.clear()
        REGISTERED_CACHE.add(uid)
        p = dict(player)
        f = FACTIONS.get(p["faction"], FACTIONS["pirate"])
        r = RACES.get(p["race"], RACES["human"])
        region = REGION_NAMES.get(p["current_region"], "🌊 East Blue")

        text = (
            f"┏━━ ⚓ <b>CAPTAIN'S LOG — WELCOME BACK</b> ━━┓\n"
            f"◈ <b>{html.escape(p['epithet'])} {html.escape(p['character_name'])}</b>\n"
            f"◈ {r['emoji']} {r['name']}  •  {f['emoji']} {get_faction_rank(p['faction'], p['level'])}\n"
            f"◈ <b>Sea:</b> {region}\n\n"
            f"▸ <b>Level:</b> <code>{p['level']}</code>  |  <b>Berries:</b> <code>{p['berries']:,} ฿</code>\n"
            f"▸ <b>Bounty:</b> <code>{p['bounty']:,} ฿</code>  |  <b>Stat Pts:</b> <code>{p['stat_points']}</code>\n"
            f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn("👤 Profile", callback_data="prof:open"), btn("🏋️ Train Stats", callback_data="train:open")],
        ])
        await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key="anim_start_voyage")
        await message.answer("🧭 <i>Quick Deck Activated below.</i>", reply_markup=dm_dock_keyboard())
        return

    # Parse optional referral payload (?start=ref_123456)
    referred_by = None
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_") and parts[1][4:].isdigit():
        cand = int(parts[1][4:])
        if cand != uid:
            referred_by = cand

    await state.clear()
    await state.set_state(OnboardingStates.entering_name)
    if referred_by:
        await state.update_data(referred_by=referred_by)

    intro = (
        "🏴‍☠️ <b>WEALTH. FAME. POWER.</b>\n"
        "<i>\"My treasure? If you want it, you can have it! Seek it out!\"</i>\n\n"
        "Welcome to <b>One Piece RPG</b>. There are no gacha pulls here—<b>YOU</b> are the legend.\n\n"
        "✍️ <b>Step 1/3 — Speak Your Name</b>\n"
        "Reply with your character name <i>(2–18 letters/numbers, e.g. <code>Tempest Keny</code>)</i>:"
    )
    await send_with_optional_media(message.bot, message.chat.id, intro, asset_key="anim_start_voyage")

@router.message(OnboardingStates.entering_name)
async def step_enter_name(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    raw_name = (message.text or "").strip()
    clean_name = re.sub(r"\s+", " ", raw_name)
    if len(clean_name) < 2 or len(clean_name) > 18 or not re.match(r"^[A-Za-z0-9 '\-_]+$", clean_name):
        return await message.reply("❌ Use <b>2–18 characters</b> (letters, numbers, spaces, <code>-</code> or <code>'</code> only).")

    await state.update_data(name=clean_name)
    await state.set_state(OnboardingStates.choosing_race)

    text = (
        f"🧬 <b>Step 2/3 — Choose Your Bloodline</b>\n"
        f"Name locked: <b>{html.escape(clean_name)}</b>\n\n"
        f"Select a race below to inspect its innate combat perks & passive:"
    )
    await message.answer(text, reply_markup=races_keyboard())

@router.callback_query(F.data.startswith("reg:race_view:"))
async def cb_view_race(callback: CallbackQuery, state: FSMContext):
    race_id = callback.data.split(":")[2]
    r = RACES.get(race_id)
    if not r:
        return await callback.answer("Unknown race.", show_alert=True)

    b = r["stat_bonus"]
    bonus_line = " • ".join(
        f"{k.replace('_stat','').upper()} {'+' if v>=0 else ''}{v}"
        for k, v in b.items() if v != 0
    )
    text = (
        f"┏━━ {r['emoji']} <b>BLOODLINE: {r['name'].upper()}</b> ━━┓\n"
        f"◈ <i>{r['title']}</i>\n\n"
        f"▸ <b>INNATE PASSIVE</b>\n{r['passive']}\n\n"
        f"▸ <b>STARTING BONUSES</b>\n<code>{bonus_line}</code>\n\n"
        f"<blockquote expandable>{r['lore']}</blockquote>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"✅ Choose {r['name']}", callback_data=f"reg:race_pick:{race_id}", style="success")],
        [btn("🔙 All Bloodlines", callback_data="reg:back_races")],
    ])
    await smart_edit(callback, text, reply_markup=kb, asset_key=r["asset_key"])
    await callback.answer()

@router.callback_query(F.data == "reg:back_races")
async def cb_back_races(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    name = data.get("name", "Voyager")
    await state.set_state(OnboardingStates.choosing_race)
    text = (
        f"🧬 <b>Step 2/3 — Choose Your Bloodline</b>\n"
        f"Voyager: <b>{html.escape(name)}</b>\n\n"
        f"Tap a race to inspect its traits:"
    )
    await smart_edit(callback, text, reply_markup=races_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("reg:race_pick:"))
async def cb_pick_race(callback: CallbackQuery, state: FSMContext):
    race_id = callback.data.split(":")[2]
    if race_id not in RACES:
        return await callback.answer("Invalid race.", show_alert=True)
    await state.update_data(race=race_id)
    await state.set_state(OnboardingStates.choosing_faction)

    r = RACES[race_id]
    text = (
        f"⚖️ <b>Step 3/3 — Swear Your Allegiance</b>\n"
        f"Bloodline: {r['emoji']} <b>{r['name']}</b>\n\n"
        f"Your faction decides your rank ladder, bounty rules, and Marine Fleet salaries:"
    )
    await smart_edit(callback, text, reply_markup=factions_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("reg:fac_view:"))
async def cb_view_faction(callback: CallbackQuery, state: FSMContext):
    fac_id = callback.data.split(":")[2]
    f = FACTIONS.get(fac_id)
    if not f:
        return await callback.answer("Unknown faction.", show_alert=True)

    text = (
        f"┏━━ {f['emoji']} <b>ALLEGIANCE: {f['name'].upper()}</b> ━━┓\n"
        f"▸ <b>FACTION PERK</b>\n{f['perk']}\n\n"
        f"▸ <b>HIGH-STAKES RULE</b>\n{f['rule']}\n\n"
        f"▸ <b>RANK LADDER</b>\n<code>{' → '.join(f['ranks'])}</code>\n\n"
        f"<blockquote expandable>{f['lore']}</blockquote>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"✅ Swear Oath ({f['name']})", callback_data=f"reg:fac_pick:{fac_id}", style="success")],
        [btn("🔙 All Factions", callback_data="reg:back_factions")],
    ])
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "reg:back_factions")
async def cb_back_factions(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    r = RACES[data.get("race", "human")]
    await state.set_state(OnboardingStates.choosing_faction)
    text = (
        f"⚖️ <b>Step 3/3 — Swear Your Allegiance</b>\n"
        f"Bloodline: {r['emoji']} <b>{r['name']}</b>\n\n"
        f"Tap a faction to inspect its perks & rules:"
    )
    await smart_edit(callback, text, reply_markup=factions_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("reg:fac_pick:"))
async def cb_pick_faction(callback: CallbackQuery, state: FSMContext):
    fac_id = callback.data.split(":")[2]
    if fac_id not in FACTIONS:
        return await callback.answer("Invalid faction.", show_alert=True)
    await state.update_data(faction=fac_id)
    await state.set_state(OnboardingStates.confirming)

    data = await state.get_data()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🏴‍☠️ SET SAIL — CONFIRM!", callback_data="reg:confirm_sail", style="success")],
        [btn("🔄 Change Name", callback_data="reg:rename"), btn("🧬 Change Race", callback_data="reg:back_races")],
    ])
    await smart_edit(callback, build_summary_text(data), reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "reg:rename")
async def cb_rename(callback: CallbackQuery, state: FSMContext):
    await state.set_state(OnboardingStates.entering_name)
    await smart_edit(callback, "✍️ <b>Type your new Character Name (2–18 chars):</b>")
    await callback.answer()

@router.callback_query(F.data == "reg:confirm_sail")
async def cb_confirm_sail(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not all(k in data for k in ("name", "race", "faction")):
        return await callback.answer("Session expired. Send /start again.", show_alert=True)

    uid = callback.from_user.id
    username = callback.from_user.username or ""
    r = RACES[data["race"]]
    f = FACTIONS[data["faction"]]
    b = r["stat_bonus"]
    ref_by = data.get("referred_by")
    start_berries = 2000 if ref_by else 500

    async with db.pool.acquire() as conn:
        valid_ref = None
        if ref_by:
            valid_ref = await conn.fetchval("SELECT user_id FROM players WHERE user_id = $1 AND is_banned = FALSE", ref_by)

        await conn.execute(
            """
            INSERT INTO players (
                user_id, username, character_name, race, faction,
                str_stat, vit_stat, spd_stat, int_stat, acc_stat, will_stat,
                weapon_id, berries, referred_by
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            ON CONFLICT (user_id) DO NOTHING
            """,
            uid, username, data["name"], data["race"], data["faction"],
            5 + b["str_stat"], 5 + b["vit_stat"], 5 + b["spd_stat"],
            5 + b["int_stat"], 5 + b["acc_stat"], 5 + b["will_stat"],
            f["starting_weapon"], start_berries if valid_ref else 500, valid_ref,
        )
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'weapon', 1) ON CONFLICT (user_id, item_id) DO NOTHING",
            uid, f["starting_weapon"],
        )

        if valid_ref:
            await conn.execute(
                "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'sea_meat', 'consumable', 2) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 2",
                uid,
            )
            new_cnt = await conn.fetchval(
                "UPDATE players SET berries = berries + 2500, referral_count = referral_count + 1 WHERE user_id = $1 RETURNING referral_count",
                valid_ref,
            )
            await conn.execute(
                "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'beast_lure', 'tool', 1) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
                valid_ref,
            )
            milestone_msg = ""
            if new_cnt == 5:
                await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'prime_bait', 'tool', 2) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 2", valid_ref)
                milestone_msg = "\n🏆 Milestone (5 Recruits): +2x Prime Bait!"
            elif new_cnt == 15:
                await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'fruit_basket', 'tool', 1) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1", valid_ref)
                milestone_msg = "\n🏆 Milestone (15 Recruits): +1x Sacred Fruit Basket!"
            elif new_cnt == 30:
                rand_s = random.choice(SHARD_FRUIT_IDS)
                await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'shard', 1) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1", valid_ref, f"shard_{rand_s}")
                milestone_msg = "\n🏆 Milestone (30 Recruits): +1x Mythical Shard!"

            try:
                await callback.bot.send_message(
                    valid_ref,
                    f"📣 <b>NEW RECRUIT JOINED!</b>\n"
                    f"<b>{html.escape(data['name'])}</b> set sail via your link!\n"
                    f"▸ Reward: <code>+2,500 ฿</code> + <code>1x Beast Lure</code> (Total: {new_cnt}){milestone_msg}"
                )
            except Exception:
                pass

    REGISTERED_CACHE.add(uid)
    await state.clear()

    if config.LOG_CHANNEL_ID:
        try:
            await callback.bot.send_message(
                config.LOG_CHANNEL_ID,
                f"🆕 <b>NEW VOYAGER:</b> {html.escape(data['name'])} (<code>{uid}</code>)\n"
                f"▸ {r['emoji']} {r['name']} | {f['emoji']} {f['name']}",
            )
        except Exception:
            pass

    await smart_edit(
        callback,
        f"🎉 <b>YOUR LEGEND BEGINS, {html.escape(data['name']).upper()}!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ Equipped: 🗡️ <b>{f['starting_weapon_name']}</b>\n"
        f"▸ Region: 🌊 <b>East Blue</b>\n"
        f"▸ Goal: Reach <b>Lv. 25</b> for your 1-of-3 Devil Fruit Draft & <b>Lv. 60</b> for Haki!\n\n"
        f"<i>Use /explore to hunt, /profile to inspect stats, and /referral to invite friends!</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn("👤 Open Profile", callback_data="prof:open")]]),
    )
    await callback.message.answer("⚓ <b>Captain's Quick Deck ready!</b>", reply_markup=dm_dock_keyboard())
    await callback.answer("🏴‍☠️ Set sail!")

def format_profile_text(p: dict) -> str:
    r = RACES.get(p["race"], RACES["human"])
    f = FACTIONS.get(p["faction"], FACTIONS["pirate"])
    derived = compute_derived_stats(p)
    need = exp_needed(p["level"])
    exp_bar = progress_bar(p["exp"], need, length=10)
    rank = get_faction_rank(p["faction"], p["level"])

    fruit_str = p["fruit_id"].replace("_", " ").title() if p["fruit_id"] else ("🚫 Fruitless (Pure Haki)" if p["refused_fruit"] else "None (Unlocks Lv.25)")
    haki_str = (
        f"🛡️ Arm:{p['haki_armament']} | 👁️ Obs:{p['haki_observation']} | 👑 Conq:{p['haki_conqueror']}"
        if p["level"] >= 60 else "🔒 Unlocks at Lv. 60"
    )
    jail_line = f"\n⛓️ <b>IMPRISONED:</b> Impel Down Level {p['jail_level']}!" if p["jail_level"] > 0 else ""

    return (
        f"┏━━ {f['emoji']} <b>{html.escape(p['epithet'])} {html.escape(p['character_name'])}</b> ━━┓\n"
        f"◈ <b>Race:</b> {r['emoji']} {r['name']}  |  <b>Rank:</b> {rank}\n"
        f"◈ <b>Sea:</b> {REGION_NAMES.get(p['current_region'], 'East Blue')}\n"
        f"◈ <b>Lv.{p['level']}</b> [{exp_bar}] <code>{p['exp']:,}/{need:,}</code>\n\n"
        f"▸ <b>WEALTH & INFAMY</b>\n"
        f"• 💰 Pocket: <code>{p['berries']:,} ฿</code>  |  🏦 Bank: <code>{p['bank_berries']:,} ฿</code>\n"
        f"• 📜 Bounty: <code>{p['bounty']:,} ฿</code>  |  ☠️ Infamy: <code>{p['criminality']:,}</code>\n\n"
        f"▸ <b>COMBAT POWER</b>\n"
        f"• ❤️ HP: <code>{derived['max_hp']:,}</code>  •  ⚡ Energy: <code>{derived['max_energy']:,}</code>\n"
        f"• ⚔️ ATK: <code>{derived['atk']}</code>  •  🛡️ DEF: <code>{derived['def']}</code>  •  💨 SPD: <code>{derived['speed']}</code>\n"
        f"• 🎯 Crit: <code>{derived['crit_pct']}%</code>  •  🍃 Dodge: <code>{derived['dodge_pct']}%</code>\n\n"
        f"▸ <b>ATTRIBUTES</b> <i>(Unspent Points: <code>{p['stat_points']}</code>)</i>\n"
        f"<code>STR {p['str_stat']:<3} | VIT {p['vit_stat']:<3} | SPD {p['spd_stat']:<3}</code>\n"
        f"<code>INT {p['int_stat']:<3} | ACC {p['acc_stat']:<3} | WILL {p['will_stat']:<3}</code>\n\n"
        f"▸ <b>ARSENAL</b>\n"
        f"• 🍇 Fruit: <b>{fruit_str}</b>\n"
        f"• 🗡️ Weapon: <b>{p['weapon_id'].replace('_',' ').title()}</b> (+{p['weapon_upgrade']})\n"
        f"• ⚡ Haki: <code>{haki_str}</code>"
        f"{jail_line}\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛"
    )

@router.message(Command("profile"))
async def cmd_profile(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
    if not row:
        return
    p = dict(row)
    rows = [[btn("🔄 Refresh", callback_data=f"prof:refresh:{uid}")]]
    if message.chat.type == "private":
        rows[0].append(btn("🏋️ Train Stats", callback_data="train:open"))
    await message.answer(format_profile_text(p), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

@router.callback_query(F.data == "prof:open")
async def cb_profile_open(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
    if not row:
        return await callback.answer("Not registered.", show_alert=True)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🔄 Refresh", callback_data=f"prof:refresh:{uid}"), btn("🏋️ Train Stats", callback_data="train:open")]
    ])
    await smart_edit(callback, format_profile_text(dict(row)), reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("prof:refresh:"))
async def cb_profile_refresh(callback: CallbackQuery):
    target_uid = int(callback.data.split(":")[2])
    if callback.from_user.id != target_uid:
        return await callback.answer("Only the owner can refresh this card.", show_alert=True)
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", target_uid)
    if not row:
        return await callback.answer("Not found.", show_alert=True)
    rows = [[btn("🔄 Refresh", callback_data=f"prof:refresh:{target_uid}")]]
    if callback.message.chat.type == "private":
        rows[0].append(btn("🏋️ Train Stats", callback_data="train:open"))
    await smart_edit(callback, format_profile_text(dict(row)), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer("Refreshed!")

def train_keyboard(p: dict, step: int = 1) -> InlineKeyboardMarkup:
    other_step = 5 if step == 1 else 1
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"+{step} 💪 STR", callback_data=f"train:add:str_stat:{step}"),
         btn(f"+{step} ❤️ VIT", callback_data=f"train:add:vit_stat:{step}"),
         btn(f"+{step} ⚡ SPD", callback_data=f"train:add:spd_stat:{step}")],
        [btn(f"+{step} 🧠 INT", callback_data=f"train:add:int_stat:{step}"),
         btn(f"+{step} 🎯 ACC", callback_data=f"train:add:acc_stat:{step}"),
         btn(f"+{step} 🔥 WILL", callback_data=f"train:add:will_stat:{step}")],
        [btn(f"⚙️ Switch to +{other_step} Mode", callback_data=f"train:mode:{other_step}"),
         btn("👤 Profile", callback_data="prof:open")],
    ])

def train_text(p: dict) -> str:
    return (
        f"🏋️ <b>STAT TRAINING GROUNDS</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✨ <b>Available Stat Points:</b> <code>{p['stat_points']}</code>\n\n"
        f"• 💪 <b>STR:</b> <code>{p['str_stat']}</code> — Melee & Sword DMG\n"
        f"• ❤️ <b>VIT:</b> <code>{p['vit_stat']}</code> — Max HP & Armor\n"
        f"• ⚡ <b>SPD:</b> <code>{p['spd_stat']}</code> — Initiative & Dodge\n"
        f"• 🧠 <b>INT:</b> <code>{p['int_stat']}</code> — Energy & Fruit Power\n"
        f"• 🎯 <b>ACC:</b> <code>{p['acc_stat']}</code> — Crit & Anti-Dodge\n"
        f"• 🔥 <b>WILL:</b> <code>{p['will_stat']}</code> — Haki Pool & Clash"
    )

@router.message(Command("train"))
async def cmd_train(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/train</code> in Private Chat.")
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", message.from_user.id)
    p = dict(row)
    await message.answer(train_text(p), reply_markup=train_keyboard(p, 1))

@router.callback_query(F.data == "train:open")
async def cb_train_open(callback: CallbackQuery):
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", callback.from_user.id)
    p = dict(row)
    await smart_edit(callback, train_text(p), reply_markup=train_keyboard(p, 1))
    await callback.answer()

@router.callback_query(F.data.startswith("train:mode:"))
async def cb_train_mode(callback: CallbackQuery):
    step = int(callback.data.split(":")[2])
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", callback.from_user.id)
    p = dict(row)
    await smart_edit(callback, train_text(p), reply_markup=train_keyboard(p, step))
    await callback.answer(f"Switched to +{step} allocation")

@router.callback_query(F.data.startswith("train:add:"))
async def cb_train_add(callback: CallbackQuery):
    _, _, col, step_str = callback.data.split(":")
    step = int(step_str)
    if col not in {"str_stat", "vit_stat", "spd_stat", "int_stat", "acc_stat", "will_stat"}:
        return await callback.answer("Invalid stat.", show_alert=True)

    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            f"UPDATE players SET {col} = {col} + $1, stat_points = stat_points - $1 WHERE user_id = $2 AND stat_points >= $1 RETURNING *",
            step, callback.from_user.id,
        )
    if not row:
        return await callback.answer("❌ Not enough Stat Points! Level up via /explore.", show_alert=True)

    p = dict(row)
    await smart_edit(callback, train_text(p), reply_markup=train_keyboard(p, step))
    await callback.answer(f"+{step} {col.replace('_stat','').upper()}!")