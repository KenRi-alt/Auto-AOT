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

@router.message(Command("story"))
async def cmd_story(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Play Canon Story Sagas in Private Chat: <code>/story</code>")

    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid))

    stage_done = p.get("story_stage", 0)
    if stage_done >= len(STORY_CHAPTERS):
        return await message.answer("👑 <b>ALL LAUNCH SAGAS CLEARED!</b>\nYou conquered Romance Dawn through Onigashima! More chapters coming soon.")

    ch = STORY_CHAPTERS[stage_done]
    lore = ch["lore_marine"] if p["faction"] == "marine" else ch["lore_pirate"]
    rew = ch["rewards"]
    can_play = p["level"] >= ch["req_lv"]
    req_line = f"✅ Lv.{ch['req_lv']}+ Met" if can_play else f"🔒 Requires Lv.{ch['req_lv']} (You are Lv.{p['level']})"

    text = (
        f"📖 <b>{ch['title'].upper()}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"<blockquote expandable>{lore}</blockquote>\n\n"
        f"👹 <b>Saga Boss:</b> {ch['boss']['name']} (Lv.{ch['boss']['level']})\n"
        f"🎁 <b>Clear Rewards:</b> <code>{rew['berries']:,} ฿</code> • <code>{rew['exp']:,} EXP</code>\n"
        f"📋 <b>Status:</b> {req_line}"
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
        return await callback.answer("Chapter unavailable or already cleared.", show_alert=True)
    ch = STORY_CHAPTERS[target_stage - 1]
    if p["level"] < ch["req_lv"]:
        return await callback.answer(f"🔒 Need Level {ch['req_lv']}!", show_alert=True)

    bm = ch["boss"]
    monster = {
        "id": bm["id"],
        "name": bm["name"],
        "tier": bm["tier"],
        "level": bm["level"],
        "asset_key": bm["asset_key"],
        "hp": bm["hp_base"],
        "max_hp": bm["hp_base"],
        "atk": bm["atk_base"],
        "def": bm["def_base"],
        "spd": bm["spd_base"],
        "posture": bm["posture"],
        "posture_max": bm["posture"],
        "stagger_turns": 0,
        "is_logia": bm["is_logia"],
        "phases_left": bm["phases"] - 1,
        "is_gate": False,
        "is_yonko": False,
        "heavy_move": bm["heavy_move"],
        "flavor": f"Saga Boss {bm['name']} stands in your path!",
        "burn_turns": 0,
        "weaken_turns": 0,
        "stun_turns": 0,
        "intent": "normal",
    }
    pet_info = PETS.get(p["active_pet_id"]) if p.get("active_pet_id") else None
    b = create_battle_state(p, monster, pet_info=pet_info, region_name=f"📖 {ch['title']}")
    b["story_ch"] = ch
    STORY_BATTLES[uid] = b

    # Re-prefix battle buttons cleanly to 'styact:' so Story Battles never collide with /explore!
    kb = battle_keyboard(b)
    for row in kb.inline_keyboard:
        for button in row:
            if button.callback_data:
                button.callback_data = button.callback_data.replace("bat:", "styact:")
    await smart_edit(callback, format_battle_hud(b), reply_markup=kb, asset_key=bm["asset_key"])
    await callback.answer("📖 Saga Battle Start!")

@router.callback_query(F.data.startswith("styact:"))
async def cb_story_action(callback: CallbackQuery):
    uid = callback.from_user.id
    b = STORY_BATTLES.get(uid)
    if not b or b["finished"]:
        return await callback.answer("No active story battle. Run /story.", show_alert=True)

    parts = callback.data.split(":")
    cmd = parts[1]

    if cmd == "flee":
        STORY_BATTLES.pop(uid, None)
        await smart_edit(callback, "🏃 <i>You retreated from the Saga chapter. Train harder and return to /story!</i>")
        return await callback.answer("Retreated!")

    if cmd == "meat":
        async with db.pool.acquire() as conn:
            meat = await conn.fetchrow(
                "UPDATE inventory SET quantity = quantity - 1 WHERE user_id = $1 AND item_id = 'sea_meat' AND quantity >= 1 RETURNING quantity",
                uid,
            )
        if not meat:
            return await callback.answer("🍖 Out of Sea-King Meat!", show_alert=True)
        heal = int(b["max_hp"] * 0.35)
        b["hp"] = min(b["max_hp"], b["hp"] + heal)
        b["log"] = [f"🍖 Ate <b>Sea-King Meat</b> → Restored <code>+{heal} HP</code>!"]
    elif cmd == "act":
        res = execute_player_turn(b, parts[2])
        if "error" in res:
            return await callback.answer(res["error"], show_alert=True)

    if not b["finished"]:
        kb = battle_keyboard(b)
        for row in kb.inline_keyboard:
            for button in row:
                if button.callback_data:
                    button.callback_data = button.callback_data.replace("bat:", "styact:")
        await smart_edit(callback, format_battle_hud(b), reply_markup=kb)
        return await callback.answer()

    STORY_BATTLES.pop(uid, None)
    ch = b["story_ch"]
    if not b["victory"]:
        await smart_edit(callback, f"💀 <b>DEFEATED IN {ch['title'].upper()}...</b>\n<i>Train stats/Haki and try /story again!</i>")
        return await callback.answer("Defeated!")

    rew = ch["rewards"]
    async with db.pool.acquire() as conn:
        p = dict(await conn.fetchrow("SELECT character_name, epithet, faction FROM players WHERE user_id = $1", uid))
        bounty_gain = rew["bounty"] if p["faction"] != "marine" else 0
        await conn.execute(
            "UPDATE players SET story_stage = $1, berries = berries + $2, exp = exp + $3, bounty = bounty + $4 WHERE user_id = $5",
            ch["stage"], rew["berries"], rew["exp"], bounty_gain, uid,
        )
        await conn.execute(
            "INSERT INTO world_news (category, headline) VALUES ('story', $1)",
            f"SAGA CLEARED: {p['epithet']} {p['character_name']} conquered {ch['title']}!",
        )

    await smart_edit(
        callback,
        f"🏆 <b>SAGA CLEARED: {ch['title'].upper()}!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"• 💰 Berries: <code>+{rew['berries']:,} ฿</code>\n"
        f"• ✨ EXP: <code>+{rew['exp']:,}</code>"
        f"{f'  |  📜 Bounty: +{bounty_gain:,}' if bounty_gain else ''}\n\n"
        f"<i>Use /story to check your next chapter!</i>",
    )
    await callback.answer("🏆 Saga Cleared!")