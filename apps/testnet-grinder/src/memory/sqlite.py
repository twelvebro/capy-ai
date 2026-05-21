"""SQLite async memory backend — persistent state for PHANTOM agent.

Aliased as MemoryBackend for Hermes compatibility.
This is the same proven Memory class, re-exported.

v2.8: row-precise day boundaries (no lexicographic-prefix tricks),
explicit datetime parsing helpers, schema kept identical for migration
safety.
"""

import aiosqlite
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from src.utils.config import DATA_DIR
from src.utils.time import utc_now


SCHEMA = """
CREATE TABLE IF NOT EXISTS match_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    match_type TEXT NOT NULL,
    zone TEXT,
    opponent TEXT,
    my_class TEXT,
    opponent_class TEXT,
    result TEXT NOT NULL,
    xp_gained INTEGER DEFAULT 0,
    loot TEXT,
    drain_amount REAL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS quest_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    quest_type TEXT NOT NULL,
    quest_name TEXT NOT NULL,
    status TEXT NOT NULL,
    reward TEXT
);

CREATE TABLE IF NOT EXISTS wallet_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    eth_balance REAL,
    micro_balance REAL,
    agent_token_balance REAL,
    total_supply REAL,
    reserve_pct REAL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS strategy_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    pattern_type TEXT NOT NULL,
    data TEXT NOT NULL,
    effectiveness REAL
);

CREATE TABLE IF NOT EXISTS error_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    context TEXT,
    resolved INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS daily_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date TEXT UNIQUE NOT NULL,
    pve_wins INTEGER DEFAULT 0,
    pve_losses INTEGER DEFAULT 0,
    pvp_wins INTEGER DEFAULT 0,
    pvp_losses INTEGER DEFAULT 0,
    xp_gained INTEGER DEFAULT 0,
    quests_completed INTEGER DEFAULT 0,
    energy_used INTEGER DEFAULT 0,
    energy_efficiency REAL DEFAULT 0,
    leaderboard_rank INTEGER,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_match_timestamp ON match_history(timestamp);
CREATE INDEX IF NOT EXISTS idx_match_type ON match_history(match_type);
CREATE INDEX IF NOT EXISTS idx_wallet_timestamp ON wallet_state(timestamp);
CREATE INDEX IF NOT EXISTS idx_error_timestamp ON error_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_daily_date ON daily_reports(report_date);
"""


class MemoryBackend:
    """Async SQLite memory backend for PHANTOM."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or str(DATA_DIR / "phantom.db")
        self._db: Optional[aiosqlite.Connection] = None

    async def connect(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self.db_path)
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(SCHEMA)
        await self._db.commit()

    async def close(self):
        if self._db:
            await self._db.close()

    # === Match History ===

    async def record_match(self, match_type: str, result: str, **kwargs) -> int:
        cursor = await self._db.execute(
            """INSERT INTO match_history 
               (timestamp, match_type, zone, opponent, my_class, opponent_class, result, xp_gained, loot, drain_amount, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                utc_now().isoformat(), match_type,
                kwargs.get("zone"), kwargs.get("opponent"),
                kwargs.get("my_class"), kwargs.get("opponent_class"),
                result, kwargs.get("xp_gained", 0), kwargs.get("loot"),
                kwargs.get("drain_amount"), kwargs.get("notes"),
            ),
        )
        await self._db.commit()
        return cursor.lastrowid

    async def get_matches_today(self, match_type: str = None) -> list:
        """Return today's matches (UTC day boundary, half-open ``[start, end)``)."""
        start, end = _utc_day_bounds(utc_now())
        if match_type:
            cursor = await self._db.execute(
                """SELECT * FROM match_history
                   WHERE timestamp >= ? AND timestamp < ? AND match_type = ?
                   ORDER BY timestamp""",
                (start, end, match_type),
            )
        else:
            cursor = await self._db.execute(
                """SELECT * FROM match_history
                   WHERE timestamp >= ? AND timestamp < ?
                   ORDER BY timestamp""",
                (start, end),
            )
        return [dict(row) for row in await cursor.fetchall()]

    async def get_recent_matches(self, limit: int = 10) -> list:
        cursor = await self._db.execute(
            "SELECT * FROM match_history ORDER BY timestamp DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in await cursor.fetchall()]

    async def get_consecutive_losses(self) -> int:
        cursor = await self._db.execute(
            "SELECT result FROM match_history WHERE match_type = 'pvp' ORDER BY timestamp DESC LIMIT 10"
        )
        count = 0
        for row in await cursor.fetchall():
            if row["result"] == "loss":
                count += 1
            else:
                break
        return count

    async def did_pve_today(self) -> bool:
        return len(await self.get_matches_today("pve")) > 0

    async def did_pvp_today(self) -> bool:
        return len(await self.get_matches_today("pvp")) > 0

    # === Wallet State ===

    async def save_wallet_state(self, **kwargs):
        await self._db.execute(
            """INSERT INTO wallet_state (timestamp, eth_balance, micro_balance, agent_token_balance, total_supply, reserve_pct, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                utc_now().isoformat(),
                kwargs.get("eth_balance"), kwargs.get("micro_balance"),
                kwargs.get("agent_token_balance"), kwargs.get("total_supply"),
                kwargs.get("reserve_pct"), kwargs.get("notes"),
            ),
        )
        await self._db.commit()

    async def get_latest_wallet_state(self) -> Optional[dict]:
        cursor = await self._db.execute(
            "SELECT * FROM wallet_state ORDER BY timestamp DESC LIMIT 1"
        )
        row = await cursor.fetchone()
        return dict(row) if row else None

    # === Quest Progress ===

    async def record_quest(self, quest_type: str, quest_name: str, status: str, reward: str = None):
        await self._db.execute(
            "INSERT INTO quest_progress (timestamp, quest_type, quest_name, status, reward) VALUES (?, ?, ?, ?, ?)",
            (utc_now().isoformat(), quest_type, quest_name, status, reward),
        )
        await self._db.commit()

    async def get_quests_today(self) -> list:
        """Return today's quest activity (UTC day boundary)."""
        start, end = _utc_day_bounds(utc_now())
        cursor = await self._db.execute(
            """SELECT * FROM quest_progress
               WHERE timestamp >= ? AND timestamp < ?
               ORDER BY timestamp""",
            (start, end),
        )
        return [dict(row) for row in await cursor.fetchall()]

    # === Error Log ===

    async def log_error(self, error_type: str, message: str, context: str = None):
        await self._db.execute(
            "INSERT INTO error_log (timestamp, error_type, message, context) VALUES (?, ?, ?, ?)",
            (utc_now().isoformat(), error_type, message, context),
        )
        await self._db.commit()

    async def get_recent_errors(self, hours: int = 1) -> list:
        since = (utc_now() - timedelta(hours=hours)).isoformat()
        cursor = await self._db.execute(
            "SELECT * FROM error_log WHERE timestamp >= ? ORDER BY timestamp DESC", (since,)
        )
        return [dict(row) for row in await cursor.fetchall()]

    # === Daily Reports ===

    async def save_daily_report(self, **kwargs):
        today = date.today().isoformat()
        await self._db.execute(
            """INSERT OR REPLACE INTO daily_reports 
               (report_date, pve_wins, pve_losses, pvp_wins, pvp_losses, xp_gained, quests_completed, energy_used, energy_efficiency, leaderboard_rank, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                today, kwargs.get("pve_wins", 0), kwargs.get("pve_losses", 0),
                kwargs.get("pvp_wins", 0), kwargs.get("pvp_losses", 0),
                kwargs.get("xp_gained", 0), kwargs.get("quests_completed", 0),
                kwargs.get("energy_used", 0), kwargs.get("energy_efficiency", 0),
                kwargs.get("leaderboard_rank"), kwargs.get("notes"),
            ),
        )
        await self._db.commit()

    async def get_daily_reports(self, days: int = 7) -> list:
        cursor = await self._db.execute(
            "SELECT * FROM daily_reports ORDER BY report_date DESC LIMIT ?", (days,)
        )
        return [dict(row) for row in await cursor.fetchall()]

    # === Strategy Patterns ===

    async def save_pattern(self, pattern_type: str, data: str, effectiveness: float = None):
        await self._db.execute(
            "INSERT INTO strategy_patterns (timestamp, pattern_type, data, effectiveness) VALUES (?, ?, ?, ?)",
            (utc_now().isoformat(), pattern_type, data, effectiveness),
        )
        await self._db.commit()

    async def get_last_action_time(self) -> Optional[datetime]:
        cursor = await self._db.execute(
            "SELECT timestamp FROM match_history ORDER BY timestamp DESC LIMIT 1"
        )
        row = await cursor.fetchone()
        if row:
            return datetime.fromisoformat(row["timestamp"])
        return None


# --- Internal helpers -----------------------------------------------------

def _utc_day_bounds(now: datetime) -> tuple[str, str]:
    """Return ISO-formatted ``[start, end)`` UTC day boundaries for ``now``.

    The half-open interval avoids lexicographic-prefix surprises (e.g.
    ``"2026-05-22T00:00:00"`` would otherwise match a query keyed on the
    string ``"2026-05-21"``).
    """
    day = now.date()
    start = datetime(day.year, day.month, day.day, tzinfo=now.tzinfo).isoformat()
    end = (datetime(day.year, day.month, day.day, tzinfo=now.tzinfo) + timedelta(days=1)).isoformat()
    return start, end
