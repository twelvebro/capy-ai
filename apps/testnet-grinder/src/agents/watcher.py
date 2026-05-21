"""WatcherAgent — Health monitoring, wallet checks, leaderboard tracking."""

from __future__ import annotations

from typing import Any

from src.agents.base import BaseAgent
from src.utils.config import load_config
from src.utils.targets import get_active_target_config
from src.utils.types import AgentName, HealthReport, HealthStatus, WalletSnapshot


class WatcherAgent(BaseAgent):
    """Continuously monitors wallet health, gas, reserve, errors."""

    agent_name = AgentName.WATCHER

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Run health check cycle."""
        import os

        cfg = load_config()
        target = get_active_target_config(cfg)
        thresholds = cfg.get("thresholds", {})
        report = HealthReport()

        # RPC check
        report.rpc_connected = await self.rpc.is_connected()
        if not report.rpc_connected:
            report.status = HealthStatus.CRITICAL
            report.alerts.append("RPC connection failed")
            await self._alert("🔴 RPC connection lost")
            self._actions += 1
            return {"notes": "RPC down"}

        # Wallet address — env wins (matches .env semantics), then YAML.
        wallet_addr = (
            os.environ.get("WALLET_ADDRESS", "")
            or cfg.get("wallet", {}).get("address", "")
            or ""
        )

        if wallet_addr:
            eth = await self.rpc.get_eth_balance(wallet_addr)
            report.wallet.eth_balance = eth

            gas_critical = thresholds.get("gas_critical_eth", 0.005)
            if eth < gas_critical:
                report.wallet.gas_sufficient = False
                report.status = HealthStatus.CRITICAL
                report.alerts.append(f"Gas critical: {eth:.4f} ETH")
                await self._alert(f"⛽ Gas critical: {eth:.4f} ETH")

                # Auto-claim faucet
                if self.faucet:
                    claimed = await self.faucet.claim_best_available()
                    if claimed:
                        report.alerts.append(f"Faucet claimed: {claimed}")

        # Token reserve
        resource_cfg = target.get("resource", {})
        token_addr = resource_cfg.get("token_address")
        if token_addr and wallet_addr:
            try:
                token_balance = await self.rpc.get_token_balance(token_addr, wallet_addr)
                total_supply = await self.rpc.get_total_supply(token_addr)
            except Exception as exc:  # noqa: BLE001 — RPC failure should not crash the cycle
                self.log.warning("Token reserve check skipped (%s)", exc)
                token_balance = 0.0
                total_supply = 0.0

            report.wallet.micro_balance = token_balance

            if total_supply > 0 and token_balance > 0:
                reserve = token_balance / total_supply
                report.wallet.reserve_pct = reserve

                critical = thresholds.get("reserve_critical", 0.08)
                if reserve < 0.03:
                    report.status = HealthStatus.CRITICAL
                    report.wallet.reserve_healthy = False
                    report.alerts.append(f"Reserve {reserve:.1%} — PvP disabled by game")
                    await self._alert(f"🚨 Reserve {reserve:.1%}")
                elif reserve < critical:
                    if report.status == HealthStatus.HEALTHY:
                        report.status = HealthStatus.WARNING
                    report.wallet.reserve_healthy = False
                    report.alerts.append(f"Reserve low: {reserve:.1%}")
            else:
                # Supply or holder balance is zero — reserve % is undefined.
                # Skip the threshold alert until the wallet actually holds the resource.
                report.wallet.reserve_pct = 0.0
                self.log.info(
                    "Reserve check skipped (balance=%s, supply=%s)",
                    token_balance, total_supply,
                )

        # Error rate
        recent_errors = await self.memory.get_recent_errors(hours=1)
        report.recent_errors = len(recent_errors)
        if report.recent_errors > 5:
            if report.status == HealthStatus.HEALTHY:
                report.status = HealthStatus.WARNING
            report.alerts.append(f"High error rate: {report.recent_errors}/hour")

        # Consecutive losses
        report.consecutive_losses = await self.memory.get_consecutive_losses()
        max_losses = thresholds.get("max_consecutive_losses", 3)
        if report.consecutive_losses >= max_losses:
            report.alerts.append(f"Loss streak: {report.consecutive_losses}")
            await self._alert(f"📉 {report.consecutive_losses} consecutive losses")

        # Save wallet snapshot
        await self.memory.save_wallet_state(
            eth_balance=report.wallet.eth_balance,
            micro_balance=report.wallet.micro_balance,
            reserve_pct=report.wallet.reserve_pct,
        )

        self._actions += 1
        return {"notes": f"Health: {report.status.value}, alerts={len(report.alerts)}"}

    async def _alert(self, msg: str):
        if self.notifier:
            await self.notifier.alert(msg)
