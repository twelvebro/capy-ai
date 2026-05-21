"""Unit tests for MemoryBackend (SQLite async memory backend)."""

import asyncio
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.memory.sqlite import MemoryBackend


class TestMemoryBackend(unittest.TestCase):
    """Test SQLite memory operations."""

    def setUp(self):
        self.db_path = "/tmp/test_phantom_v21.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.memory = MemoryBackend(self.db_path)
        asyncio.run(self.memory.connect())

    def tearDown(self):
        asyncio.run(self.memory.close())
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_record_and_retrieve_match(self):
        async def _t():
            mid = await self.memory.record_match(
                match_type="pve", result="win", zone="airdrop", xp_gained=30
            )
            self.assertIsNotNone(mid)
            recent = await self.memory.get_recent_matches(limit=1)
            self.assertEqual(len(recent), 1)
            self.assertEqual(recent[0]["match_type"], "pve")
            self.assertEqual(recent[0]["result"], "win")
            self.assertEqual(recent[0]["zone"], "airdrop")

        asyncio.run(_t())

    def test_consecutive_losses(self):
        async def _t():
            await self.memory.record_match(match_type="pvp", result="loss")
            await self.memory.record_match(match_type="pvp", result="loss")
            await self.memory.record_match(match_type="pvp", result="loss")
            self.assertEqual(await self.memory.get_consecutive_losses(), 3)

        asyncio.run(_t())

    def test_consecutive_losses_reset_on_win(self):
        async def _t():
            await self.memory.record_match(match_type="pvp", result="loss")
            await self.memory.record_match(match_type="pvp", result="loss")
            await self.memory.record_match(match_type="pvp", result="win")
            await self.memory.record_match(match_type="pvp", result="loss")
            self.assertEqual(await self.memory.get_consecutive_losses(), 1)

        asyncio.run(_t())

    def test_wallet_state(self):
        async def _t():
            await self.memory.save_wallet_state(
                eth_balance=0.05, reserve_pct=0.20, micro_balance=5000,
            )
            state = await self.memory.get_latest_wallet_state()
            self.assertIsNotNone(state)
            self.assertAlmostEqual(state["eth_balance"], 0.05)
            self.assertAlmostEqual(state["reserve_pct"], 0.20)

        asyncio.run(_t())

    def test_quest_recording(self):
        async def _t():
            await self.memory.record_quest("daily", "DAILY TRAINING", "claimed")
            await self.memory.record_quest("daily", "DAILY BATTLE", "claimed")
            quests = await self.memory.get_quests_today()
            self.assertEqual(len(quests), 2)

        asyncio.run(_t())

    def test_error_logging(self):
        async def _t():
            await self.memory.log_error("test", "Something broke")
            await self.memory.log_error("test", "Another thing broke")
            errors = await self.memory.get_recent_errors(hours=1)
            self.assertEqual(len(errors), 2)

        asyncio.run(_t())

    def test_daily_report(self):
        async def _t():
            await self.memory.save_daily_report(
                pve_wins=5, pve_losses=1, pvp_wins=2, pvp_losses=1,
                xp_gained=250, quests_completed=5,
                energy_used=6, energy_efficiency=1.0,
            )
            reports = await self.memory.get_daily_reports(days=1)
            self.assertEqual(len(reports), 1)
            self.assertEqual(reports[0]["pve_wins"], 5)
            self.assertEqual(reports[0]["xp_gained"], 250)

        asyncio.run(_t())


if __name__ == "__main__":
    unittest.main()
