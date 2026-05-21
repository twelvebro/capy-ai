"""PhantomOrchestrator — central coordinator for PHANTOM system."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from src.agents.base import BaseAgent
from src.llm.model_router import ModelRouter
from src.orchestrator.scheduler import PhantomScheduler
from src.utils.logger import get_logger
from src.utils.time import utc_now
from src.utils.types import AgentName

log = get_logger("orchestrator")


class PhantomOrchestrator:
    """Main orchestrator — scheduler, agent coordinator, operator gateway."""

    def __init__(self, router: ModelRouter, schedule_config: dict | None = None):
        self._router = router
        self._scheduler = PhantomScheduler(schedule_config=schedule_config)
        self._agents: dict[AgentName, BaseAgent] = {}
        self._running = False
        self._cycle_count = 0
        self._last_cycle_time: datetime | None = None

        # Notifier set after agent registration
        self._notifier = None

    # --- Agent Registration ---

    def register_agent(self, agent: BaseAgent) -> None:
        self._agents[agent.agent_name] = agent
        log.info("Registered agent: %s", agent.agent_name.value)

    def get_agent(self, name: AgentName) -> BaseAgent | None:
        return self._agents.get(name)

    # --- Lifecycle ---

    async def start(self) -> None:
        log.info("Starting PHANTOM Orchestrator...")

        # Get notifier from watcher
        watcher = self.get_agent(AgentName.WATCHER)
        if watcher and watcher.notifier:
            self._notifier = watcher.notifier

        # Register scheduled cycles
        self._scheduler.register_health_cycle(self.run_health_cycle)
        if self.get_agent(AgentName.GRINDER):
            self._scheduler.register_pve_cycle(self.run_pve_cycle)
        if self.get_agent(AgentName.QUESTER):
            self._scheduler.register_quest_cycle(self.run_quest_cycle)
        if self.get_agent(AgentName.FIGHTER):
            self._scheduler.register_pvp_cycle(self.run_pvp_cycle)
        self._scheduler.register_daily_report(self.run_report_cycle)

        if self.get_agent(AgentName.SOCIALIZER):
            self._scheduler.register_social_cycle(self.run_social_cycle)

        self._scheduler.start()
        self._running = True

        if self._notifier:
            await self._notifier.send(
                f"🟢 *PHANTOM Online*\n"
                f"Agents: {len(self._agents)}\n"
                f"Schedule: active"
            )

        log.info("Orchestrator started with %d agents", len(self._agents))

    async def shutdown(self) -> None:
        log.info("Shutting down...")
        self._scheduler.shutdown()

        # Close browser
        for agent in self._agents.values():
            if hasattr(agent, "browser") and agent.browser:
                try:
                    await agent.browser.close()
                except Exception:
                    pass
                break  # All agents share same browser

        if self._notifier:
            await self._notifier.send("🔴 *PHANTOM Offline*")

        await self._router.close()
        self._running = False
        log.info("Shutdown complete")

    # --- Cycle Runners ---

    async def run_health_cycle(self) -> None:
        watcher = self.get_agent(AgentName.WATCHER)
        if watcher:
            report = await watcher.run_cycle()
            self._cycle_count += 1
            self._last_cycle_time = utc_now()

    async def run_pve_cycle(self) -> None:
        grinder = self.get_agent(AgentName.GRINDER)
        if grinder:
            report = await grinder.run_cycle()
            log.info("PvE: %d actions, %s", report.actions_taken, report.notes)
            self._cycle_count += 1
            self._last_cycle_time = utc_now()

    async def run_quest_cycle(self) -> None:
        quester = self.get_agent(AgentName.QUESTER)
        if quester:
            report = await quester.run_cycle()
            log.info("Quests: %d actions, %s", report.actions_taken, report.notes)
            self._cycle_count += 1

    async def run_pvp_cycle(self) -> None:
        fighter = self.get_agent(AgentName.FIGHTER)
        if fighter:
            report = await fighter.run_cycle()
            log.info("PvP: %d actions, %s", report.actions_taken, report.notes)
            self._cycle_count += 1

    async def run_social_cycle(self) -> None:
        socializer = self.get_agent(AgentName.SOCIALIZER)
        if socializer:
            report = await socializer.run_cycle()
            log.info("Social: %d actions, %s", report.actions_taken, report.notes)
            self._cycle_count += 1

    async def run_report_cycle(self) -> None:
        """Generate daily report from memory and send via notifier."""
        if not self._notifier:
            return

        watcher = self.get_agent(AgentName.WATCHER)
        if not watcher or not watcher.memory:
            return

        mem = watcher.memory
        today_matches = await mem.get_matches_today()
        wallet = await mem.get_latest_wallet_state() or {}

        pve_w = sum(1 for m in today_matches if m.get("match_type") == "pve" and m.get("result") == "win")
        pve_l = sum(1 for m in today_matches if m.get("match_type") == "pve" and m.get("result") == "loss")
        pvp_w = sum(1 for m in today_matches if m.get("match_type") == "pvp" and m.get("result") == "win")
        pvp_l = sum(1 for m in today_matches if m.get("match_type") == "pvp" and m.get("result") == "loss")
        quests = len(await mem.get_quests_today())
        total_xp = sum(m.get("xp_gained", 0) for m in today_matches)

        report_text = (
            f"📊 *PHANTOM Daily Report*\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"PvE: {pve_w}W / {pve_l}L\n"
            f"PvP: {pvp_w}W / {pvp_l}L\n"
            f"Quests: {quests} completed\n"
            f"XP: +{total_xp}\n"
            f"Reserve: {wallet.get('reserve_pct', 0):.1%}\n"
            f"Cycles: {self._cycle_count}\n"
        )

        await self._notifier.send(report_text)
        self._cycle_count += 1

    # --- Operator Commands (called by TelegramInterface) ---

    async def trigger_pve(self) -> str:
        await self.run_pve_cycle()
        return "✅ PvE cycle completed"

    async def trigger_pvp(self) -> str:
        await self.run_pvp_cycle()
        return "✅ PvP cycle completed"

    async def trigger_quest(self) -> str:
        await self.run_quest_cycle()
        return "✅ Quest sweep completed"

    async def trigger_report(self) -> str:
        await self.run_report_cycle()
        return "✅ Report sent"

    def pause(self) -> None:
        self._scheduler.pause()

    def resume(self) -> None:
        self._scheduler.resume()

    async def get_status(self) -> str:
        jobs = self._scheduler.get_jobs_summary()
        paused = "⏸ PAUSED" if self._scheduler.is_paused else "▶️ RUNNING"
        budget = self._router.get_budget_summary()
        budget_lines = "\n".join(f"  {k}: {v}" for k, v in budget.items())

        return (
            f"📊 *PHANTOM Status* {paused}\n"
            f"━━━━━━━━━━━━━━\n"
            f"Agents: {len(self._agents)}\n"
            f"Cycles: {self._cycle_count}\n"
            f"Last cycle: {self._last_cycle_time or 'never'}\n"
            f"Jobs: {len(jobs)} scheduled\n\n"
            f"*Budget:*\n{budget_lines}"
        )
