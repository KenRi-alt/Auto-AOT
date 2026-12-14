import asyncio
import gc
import html
import json
import logging
import traceback
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.types import ErrorEvent
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

try:
    import uvloop
    uvloop.install()
except ImportError:
    pass

import config
from database import db
from database.fsm_storage import PostgresFSMStorage
from game.monsters import register_custom_mob
from handlers.crews import router as crews_router
from handlers.endgame import router as endgame_router
from handlers.explore import router as explore_router
from handlers.fight import router as fight_router
from handlers.fruit import router as fruit_router
from handlers.haki import router as haki_router
from handlers.info import router as info_router
from handlers.newspaper_quests import router as news_router
from handlers.owner_sudo import router as sudo_router
from handlers.poster import POSTER_CACHE, router as poster_router
from handlers.shops_market import router as shops_router
from handlers.social_economy import router as social_router
from handlers.start import router as start_router
from handlers.story import router as story_router
from handlers.travel_gate import router as travel_router
from middlewares.ban_check import GlobalBanMiddleware
from middlewares.registration import REGISTERED_CACHE, RegistrationMiddleware
from utils.poster_gen import warm_poster_templates

gc.set_threshold(2000, 20, 20)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
fsm_storage = PostgresFSMStorage()

async def html_dashboard(request: web.Request):
    stats = await db.get_public_stats()
    bounty_rows = "".join(
        f"<li><b>{html.escape(p['character_name'])}</b> ({html.escape(p['faction'].title())}) — ฿ {p['bounty']:,}</li>"
        for p in stats["top_bounties"]
    ) or "<li>No bounties posted yet.</li>"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{config.BOT_NAME} — Live Grand Line Status</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0d1117; color: #e6edf3; margin: 0; padding: 24px; }}
    .card {{ max-width: 560px; margin: 30px auto; background: #161b22; border: 1px solid #30363d; border-radius: 14px; padding: 24px; }}
    h1 {{ margin-top: 0; color: #f0b429; }}
    .badge {{ display: inline-block; background: #238636; padding: 4px 10px; border-radius: 999px; font-size: 13px; }}
    .stats {{ display: flex; gap: 16px; margin: 18px 0; }}
    .box {{ flex: 1; background: #0d1117; border: 1px solid #30363d; border-radius: 10px; padding: 12px; text-align: center; }}
    .btn {{ display: inline-block; margin-top: 16px; background: #1f6feb; color: #fff; text-decoration: none; padding: 10px 18px; border-radius: 8px; font-weight: 600; }}
  </style>
</head>
<body>
  <div class="card">
    <span class="badge">● ONLINE</span>
    <h1>🏴‍☠️ {config.BOT_NAME}</h1>
    <p>Hardcore One Piece Telegram RPG — Devil Fruits, Haki, Fleets, Crews &amp; High-Stakes Bounties.</p>
    <div class="stats">
      <div class="box"><h2>{stats['players']}</h2><small>Active Voyagers</small></div>
      <div class="box"><h2>{stats['crews']}</h2><small>Crews &amp; Fleets</small></div>
    </div>
    <h3>🔥 Top Bounties</h3>
    <ol>{bounty_rows}</ol>
    <a class="btn" href="https://t.me/{config.BOT_USERNAME}">▶ Play on Telegram</a>
  </div>
</body>
</html>"""
    return web.Response(text=page, content_type="text/html")

async def keepalive_check(request: web.Request):
    await db.keep_supabase_alive()
    return web.Response(text="OK - Supabase & Render Alive")

async def preload_hot_caches(bot: Bot):
    async with db.pool.acquire() as conn:
        reg_rows = await conn.fetch("SELECT user_id FROM players WHERE character_name != 'Banned User'")
        fsm_rows = await conn.fetch("SELECT storage_key, state, data FROM fsm_states")
        mob_rows = await conn.fetch("SELECT * FROM custom_mobs")
        poster_rows = await conn.fetch("SELECT session_key, payload FROM sessions WHERE session_key LIKE 'poster:%'")

    REGISTERED_CACHE.update(r["user_id"] for r in reg_rows)
    for r in fsm_rows:
        data = json.loads(r["data"]) if isinstance(r["data"], str) else dict(r["data"] or {})
        fsm_storage._mem[r["storage_key"]] = (r["state"], data)
    for m in mob_rows:
        register_custom_mob(dict(m))
    for pr in poster_rows:
        uid = int(pr["session_key"].split(":")[1])
        POSTER_CACHE[uid] = json.loads(pr["payload"]) if isinstance(pr["payload"], str) else dict(pr["payload"])

    await warm_poster_templates(bot)
    logger.info(f"Preloaded {len(REGISTERED_CACHE)} users, {len(POSTER_CACHE)} posters, {len(mob_rows)} custom mobs.")

async def notify_startup_async(bot: Bot):
    if config.LOG_CHANNEL_ID:
        try:
            await bot.send_message(config.LOG_CHANNEL_ID, f"🟢 <b>One Piece RPG Online!</b>\n🌐 <code>{config.WEBHOOK_URL}</code>")
        except Exception as e:
            logger.warning(f"Startup log failed: {e}")

async def on_startup(bot: Bot):
    await db.init_db()
    await preload_hot_caches(bot)
    if config.WEBHOOK_URL.startswith("https://"):
        webhook_target = f"{config.WEBHOOK_URL}/webhook"
        await bot.set_webhook(url=webhook_target, secret_token=config.WEBHOOK_SECRET, drop_pending_updates=True)
        logger.info(f"Webhook set to {webhook_target}")
    asyncio.create_task(notify_startup_async(bot))

async def on_shutdown(bot: Bot):
    await fsm_storage.close()
    await db.close_db()
    await bot.session.close()

async def global_error_handler(event: ErrorEvent, bot: Bot):
    tb = "".join(traceback.format_exception(type(event.exception), event.exception, event.exception.__traceback__))
    logger.error(f"Unhandled error:\n{tb}")
    if config.OWNER_ID:
        try:
            await bot.send_message(config.OWNER_ID, f"🚨 <b>BOT ERROR</b>\n<pre><code>{html.escape(tb[-1500:])}</code></pre>")
        except Exception:
            pass

def main():
    session = AiohttpSession(limit=100)
    bot = Bot(token=config.BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=fsm_storage)
    dp.errors.register(global_error_handler)

    dp.message.middleware(GlobalBanMiddleware())
    dp.callback_query.middleware(GlobalBanMiddleware())
    dp.message.middleware(RegistrationMiddleware())
    dp.callback_query.middleware(RegistrationMiddleware())

    dp.include_router(sudo_router)
    dp.include_router(start_router)
    dp.include_router(info_router)
    dp.include_router(social_router)
    dp.include_router(fruit_router)
    dp.include_router(explore_router)
    dp.include_router(travel_router)
    dp.include_router(poster_router)
    dp.include_router(shops_router)
    dp.include_router(crews_router)
    dp.include_router(news_router)
    dp.include_router(haki_router)
    dp.include_router(story_router)
    dp.include_router(fight_router)
    dp.include_router(endgame_router)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()
    app.router.add_get("/", html_dashboard)
    app.router.add_get("/keepalive", keepalive_check)

    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=config.WEBHOOK_SECRET).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=config.PORT)

if __name__ == "__main__":
    main()