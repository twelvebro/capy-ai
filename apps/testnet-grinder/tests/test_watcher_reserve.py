"""Tests for WatcherAgent skip-reserve-when-supply-is-zero behaviour (v2.8)."""

import asyncio
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.watcher import WatcherAgent
from src.memory.sqlite import MemoryBackend
from src.utils.types import HealthStatus


class _Rpc:
    """In-memory stub for the RpcClient surface WatcherAgent uses."""

    def __init__(self, *, eth: float = 0.05, balance: float = 0.0, supply: float = 0.0):
        self.eth = eth
        self.balance = balance
        self.supply = supply
        self.connected = True

    async def is_connected(self) -> bool:
        return self.connected

    async def get_eth_balance(self, address: str) -> float:
        return self.eth

    async def get_token_balance(self, token: str, holder: str) -> float:
        return self.balance

    async def get_total_supply(self, token: str) -> float:
        return self.supply

    async def get_wallet_reserve_pct(self, token: str, holder: str) -> float:  # pragma: no cover
        if self.supply == 0:
            return 0.0
        return self.balance / self.supply


class _Notifier:
    def __init__(self):
        self.alerts: list[str] = []

    async def alert(self, msg: str):
        self.alerts.append(msg)

    async def send(self, msg: str):  # pragma: no cover
        self.alerts.append(msg)


class TestWatcherReserveSkip(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db_path = "/tmp/test_phantom_v28_watcher.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.memory = MemoryBackend(self.db_path)
        await self.memory.connect()

        os.environ["WALLET_ADDRESS"] = "0x000000000000000000000000000000000000dEaD"

        # Build a minimal target config that enables PvE so the resource block is exercised.
        self.target_cfg = {
            "id": "test-target",
            "enabled": True,
            "chain_family": "evm",
            "capabilities": {"health": True},
            "resource": {
                "symbol": "TST",
                "token_address": "0x0000000000000000000000000000000000000001",
                "balance_keys": ["resource_balance"],
            },
        }

        # Monkey-patch get_active_target_config so the watcher reads our test target
        # without touching the YAML on disk.
        from src.agents import watcher as watcher_module
        self._orig_get_active = watcher_module.get_active_target_config
        watcher_module.get_active_target_config = lambda *_args, **_kw: self.target_cfg

    async def asyncTearDown(self):
        await self.memory.close()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        from src.agents import watcher as watcher_module
        watcher_module.get_active_target_config = self._orig_get_active

    async def _build_agent(self, rpc):
        notifier = _Notifier()
        agent = WatcherAgent.__new__(WatcherAgent)
        agent._router = None  # type: ignore[attr-defined]
        agent._log = __import__("logging").getLogger("phantom.test.watcher")
        agent._cycle_start = None
        agent._llm_calls = 0
        agent._actions = 0
        agent._errors = []
        agent.browser = None
        agent.memory = self.memory
        agent.rpc = rpc
        agent.notifier = notifier
        agent.strategy = None
        agent.wallet_manager = None
        agent.faucet = None
        return agent, notifier

    async def test_supply_zero_skips_reserve_alert(self):
        agent, notifier = await self._build_agent(
            _Rpc(eth=0.05, balance=0.0, supply=0.0)
        )
        await agent.run_cycle()
        # No "🚨 Reserve" alert when supply is zero.
        alerts = " ".join(notifier.alerts)
        self.assertNotIn("Reserve", alerts)

    async def test_supply_nonzero_with_low_reserve_alerts(self):
        agent, notifier = await self._build_agent(
            _Rpc(eth=0.05, balance=1.0, supply=100.0)  # 1% reserve → game-disable territory
        )
        await agent.run_cycle()
        alerts = " ".join(notifier.alerts)
        self.assertIn("Reserve", alerts)

    async def test_low_gas_still_alerts(self):
        agent, notifier = await self._build_agent(
            _Rpc(eth=0.0001, balance=0.0, supply=0.0)
        )
        await agent.run_cycle()
        alerts = " ".join(notifier.alerts)
        self.assertIn("Gas critical", alerts)


if __name__ == "__main__":
    unittest.main()
