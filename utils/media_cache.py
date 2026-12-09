import asyncio
from aiogram import Bot
from aiogram.types import URLInputFile
import config
from database import db
from utils.assets_manifest import ASSETS_MANIFEST

async def cache_single_asset(bot: Bot, asset_key: str, media_type: str, catbox_url: str) -> str:
    input_file = URLInputFile(catbox_url)
    if media_type == "animation":
        msg = await bot.send_animation(
            chat_id=config.STORAGE_CHANNEL_ID,
            animation=input_file,
            caption=f"🎬 {asset_key}",
        )
        file_id = msg.animation.file_id
    else:
        msg = await bot.send_photo(
            chat_id=config.STORAGE_CHANNEL_ID,
            photo=input_file,
            caption=f"🖼️ {asset_key}",
        )
        file_id = msg.photo[-1].file_id

    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO media_assets (asset_key, media_type, catbox_url, telegram_file_id)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (asset_key) DO UPDATE
            SET media_type = $2, catbox_url = $3, telegram_file_id = $4
            """,
            asset_key, media_type, catbox_url, file_id,
        )
    db.MEDIA_RAM_CACHE[asset_key] = (file_id, media_type)
    return file_id

async def get_media_file_id(bot: Bot, asset_key: str) -> tuple[str | None, str]:
    # 1. Instant 0.01ms RAM hit!
    if asset_key in db.MEDIA_RAM_CACHE:
        return db.MEDIA_RAM_CACHE[asset_key]

    # 2. Fallback DB check
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT media_type, catbox_url, telegram_file_id FROM media_assets WHERE asset_key = $1",
            asset_key,
        )

    if row and row["telegram_file_id"]:
        db.MEDIA_RAM_CACHE[asset_key] = (row["telegram_file_id"], row["media_type"])
        return row["telegram_file_id"], row["media_type"]

    if row and row["catbox_url"]:
        file_id = await cache_single_asset(bot, asset_key, row["media_type"], row["catbox_url"])
        return file_id, row["media_type"]

    if asset_key in ASSETS_MANIFEST:
        m_type, url = ASSETS_MANIFEST[asset_key]
        if url.strip():
            file_id = await cache_single_asset(bot, asset_key, m_type, url.strip())
            return file_id, m_type

    return None, "photo"

async def sync_all_assets(bot: Bot) -> tuple[int, int, int]:
    synced = 0
    skipped_empty = 0
    failed = 0

    async with db.pool.acquire() as conn:
        existing = await conn.fetch("SELECT asset_key, catbox_url, telegram_file_id FROM media_assets")
        existing_map = {r["asset_key"]: r for r in existing}

    for key, (m_type, url) in ASSETS_MANIFEST.items():
        url = url.strip()
        if not url:
            skipped_empty += 1
            continue

        row = existing_map.get(key)
        if row and row["telegram_file_id"] and row["catbox_url"] == url:
            db.MEDIA_RAM_CACHE[key] = (row["telegram_file_id"], m_type)
            continue

        try:
            await cache_single_asset(bot, key, m_type, url)
            synced += 1
            await asyncio.sleep(0.4)
        except Exception:
            failed += 1

    return synced, skipped_empty, failed