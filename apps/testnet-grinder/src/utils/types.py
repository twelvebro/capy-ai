"""Shared type definitions for PHANTOM Hermes Agent system."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from src.utils.time import utc_now


# --- Enums ---

class AgentName(str, enum.Enum):
    ORCHESTRATOR = "orchestrator"
    GRINDER = "grinder"        # PvE runner
    FIGHTER = "fighter"        # PvP runner
    QUESTER = "quester"        # Quest completion
    WATCHER = "watcher"        # Health + leaderboard
    SOCIALIZER = "socializer"  # Twitter quests


class MatchResult(str, enum.Enum):
    WIN = "win"
    LOSS = "loss"
    DRAW = "draw"
    ERROR = "error"


class MatchType(str, enum.Enum):
    PVE = "pve"
    PVP = "pvp"


class QuestType(str, enum.Enum):
    DAILY = "daily"
    MILESTONE = "milestone"
    SOCIAL = "social"


class HealthStatus(str, enum.Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"


# --- Data Models ---

class CycleReport(BaseModel):
    """Summary of an agent's cycle run."""
    agent: AgentName
    started_at: datetime
    finished_at: datetime
    actions_taken: int = 0
    errors: list[str] = Field(default_factory=list)
    llm_calls: int = 0
    notes: str = ""


class MatchRecord(BaseModel):
    """Single match record."""
    match_type: MatchType
    result: MatchResult
    zone: str | None = None
    opponent: str | None = None
    my_class: str | None = None
    opponent_class: str | None = None
    xp_gained: int = 0
    drain_amount: float = 0.0
    loot: str | None = None


class WalletSnapshot(BaseModel):
    """Wallet state at a point in time."""
    eth_balance: float = 0.0
    reserve_pct: float = 0.0
    micro_balance: float = 0.0  # legacy storage slot for target resource balance
    gas_sufficient: bool = True
    reserve_healthy: bool = True


class HealthReport(BaseModel):
    """Health check result."""
    status: HealthStatus = HealthStatus.HEALTHY
    wallet: WalletSnapshot = Field(default_factory=WalletSnapshot)
    rpc_connected: bool = True
    recent_errors: int = 0
    consecutive_losses: int = 0
    alerts: list[str] = Field(default_factory=list)


# --- Inter-Agent Messages ---

class AgentMessage(BaseModel):
    """Compact message passed between agents."""
    from_agent: AgentName
    to_agent: AgentName
    msg_type: str  # task, result, error, status
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=utc_now)

    def to_compact(self) -> str:
        """RTK-compressed string representation."""
        return f"{self.from_agent.value}→{self.to_agent.value}|{self.msg_type}|{len(self.payload)}keys"
