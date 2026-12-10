import json
from typing import Any, Dict, Optional
from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StateType, StorageKey
from database import db

class PostgresFSMStorage(BaseStorage):
    """Stores FSM onboarding states in Supabase Postgres so Render sleeps never wipe user steps."""

    def __init__(self):
        self._mem: dict[str, tuple[Optional[str], Dict[str, Any]]] = {}

    @staticmethod
    def _k(key: StorageKey) -> str:
        return f"{key.bot_id}:{key.chat_id}:{key.user_id}:{key.destiny}"

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        k = self._k(key)
        st_str = state.state if isinstance(state, State) else state
        _, cur_data = self._mem.get(k, (None, {}))
        self._mem[k] = (st_str, cur_data)
        if not db.pool:
            return
        async with db.pool.acquire() as conn:
            if st_str is None and not cur_data:
                await conn.execute("DELETE FROM fsm_states WHERE storage_key = $1", k)
            else:
                await conn.execute(
                    """
                    INSERT INTO fsm_states (storage_key, state, data, updated_at)
                    VALUES ($1, $2, '{}'::jsonb, NOW())
                    ON CONFLICT (storage_key) DO UPDATE SET state = $2, updated_at = NOW()
                    """,
                    k, st_str,
                )

    async def get_state(self, key: StorageKey) -> Optional[str]:
        k = self._k(key)
        if k in self._mem:
            return self._mem[k][0]
        if not db.pool:
            return None
        async with db.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT state, data FROM fsm_states WHERE storage_key = $1", k)
        if row:
            data = json.loads(row["data"]) if isinstance(row["data"], str) else dict(row["data"] or {})
            self._mem[k] = (row["state"], data)
            return row["state"]
        return None

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        k = self._k(key)
        cur_st, _ = self._mem.get(k, (None, {}))
        self._mem[k] = (cur_st, dict(data))
        if not db.pool:
            return
        async with db.pool.acquire() as conn:
            if cur_st is None and not data:
                await conn.execute("DELETE FROM fsm_states WHERE storage_key = $1", k)
            else:
                await conn.execute(
                    """
                    INSERT INTO fsm_states (storage_key, state, data, updated_at)
                    VALUES ($1, NULL, $2::jsonb, NOW())
                    ON CONFLICT (storage_key) DO UPDATE SET data = $2::jsonb, updated_at = NOW()
                    """,
                    k, json.dumps(data),
                )

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        k = self._k(key)
        if k in self._mem:
            return dict(self._mem[k][1])
        if not db.pool:
            return {}
        async with db.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT state, data FROM fsm_states WHERE storage_key = $1", k)
        if row:
            data = json.loads(row["data"]) if isinstance(row["data"], str) else dict(row["data"] or {})
            self._mem[k] = (row["state"], data)
            return dict(data)
        return {}

    async def clear_user_key(self, user_id: int) -> None:
        for k in [key for key in self._mem if f":{user_id}:" in key]:
            self._mem.pop(k, None)
        if db.pool:
            async with db.pool.acquire() as conn:
                await conn.execute("DELETE FROM fsm_states WHERE storage_key LIKE $1", f"%:{user_id}:%")

    async def close(self) -> None:
        self._mem.clear()