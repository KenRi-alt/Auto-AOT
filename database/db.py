import json
import time
import asyncpg
import config

pool: asyncpg.Pool | None = None
BANNED_USERS: set[int] = set()
MEDIA_RAM_CACHE: dict[str, tuple[str, str]] = {}
MAINTENANCE_MODE: bool = False

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS players (
    user_id BIGINT PRIMARY KEY,
    username TEXT,
    character_name TEXT NOT NULL,
    epithet TEXT DEFAULT 'Rookie',
    race TEXT NOT NULL,
    faction TEXT NOT NULL,
    level INT DEFAULT 1,
    exp BIGINT DEFAULT 0,
    stat_points INT DEFAULT 0,
    berries BIGINT DEFAULT 250,
    bank_berries BIGINT DEFAULT 0,
    bounty BIGINT DEFAULT 0,
    criminality INT DEFAULT 0,
    marine_merit INT DEFAULT 0,
    kills_total INT DEFAULT 0,
    kills_today INT DEFAULT 0,
    kills_date DATE DEFAULT (NOW() AT TIME ZONE 'UTC')::DATE,
    current_region TEXT DEFAULT 'east_blue',
    current_sector TEXT DEFAULT 'foosha_reef',
    unlocked_regions TEXT[] DEFAULT ARRAY['east_blue'],
    str_stat INT DEFAULT 5,
    vit_stat INT DEFAULT 5,
    spd_stat INT DEFAULT 5,
    int_stat INT DEFAULT 5,
    acc_stat INT DEFAULT 5,
    will_stat INT DEFAULT 5,
    fruit_id TEXT DEFAULT NULL,
    fruit_tier INT DEFAULT 0,
    fruit_exp BIGINT DEFAULT 0,
    fruit_id_2 TEXT DEFAULT NULL,
    fruit_tier_2 INT DEFAULT 0,
    fruit_exp_2 BIGINT DEFAULT 0,
    fruit_draft_options TEXT[] DEFAULT NULL,
    refused_fruit BOOLEAN DEFAULT FALSE,
    active_shard_focus TEXT DEFAULT NULL,
    weapon_id TEXT DEFAULT 'rusty_cutlass',
    weapon_upgrade INT DEFAULT 0,
    weapon_durability INT DEFAULT 50,
    weapon_max_durability INT DEFAULT 50,
    weapon_ore TEXT DEFAULT NULL,
    weapon_kills INT DEFAULT 0,
    is_black_blade BOOLEAN DEFAULT FALSE,
    haki_armament INT DEFAULT 0,
    haki_observation INT DEFAULT 0,
    haki_conqueror INT DEFAULT 0,
    conq_pity INT DEFAULT 0,
    story_stage INT DEFAULT 0,
    active_pet_id TEXT DEFAULT NULL,
    crew_id BIGINT DEFAULT NULL,
    crew_contribution BIGINT DEFAULT 0,
    crew_role TEXT DEFAULT 'member',
    last_salary_at TIMESTAMPTZ DEFAULT NULL,
    jail_level INT DEFAULT 0,
    jail_until TIMESTAMPTZ DEFAULT NULL,
    referred_by BIGINT DEFAULT NULL,
    referral_count INT DEFAULT 0,
    is_banned BOOLEAN DEFAULT FALSE,
    ban_reason TEXT DEFAULT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS inventory (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES players(user_id) ON DELETE CASCADE,
    item_id TEXT NOT NULL,
    item_type TEXT NOT NULL,
    quantity INT DEFAULT 1,
    meta JSONB DEFAULT '{}'::jsonb,
    UNIQUE(user_id, item_id)
);

CREATE TABLE IF NOT EXISTS player_pets (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES players(user_id) ON DELETE CASCADE,
    pet_id TEXT NOT NULL,
    level INT DEFAULT 1,
    exp BIGINT DEFAULT 0,
    loyalty INT DEFAULT 100
);

CREATE TABLE IF NOT EXISTS player_quests (
    user_id BIGINT REFERENCES players(user_id) ON DELETE CASCADE,
    quest_id TEXT NOT NULL,
    period_type TEXT NOT NULL,
    progress INT DEFAULT 0,
    target INT NOT NULL,
    claimed BOOLEAN DEFAULT FALSE,
    reset_date DATE DEFAULT (NOW() AT TIME ZONE 'UTC')::DATE,
    PRIMARY KEY (user_id, quest_id)
);

CREATE TABLE IF NOT EXISTS crews (
    crew_id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    captain_id BIGINT NOT NULL,
    faction TEXT NOT NULL,
    level INT DEFAULT 1,
    exp BIGINT DEFAULT 0,
    renown BIGINT DEFAULT 0,
    treasury BIGINT DEFAULT 0,
    ship_level INT DEFAULT 1,
    manifesto TEXT DEFAULT '',
    crew_chat_id BIGINT DEFAULT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS custom_mobs (
    mob_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    region TEXT NOT NULL,
    tier TEXT NOT NULL,
    lv_min INT NOT NULL,
    lv_max INT NOT NULL,
    hp_base INT NOT NULL,
    atk_base INT NOT NULL,
    def_base INT NOT NULL,
    spd_base INT DEFAULT 20,
    exp INT NOT NULL,
    b_min INT NOT NULL,
    b_max INT NOT NULL,
    weight INT DEFAULT 20,
    flavor TEXT DEFAULT 'A dangerous foe appears across the waves!',
    heavy_move TEXT DEFAULT 'Crushing Strike',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS hit_contracts (
    contract_id SERIAL PRIMARY KEY,
    hirer_id BIGINT NOT NULL,
    target_id BIGINT NOT NULL,
    reward_berries BIGINT NOT NULL,
    status TEXT DEFAULT 'open',
    claimed_by BIGINT DEFAULT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS world_seats (
    seat_key TEXT PRIMARY KEY,
    seat_type TEXT NOT NULL,
    title TEXT NOT NULL,
    holder_user_id BIGINT DEFAULT NULL,
    npc_boss_id TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS media_assets (
    asset_key TEXT PRIMARY KEY,
    media_type TEXT NOT NULL,
    catbox_url TEXT NOT NULL,
    telegram_file_id TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS world_state (
    key TEXT PRIMARY KEY,
    value JSONB NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS world_news (
    id SERIAL PRIMARY KEY,
    utc_date DATE DEFAULT (NOW() AT TIME ZONE 'UTC')::DATE,
    category TEXT NOT NULL,
    headline TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fsm_states (
    storage_key TEXT PRIMARY KEY,
    state TEXT DEFAULT NULL,
    data JSONB DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sessions (
    session_key TEXT PRIMARY KEY,
    payload JSONB NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_players_bounty ON players(bounty DESC);
CREATE INDEX IF NOT EXISTS idx_inventory_user ON inventory(user_id);
CREATE INDEX IF NOT EXISTS idx_news_date ON world_news(utc_date);
CREATE INDEX IF NOT EXISTS idx_contracts_status ON hit_contracts(status, target_id);
"""

MIGRATIONS = [
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS ban_reason TEXT DEFAULT NULL;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS fruit_draft_options TEXT[] DEFAULT NULL;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS referred_by BIGINT DEFAULT NULL;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS referral_count INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS conq_pity INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS story_stage INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS marine_merit INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS kills_total INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS kills_today INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS kills_date DATE DEFAULT (NOW() AT TIME ZONE 'UTC')::DATE;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS current_sector TEXT DEFAULT 'foosha_reef';",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS fruit_id_2 TEXT DEFAULT NULL;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS fruit_tier_2 INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS fruit_exp_2 BIGINT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS weapon_durability INT DEFAULT 50;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS weapon_max_durability INT DEFAULT 50;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS weapon_ore TEXT DEFAULT NULL;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS weapon_kills INT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS crew_contribution BIGINT DEFAULT 0;",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS crew_role TEXT DEFAULT 'member';",
    "ALTER TABLE crews ADD COLUMN IF NOT EXISTS renown BIGINT DEFAULT 0;",
    "ALTER TABLE crews ADD COLUMN IF NOT EXISTS ship_level INT DEFAULT 1;",
    "ALTER TABLE crews ADD COLUMN IF NOT EXISTS manifesto TEXT DEFAULT '';",
]

SEED_SEATS = [
    ("emperor_1", "emperor", "1st Emperor — Beasts", "yonko_kaido"),
    ("emperor_2", "emperor", "2nd Emperor — Red-Haired", "yonko_shanks"),
    ("emperor_3", "emperor", "3rd Emperor — Totto Land", "yonko_bigmom"),
    ("emperor_4", "emperor", "4th Emperor — Darkness", "yonko_blackbeard"),
    ("emperor_5", "emperor", "5th Emperor — Liberation", "yonko_fifth"),
]

async def init_db():
    global pool, BANNED_USERS, MEDIA_RAM_CACHE, MAINTENANCE_MODE
    pool = await asyncpg.create_pool(
        dsn=config.DATABASE_URL,
        min_size=config.DB_POOL_MIN,
        max_size=config.DB_POOL_MAX,
        statement_cache_size=0,
    )
    async with pool.acquire() as conn:
        await conn.execute(SCHEMA_SQL)
        for sql in MIGRATIONS:
            await conn.execute(sql)

        for s_key, s_type, title, npc_id in SEED_SEATS:
            await conn.execute(
                "INSERT INTO world_seats (seat_key, seat_type, title, npc_boss_id) "
                "VALUES ($1, $2, $3, $4) ON CONFLICT (seat_key) DO UPDATE SET title = $3",
                s_key, s_type, title, npc_id,
            )

        banned_rows = await conn.fetch("SELECT user_id FROM players WHERE is_banned = TRUE")
        BANNED_USERS = {r["user_id"] for r in banned_rows}

        media_rows = await conn.fetch(
            "SELECT asset_key, telegram_file_id, media_type FROM media_assets WHERE telegram_file_id IS NOT NULL"
        )
        MEDIA_RAM_CACHE = {r["asset_key"]: (r["telegram_file_id"], r["media_type"]) for r in media_rows}

        maint_raw = await conn.fetchval("SELECT value FROM world_state WHERE key = 'maintenance'")
        if maint_raw:
            m = json.loads(maint_raw) if isinstance(maint_raw, str) else maint_raw
            MAINTENANCE_MODE = bool(m.get("on", False))

        sudo_raw = await conn.fetchval("SELECT value FROM world_state WHERE key = 'dynamic_sudos'")
        if sudo_raw:
            s = json.loads(sudo_raw) if isinstance(sudo_raw, str) else sudo_raw
            for uid in s.get("ids", []):
                config.SUDO_IDS.add(int(uid))

async def save_session(session_key: str, payload: dict):
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO sessions (session_key, payload, updated_at) VALUES ($1, $2::jsonb, NOW()) "
            "ON CONFLICT (session_key) DO UPDATE SET payload = $2::jsonb, updated_at = NOW()",
            session_key, json.dumps(payload, default=str),
        )

async def load_session(session_key: str) -> dict | None:
    if not pool: return None
    async with pool.acquire() as conn:
        raw = await conn.fetchval("SELECT payload FROM sessions WHERE session_key = $1", session_key)
    if not raw: return None
    return json.loads(raw) if isinstance(raw, str) else dict(raw)

async def delete_session(session_key: str):
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM sessions WHERE session_key = $1", session_key)

async def get_db_ping_ms() -> float:
    t0 = time.perf_counter()
    async with pool.acquire() as conn:
        await conn.fetchval("SELECT 1")
    return (time.perf_counter() - t0) * 1000.0

async def keep_supabase_alive():
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO world_state (key, value, updated_at) VALUES ('heartbeat', '{\"status\": \"alive\"}'::jsonb, NOW()) "
            "ON CONFLICT (key) DO UPDATE SET updated_at = NOW()"
        )

async def get_public_stats() -> dict:
    if not pool: return {"players": 0, "crews": 0, "top_bounties": []}
    async with pool.acquire() as conn:
        players = await conn.fetchval("SELECT COUNT(*) FROM players WHERE is_banned = FALSE")
        crews = await conn.fetchval("SELECT COUNT(*) FROM crews")
        top = await conn.fetch("SELECT character_name, epithet, faction, bounty FROM players WHERE is_banned = FALSE ORDER BY bounty DESC LIMIT 5")
        return {"players": players or 0, "crews": crews or 0, "top_bounties": [dict(r) for r in top]}

async def close_db():
    global pool
    if pool: await pool.close()