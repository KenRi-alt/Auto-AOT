import html
import re
from datetime import datetime, timezone
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, KeyboardButton, Message, ReplyKeyboardMarkup
import config
from database import db
from game.characters import FACTIONS, RACES, REGION_SECTORS, compute_derived_stats, exp_needed, get_faction_rank
from game.weapons import WEAPONS
from middlewares.registration import REGISTERED_CACHE
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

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
            [KeyboardButton(text="/profile"), KeyboardButton(text="/gate"), KeyboardButton(text="/shop")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )

def races_keyboard() -> InlineKeyboardMarkup:
    keys = list(RACES.keys())
    return InlineKeyboardMarkup(inline_keyboard=[[btn(f"{RACES[k]['emoji']} {RACES[k]['name']}", callback_data=f"reg:race_view:{k}") for k in keys[i:i+2]] for i in range(0, len(keys), 2)])

def factions_keyboard() -> InlineKeyboardMarkup:
    keys = list(FACTIONS.keys())
    rows = [[btn(f"{FACTIONS[k]['emoji']} {FACTIONS[k]['name']}", callback_data=f"reg:fac_view:{k}") for k in keys[i:i+2]] for i in range(0, len(keys), 2)]
    rows.append([btn("🔙 Change Bloodline", callback_data="reg:back_races")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def build_summary_text(data: dict) -> str:
    r, f = RACES[data["race"]], FACTIONS[data["faction"]]
    b = r["stat_bonus"]
    ref_line = "\n🎁 <i>Referral Gift: +1,500 ฿ &amp; 2x Sea-King Meat</i>" if data.get("referred_by") else ""
    return (
        f"📜 <b>𝓥𝓸𝔂𝓪𝓰𝓮𝓻 𝓛𝓮𝓭𝓰𝓮𝓻</b>\n"
        f"───────────────\n"
        f"▸ Name: <b>{html.escape(data['name'])}</b>\n"
        f"▸ Bloodline: {r['emoji']} {r['name']}\n"
        f"▸ Allegiance: {f['emoji']} {f['name']}\n\n"
        f"╭─ <b>Starting Attributes</b>\n"
        f"├ <code>STR {5+b['str_stat']:<2} • VIT {5+b['vit_stat']:<2} • SPD {5+b['spd_stat']:<2}</code>\n"
        f"╰ <code>INT {5+b['int_stat']:<2} • ACC {5+b['acc_stat']:<2} • WILL {5+b['will_stat']:<2}</code>\n"
        f"▸ 🗡️ {f['starting_weapon_name']} | 💰 250 ฿{ref_line}"
    )

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        player = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1 AND character_name != 'Banned User'", uid)

    if message.chat.type != "private":
        if player:
            return await message.reply(f"⚓ <b>{html.escape(player['character_name'])}</b>, your voyage is active!")
        kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🏴‍☠️ Start in DM", url=f"https://t.me/{config.BOT_USERNAME}?start=register", style="primary")]])
        return await message.reply("⚓ <b>Start your voyage in Private Chat first!</b>", reply_markup=kb)

    if player:
        await state.clear()
        REGISTERED_CACHE.add(uid)
        p = dict(player)
        f, r = FACTIONS.get(p["faction"], FACTIONS["pirate"]), RACES.get(p["race"], RACES["human"])
        text = (
            f"⚓ <b>𝓒𝓪𝓹𝓽𝓪𝓲𝓷'𝓼 𝓛𝓸𝓰</b>\n"
            f"───────────────\n"
            f"▸ <b>{html.escape(p['character_name'])}</b> ({r['emoji']} {r['name']} • {f['emoji']} {get_faction_rank(p['faction'], p['level'])})\n"
            f"▸ Lv.<code>{p['level']}</code> • 💰 <code>{p['berries']:,} ฿</code> • ✨ Pts: <code>{p['stat_points']}</code>"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[[btn("👤 Profile", callback_data=f"prof:tab:{uid}:ov"), btn("🏋️ Train", callback_data="train:open")]])
        await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key="anim_start_voyage")
        await message.answer("🧭 <i>Quick Deck Activated.</i>", reply_markup=dm_dock_keyboard())
        return

    referred_by = None
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_") and parts[1][4:].isdigit() and int(parts[1][4:]) != uid:
        referred_by = int(parts[1][4:])

    await state.clear()
    await state.set_state(OnboardingStates.entering_name)
    if referred_by:
        await state.update_data(referred_by=referred_by)

    intro = (
        "🏴‍☠️ <b>𝓦𝓔𝓐𝓛𝓣𝓗. 𝓕𝓐𝓜𝓔. 𝓟𝓞𝓦𝓔𝓡.</b>\n"
        "<blockquote><i>\"My treasure? If you want it, you can have it! Seek it out!\"</i></blockquote>\n"
        "Welcome to <b>One Piece RPG</b>. No gacha pulls—<b>YOU</b> are the legend.\n\n"
        "✍️ <b>Step 1/3 — Speak Your Name</b>\n"
        "Reply with your character name <i>(2–18 chars, e.g. <code>Tempest Keny</code>)</i>:"
    )
    await send_with_optional_media(message.bot, message.chat.id, intro, asset_key="anim_start_voyage")

@router.message(OnboardingStates.entering_name)
async def step_enter_name(message: Message, state: FSMContext):
    if message.chat.type != "private": return
    clean_name = re.sub(r"\s+", " ", (message.text or "").strip())
    if len(clean_name) < 2 or len(clean_name) > 18 or not re.match(r"^[A-Za-z0-9 '\-_]+$", clean_name):
        return await message.reply("❌ Use <b>2–18 characters</b> (letters, numbers, spaces, <code>-</code> or <code>'</code>).")
    await state.update_data(name=clean_name)
    await state.set_state(OnboardingStates.choosing_race)
    await message.answer(f"🧬 <b>Step 2/3 — 𝓑𝓵𝓸𝓸𝓭𝓵𝓲𝓷𝓮</b>\n▸ Voyager: <b>{html.escape(clean_name)}</b>", reply_markup=races_keyboard())

@router.callback_query(F.data.startswith("reg:race_view:"))
async def cb_view_race(callback: CallbackQuery, state: FSMContext):
    race_id = callback.data.split(":")[2]
    r = RACES.get(race_id)
    if not r: return await callback.answer("Unknown.", show_alert=True)
    bonus = " • ".join(f"{k.replace('_stat','').upper()} {'+' if v>=0 else ''}{v}" for k, v in r["stat_bonus"].items() if v != 0)
    text = (
        f"{r['emoji']} <b>{r['name'].upper()}</b> — <i>{r['title']}</i>\n"
        f"───────────────\n"
        f"╭─ <b>Passive:</b> {r['passive']}\n"
        f"╰ <b>Bonuses:</b> <code>{bonus}</code>\n"
        f"<blockquote expandable>{r['lore']}</blockquote>"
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
    await state.set_state(OnboardingStates.choosing_race)
    await smart_edit(callback, f"🧬 <b>Step 2/3 — 𝓑𝓵𝓸𝓸𝓭𝓵𝓲𝓷𝓮</b>\n▸ Voyager: <b>{html.escape(data.get('name', 'Voyager'))}</b>", reply_markup=races_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("reg:race_pick:"))
async def cb_pick_race(callback: CallbackQuery, state: FSMContext):
    race_id = callback.data.split(":")[2]
    if race_id not in RACES: return await callback.answer("Invalid.", show_alert=True)
    await state.update_data(race=race_id)
    await state.set_state(OnboardingStates.choosing_faction)
    r = RACES[race_id]
    await smart_edit(callback, f"⚖️ <b>Step 3/3 — 𝓐𝓵𝓵𝓮𝓰𝓲𝓪𝓷𝓬𝓮</b>\n▸ Bloodline: {r['emoji']} <b>{r['name']}</b>", reply_markup=factions_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("reg:fac_view:"))
async def cb_view_faction(callback: CallbackQuery, state: FSMContext):
    fac_id = callback.data.split(":")[2]
    f = FACTIONS.get(fac_id)
    if not f: return await callback.answer("Unknown.", show_alert=True)
    text = (
        f"{f['emoji']} <b>{f['name'].upper()}</b>\n"
        f"───────────────\n"
        f"╭─ <b>Perk:</b> {f['perk']}\n"
        f"├ <b>Rule:</b> {f['rule']}\n"
        f"╰ <b>Ranks:</b> <code>{' → '.join(f['ranks'])}</code>\n"
        f"<blockquote expandable>{f['lore']}</blockquote>"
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
    await smart_edit(callback, f"⚖️ <b>Step 3/3 — 𝓐𝓵𝓵𝓮𝓰𝓲𝓪𝓷𝓬𝓮</b>\n▸ Bloodline: {r['emoji']} <b>{r['name']}</b>", reply_markup=factions_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("reg:fac_pick:"))
async def cb_pick_faction(callback: CallbackQuery, state: FSMContext):
    fac_id = callback.data.split(":")[2]
    if fac_id not in FACTIONS: return await callback.answer("Invalid.", show_alert=True)
    await state.update_data(faction=fac_id)
    await state.set_state(OnboardingStates.confirming)
    data = await state.get_data()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🏴‍☠️ SET SAIL!", callback_data="reg:confirm_sail", style="success")],
        [btn("🔄 Name", callback_data="reg:rename"), btn("🧬 Race", callback_data="reg:back_races")],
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
        return await callback.answer("Session expired. Send /start.", show_alert=True)
    uid, username = callback.from_user.id, callback.from_user.username or ""
    r, f = RACES[data["race"]], FACTIONS[data["faction"]]
    b = r["stat_bonus"]
    w_dur = WEAPONS[f["starting_weapon"]]["durability_max"]
    ref_by = data.get("referred_by")

    async with db.pool.acquire() as conn:
        valid_ref = await conn.fetchval("SELECT user_id FROM players WHERE user_id = $1 AND is_banned = FALSE", ref_by) if ref_by else None
        await conn.execute(
            """
            INSERT INTO players (
                user_id, username, character_name, race, faction,
                str_stat, vit_stat, spd_stat, int_stat, acc_stat, will_stat,
                weapon_id, weapon_durability, weapon_max_durability, berries, referred_by
            )
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$13,$14,$15)
            ON CONFLICT (user_id) DO NOTHING
            """,
            uid, username, data["name"], data["race"], data["faction"],
            5 + b["str_stat"], 5 + b["vit_stat"], 5 + b["spd_stat"],
            5 + b["int_stat"], 5 + b["acc_stat"], 5 + b["will_stat"],
            f["starting_weapon"], w_dur, 1750 if valid_ref else 250, valid_ref,
        )
        await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, $2, 'weapon', 1) ON CONFLICT (user_id, item_id) DO NOTHING", uid, f["starting_weapon"])
        if valid_ref:
            await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'sea_meat', 'consumable', 2) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 2", uid)
            new_cnt = await conn.fetchval("UPDATE players SET berries = berries + 2500, referral_count = referral_count + 1 WHERE user_id = $1 RETURNING referral_count", valid_ref)
            await conn.execute("INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'ship_snare', 'tool', 1) ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1", valid_ref)
            try: await callback.bot.send_message(valid_ref, f"📣 <b>Recruit Joined:</b> {html.escape(data['name'])}! (+2,500 ฿ &amp; Snare • Total: {new_cnt})")
            except Exception: pass

    REGISTERED_CACHE.add(uid)
    await state.clear()
    await smart_edit(
        callback,
        f"🎉 <b>𝓢𝓮𝓽 𝓢𝓪𝓲𝓵, {html.escape(data['name'])}!</b>\n"
        f"───────────────\n"
        f"▸ Weapon: 🗡️ <b>{f['starting_weapon_name']}</b>\n"
        f"▸ Sea: 🌊 East Blue\n"
        f"<i>Use /explore to hunt &amp; /help for all commands.</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn("👤 Open Profile", callback_data=f"prof:tab:{uid}:ov")]]),
    )
    await callback.message.answer("⚓ <b>Captain's Dock ready!</b>", reply_markup=dm_dock_keyboard())
    await callback.answer("🏴‍☠️ Set sail!")

# ==========================
# EXOTIC MOBILE-PROOF /profile
# ==========================
def format_profile_tab(p: dict, crew_row: dict | None, tab: str = "ov") -> str:
    r = RACES.get(p["race"], RACES["human"])
    f = FACTIONS.get(p["faction"], FACTIONS["pirate"])
    derived = compute_derived_stats(p)
    need = exp_needed(p["level"])
    today_utc = datetime.now(timezone.utc).date()
    kills_today = p.get("kills_today", 0) if p.get("kills_date") == today_utc else 0
    join_str = p["created_at"].strftime("%d/%m/%y") if p.get("created_at") else "—"
    sec_label = REGION_SECTORS.get(p.get("current_region", "east_blue"), {}).get(p.get("current_sector", "foosha_reef"), "「 Open Sea 」")

    if tab == "st":
        return (
            f"📊 <b>𝓢𝓽𝓪𝓽𝓼 • {html.escape(p['character_name'])}</b>\n"
            f"───────────────\n"
            f"▸ {r['emoji']} {r['name']} • {f['emoji']} {get_faction_rank(p['faction'], p['level'])}\n\n"
            f"╭─ <b>Attributes</b> <i>(Unspent: <code>{p['stat_points']}</code>)</i>\n"
            f"├ 💪 STR <code>{p['str_stat']:<3}</code> • ❤️ VIT <code>{p['vit_stat']}</code>\n"
            f"├ ⚡ SPD <code>{p['spd_stat']:<3}</code> • 🧠 INT <code>{p['int_stat']}</code>\n"
            f"╰ 🎯 ACC <code>{p['acc_stat']:<3}</code> • 🔥 WILL <code>{p['will_stat']}</code>\n\n"
            f"╭─ <b>Combat Power</b>\n"
            f"├ ❤️ HP: <code>{derived['max_hp']:,}</code> • ⚡ Stamina: <code>200</code>\n"
            f"├ ⚔️ ATK: <code>{derived['atk']}</code> • 🛡️ DEF: <code>{derived['def']}</code>\n"
            f"╰ 🎯 Crit: <code>{derived['crit_pct']}%</code> • 🍃 Dodge: <code>{derived['dodge_pct']}%</code>"
        )

    if tab == "ar":
        f1 = p["fruit_id"].replace("_", " ").title() if p["fruit_id"] else ("🚫 Fruitless (100% Conqueror)" if p["refused_fruit"] else "None (Lv.25)")
        f2 = f"\n├ 🌑 2nd: <b>{p['fruit_id_2'].replace('_',' ').title()}</b> (T{p['fruit_tier_2']}/5)" if p.get("fruit_id_2") else ""
        haki_s = f"Arm {p['haki_armament']} • Obs {p['haki_observation']} • Conq {p['haki_conqueror']}" if p["level"] >= 60 else "🔒 Unlocks Lv.60"
        w_name = WEAPONS.get(p["weapon_id"], WEAPONS["rusty_cutlass"])["name"]
        bb = "🖤Kokuto" if p["is_black_blade"] else f"{p['weapon_durability']}/{p['weapon_max_durability']}"
        return (
            f"⚡ <b>𝓐𝓻𝓼𝓮𝓷𝓪𝓵 • {html.escape(p['character_name'])}</b>\n"
            f"───────────────\n"
            f"╭─ <b>Powers</b>\n"
            f"├ 🍇 Fruit: <b>{f1}</b> (T{p['fruit_tier']}/5){f2}\n"
            f"├ ⚡ Haki: <code>{haki_s}</code>\n"
            f"├ 🗡️ Blade: <b>{w_name}</b> (+{p['weapon_upgrade']} • {bb})\n"
            f"╰ 🐾 Pet: <b>{p['active_pet_id'].replace('_',' ').title() if p['active_pet_id'] else 'None'}</b>\n\n"
            f"╭─ <b>Wealth &amp; Record</b>\n"
            f"├ 💰 Pocket: <code>{p['berries']:,} ฿</code> | 🏦 Vault: <code>{p['bank_berries']:,} ฿</code>\n"
            f"╰ 📜 Bounty: <code>{p['bounty']:,} ฿</code> | ☠️ Infamy: <code>{p['criminality']:,}</code>"
        )

    if crew_row:
        c_icon = "⚓" if crew_row["faction"] == "marine" else ("🐉" if crew_row["faction"] == "revolutionary" else "🏴‍☠️")
        role_t = p.get("crew_role", "Member").replace("_", " ").title()
        crew_blk = f"\n{c_icon} <b>{'Fleet' if crew_row['faction']=='marine' else 'Crew'}:</b> {html.escape(crew_row['name'])}\n🏙 <b>Contribution:</b> <code>{p.get('crew_contribution', 0):,}</code> 〖{role_t}〗\n"
    else:
        crew_blk = "\n🏴‍☠️ <b>Crew:</b> Independent\n"

    jail_l = f"\n⛓️ <b>Impel Down:</b> Level {p['jail_level']}" if p["jail_level"] > 0 else ""
    return (
        f"🏴‍☠️ <b>𝓟𝓻𝓸𝓯𝓲𝓵𝓮</b>\n"
        f"───────────────\n"
        f"► <b>Name :</b> {html.escape(p['character_name'])}\n"
        f"► <b>ID :</b> <code>{p['user_id']}</code>\n"
        f"► <b>Level :</b> <code>{p['level']}</code>\n"
        f"<b>Exp needed :</b> <code>{p['exp']:,}/{need:,}</code>\n\n"
        f"<b>Kills count :</b> <code>{p.get('kills_total', 0):,}</code>\n"
        f"► <b>Location :</b> {sec_label}\n"
        f"{crew_blk}"
        f"<b>Defeated today :</b> <code>{kills_today}</code>{jail_l}\n"
        f"───────────────\n"
        f"<i>Join date : {join_str}</i>"
    )

def profile_kb(uid: int, is_dm: bool, viewer_id: int) -> InlineKeyboardMarkup:
    rows = [[btn("👤 Overview", callback_data=f"prof:tab:{uid}:ov"), btn("📊 Stats", callback_data=f"prof:tab:{uid}:st"), btn("⚡ Arsenal", callback_data=f"prof:tab:{uid}:ar")]]
    if is_dm and viewer_id == uid:
        rows.append([btn("🏋️ Train Stats", callback_data="train:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("profile"))
async def cmd_profile(message: Message):
    t_uid = message.reply_to_message.from_user.id if (message.reply_to_message and message.reply_to_message.from_user) else message.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1 AND character_name != 'Banned User'", t_uid)
        if not row: return await message.reply("❌ Voyager not registered.")
        p = dict(row)
        crew = await conn.fetchrow("SELECT name, faction FROM crews WHERE crew_id = $1", p["crew_id"]) if p.get("crew_id") else None
    await message.answer(format_profile_tab(p, dict(crew) if crew else None, "ov"), reply_markup=profile_kb(t_uid, message.chat.type == "private", message.from_user.id))

@router.callback_query(F.data.startswith("prof:tab:"))
async def cb_profile_tab(callback: CallbackQuery):
    _, _, uid_s, tab = callback.data.split(":")
    t_uid = int(uid_s)
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", t_uid)
        if not row: return await callback.answer("Not found.", show_alert=True)
        p = dict(row)
        crew = await conn.fetchrow("SELECT name, faction FROM crews WHERE crew_id = $1", p["crew_id"]) if p.get("crew_id") else None
    await smart_edit(callback, format_profile_tab(p, dict(crew) if crew else None, tab), reply_markup=profile_kb(t_uid, callback.message.chat.type == "private", callback.from_user.id))
    await callback.answer()

def train_keyboard(p: dict, step: int = 1) -> InlineKeyboardMarkup:
    other = 5 if step == 1 else 1
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"+{step} STR", callback_data=f"train:add:str_stat:{step}"), btn(f"+{step} VIT", callback_data=f"train:add:vit_stat:{step}"), btn(f"+{step} SPD", callback_data=f"train:add:spd_stat:{step}")],
        [btn(f"+{step} INT", callback_data=f"train:add:int_stat:{step}"), btn(f"+{step} ACC", callback_data=f"train:add:acc_stat:{step}"), btn(f"+{step} WILL", callback_data=f"train:add:will_stat:{step}")],
        [btn(f"⚙️ +{other} Mode", callback_data=f"train:mode:{other}"), btn("👤 Profile", callback_data=f"prof:tab:{p['user_id']}:st")],
    ])

def train_text(p: dict) -> str:
    return (
        f"🏋️ <b>𝓣𝓻𝓪𝓲𝓷𝓲𝓷𝓰 𝓖𝓻𝓸𝓾𝓷𝓭𝓼</b>\n"
        f"───────────────\n"
        f"▸ Available Points: <code>{p['stat_points']}</code>\n\n"
        f"╭─ <b>Current Attributes</b>\n"
        f"├ 💪 STR <code>{p['str_stat']:<3}</code> • ❤️ VIT <code>{p['vit_stat']}</code>\n"
        f"├ ⚡ SPD <code>{p['spd_stat']:<3}</code> • 🧠 INT <code>{p['int_stat']}</code>\n"
        f"╰ 🎯 ACC <code>{p['acc_stat']:<3}</code> • 🔥 WILL <code>{p['will_stat']}</code>"
    )

@router.message(Command("train"))
async def cmd_train(message: Message):
    if message.chat.type != "private": return await message.reply("🔒 Use <code>/train</code> in Private Chat.")
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", message.from_user.id))
    await message.answer(train_text(p), reply_markup=train_keyboard(p, 1))

@router.callback_query(F.data == "train:open")
async def cb_train_open(callback: CallbackQuery):
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", callback.from_user.id))
    await smart_edit(callback, train_text(p), reply_markup=train_keyboard(p, 1))
    await callback.answer()

@router.callback_query(F.data.startswith("train:mode:"))
async def cb_train_mode(callback: CallbackQuery):
    step = int(callback.data.split(":")[2])
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", callback.from_user.id))
    await smart_edit(callback, train_text(p), reply_markup=train_keyboard(p, step))
    await callback.answer(f"+{step} mode")

@router.callback_query(F.data.startswith("train:add:"))
async def cb_train_add(callback: CallbackQuery):
    _, _, col, step_str = callback.data.split(":")
    step = int(step_str)
    if col not in {"str_stat", "vit_stat", "spd_stat", "int_stat", "acc_stat", "will_stat"}:
        return await callback.answer("Invalid stat.", show_alert=True)
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(f"UPDATE players SET {col} = {col} + $1, stat_points = stat_points - $1 WHERE user_id = $2 AND stat_points >= $1 RETURNING *", step, callback.from_user.id)
    if not row: return await callback.answer("❌ Not enough Points!", show_alert=True)
    await smart_edit(callback, train_text(dict(row)), reply_markup=train_keyboard(dict(row), step))
    await callback.answer(f"+{step} {col.replace('_stat','').upper()}!")