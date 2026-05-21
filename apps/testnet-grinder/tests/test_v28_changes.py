"""Tests for v2.8 behaviour changes — orchestrator helpers + memory boundary."""

import asyncio
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.memory.sqlite import MemoryBackend, _utc_day_bounds
from src.utils.time import utc_now


class TestUtcDayBounds(unittest.TestCase):
    def test_bounds_are_half_open_and_24h_apart(self):
        start, end = _utc_day_bounds(utc_now())
        self.assertTrue(start < end)
        # half-open: end is exactly 24h after start
        import datetime as _dt
        start_dt = _dt.datetime.fromisoformat(start)
        end_dt = _dt.datetime.fromisoformat(end)
        self.assertEqual(end_dt - start_dt, _dt.timedelta(days=1))

    def test_bounds_include_now(self):
        now = utc_now()
        start, end = _utc_day_bounds(now)
        self.assertLessEqual(start, now.isoformat())
        self.assertLess(now.isoformat(), end)


class TestMemoryDayBoundary(unittest.TestCase):
    def setUp(self):
        self.db_path = "/tmp/test_phantom_v28_boundary.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.memory = MemoryBackend(self.db_path)
        asyncio.run(self.memory.connect())

    def tearDown(self):
        asyncio.run(self.memory.close())
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_yesterday_match_excluded_from_today(self):
        async def _t():
            # Insert a match with yesterday's timestamp.
            from datetime import timedelta
            yesterday = (utc_now() - timedelta(days=1)).isoformat()
            await self.memory._db.execute(
                """INSERT INTO match_history
                   (timestamp, match_type, zone, opponent, my_class, opponent_class, result, xp_gained, loot, drain_amount, notes)
                   VALUES (?, 'pve', 'zone-x', NULL, NULL, NULL, 'win', 10, NULL, NULL, NULL)""",
                (yesterday,),
            )
            await self.memory._db.commit()
            # Insert a match for "today".
            await self.memory.record_match(match_type="pve", result="win", zone="zone-y", xp_gained=15)

            today = await self.memory.get_matches_today("pve")
            zones = {m["zone"] for m in today}
            self.assertEqual(zones, {"zone-y"})

        asyncio.run(_t())

    def test_tomorrow_timestamp_excluded(self):
        async def _t():
            from datetime import timedelta
            tomorrow = (utc_now() + timedelta(days=1)).isoformat()
            await self.memory._db.execute(
                """INSERT INTO match_history
                   (timestamp, match_type, zone, opponent, my_class, opponent_class, result, xp_gained, loot, drain_amount, notes)
                   VALUES (?, 'pve', 'future', NULL, NULL, NULL, 'win', 10, NULL, NULL, NULL)""",
                (tomorrow,),
            )
            await self.memory._db.commit()
            today = await self.memory.get_matches_today("pve")
            zones = {m["zone"] for m in today}
            self.assertNotIn("future", zones)

        asyncio.run(_t())


class TestSchedulerAuditCycle(unittest.TestCase):
    def test_audit_cycle_registers_from_default(self):
        from src.orchestrator.scheduler import PhantomScheduler

        scheduler = PhantomScheduler({"cycles": {"audit": {"cron": "10 1 * * 2"}}})

        async def dummy():
            return None

        scheduler.register_audit_cycle(dummy)
        job = scheduler._scheduler.get_job("audit_cycle")
        self.assertIsNotNone(job)
        # CronTrigger doesn't expose interval; just confirm the job exists with the cron pattern.
        self.assertEqual(job.name, "Self-Audit")

    def test_bad_audit_cron_falls_back_to_default(self):
        from src.orchestrator.scheduler import PhantomScheduler

        scheduler = PhantomScheduler({"cycles": {"audit": {"cron": "totally bogus"}}})

        async def dummy():
            return None

        scheduler.register_audit_cycle(dummy)
        job = scheduler._scheduler.get_job("audit_cycle")
        self.assertIsNotNone(job)


class TestModelRouterChainFiltering(unittest.TestCase):
    def test_unknown_fallback_keys_are_dropped(self):
        from src.llm.model_router import ModelRouter
        from src.utils.types import AgentName

        router = ModelRouter.__new__(ModelRouter)
        router._models_config = {"haiku": {"id": "anthropic/claude-haiku-4-5", "limits": {}}}
        router._agents_config = {
            "grinder": {"model": "haiku", "fallback": ["ghost-model", "another-ghost"]},
        }
        chain = router._get_model_chain(AgentName.GRINDER)
        self.assertEqual(chain, ["haiku"])


if __name__ == "__main__":
    unittest.main()
