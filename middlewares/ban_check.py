from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
import config
from database import db

class GlobalBanMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user:
            if user.id != config.OWNER_ID and user.id in db.BANNED_USERS:
                if isinstance(event, CallbackQuery):
                    await event.answer("🚫 You are globally banned from One Piece RPG.", show_alert=True)
                elif isinstance(event, Message) and event.chat.type == "private":
                    await event.answer("🚫 <b>You are globally banned from One Piece RPG.</b>")
                return

            if db.MAINTENANCE_MODE and user.id not in config.SUDO_IDS:
                if isinstance(event, CallbackQuery):
                    await event.answer("🔧 Server under maintenance! Back soon.", show_alert=True)
                elif isinstance(event, Message) and (event.text or "").startswith("/"):
                    await event.answer("🔧 <b>Server Maintenance</b>\n<i>The Grand Line is being upgraded. Check back shortly!</i>")
                return

        return await handler(event, data)