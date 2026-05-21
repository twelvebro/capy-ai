"""Integration tests for Hermes Framework components."""

import asyncio
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.types import AgentName, CycleReport, HealthReport, HealthStatus, WalletSnapshot
from src.utils.config import load_config, load_agents_config, load_schedule_config
from src.llm.model_router import ModelRouter, BudgetTracker
from src.orchestrator.scheduler import PhantomScheduler
from src.utils.time import utc_now


class TestTypes(unittest.TestCase):
    """Test Pydantic data models."""

    def test_agent_names(self):
        names = [a.value for a in AgentName]
        self.assertIn("grinder", names)
        self.assertIn("fighter", names)
        self.assertIn("watcher", names)
        self.assertIn("orchestrator", names)

    def test_cycle_report(self):
        report = CycleReport(
            agent=AgentName.GRINDER,
            started_at=utc_now(),
            finished_at=utc_now(),
            actions_taken=3,
            notes="PvE done",
        )
        self.assertEqual(report.agent, AgentName.GRINDER)
        self.assertEqual(report.actions_taken, 3)

    def test_health_report(self):
        report = HealthReport(status=HealthStatus.WARNING)
        self.assertEqual(report.status, HealthStatus.WARNING)
        self.assertEqual(report.wallet.eth_balance, 0.0)

    def test_wallet_snapshot(self):
        snap = WalletSnapshot(eth_balance=0.5, reserve_pct=0.12)
        self.assertTrue(snap.gas_sufficient)
        self.assertTrue(snap.reserve_healthy)


class TestConfig(unittest.TestCase):
    """Test Hermes config loaders."""

    def test_load_agents_config(self):
        cfg = load_agents_config()
        self.assertIn("models", cfg)
        self.assertIn("agents", cfg)
        self.assertIn("grinder", cfg["agents"])

    def test_load_schedule_config(self):
        cfg = load_schedule_config()
        self.assertIn("cycles", cfg)
        self.assertIn("pve", cfg["cycles"])
        self.assertIn("pvp", cfg["cycles"])

    def test_agent_model_assignment(self):
        cfg = load_agents_config()
        fighter = cfg["agents"]["fighter"]
        self.assertEqual(fighter["model"], "sonnet")
        self.assertIn("haiku", fighter["fallback"])


class TestBudgetTracker(unittest.TestCase):
    """Test LLM budget tracking."""

    def test_record_and_check(self):
        models = {"haiku": {"id": "test", "limits": {"per_month": 100}}}
        tracker = BudgetTracker(models)
        self.assertTrue(tracker.is_available("haiku"))
        for _ in range(5):
            tracker.record_call("haiku")
        usage = tracker.get_usage("haiku")
        self.assertEqual(usage["used"], 5)

    def test_budget_exhaustion(self):
        models = {"tiny": {"id": "test", "limits": {"per_month": 10}}}
        tracker = BudgetTracker(models)
        for _ in range(10):
            tracker.record_call("tiny")
        self.assertFalse(tracker.is_available("tiny"))


class TestScheduler(unittest.TestCase):
    """Test scheduler registration."""

    def test_scheduler_creation(self):
        scheduler = PhantomScheduler()
        self.assertFalse(scheduler.is_paused)
        self.assertIsInstance(scheduler.get_jobs_summary(), list)

    def test_job_registration(self):
        scheduler = PhantomScheduler()

        async def dummy():
            pass

        scheduler.register_health_cycle(dummy)
        scheduler.register_pve_cycle(dummy)
        scheduler.register_pvp_cycle(dummy)
        jobs = scheduler.get_jobs_summary()
        self.assertGreaterEqual(len(jobs), 3)


class TestBaseAgent(unittest.TestCase):
    """Test BaseAgent abstract class."""

    def test_cannot_instantiate(self):
        from src.agents.base import BaseAgent
        with self.assertRaises(TypeError):
            BaseAgent(router=None)

    def test_agent_has_name(self):
        from src.agents.grinder import GrinderAgent
        self.assertEqual(GrinderAgent.agent_name, AgentName.GRINDER)

    def test_agent_has_name_fighter(self):
        from src.agents.fighter import FighterAgent
        self.assertEqual(FighterAgent.agent_name, AgentName.FIGHTER)


if __name__ == "__main__":
    unittest.main()
