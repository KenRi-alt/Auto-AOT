import html
import json
import random
from datetime import datetime, timezone
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from database import db
from utils.ui_helpers import btn, send_with_optional_media, smart_edit

router = Router()

WEATHERS = [
    "☀️ Clear Grand Line Skies — Normal Sea Conditions",
    "🌕 FULL MOON TONIGHT — Mink Sulong (+35% ATK & SPD) Active!",
    "⚡ Violent Lightning Squall — Heavy Seas Ahead",
    "⚓ Navy Patrol Alert — High Criminality targets exposed!",
]

async def ensure_utc_daily_rollover() -> dict:
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    async with db.pool.acquire() as conn:
        raw = await conn.fetchval("SELECT value FROM world_state WHERE key = 'daily_edition'")
        state = json.loads(raw) if isinstance(raw, str) else raw
        if state and state.get("date") == today_str:
            return state
        new_state = {
            "date": today_str,
            "issue_no": (state.get("issue_no", 0) + 1) if state else 1,
            "weather": random.choice(WEATHERS),
        }
        await conn.execute(
            "INSERT INTO world_state (key, value, updated_at) VALUES ('daily_edition', $1::jsonb, NOW()) "
            "ON CONFLICT (key) DO UPDATE SET value = $1::jsonb, updated_at = NOW()",
            json.dumps(new_state),
        )
        return new_state

@router.message(Command("newspaper"))
async def cmd_newspaper(message: Message):
    edition = await ensure_utc_daily_rollover()
    now_utc = datetime.now(timezone.utc)
    days_to_sun = (6 - now_utc.weekday()) % 7
    sun_note = "🟢 Underworld Sunday Market is OPEN TODAY!" if days_to_sun == 0 else f"🃏 {days_to_sun} day(s) until Sunday Market"

    async with db.pool.acquire() as conn:
        news_rows = await conn.fetch("SELECT category, headline FROM world_news WHERE utc_date = (NOW() AT TIME ZONE 'UTC')::DATE ORDER BY id DESC LIMIT 5")
        wanted = await conn.fetch("SELECT character_name, bounty FROM players WHERE is_banned = FALSE ORDER BY bounty DESC LIMIT 3")
        top_slayer = await conn.fetchrow(
            "SELECT character_name, kills_today FROM players WHERE is_banned = FALSE "
            "AND kills_date = (NOW() AT TIME ZONE 'UTC')::DATE AND kills_today > 0 ORDER BY kills_today DESC LIMIT 1"
        )

    headlines = "\n".join(f"▸ [{r['category'].upper()}] {html.escape(r['headline'])}" for r in news_rows) or "▸ Calm waters so far today..."
    wanted_lines = "\n".join(f"{i+1}. <b>{html.escape(w['character_name'])}</b> — <code>{w['bounty']:,} ฿</code>" for i, w in enumerate(wanted))
    slayer_line = f"⚔️ <b>Top Hunter Today:</b> {html.escape(top_slayer['character_name'])} (<code>{top_slayer['kills_today']}</code> kills)" if top_slayer else "⚔️ <b>Top Hunter Today:</b> Unclaimed"

    text = (
        f"🗞️ <b>WORLD ECONOMIC JOURNAL — ISSUE #{edition['issue_no']}</b>\n"
        f"📅 <code>{edition['date']}</code> <i>(Resets 00:00 UTC)</i>\n"
        f"<blockquote>{headlines}</blockquote>\n\n"
        f"{slayer_line}\n\n"
        f"📜 <b>MOST WANTED</b>\n{wanted_lines}\n\n"
        f"🌊 <b>SEA FORECAST</b>\n"
        f"• {edition['weather']}\n• {sun_note}"
    )
    await send_with_optional_media(message.bot, message.chat.id, text, asset_key="banner_newspaper")

@router.message(Command("quests"))
async def cmd_quests(message: Message):
    if message.chat.type != "private":
        return await message.reply("🔒 Check contracts in Private Chat.")
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        q = await conn.fetchrow("SELECT progress, target, claimed, reset_date FROM player_quests WHERE user_id = $1 AND quest_id = 'daily_hunts'", uid)
        today = await conn.fetchval("SELECT (NOW() AT TIME ZONE 'UTC')::DATE")

    prog = q["progress"] if (q and q["reset_date"] == today) else 0
    claimed = q["claimed"] if (q and q["reset_date"] == today) else False
    status = "✅ CLAIMED" if claimed else (f"🎁 READY ({prog}/10)" if prog >= 10 else f"⏳ {prog}/10")

    text = (
        f"📜 <b>DAILY CONTRACTS</b> <i>(Resets 00:00 UTC)</i>\n"
        f"<blockquote><b>Sea Sweep:</b> Defeat 10 monsters in /explore\n"
        f"Reward: <code>+650 ฿</code> • <code>+400 EXP</code> • <code>1x Spiced Sea-Meat</code></blockquote>\n"
        f"▸ Status: <b>{status}</b>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🎁 Claim Contract", callback_data="qst:claim:daily_hunts", style="success")]]) if (prog >= 10 and not claimed) else None
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "qst:claim:daily_hunts")
async def cb_claim_quest(callback: CallbackQuery):
    uid = callback.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "UPDATE player_quests SET claimed = TRUE WHERE user_id = $1 AND quest_id = 'daily_hunts' "
            "AND progress >= 10 AND claimed = FALSE AND reset_date = (NOW() AT TIME ZONE 'UTC')::DATE RETURNING progress",
            uid,
        )
        if not row:
            return await callback.answer("Not ready!", show_alert=True)
        await conn.execute("UPDATE players SET berries = berries + 650, exp = exp + 400 WHERE user_id = $1", uid)
        await conn.execute(
            "INSERT INTO inventory (user_id, item_id, item_type, quantity) VALUES ($1, 'spiced_meat', 'tool', 1) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + 1",
            uid,
        )
    await smart_edit(callback, "✅ <b>CONTRACT CLAIMED!</b>\n▸ <code>+650 ฿</code> • <code>+400 EXP</code> • <code>+1x Spiced Sea-Meat</code>")
    await callback.answer("🎁 Claimed!")