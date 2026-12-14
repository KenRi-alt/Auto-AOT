import asyncio
import html
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, Message
from database import db
from game.characters import get_faction_rank
from utils.poster_gen import generate_poster_bytes

router = Router()
# Maps user_id -> {"sig": str, "file_id": str} for instant ~40ms delivery!
POSTER_CACHE: dict[int, dict] = {}

@router.message(Command("poster"))
async def cmd_poster(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM players WHERE user_id = $1", uid)
        if not row: return
        p = dict(row)
        crew_name = await conn.fetchval("SELECT name FROM crews WHERE crew_id = $1", p["crew_id"]) if p["crew_id"] else None

    rank = get_faction_rank(p["faction"], p["level"])
    caption = (
        f"📜 <b>{html.escape(p['character_name'])}</b> [<code>{uid}</code>]\n"
        f"───────────────\n"
        f"▸ Rank: <b>{rank}</b> (Lv.{p['level']})\n"
        f"▸ Bounty: <code>{p['bounty']:,} ฿</code>  •  Infamy: <code>{p['criminality']:,}</code>"
    )
    sig = f"{p['bounty']}:{p['jail_level']}:{p['crew_id']}:{p['character_name']}:{p['faction']}"

    cached = POSTER_CACHE.get(uid)
    if cached and cached.get("sig") == sig and cached.get("file_id"):
        try:
            return await message.reply_photo(photo=cached["file_id"], caption=caption)
        except Exception:
            pass

    jpg_bytes = await generate_poster_bytes(message.bot, p, crew_name)
    sent = await message.reply_photo(photo=BufferedInputFile(jpg_bytes, filename=f"poster_{uid}.jpg"), caption=caption)
    if sent.photo:
        entry = {"sig": sig, "file_id": sent.photo[-1].file_id}
        POSTER_CACHE[uid] = entry
        asyncio.create_task(db.save_session(f"poster:{uid}", entry))