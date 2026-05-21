---
name: PHANTOM Memory Schema
version: 2.0.0
backend: sqlite
location: ./data/phantom.db
created: 2026-05-18
updated: 2026-05-21
---

# Memory Architecture

## Overview

PHANTOM uses a SQLite-backed persistent memory system, accessed through
`src/memory/sqlite.py::MemoryBackend`. All match outcomes, quest
progress, wallet snapshots, daily summaries, errors, and learned
strategy patterns are stored and queryable. Memory survives crashes,
restarts, and session changes.

> This document is the **canonical schema** as actually implemented in
> `src/memory/sqlite.py`. Anything the agent docs or knowledge-base
> claims to store but isn't listed below is **not currently persisted**.
> Add it to the schema + repository class before relying on it.

## Short-Term Memory (In-Session)

Volatile state held in RAM during active operation. Not persisted —
recomputed each cycle from the persistent store + browser state.

```python
class SessionState:
    current_page: str           # Current URL/page identifier
    energy_level: int           # Available energy (target-defined units)
    active_cooldowns: dict      # {action: expires_at}
    pending_quests: list        # Quests identified but not yet completed
    last_action_time: datetime  # When we last did something
    last_screenshot: bytes      # Most recent screenshot path
    current_target: str         # Active target identifier
    wallet_connected: bool      # Is wallet currently connected
    error_count: int            # Errors this session (reset on success)
```

## Long-Term Memory (Persistent SQLite)

The actual `CREATE TABLE` definitions live in
`src/memory/sqlite.py::SCHEMA`. Reproduced here for reference. Every
schema change MUST be made in code first; this document is updated to
match.

### Table: `match_history`

Records every PvE and PvP encounter.

```sql
CREATE TABLE IF NOT EXISTS match_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,           -- ISO-8601 UTC (datetime.fromisoformat)
    match_type TEXT NOT NULL,          -- "pve" / "pvp"
    zone TEXT,                         -- Zone name (PvE)
    opponent TEXT,                     -- Opponent identifier (PvP)
    my_class TEXT,                     -- Combat class we picked
    opponent_class TEXT,               -- Opponent's highest stat / archetype
    result TEXT NOT NULL,              -- "win" / "loss" / "draw" / "error" / "unknown"
    xp_gained INTEGER DEFAULT 0,
    loot TEXT,                         -- Free-form (JSON encouraged)
    drain_amount REAL,                 -- PvP drain (target resource units)
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_match_timestamp ON match_history(timestamp);
CREATE INDEX IF NOT EXISTS idx_match_type ON match_history(match_type);
```

### Table: `quest_progress`

Tracks claimed / completed quest activity.

```sql
CREATE TABLE IF NOT EXISTS quest_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    quest_type TEXT NOT NULL,          -- "daily" / "milestone" / "social"
    quest_name TEXT NOT NULL,
    status TEXT NOT NULL,              -- "pending" / "in_progress" / "completed" / "claimed"
    reward TEXT
);
```

### Table: `wallet_state`

Periodic snapshots of wallet health (written by WatcherAgent).

```sql
CREATE TABLE IF NOT EXISTS wallet_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    eth_balance REAL,                  -- Native gas balance (decimal-adjusted)
    micro_balance REAL,                -- Target resource balance (decimal-adjusted)
    agent_token_balance REAL,          -- Optional secondary token
    total_supply REAL,                 -- Snapshotted total supply
    reserve_pct REAL,                  -- holder / total_supply ratio (0..1)
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_wallet_timestamp ON wallet_state(timestamp);
```

### Table: `strategy_patterns`

Learned patterns persisted by MetaAnalyzer for later review.

```sql
CREATE TABLE IF NOT EXISTS strategy_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    pattern_type TEXT NOT NULL,        -- "build" / "counter" / "zone" / "timing" / "meta"
    data TEXT NOT NULL,                -- JSON-encoded body
    effectiveness REAL                 -- 0.0 .. 1.0
);
```

### Table: `error_log`

Errors for debugging and pattern detection.

```sql
CREATE TABLE IF NOT EXISTS error_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    error_type TEXT NOT NULL,          -- "ui_not_found" / "tx_failed" / "timeout" / etc
    message TEXT NOT NULL,
    context TEXT,                      -- Free-form context (selector, agent name, etc.)
    resolved INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_error_timestamp ON error_log(timestamp);
```

### Table: `daily_reports`

Aggregated daily performance snapshots (written by Orchestrator).

```sql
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
    energy_efficiency REAL DEFAULT 0,  -- 0..1 (used / max)
    leaderboard_rank INTEGER,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_daily_date ON daily_reports(report_date);
```

## Day Boundary Convention

All `*_today` queries (matches and quests) use a **UTC half-open
interval** `[start_of_day, start_of_next_day)`. This avoids the
lexicographic-prefix surprises that the old `YYYY-MM-DD` string
comparison could trigger when a new day rolled over but a timestamp
still had the previous-day date prefix in its TZ-offset suffix.

```python
# src/memory/sqlite.py
def _utc_day_bounds(now: datetime) -> tuple[str, str]:
    day = now.date()
    start = datetime(day.year, day.month, day.day, tzinfo=now.tzinfo).isoformat()
    end = (start + timedelta(days=1)).isoformat()
    return start, end
```

## Learning Rules (decision thresholds)

```python
LEARNING_RULES = {
    "loss_streak_threshold": 5,
    "counter_confidence_threshold": 3,
    "pvp_pause_threshold": 0.10,        # 10% reserve
    "energy_waste_alert": True,
    "meta_shift_window_days": 7,
    "meta_shift_threshold": 0.3,
    "zone_efficiency_min_samples": 10,
    "min_confidence_to_act": 0.65,
    "min_samples_for_confidence": 5,
}
```

## Common Queries

```python
# Best zone for current level
SELECT zone, AVG(xp_gained) AS avg_xp,
       COUNT(*) AS runs,
       SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) AS wins
FROM match_history
WHERE match_type='pve'
GROUP BY zone
ORDER BY avg_xp DESC;

# PvP win rate by class vs opponent
SELECT my_class, opponent_class,
       COUNT(*) AS matches,
       SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS winrate
FROM match_history
WHERE match_type='pvp'
GROUP BY my_class, opponent_class
HAVING matches >= 3;

# Wallet health trend (last 7 days)
SELECT DATE(timestamp) AS day,
       AVG(reserve_pct) AS avg_reserve,
       AVG(eth_balance) AS avg_eth
FROM wallet_state
WHERE timestamp > datetime('now', '-7 days')
GROUP BY day
ORDER BY day;

# Energy efficiency (last 7 days)
SELECT report_date, energy_efficiency
FROM daily_reports
ORDER BY report_date DESC
LIMIT 7;
```

## Data Retention

```yaml
retention:
  match_history: forever        # Never delete — core learning data
  quest_progress: 90_days       # Keep completed quests for 90 days
  wallet_state: 30_days         # Snapshots older than 30 days → aggregate
  strategy_patterns: forever    # Never delete — accumulated wisdom
  error_log: 30_days            # Rotate old errors
  daily_reports: forever        # Never delete — performance history

backup:
  frequency: daily
  location: ./data/backups/
  format: sqlite_dump
  keep_last: 7
```

A retention sweeper / backup task is **not yet implemented** — these
values define the intended policy, not current behavior. Operator can
run `sqlite3 data/phantom.db .dump > data/backups/$(date +%F).sql` from
cron until the in-process sweeper lands.
