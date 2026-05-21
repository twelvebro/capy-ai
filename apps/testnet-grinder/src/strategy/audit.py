"""x1-style self-audit protocol (SUPERAGENT integration).

Periodic structured audit of PHANTOM's own performance. Different from
MetaAnalyzer in `strategy/meta.py`: that focuses on game performance.
This focuses on the AGENT — is it doing its job correctly, are there
operational anomalies, is anything degrading.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any

from src.utils.time import utc_now


@dataclass
class AuditFinding:
    severity: str   # "info" | "warn" | "crit"
    layer: str      # "output" | "execution" | "memory" | "config"
    title: str
    detail: str
    suggestion: str = ""


@dataclass
class AuditReport:
    started_at: str
    period_hours: int
    findings: list[AuditFinding]
    score: float            # 0–1, higher = healthier

    def to_dict(self) -> dict[str, Any]:
        return {
            "started_at": self.started_at,
            "period_hours": self.period_hours,
            "score": self.score,
            "findings": [asdict(f) for f in self.findings],
        }


class SelfAudit:
    """Run an x1-style audit over recent memory snapshots."""

    def __init__(self, memory):
        self.memory = memory

    async def run(self, hours: int = 24) -> AuditReport:
        findings: list[AuditFinding] = []

        # --- Layer 1: Output quality (recent matches actually happening) ---
        recent_matches = await self.memory.get_recent_matches(limit=50)
        cutoff = utc_now() - timedelta(hours=hours)
        in_window = [
            m for m in recent_matches
            if _parse_ts(m.get("timestamp")) and _parse_ts(m["timestamp"]) >= cutoff
        ]
        if not in_window:
            findings.append(AuditFinding(
                severity="crit", layer="output",
                title="No matches in audit window",
                detail=f"No PvE/PvP matches recorded in last {hours}h.",
                suggestion="Check scheduler, browser, and wallet are all live.",
            ))
        elif len(in_window) < max(1, hours // 4):
            findings.append(AuditFinding(
                severity="warn", layer="output",
                title="Sub-baseline match count",
                detail=f"Only {len(in_window)} matches in {hours}h "
                       f"(baseline ≈ {hours // 4}).",
                suggestion="Inspect skipped cycles in logs.",
            ))

        # --- Layer 2: Execution stability (error rate) ---
        recent_errors = await self.memory.get_recent_errors(hours=hours)
        if len(recent_errors) > max(10, hours):
            findings.append(AuditFinding(
                severity="crit", layer="execution",
                title="High error rate",
                detail=f"{len(recent_errors)} errors in {hours}h "
                       f"(threshold: {max(10, hours)}).",
                suggestion="Run x3 debug payload, inspect last screenshots.",
            ))
        elif len(recent_errors) > max(5, hours // 2):
            findings.append(AuditFinding(
                severity="warn", layer="execution",
                title="Elevated error rate",
                detail=f"{len(recent_errors)} errors in {hours}h.",
            ))

        # --- Layer 3: Wallet posture ---
        wallet = await self.memory.get_latest_wallet_state() or {}
        eth = wallet.get("eth_balance") or 0.0
        reserve = wallet.get("reserve_pct") or 0.0
        if eth < 0.005:
            findings.append(AuditFinding(
                severity="crit", layer="config",
                title="Gas critical",
                detail=f"ETH balance {eth:.4f}",
                suggestion="Auto-claim faucet or top up manually.",
            ))
        if reserve and reserve < 0.08:
            findings.append(AuditFinding(
                severity="warn", layer="config",
                title="Reserve below safety threshold",
                detail=f"Reserve {reserve:.1%}",
                suggestion="Pause PvP, grind PvE to rebuild.",
            ))

        # --- Layer 4: Loss streaks ---
        try:
            losses = await self.memory.get_consecutive_losses()
        except Exception:
            losses = 0
        if losses >= 3:
            findings.append(AuditFinding(
                severity="warn", layer="execution",
                title="PvP loss streak",
                detail=f"{losses} consecutive PvP losses.",
                suggestion="Review counter-pick correctness; pause PvP.",
            ))

        score = _score_findings(findings)
        return AuditReport(
            started_at=utc_now().isoformat(),
            period_hours=hours,
            findings=findings,
            score=score,
        )


def _parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def _score_findings(findings: list[AuditFinding]) -> float:
    """Health score in [0, 1]. Crit -0.3, warn -0.1, info -0.02."""
    if not findings:
        return 1.0
    score = 1.0
    for f in findings:
        score -= {"crit": 0.3, "warn": 0.1, "info": 0.02}.get(f.severity, 0.05)
    return max(0.0, round(score, 2))
