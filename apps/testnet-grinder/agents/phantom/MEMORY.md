---
name: PHANTOM Memory Schema
version: 1.0.0
backend: sqlite
location: ./data/phantom.db
created: 2026-05-18
---

# Memory Architecture

## Overview

PHANTOM uses a SQLite-backed persistent memory system. All game state, decisions, and learned patterns are stored and queryable. Memory survives crashes, restarts, and session changes.

## Short-Term Memory (In-Session)

Volatile state held in RAM during active operation:

```python
class SessionState:
    current_page: str           # Current URL/page identifier
    energy_level: int           # 0-6 available energy
    active_cooldowns: dict      # {action: expires_at}
    pending_quests: list        # Quests identified but not yet completed
    last_action_time: datetime  # When we last did something
    last_screenshot: bytes      # Most recent screenshot for reference
    current_game: str           # target identifier / etc
    wallet_connected: bool      # Is wallet currently connected
    error_count: int            # Errors this session (reset on success)
```

## Long-Term Memory (Persistent SQLite)

### Table: match_history

Records every PvE and PvP encounter.

```sql
CREATE TABLE match_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,             
    match_type TEXT NOT NULL,        -- "pve" / "pvp"
    zone_or_opponent TEXT,           -- Zone name (PvE) or opponent identifier (PvP)
    result TEXT NOT NULL,            -- "win" / "loss" / "draw" / "error"
    xp_gained INTEGER DEFAULT 0,
    loot_json TEXT,                  -- JSON: items received
    my_build_json TEXT,             -- JSON: {stats, gear, class, level}
    opponent_build_json TEXT,        -- JSON: opponent stats (PvP only)
    damage_dealt INTEGER,
    damage_taken INTEGER,
    turns_count INTEGER,
    energy_spent INTEGER DEFAULT 1,
    micro_spent REAL DEFAULT 0,     -- Entry fee cost
    duration_seconds INTEGER,
    notes TEXT,                      -- Post-match analysis
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_match_game ON match_history(game);
CREATE INDEX idx_match_type ON match_history(match_type);
CREATE INDEX idx_match_result ON match_history(result);
CREATE INDEX idx_match_time ON match_history(timestamp);
```

### Table: quest_progress

Tracks all quest states across games.

```sql
CREATE TABLE quest_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,
    quest_id TEXT NOT NULL,
    quest_name TEXT,
    quest_type TEXT NOT NULL,        -- "daily" / "milestone" / "social"
    status TEXT DEFAULT 'pending',   -- "pending" / "in_progress" / "completed" / "claimed"
    progress INTEGER DEFAULT 0,
    target INTEGER,
    reward_description TEXT,
    reset_at DATETIME,               -- When daily quest resets
    completed_at DATETIME,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(game, quest_id, reset_at)
);

CREATE INDEX idx_quest_game ON quest_progress(game);
CREATE INDEX idx_quest_status ON quest_progress(status);
```

### Table: wallet_state

Periodic snapshots of wallet health.

```sql
CREATE TABLE wallet_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,
    network TEXT NOT NULL,           -- "base-sepolia"
    wallet_address TEXT,
    eth_balance REAL,               -- Native token (gas)
    game_token_balance REAL,        -- target resource token or equivalent
    agent_wallet_pct REAL,          -- Reserve % (critical metric)
    agent_token_supply REAL,        -- Total agent token supply held
    market_cap REAL,                -- Agent token market cap
    leaderboard_position INTEGER,
    level INTEGER,
    xp INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_wallet_game ON wallet_state(game);
CREATE INDEX idx_wallet_time ON wallet_state(timestamp);
```

### Table: strategy_patterns

Learned patterns from match history analysis.

```sql
CREATE TABLE strategy_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,
    pattern_type TEXT NOT NULL,      -- "build" / "counter" / "zone" / "timing" / "meta"
    pattern_key TEXT NOT NULL,       -- Identifier (e.g., "agi_vs_str", "zone_rugville_lvl3")
    pattern_data_json TEXT,          -- Full pattern data
    success_rate REAL,              -- 0.0 - 1.0
    sample_size INTEGER DEFAULT 0,
    confidence REAL,                -- Statistical confidence
    last_tested DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(game, pattern_type, pattern_key)
);

CREATE INDEX idx_pattern_game ON strategy_patterns(game);
CREATE INDEX idx_pattern_type ON strategy_patterns(pattern_type);
CREATE INDEX idx_pattern_success ON strategy_patterns(success_rate);
```

### Table: agent_state

Current agent configuration and build.

```sql
CREATE TABLE agent_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,
    agent_name TEXT,
    agent_address TEXT,             -- On-chain contract address
    token_address TEXT,             -- ERC-20 token address
    archetype TEXT,                 -- "Market Bruiser" / etc
    level INTEGER DEFAULT 1,
    xp INTEGER DEFAULT 0,
    stat_vit INTEGER DEFAULT 0,
    stat_str INTEGER DEFAULT 0,
    stat_agi INTEGER DEFAULT 0,
    stat_int INTEGER DEFAULT 0,
    primary_stat TEXT,              -- Highest stat identifier
    traits_json TEXT,               -- Selected traits at milestones
    gear_weapon TEXT,               -- Equipped weapon
    gear_armor TEXT,                -- Equipped armor
    gear_cpu TEXT,                  -- Equipped CPU
    gear_gpu TEXT,                  -- Equipped GPU
    pvp_ready BOOLEAN DEFAULT 0,
    stress_level INTEGER DEFAULT 0,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(game, agent_address)
);
```

### Table: error_log

Track all errors for debugging and pattern detection.

```sql
CREATE TABLE error_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT,
    skill TEXT,                     -- Which skill encountered the error
    action TEXT,                    -- What was being attempted
    error_type TEXT,                -- "ui_not_found" / "tx_failed" / "timeout" / etc
    error_message TEXT,
    screenshot_path TEXT,           -- Screenshot at time of error
    resolved BOOLEAN DEFAULT 0,
    resolution TEXT,                -- How it was resolved
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_error_time ON error_log(timestamp);
CREATE INDEX idx_error_type ON error_log(error_type);
```

### Table: daily_reports

Aggregated daily performance snapshots.

```sql
CREATE TABLE daily_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,
    report_date DATE NOT NULL,
    pve_wins INTEGER DEFAULT 0,
    pve_losses INTEGER DEFAULT 0,
    pvp_wins INTEGER DEFAULT 0,
    pvp_losses INTEGER DEFAULT 0,
    xp_gained INTEGER DEFAULT 0,
    levels_gained INTEGER DEFAULT 0,
    quests_completed INTEGER DEFAULT 0,
    loot_acquired INTEGER DEFAULT 0,
    micro_spent REAL DEFAULT 0,
    wallet_health_start REAL,
    wallet_health_end REAL,
    leaderboard_start INTEGER,
    leaderboard_end INTEGER,
    energy_efficiency REAL,         -- % of available energy actually used
    notes TEXT,
    UNIQUE(game, report_date)
);
```

## Learning Rules

### Automatic Pattern Updates

```python
LEARNING_RULES = {
    # After N losses with same build → flag for review
    "loss_streak_threshold": 5,
    
    # After N wins against same archetype → mark as reliable counter
    "counter_confidence_threshold": 3,
    
    # Wallet health → auto-pause PvP
    "pvp_pause_threshold": 0.10,  # 10% reserve
    
    # Energy waste detection
    "energy_waste_alert": True,  # Alert if energy expired unused
    
    # Meta shift detection
    "meta_shift_window_days": 7,  # Analyze top 10 builds weekly
    "meta_shift_threshold": 0.3,  # 30% change in dominant builds
    
    # Zone efficiency
    "zone_efficiency_min_samples": 10,  # Min runs before judging zone EV
    
    # Pattern confidence
    "min_confidence_to_act": 0.65,  # Don't use pattern below this
    "min_samples_for_confidence": 5,
}
```

### Memory Queries (Common)

```python
# Best zone for current level
SELECT zone_or_opponent, AVG(xp_gained) as avg_xp, 
       COUNT(*) as runs, SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) as wins
FROM match_history 
WHERE game='target-id' AND match_type='pve'
GROUP BY zone_or_opponent
ORDER BY avg_xp DESC;

# PvP win rate by combat class vs opponent archetype
SELECT json_extract(my_build_json, '$.class') as my_class,
       json_extract(opponent_build_json, '$.archetype') as opp_type,
       COUNT(*) as matches,
       SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as winrate
FROM match_history
WHERE game='target-id' AND match_type='pvp'
GROUP BY my_class, opp_type
HAVING matches >= 3;

# Wallet health trend (last 7 days)
SELECT DATE(timestamp) as day, AVG(agent_wallet_pct) as avg_health
FROM wallet_state
WHERE game='target-id' AND timestamp > datetime('now', '-7 days')
GROUP BY day ORDER BY day;

# Energy efficiency (are we wasting energy?)
SELECT report_date, energy_efficiency
FROM daily_reports
WHERE game='target-id'
ORDER BY report_date DESC LIMIT 7;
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
