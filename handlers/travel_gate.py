import time
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.characters import REGION_SECTORS
from game.monsters import MONSTERS, REGIONS, build_monster_instance
from game.pets import PETS
from handlers.explore import PENDING_ENCOUNTERS, encounter_keyboard, encounter_text
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()
TRAVEL_COOLDOWNS: dict[int, float] = {}

@router.message(Command("gate"))
async def cmd_gate(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Challenge Region Gatekeepers in Private Chat.")

    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    reg = REGIONS.get(p["current_region"], REGIONS["east_blue"])
    gate_id = reg["gate_boss"]
    gate_mob = MONSTERS[gate_id]

    if not reg["next_region"]:
        return await message.answer(
            f"🗝️ <b>FINAL SEA APEX: {reg['name']}</b>\n"
            f"───────────────\n"
            f"Challenge <b>{gate_mob['name']}</b> (Lv.{gate_mob['lv_min']}+) for Apex Awakening Drops:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn(f"⚔️ Challenge {gate_mob['name']}", callback_data=f"gate:start:{gate_id}", style="danger")]]),
        )

    nxt = REGIONS[reg["next_region"]]
    if reg["next_region"] in (p["unlocked_regions"] or []):
        return await message.answer(f"✅ You already defeated <b>{gate_mob['name']}</b>!\nUse <code>/travel</code> to sail to <b>{nxt['name']}</b>.")

    req_lv = reg["next_req_lv"]
    can_fight = p["level"] >= req_lv
    status = f"✅ Lv.{req_lv}+ Met" if can_fight else f"🔒 Requires Lv.{req_lv} (You are Lv.{p['level']})"
    text = (
        f"🚪 <b>GATEKEEPER TRIAL</b>\n"
        f"───────────────\n"
        f"▸ Boss: <b>{gate_mob['name']}</b> (Lv.{gate_mob['lv_min']})\n"
        f"▸ Unlocks: <b>{nxt['name']}</b>\n"
        f"▸ Status: <b>{status}</b>\n"
        f"<blockquote><i>{gate_mob['flavor']}</i></blockquote>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("⚔️ Challenge Gatekeeper", callback_data=f"gate:start:{gate_id}", style="danger")]]) if can_fight else None
    await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key=gate_mob["asset_key"])

@router.callback_query(F.data.startswith("gate:start:"))
async def cb_gate_start(callback: CallbackQuery):
    uid, gate_id = callback.from_user.id, callback.data.split(":")[2]
    if gate_id not in MONSTERS:
        return await callback.answer("Invalid gate.", show_alert=True)
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
    reg = REGIONS.get(p["current_region"], REGIONS["east_blue"])
    if p["level"] < reg["next_req_lv"]:
        return await callback.answer(f"🔒 Need Level {reg['next_req_lv']}!", show_alert=True)
    m = build_monster_instance(gate_id, max(MONSTERS[gate_id]["lv_min"], p["level"]))
    PENDING_ENCOUNTERS[uid] = {"monster": m, "region_name": f"🚪 {reg['name']} Gate"}
    await smart_edit(callback, encounter_text(m, f"🚪 {reg['name']} Gate"), reply_markup=encounter_keyboard(uid))
    await callback.answer("🚪 Gatekeeper Engaged!")

@router.message(Command("travel"))
async def cmd_travel(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Use <code>/travel</code> in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        crew_ship = await conn.fetchval("SELECT ship_level FROM crews WHERE crew_id = $1", p["crew_id"]) if p.get("crew_id") else 0

    unlocked = set(p["unlocked_regions"] or ["east_blue"])
    rows, lines = [], []
    prev_gate_lv = 25
    for r_id, r in REGIONS.items():
        if r_id == p["current_region"]:
            lines.append(f"📍 <b>{r['name']}</b> — <i>Current Sea</i>")
        elif r_id in unlocked:
            lines.append(f"✅ <b>{r['name']}</b> (Lv.{r['min_lv']}–{r['max_lv']})")
            rows.append([btn(f"⛵ {r['name']}", callback_data=f"trv:go:{r_id}", style="primary")])
        else:
            lines.append(f"🔒 <b>{r['name']}</b> (Clear <code>/gate</code> at Lv.{prev_gate_lv})")
        prev_gate_lv = r["next_req_lv"]

    # Secret Crew-Map Islands if Crew Ship Lv 2+ (Tier 4+ Map)!
    cur_reg = REGIONS.get(p["current_region"], REGIONS["east_blue"])
    secrets = cur_reg.get("secret_sectors", [])
    if secrets and (crew_ship or 0) >= 2:
        for s_id in secrets:
            s_name = REGION_SECTORS[p["current_region"]][s_id]
            rows.append([btn(f"🗺️ Secret: {s_name}", callback_data=f"trv:sec:{s_id}")])

    await message.answer(
        "🧭 <b>𝓛𝓸𝓰 𝓟𝓸𝓼𝓮 — 𝓖𝓻𝓪𝓷𝓭 𝓛𝓲𝓷𝓮</b>\n───────────────\n" + "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows) if rows else None,
    )

@router.callback_query(F.data.startswith("trv:go:"))
async def cb_travel_go(callback: CallbackQuery):
    uid, target = callback.from_user.id, callback.data.split(":")[2]
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if target not in (p["unlocked_regions"] or ["east_blue"]):
            return await callback.answer("🔒 Sea locked! Beat /gate first.", show_alert=True)
        cd = 15.0 * (1.0 - PETS["news_coo"]["base_buffs"]["travel_cd_cut"] if p["active_pet_id"] == "news_coo" else 1.0)
        rem = TRAVEL_COOLDOWNS.get(uid, 0) - time.time()
        if rem > 0:
            return await callback.answer(f"⛵ Sailing... wait {rem:.0f}s!", show_alert=True)
        TRAVEL_COOLDOWNS[uid] = time.time() + cd
        default_sec = REGIONS[target]["sectors"][0]
        await conn.execute("UPDATE players SET current_region = $1, current_sector = $2 WHERE user_id = $3", target, default_sec, uid)
    reg = REGIONS[target]
    await smart_edit(callback, f"⛵ <b>Arrived at {reg['name']}!</b>\n▸ Threat Tier: <code>Lv.{reg['min_lv']}–{reg['max_lv']}</code>\n<i>Use /explore to hunt!</i>", asset_key=reg["banner_key"])
    await callback.answer(f"⛵ {reg['name']}!")

@router.callback_query(F.data.startswith("trv:sec:"))
async def cb_travel_secret(callback: CallbackQuery):
    uid, sec_id = callback.from_user.id, callback.data.split(":")[2]
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT current_region, crew_id FROM players WHERE user_id = $1", uid))
        ship_lv = await conn.fetchval("SELECT ship_level FROM crews WHERE crew_id = $1", p["crew_id"]) if p.get("crew_id") else 0
        if (ship_lv or 0) < 2 or sec_id not in REGIONS.get(p["current_region"], {}).get("secret_sectors", []):
            return await callback.answer("🗺️ Craft your Crew Sea Map (/crewmap) first!", show_alert=True)
        await conn.execute("UPDATE players SET current_sector = $1 WHERE user_id = $2", sec_id, uid)
    s_name = REGION_SECTORS[p["current_region"]][sec_id]
    await smart_edit(callback, f"🗺️ <b>Charted Secret Island: {s_name}!</b>\n<i>Use /explore to hunt rare treasures here!</i>")
    await callback.answer("🗺️ Secret Island Reached!")