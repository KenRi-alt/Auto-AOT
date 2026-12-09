import html
import time
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, Message
from database import db
from game.characters import get_faction_rank
from utils.poster_gen import generate_poster_bytes

router = Router()
POSTER_COOLDOWNS: dict[int, float] = {}

@router.message(Command("poster"))
async def cmd_poster(message: Message):
    uid = message.from_user.id
    now = time.time()
    rem = POSTER_COOLDOWNS.get(uid, 0) - now
    if rem > 0:
        return await message.reply(f"⏳ Wait <code>{rem:.0f}s</code> before printing another poster.")
    POSTER_COOLDOWNS[uid] = now + 12.0

    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
        if not row:
            return
        p = dict(row)
        crew_name = None
        if p["crew_id"]:
            crew_name = await conn.fetchval("SELECT name FROM crews WHERE crew_id = $1", p["crew_id"])

    wait_msg = await message.reply("🖨️ <i>Printing Grand Line Bounty Poster...</i>")
    png_bytes = await generate_poster_bytes(message.bot, p, crew_name)
    img_file = BufferedInputFile(png_bytes, filename=f"poster_{uid}.png")

    rank = get_faction_rank(p["faction"], p["level"])
    caption = (
        f"📜 <b>{html.escape(p['epithet'])} {html.escape(p['character_name'])}</b> [<code>{uid}</code>]\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ <b>Rank:</b> {rank} (Lv.{p['level']})\n"
        f"▸ <b>Bounty:</b> <code>{p['bounty']:,} ฿</code>  •  <b>Infamy:</b> <code>{p['criminality']:,}</code>"
    )
    await message.reply_photo(photo=img_file, caption=caption)
    try:
        await wait_msg.delete()
    except Exception:
        pass