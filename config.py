import os
from dotenv import load_dotenv

load_dotenv()

# === RENDER SECRETS (Put ONLY these in Render Environment) ===
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
WEBHOOK_URL = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "op_rpg_secret_key").strip()
OWNER_ID = int(os.getenv("OWNER_ID", 0))
STORAGE_CHANNEL_ID = int(os.getenv("STORAGE_CHANNEL_ID", 0))
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", 0))

SUDO_IDS = {int(x.strip()) for x in os.getenv("SUDO_IDS", "").split(",") if x.strip().isdigit()}
SUDO_IDS.add(OWNER_ID)

# === HARDCODED APP CONFIG ===
BOT_USERNAME = "One_piecerpg_bot"
BOT_NAME = "One Piece RPG"
PORT = int(os.getenv("PORT", 10000))
DB_POOL_MIN = 2
DB_POOL_MAX = 6