from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaAnimation,
    InputMediaPhoto,
    Message,
)
from utils.media_cache import get_media_file_id

def progress_bar(current: int, maximum: int, length: int = 10, fill: str = "█", empty: str = "░") -> str:
    if maximum <= 0:
        return empty * length
    ratio = max(0.0, min(1.0, current / maximum))
    filled = round(ratio * length)
    return (fill * filled) + (empty * (length - filled))

def btn(text: str, callback_data: str | None = None, url: str | None = None, style: str | None = None) -> InlineKeyboardButton:
    """Builds plain buttons by default; pass style='primary'|'success'|'danger' ONLY for key ~15% CTAs."""
    kwargs = {"text": text}
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    if style is not None:
        kwargs["style"] = style
    return InlineKeyboardButton(**kwargs)

async def send_with_optional_media(
    bot: Bot,
    chat_id: int,
    text: str,
    reply_markup=None,
    asset_key: str | None = None,
) -> Message:
    """Sends cached photo/animation if uploaded in assets_manifest, else sends crisp HTML text."""
    if asset_key:
        file_id, media_type = await get_media_file_id(bot, asset_key)
        if file_id:
            if media_type == "animation":
                return await bot.send_animation(chat_id=chat_id, animation=file_id, caption=text, reply_markup=reply_markup)
            return await bot.send_photo(chat_id=chat_id, photo=file_id, caption=text, reply_markup=reply_markup)
    return await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup)

async def smart_edit(
    callback: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    asset_key: str | None = None,
):
    """Safely edits either a media caption or a text message without Telegram BadRequest crashes."""
    msg = callback.message
    has_media = bool(msg.photo or msg.animation or msg.video)

    try:
        if has_media:
            if asset_key:
                file_id, media_type = await get_media_file_id(callback.bot, asset_key)
                if file_id:
                    media = (
                        InputMediaAnimation(media=file_id, caption=text)
                        if media_type == "animation"
                        else InputMediaPhoto(media=file_id, caption=text)
                    )
                    await msg.edit_media(media=media, reply_markup=reply_markup)
                    return
            await msg.edit_caption(caption=text, reply_markup=reply_markup)
        else:
            if asset_key:
                file_id, media_type = await get_media_file_id(callback.bot, asset_key)
                if file_id:
                    await msg.delete()
                    await send_with_optional_media(
                        callback.bot, msg.chat.id, text, reply_markup=reply_markup, asset_key=asset_key
                    )
                    return
            await msg.edit_text(text=text, reply_markup=reply_markup)
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e).lower():
            raise