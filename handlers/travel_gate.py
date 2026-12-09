import time
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.monsters import MONSTERS, REGIONS, build_monster_instance
from game.pets import PETS
from handlers.explore import ACTIVE_BATTLES, PENDING_ENCOUNTERS, battle_keyboard, encounter_keyboard, encounter_text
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
            f"🔥 <b>FINAL FRONTIER: {reg['name']}</b>\n"
            f"You are already in the final unlocked sea! Challenge <b>{gate_mob['name']}</b> below for Endgame Drops & Bounties:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [btn(f"⚔️ Challenge {gate_mob['name']}", callback_data=f"gate:start:{gate_id}", style="danger")]
            ]),
        )

    nxt = REGIONS[reg["next_region"]]
    if reg["next_region"] in (p["unlocked_regions"] or []):
        return await message.answer(
            f"✅ You already cleared <b>{gate_mob['name']}</b>!\nUse <code>/travel</code> to sail to <b>{nxt['name']}</b>."
        )

    req_lv = reg["next_req_lv"]
    can_fight = p["level"] >= req_lv
    status = f"✅ Level {req_lv}+ Met!" if can_fight else f"🔒 Requires Level {req_lv} (You are Lv.{p['level']})"

    text = (
        f"🚪 <b>REGION GATEKEEPER TRIAL</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👹 Boss: <b>{gate_mob['name']}</b> (Lv.{gate_mob['lv_min']})\n"
        f"🌊 Unlocks: <b>{nxt['name']}</b>\n"
        f"📋 Requirement: <b>{status}</b>\n\n"
        f"<i>{gate_mob['flavor']}</i>"
    )
    kb = (
        InlineKeyboardMarkup(inline_keyboard=[[btn("⚔️ Challenge Gatekeeper", callback_data=f"gate:start:{gate_id}", style="danger")]])
        if can_fight
        else None
    )
    await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key=gate_mob["asset_key"])

@router.callback_query(F.data.startswith("gate:start:"))
async def cb_gate_start(callback: CallbackQuery):
    uid = callback.from_user.id
    gate_id = callback.data.split(":")[2]
    if gate_id not in MONSTERS:
        return await callback.answer("Invalid gate.", show_alert=True)

    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    reg = REGIONS.get(p["current_region"], REGIONS["east_blue"])
    if p["level"] < reg["next_req_lv"]:
        return await callback.answer(f"🔒 Need Level {reg['next_req_lv']}!", show_alert=True)

    m = build_monster_instance(gate_id, MONSTERS[gate_id]["lv_min"])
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

    unlocked = set(p["unlocked_regions"] or ["east_blue"])
    rows = []
    lines = []
    for r_id, r in REGIONS.items():
        if r_id == p["current_region"]:
            lines.append(f"📍 <b>{r['name']}</b> — <i>Current Location</i>")
        elif r_id in unlocked:
            lines.append(f"✅ <b>{r['name']}</b> (Lv.{r['min_lv']}–{r['max_lv']})")
            rows.append([btn(f"⛵ Sail to {r['name']}", callback_data=f"trv:go:{r_id}", style="primary")])
        else:
            lines.append(f"🔒 <b>{r['name']}</b> (Clear <code>/gate</code> at Lv.{r['next_req_lv'] if r_id=='paradise' else 59})")

    text = "🧭 <b>LOG POSE — GRAND LINE NAVIGATION</b>\n━━━━━━━━━━━━━━━━━━━━━\n" + "\n".join(lines)
    await message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows) if rows else None)

@router.callback_query(F.data.startswith("trv:go:"))
async def cb_travel_go(callback: CallbackQuery):
    uid = callback.from_user.id
    target = callback.data.split(":")[2]
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
        if target not in (p["unlocked_regions"] or ["east_blue"]):
            return await callback.answer("🔒 Region locked! Beat /gate first.", show_alert=True)

        cd = 20.0 * (1.0 - PETS["news_coo"]["base_buffs"]["travel_cd_cut"] if p["active_pet_id"] == "news_coo" else 1.0)
        rem = TRAVEL_COOLDOWNS.get(uid, 0) - time.time()
        if rem > 0:
            return await callback.answer(f"⛵ Log Pose resetting... wait {rem:.0f}s!", show_alert=True)
        TRAVEL_COOLDOWNS[uid] = time.time() + cd

        await conn.execute("UPDATE players SET current_region = $1 WHERE user_id = $2", target, uid)

    reg = REGIONS[target]
    await smart_edit(
        callback,
        f"⛵ <b>ARRIVED AT {reg['name'].upper()}!</b>\n"
        f"▸ Monster Tier: <code>Lv. {reg['min_lv']}–{reg['max_lv']}</code>\n"
        f"▸ Use <code>/explore</code> to hunt in these waters!",
        asset_key=reg["banner_key"],
    )
    await callback.answer(f"⛵ Sailed to {reg['name']}!")