import html
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

import config
from database import db
from handlers.owner_sudo import router as sudo_router
from middlewares.ban_check import GlobalBanMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
base_router = Router()

@base_router.message(CommandStart())
async def cmd_start(message: Message):
    if message.chat.type != "private":
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text="🏴‍☠️ Begin Voyage in DM",
                url=f"https://t.me/{config.BOT_USERNAME}?start=register",
                style="primary",
            )
        ]])
        return await message.reply(
            "⚓ <b>You must register your character in Private Chat before using commands here!</b>",
            reply_markup=kb,
        )

    await message.answer(
        "🏴‍☠️ <b>ONE PIECE RPG</b>\n"
        "<i>Set sail across East Blue, Paradise & the New World.</i>\n\n"
        "✅ <b>System Online:</b> Webhook, Supabase DB & God Tools ready.\n"
        "📌 Next: Paste your monster/region pics into <code>utils/assets_manifest.py</code> and run <code>/syncassets</code>."
    )

async def html_dashboard(request: web.Request):
    stats = await db.get_public_stats()
    bounty_rows = "".join(
        f"<li><b>{html.escape(p['epithet'])} {html.escape(p['character_name'])}</b> "
        f"({html.escape(p['faction'].title())}) — ฿ {p['bounty']:,}</li>"
        for p in stats["top_bounties"]
    ) or "<li>No bounties posted yet.</li>"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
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
    <p>Hardcore One Piece Telegram RPG — Devil Fruits, Haki, Fleets, Crews & High-Stakes Bounties.</p>
    <div class="stats">
      <div class="box"><h2>{stats['players']}</h2><small>Active Voyagers</small></div>
      <div class="box"><h2>{stats['crews']}</h2><small>Crews & Fleets</small></div>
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

async def on_startup(bot: Bot):
    await db.init_db()
    if config.WEBHOOK_URL.startswith("https://"):
        webhook_target = f"{config.WEBHOOK_URL}/webhook"
        await bot.set_webhook(
            url=webhook_target,
            secret_token=config.WEBHOOK_SECRET,
            drop_pending_updates=True,
        )
        logger.info(f"Webhook set to {webhook_target}")
    else:
        logger.warning(f"WEBHOOK_URL missing or invalid ({config.WEBHOOK_URL!r}) — skipping set_webhook.")

    if config.LOG_CHANNEL_ID:
        try:
            await bot.send_message(
                config.LOG_CHANNEL_ID,
                f"🟢 <b>One Piece RPG Online!</b>\n🌐 Webhook: <code>{config.WEBHOOK_URL or 'Not set yet'}</code>",
            )
        except Exception as e:
            logger.warning(f"Could not send startup log to LOG_CHANNEL_ID: {e}")

async def on_shutdown(bot: Bot):
    await db.close_db()
    await bot.session.close()

def main():
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    dp.message.middleware(GlobalBanMiddleware())
    dp.callback_query.middleware(GlobalBanMiddleware())

    dp.include_router(sudo_router)
    dp.include_router(base_router)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()
    app.router.add_get("/", html_dashboard)
    app.router.add_get("/keepalive", keepalive_check)

    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=config.WEBHOOK_SECRET,
    ).register(app, path="/webhook")

    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=config.PORT)

if __name__ == "__main__":
    main()