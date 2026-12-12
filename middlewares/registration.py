from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, TelegramObject
import config
from database import db
from utils.ui_helpers import btn

REGISTERED_CACHE: set[int] = set()

SUDO_COMMANDS = {
    "/dev", "/sys", "/ping", "/eval", "/users", "/dbinfo",
    "/inspect", "/resetuser", "/clearbattles", "/maint", "/sudo", "/news",
    "/gban", "/ungban", "/add", "/set", "/refund", "/sunday",
    "/addmob", "/delmob", "/mobs", "/jail", "/unjail",
    "/addasset", "/delasset", "/assets", "/syncassets", "/backup", "/broadcast"
}

class RegistrationMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        state = data.get("state")
        if state and await state.get_state() is not None:
            return await handler(event, data)

        if isinstance(event, Message):
            text = (event.text or "").strip()
            cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
            if cmd == "/start" or (user.id in config.SUDO_IDS and cmd in SUDO_COMMANDS):
                return await handler(event, data)
            if event.chat.type != "private" and not text.startswith("/"):
                return await handler(event, data)

        if isinstance(event, CallbackQuery):
            cb_data = event.data or ""
            if cb_data.startswith("reg:") or (user.id == config.OWNER_ID and cb_data.startswith("dev:")):
                return await handler(event, data)

        uid = user.id
        if uid not in REGISTERED_CACHE:
            async with db.pool.acquire() as conn:
                exists = await conn.fetchval("SELECT 1 FROM players WHERE user_id = $1 AND character_name != 'Banned User'", uid)
            if exists:
                REGISTERED_CACHE.add(uid)
            else:
                if isinstance(event, CallbackQuery):
                    await event.answer("⚓ Start your voyage in Private Chat first! Use /start", show_alert=True)
                    return
                if isinstance(event, Message):
                    if event.chat.type != "private":
                        kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🏴‍☠️ Start in DM", url=f"https://t.me/{config.BOT_USERNAME}?start=register", style="primary")]])
                        await event.reply("⚓ <b>Start your voyage in Private Chat first!</b>", reply_markup=kb)
                    else:
                        await event.answer("⚓ Tap /start to create your character first.")
                    return

        return await handler(event, data)