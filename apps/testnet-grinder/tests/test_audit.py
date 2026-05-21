"""Unit tests for SelfAudit (x1-style audit)."""

import asyncio
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.strategy.audit import SelfAudit
from src.utils.time import utc_now


class _FakeMemory:
    def __init__(
        self,
        matches=None,
        errors=None,
        wallet=None,
        losses=0,
    ):
        self._matches = matches or []
        self._errors = errors or []
        self._wallet = wallet
        self._losses = losses

    async def get_recent_matches(self, limit=50):
        return self._matches

    async def get_recent_errors(self, hours=24):
        return self._errors

    async def get_latest_wallet_state(self):
        return self._wallet

    async def get_consecutive_losses(self):
        return self._losses


def _ts(hours_ago: float) -> str:
    return (utc_now() - timedelta(hours=hours_ago)).isoformat()


class TestSelfAudit(unittest.TestCase):
    def test_no_activity_is_critical(self):
        audit = SelfAudit(_FakeMemory())
        report = asyncio.run(audit.run(hours=24))
        titles = [f.title for f in report.findings]
        self.assertIn("No matches in audit window", titles)
        self.assertLess(report.score, 1.0)

    def test_healthy_state_clean(self):
        matches = [
            {"timestamp": _ts(1), "match_type": "pve", "result": "win"},
            {"timestamp": _ts(5), "match_type": "pve", "result": "win"},
            {"timestamp": _ts(9), "match_type": "pvp", "result": "win"},
            {"timestamp": _ts(13), "match_type": "pve", "result": "win"},
            {"timestamp": _ts(17), "match_type": "pve", "result": "win"},
            {"timestamp": _ts(21), "match_type": "pvp", "result": "win"},
        ]
        audit = SelfAudit(_FakeMemory(
            matches=matches,
            wallet={"eth_balance": 0.05, "reserve_pct": 0.2},
        ))
        report = asyncio.run(audit.run(hours=24))
        self.assertEqual(report.findings, [])
        self.assertEqual(report.score, 1.0)

    def test_high_error_rate_flags(self):
        matches = [
            {"timestamp": _ts(i), "match_type": "pve", "result": "win"}
            for i in range(0, 24, 2)
        ]
        # 30 errors > threshold max(10, 24) = 24
        errors = [{"error_type": "rpc"} for _ in range(30)]
        audit = SelfAudit(_FakeMemory(matches=matches, errors=errors))
        report = asyncio.run(audit.run(hours=24))
        titles = {f.title for f in report.findings}
        self.assertIn("High error rate", titles)

    def test_loss_streak_warning(self):
        matches = [
            {"timestamp": _ts(i), "match_type": "pvp", "result": "loss"}
            for i in range(0, 12, 2)
        ]
        audit = SelfAudit(_FakeMemory(matches=matches, losses=4))
        report = asyncio.run(audit.run(hours=24))
        titles = {f.title for f in report.findings}
        self.assertIn("PvP loss streak", titles)

    def test_low_gas_critical(self):
        matches = [
            {"timestamp": _ts(i), "match_type": "pve", "result": "win"}
            for i in range(0, 24, 2)
        ]
        audit = SelfAudit(_FakeMemory(
            matches=matches,
            wallet={"eth_balance": 0.001, "reserve_pct": 0.5},
        ))
        report = asyncio.run(audit.run(hours=24))
        titles = {f.title for f in report.findings}
        self.assertIn("Gas critical", titles)


if __name__ == "__main__":
    unittest.main()
