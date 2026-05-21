"""FighterAgent — PvP arena runner. Strategy-driven.

v2.8 — defensive guards on every UI hop, safer empty-selector handling,
and clearer notes when the active target profile is missing PvP wiring.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from src.agents.base import BaseAgent
from src.utils.targets import (
    get_active_target_config,
    get_target_home_url,
    get_target_selector,
    get_target_stat_names,
    has_target_capability,
)
from src.utils.types import AgentName


class FighterAgent(BaseAgent):
    """Executes PvP: queue → inspect → counter-pick → fight → result."""

    agent_name = AgentName.FIGHTER

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Run one PvP cycle with strategy check."""
        target = get_active_target_config()
        if not has_target_capability(target, "pvp"):
            return {"notes": "Active target does not enable PvP"}
        home_url = get_target_home_url(target)
        if not home_url:
            return {"notes": "Active target has no home URL configured"}

        entry_selector = get_target_selector(target, "pvp", "entry")
        queue_selector = get_target_selector(target, "pvp", "queue")
        opponent_selector = get_target_selector(target, "pvp", "opponent_stats")
        confirm_selector = get_target_selector(target, "pvp", "confirm")
        result_selector = get_target_selector(target, "pvp", "result_screen")
        continue_selector = get_target_selector(target, "pvp", "continue_button")
        if not all([entry_selector, queue_selector, opponent_selector, result_selector]):
            return {"notes": "PvP selectors are not fully configured for the active target"}

        # Check if strategy allows PvP
        wallet_state = await self.memory.get_latest_wallet_state() or {}
        losses = await self.memory.get_consecutive_losses()
        matches_today = len(await self.memory.get_matches_today("pvp"))

        state = {
            "agent_wallet_pct": wallet_state.get("reserve_pct", 1.0),
            "consecutive_losses": losses,
            "pvp_matches_today": matches_today,
            "daily_pvp_quest_incomplete": not await self.memory.did_pvp_today(),
        }

        if not self.strategy.should_pvp(state):
            self.log.info("PvP skipped (strategy says no)")
            return {"notes": "PvP skipped by strategy"}

        # Navigate → PvP → Queue
        await self.browser.navigate(home_url)
        await asyncio.sleep(2)

        if not await self.browser.safe_click(entry_selector):
            await self.browser.screenshot("pvp_entry_missing")
            return {"notes": "PvP button not found"}
        await asyncio.sleep(2)

        if not await self.browser.safe_click(queue_selector):
            await self.browser.screenshot("pvp_queue_missing")
            return {"notes": "Queue button not found"}
        await asyncio.sleep(3)

        # Handle MetaMask entry fee
        await self._handle_metamask_if_present()
        await asyncio.sleep(3)

        # Wait for opponent
        found = await self.browser.wait_for_selector(opponent_selector, timeout=60000)
        if not found:
            await self.browser.screenshot("pvp_no_opponent")
            return {"notes": "No opponent found"}

        # Read opponent stats
        opponent = await self._read_opponent(target)
        best_class = self.strategy.select_combat_class(opponent)
        self.log.info("Counter-pick: %s vs %s", best_class, opponent.get("highest_stat"))

        # Select class + confirm
        if best_class:
            for variant in [best_class, best_class.upper(), best_class.lower()]:
                if await self.browser.safe_click(f'*:has-text("{variant}")', timeout=2000):
                    break
        if confirm_selector:
            await self.browser.safe_click(confirm_selector)
        await asyncio.sleep(5)

        # Wait for result
        result_el = await self.browser.wait_for_selector(result_selector, timeout=120000)
        if result_el is None:
            await self.browser.screenshot("pvp_result_missing")
            return {"notes": "PvP result screen never appeared"}

        await asyncio.sleep(2)
        await self.browser.screenshot("pvp_result")

        # Parse result
        full_text = (await self.browser.get_page_text()).lower()
        if any(w in full_text for w in ["victory", "won", "winner"]):
            result = "win"
        elif any(w in full_text for w in ["defeat", "lost", "loser"]):
            result = "loss"
        else:
            result = "unknown"

        drain = 0.0
        drain_text = await self.browser.extract_text(get_target_selector(target, "pvp", "drain_text"))
        if drain_text:
            nums = re.findall(r"[\d.]+", drain_text)
            if nums:
                try:
                    drain = float(nums[0])
                except ValueError:
                    drain = 0.0

        if continue_selector:
            await self.browser.safe_click(continue_selector)

        # Record
        await self.memory.record_match(
            match_type="pvp", result=result,
            opponent=opponent.get("name"), my_class=best_class,
            opponent_class=opponent.get("highest_stat"), drain_amount=drain,
        )
        self._actions += 1

        return {"notes": f"PvP: {result}, class={best_class}, drain={drain}"}

    async def _read_opponent(self, target: dict[str, Any] | None = None) -> dict:
        target = target or get_active_target_config()
        stat_names = get_target_stat_names(target)
        default_class = self.strategy.select_combat_class({})
        opponent = {"name": "unknown", "highest_stat": default_class, "stats": {}}
        name = await self.browser.extract_text(get_target_selector(target, "pvp", "opponent_name"))
        if name:
            opponent["name"] = name.strip()

        stat_selector = get_target_selector(target, "pvp", "stat_value")
        if stat_selector and stat_names:
            try:
                stat_els = await self.browser.page.query_selector_all(stat_selector)
            except Exception:
                stat_els = []
            for i, el in enumerate(stat_els[: len(stat_names)]):
                text = await el.text_content()
                if text and i < len(stat_names):
                    try:
                        opponent["stats"][stat_names[i]] = int(text.strip())
                    except ValueError:
                        pass

        if opponent["stats"]:
            opponent["highest_stat"] = max(opponent["stats"], key=opponent["stats"].get)

        await self.browser.screenshot("pvp_opponent")
        return opponent

    async def _handle_metamask_if_present(self):
        if not self.wallet_manager:
            return
        for page in self.browser.context.pages:
            if "chrome-extension://" in page.url and "notification" in page.url:
                await self.wallet_manager.approve_transaction()
                break
