from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from game.combat import create_battle_state, execute_player_turn, format_battle_hud
from game.pets import PETS
from game.story import STORY_CHAPTERS
from handlers.explore import battle_keyboard
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()
STORY_BATTLES: dict[int, dict] = {}

def story_kb(b: dict, submenu: str = "main") -> InlineKeyboardMarkup:
    kb = battle_keyboard(b, submenu)
    for row in kb.inline_keyboard:
        for button in row:
            if button.callback_data:
                button.callback_data = button.callback_data.replace("bat:", "styact:")
    return kb

@router.message(Command("story"))
async def cmd_story(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Play Canon Story Sagas in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    stage_done = p.get("story_stage", 0)
    if stage_done >= len(STORY_CHAPTERS):
        return await message.answer("👑 <b>ALL LAUNCH SAGAS CLEARED!</b>\nMore chapters coming in future sea updates.")

    ch = STORY_CHAPTERS[stage_done]
    lore = ch["lore_marine"] if p["faction"] == "marine" else ch["lore_pirate"]
    rew = ch["rewards"]
    can_play = p["level"] >= ch["req_lv"]
    req_line = f"✅ Lv.{ch['req_lv']}+ Met" if can_play else f"🔒 Requires Lv.{ch['req_lv']} (You are Lv.{p['level']})"

    text = (
        f"📖 <b>{ch['title'].upper()}</b>\n───────────────\n"
        f"<blockquote expandable>{lore}</blockquote>\n\n"
        f"▸ Boss: <b>{ch['boss']['name']}</b> (Lv.{ch['boss']['level']})\n"
        f"▸ Clear: <code>{rew['berries']:,} ฿</code> • <code>{rew['exp']:,} EXP</code>\n"
        f"▸ Status: <b>{req_line}</b>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("⚔️ Enter Saga Battle", callback_data=f"sty:start:{ch['stage']}", style="danger")]]) if can_play else None
    await send_with_optional_media(message.bot, message.chat.id, text, reply_markup=kb, asset_key=ch["anim_key"])

@router.callback_query(F.data.startswith("sty:start:"))
async def cb_story_start(callback: CallbackQuery):
    uid = callback.from_user.id
    target_stage = int(callback.data.split(":")[2])
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))
    if p.get("story_stage", 0) + 1 != target_stage:
        return await callback.answer("Chapter unavailable or cleared.", show_alert=True)
    ch = STORY_CHAPTERS[target_stage - 1]
    if p["level"] < ch["req_lv"]:
        return await callback.answer(f"🔒 Need Level {ch['req_lv']}!", show_alert=True)

    bm = ch["boss"]
    hp_scaled = bm["hp_base"] * 4
    monster = {
        "id": bm["id"], "name": bm["name"], "tier": bm["tier"], "level": bm["level"], "asset_key": bm["asset_key"],
        "hp": hp_scaled, "max_hp": hp_scaled, "atk": int(bm["atk_base"] * 1.4), "def": bm["def_base"], "spd": bm["spd_base"],
        "posture": bm["posture"] * 2, "posture_max": bm["posture"] * 2, "stagger_turns": 0,
        "is_logia": bm["is_logia"], "phases_left": bm["phases"] - 1, "is_gate": False, "is_yonko": False,
        "heavy_move": bm["heavy_move"], "flavor": f"Saga Boss {bm['name']} stands in your path!",
        "ladders": {}, "cc_immunity": {}, "dehydration_turns": 0, "blind_turns": 0, "gravity_turns": 0,
        "petrify_turns": 0, "silence_turns": 0, "terror_turns": 0, "confusion_turns": 0, "trauma_turns": 0,
        "weaken_turns": 0, "intent": "normal",
    }
    pet_info = PETS.get(p["active_pet_id"]) if p.get("active_pet_id") else None
    b = create_battle_state(p, monster, pet_info=pet_info, region_name=f"📖 {ch['title']}")
    b["story_ch"] = ch
    STORY_BATTLES[uid] = b
    await smart_edit(callback, format_battle_hud(b), reply_markup=story_kb(b), asset_key=bm["asset_key"])
    await callback.answer("📖 Saga Battle Start!")

@router.callback_query(F.data.startswith("styact:"))
async def cb_story_action(callback: CallbackQuery):
    uid = callback.from_user.id
    b = STORY_BATTLES.get(uid)
    if not b or b["finished"]:
        return await callback.answer("No active story battle.", show_alert=True)

    parts = callback.data.split(":")
    cmd = parts[1]

    if cmd == "menu":
        await callback.answer()
        return await callback.message.edit_reply_markup(reply_markup=story_kb(b, parts[2]))

    if cmd == "flee":
        STORY_BATTLES.pop(uid, None)
        await callback.answer("Retreated!")
        return await smart_edit(callback, "🏃 <i>Retreated from the Saga chapter. Train harder and return to /story!</i>")

    if cmd in ("meat", "cola", "dial"):
        imap = {"meat": "sea_meat", "cola": "super_cola", "dial": "impact_dial"}
        async with db.pool.acquire() as conn:
            ok = await conn.fetchrow("UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = $2 AND quantity >= 1 RETURNING quantity", uid, imap[cmd])
        if not ok: return await callback.answer(f"❌ Out of {imap[cmd].replace('_',' ').title()}!", show_alert=True)
        if cmd == "meat":
            heal = int(b["max_hp"] * 0.35); b["hp"] = min(b["max_hp"], b["hp"] + heal); b["log"] = [f"🍖 Sea-King Meat → +{heal:,} HP!"]
        elif cmd == "cola":
            rec = 95 if b["race"] == "cyborg" else 70; b["energy"] = min(200, b["energy"] + rec); b["log"] = [f"🥤 Super Cola → +{rec}⚡!"]
        else:
            b["blocks"] = min(4, b["blocks"] + 1); b["log"] = ["🐚 Impact Dial → +1 Real Block!"]
        await callback.answer("Used!")
        return await smart_edit(callback, format_battle_hud(b), reply_markup=story_kb(b))

    if cmd == "act":
        res = execute_player_turn(b, ":".join(parts[2:]))
        if "error" in res:
            return await callback.answer(res["error"], show_alert=True)

    if not b["finished"]:
        await callback.answer()
        return await smart_edit(callback, format_battle_hud(b), reply_markup=story_kb(b))

    STORY_BATTLES.pop(uid, None)
    ch = b["story_ch"]
    if not b["victory"]:
        await callback.answer("Defeated!")
        return await smart_edit(callback, f"💀 <b>DEFEATED IN {ch['title'].upper()}...</b>\n<i>Train stats/Haki and try /story again!</i>")

    rew = ch["rewards"]
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT character_name, faction FROM players WHERE user_id = $1", uid))
        bounty_gain = rew["bounty"] if p["faction"] != "marine" else 0
        await conn.execute("UPDATE players SET story_stage = $1, berries = berries + $2, exp = exp + $3, bounty = bounty + $4 WHERE user_id = $5", ch["stage"], rew["berries"], rew["exp"], bounty_gain, uid)
        await conn.execute("INSERT INTO world_news (category, headline) VALUES ('story', $1)", f"SAGA CLEARED: {p['character_name']} conquered {ch['title']}!")

    await smart_edit(
        callback,
        f"🏆 <b>SAGA CLEARED: {ch['title'].upper()}!</b>\n───────────────\n"
        f"▸ 💰 Berries: <code>+{rew['berries']:,} ฿</code>  |  ✨ EXP: <code>+{rew['exp']:,}</code>"
        f"{f'  |  📜 +{bounty_gain:,}' if bounty_gain else ''}\n<i>Use /story for your next chapter!</i>",
    )
    await callback.answer("🏆 Saga Cleared!")