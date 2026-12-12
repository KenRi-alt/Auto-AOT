import asyncio
import logging
import aiohttp
from aiogram import Bot
from aiogram.types import BufferedInputFile
import config
from database import db
from utils.assets_manifest import ASSETS_MANIFEST

logger = logging.getLogger(__name__)

async def download_bytes(url: str) -> tuple[bytes, str]:
    clean_url = url.split("#")[0].strip()
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(clean_url) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} from {clean_url}")
            data = await resp.read()
            ext = ".gif" if clean_url.lower().endswith(".gif") else (".mp4" if clean_url.lower().endswith(".mp4") else ".jpg")
            return data, ext

async def upload_to_catbox(raw_bytes: bytes, filename: str) -> str:
    """Uploads bytes to catbox.moe and returns permanent https://files.catbox.moe/... URL."""
    form = aiohttp.FormData()
    form.add_field("reqtype", "fileupload")
    form.add_field("fileToUpload", raw_bytes, filename=filename)
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post("https://catbox.moe/user/api.php", data=form) as resp:
            txt = (await resp.text()).strip()
            if resp.status != 200 or not txt.startswith("https://"):
                raise RuntimeError(f"Catbox upload failed ({resp.status}): {txt[:80]}")
            return txt

async def save_cached_file_id(asset_key: str, media_type: str, source_url: str, file_id: str):
    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO media_assets (asset_key, media_type, catbox_url, telegram_file_id)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (asset_key) DO UPDATE
            SET media_type = $2, catbox_url = $3, telegram_file_id = $4
            """,
            asset_key, media_type, source_url, file_id,
        )
    db.MEDIA_RAM_CACHE[asset_key] = (file_id, media_type)

async def delete_cached_asset(asset_key: str) -> bool:
    db.MEDIA_RAM_CACHE.pop(asset_key, None)
    async with db.pool.acquire() as conn:
        res = await conn.execute("DELETE FROM media_assets WHERE asset_key = $1", asset_key)
    return res != "DELETE 0"

async def cache_single_asset(bot: Bot, asset_key: str, media_type: str, catbox_url: str) -> str:
    clean_url = catbox_url.split("#")[0].strip()
    raw_bytes, ext = await download_bytes(clean_url)
    input_file = BufferedInputFile(raw_bytes, filename=f"{asset_key}{ext}")
    target_chat = config.STORAGE_CHANNEL_ID or config.OWNER_ID

    try:
        if media_type == "animation":
            msg = await bot.send_animation(chat_id=target_chat, animation=input_file, caption=f"🎬 {asset_key}")
            file_id = msg.animation.file_id
        else:
            msg = await bot.send_photo(chat_id=target_chat, photo=input_file, caption=f"🖼️ {asset_key}")
            file_id = msg.photo[-1].file_id
    except Exception as e:
        if target_chat != config.OWNER_ID and config.OWNER_ID:
            logger.warning(f"STORAGE_CHANNEL_ID failed ({e}), caching via OWNER_ID DM...")
            retry_file = BufferedInputFile(raw_bytes, filename=f"{asset_key}{ext}")
            if media_type == "animation":
                msg = await bot.send_animation(chat_id=config.OWNER_ID, animation=retry_file, caption=f"🎬 {asset_key}")
                file_id = msg.animation.file_id
            else:
                msg = await bot.send_photo(chat_id=config.OWNER_ID, photo=retry_file, caption=f"🖼️ {asset_key}")
                file_id = msg.photo[-1].file_id
        else:
            raise

    await save_cached_file_id(asset_key, media_type, clean_url, file_id)
    return file_id

async def get_media_file_id(bot: Bot, asset_key: str) -> tuple[str | None, str]:
    if asset_key in db.MEDIA_RAM_CACHE:
        return db.MEDIA_RAM_CACHE[asset_key]

    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT media_type, catbox_url, telegram_file_id FROM media_assets WHERE asset_key = $1",
            asset_key,
        )

    if row and row["telegram_file_id"]:
        db.MEDIA_RAM_CACHE[asset_key] = (row["telegram_file_id"], row["media_type"])
        return row["telegram_file_id"], row["media_type"]

    if row and row["catbox_url"] and row["catbox_url"].startswith("http"):
        file_id = await cache_single_asset(bot, asset_key, row["media_type"], row["catbox_url"])
        return file_id, row["media_type"]

    if asset_key in ASSETS_MANIFEST:
        m_type, url = ASSETS_MANIFEST[asset_key]
        if url.strip():
            file_id = await cache_single_asset(bot, asset_key, m_type, url.strip())
            return file_id, m_type

    return None, "photo"

async def sync_all_assets(bot: Bot) -> tuple[int, int, list[str]]:
    synced = 0
    skipped_empty = 0
    failures: list[str] = []

    async with db.pool.acquire() as conn:
        existing = await conn.fetch("SELECT asset_key, media_type, catbox_url, telegram_file_id FROM media_assets")
        existing_map = {r["asset_key"]: r for r in existing}

    for key, (m_type, url) in ASSETS_MANIFEST.items():
        clean_url = url.split("#")[0].strip()
        row = existing_map.get(key)
        if not clean_url:
            if row and row["telegram_file_id"]:
                db.MEDIA_RAM_CACHE[key] = (row["telegram_file_id"], row["media_type"])
            skipped_empty += 1
            continue
        if row and row["telegram_file_id"] and row["catbox_url"] == clean_url:
            db.MEDIA_RAM_CACHE[key] = (row["telegram_file_id"], m_type)
            continue
        try:
            await cache_single_asset(bot, key, m_type, clean_url)
            synced += 1
            await asyncio.sleep(0.4)
        except Exception as e:
            failures.append(f"{key}: {str(e)[:80]}")

    return synced, skipped_empty, failures