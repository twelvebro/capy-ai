"""Smoke tests for v2.8 orchestrator Telegram command surface."""

import asyncio
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class _StubRouter:
    async def close(self):
        pass

    def get_budget_summary(self):
        return {"haiku": "0/20000 (0.0%)"}


class _StubMemory:
    async def get_recent_matches(self, limit=50):
        return []

    async def get_recent_errors(self, hours=24):
        return []

    async def get_latest_wallet_state(self):
        return {"eth_balance": 0.05, "reserve_pct": 0.2}

    async def get_consecutive_losses(self):
        return 0


class _StubWatcher:
    def __init__(self):
        self.notifier = None
        self.memory = _StubMemory()


class _StubAgent:
    def __init__(self):
        self.calls = 0

    async def run_cycle(self):
        self.calls += 1

        class _R:
            actions_taken = 1
            notes = "stub"

        return _R()


class TestOrchestratorSurface(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from src.orchestrator.core import PhantomOrchestrator
        from src.utils.types import AgentName

        self.orch = PhantomOrchestrator(router=_StubRouter())  # type: ignore[arg-type]
        self.orch._agents[AgentName.WATCHER] = _StubWatcher()  # type: ignore[index, assignment]

    async def test_trigger_pve_without_grinder_returns_friendly_note(self):
        result = await self.orch.trigger_pve()
        self.assertIn("not registered", result.lower())

    async def test_trigger_pvp_without_fighter_returns_friendly_note(self):
        result = await self.orch.trigger_pvp()
        self.assertIn("not registered", result.lower())

    async def test_trigger_audit_runs_selfaudit(self):
        result = await self.orch.trigger_audit()
        self.assertTrue(
            result.startswith("🧪") or "audit" in result.lower(),
            f"unexpected audit reply: {result}",
        )

    async def test_trigger_debug_payload_returns_string(self):
        result = await self.orch.trigger_debug_payload()
        self.assertIsInstance(result, str)
        self.assertIn("PHANTOM Debug Payload", result)


class TestTelegramHelp(unittest.TestCase):
    def test_help_lists_new_commands(self):
        from src.orchestrator.telegram_interface import TelegramInterface

        text = TelegramInterface.HELP_TEXT
        for cmd in ("/audit", "/debug", "/jobs", "/social"):
            self.assertIn(cmd, text, f"missing {cmd}")


if __name__ == "__main__":
    unittest.main()
