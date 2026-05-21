"""GrinderAgent — PvE zone runner. Fully autonomous.

v2.8 — defensive guards on every UI hop so a missing selector no longer
silently leaves the cycle hanging on the next ``wait_for_selector``: the
agent returns a structured note instead, the failure is logged, and a
screenshot is saved for post-mortem.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from src.agents.base import BaseAgent
from src.utils.targets import (
    get_active_target_config,
    get_target_flow_value,
    get_target_home_url,
    get_target_selector,
    has_target_capability,
)
from src.utils.types import AgentName


class GrinderAgent(BaseAgent):
    """Executes PvE runs: navigate → zone → scenarios → boss → rewards."""

    agent_name = AgentName.GRINDER

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Run one PvE cycle."""
        target = get_active_target_config()
        if not has_target_capability(target, "pve"):
            return {"notes": "Active target does not enable PvE"}
        home_url = get_target_home_url(target)
        if not home_url:
            return {"notes": "Active target has no home URL configured"}

        pve_cfg = target.get("activities", {}).get("pve", {})
        zone = kwargs.get("zone")

        # Auto-select zone if not specified
        if not zone:
            wallet_state = await self.memory.get_latest_wallet_state() or {}
            zone = self.strategy.select_zone(wallet_state)
        if not zone:
            return {"notes": "No PvE zone configured for active target"}

        self.log.info("PvE run → zone=%s", zone)

        # Navigate to game → PvE
        await self.browser.navigate(home_url)
        await asyncio.sleep(2)

        pve_entry = get_target_selector(target, "pve", "entry")
        if not pve_entry or not await self.browser.safe_click(pve_entry):
            await self.browser.screenshot("pve_button_missing")
            return {"notes": "PvE button not found"}

        await asyncio.sleep(2)

        # Select zone
        zone_details = pve_cfg.get("zones", {}).get(zone, {})
        if not zone_details:
            await self.browser.screenshot(f"pve_zone_missing_{zone}")
            return {"notes": f"Zone '{zone}' is not declared in the active target profile"}

        display = zone_details.get("label", zone_details.get("display_name", zone))
        clicked = await self.browser.safe_click(f'*:has-text("{display}")')
        if not clicked:
            return {"notes": f"Zone '{zone}' not found in UI"}
        await asyncio.sleep(2)

        # Confirm entry (may trigger MetaMask)
        enter_zone = get_target_selector(target, "pve", "enter_zone")
        if enter_zone:
            await self.browser.safe_click(enter_zone)
            await asyncio.sleep(3)
            await self._handle_metamask_if_present()

        # Handle scenarios + boss
        scenario_steps = int(get_target_flow_value(target, "pve", "scenario_steps", 0) or 0)
        continue_selector = get_target_selector(target, "pve", "continue_button")
        for _ in range(max(scenario_steps, 0)):
            await asyncio.sleep(4)
            if continue_selector:
                await self.browser.safe_click(continue_selector, timeout=3000)

        boss_selector = get_target_selector(target, "pve", "boss_fight")
        boss_command_selector = get_target_selector(target, "pve", "boss_command")
        boss_round_limit = int(get_target_flow_value(target, "pve", "boss_round_limit", 0) or 0)
        result_screen = get_target_selector(target, "pve", "result_screen")
        if boss_selector and boss_command_selector and boss_round_limit > 0:
            boss = await self.browser.wait_for_selector(boss_selector, timeout=15000)
            if boss is None:
                await self.browser.screenshot(f"pve_boss_missing_{zone}")
                return {"notes": f"PvE boss screen never appeared for zone '{zone}'"}
            for _ in range(boss_round_limit):
                if result_screen and await self.browser.page.query_selector(result_screen):
                    break
                await self.browser.safe_click(boss_command_selector, timeout=3000)
                await asyncio.sleep(2)

        # Collect results
        if not result_screen:
            await self.browser.screenshot(f"pve_no_result_selector_{zone}")
            return {"notes": "PvE result selector not configured for the active target"}

        result_el = await self.browser.wait_for_selector(result_screen, timeout=10000)
        if result_el is None:
            await self.browser.screenshot(f"pve_result_missing_{zone}")
            return {"notes": f"PvE result screen never appeared for zone '{zone}'"}

        await asyncio.sleep(2)
        await self.browser.screenshot(f"pve_result_{zone}")

        xp = 0
        xp_text = await self.browser.extract_text(get_target_selector(target, "pve", "result_text"))
        if xp_text:
            nums = re.findall(r"\d+", xp_text)
            if nums:
                xp = int(nums[0])

        full_text = (await self.browser.get_page_text()).lower()
        result = "loss" if any(w in full_text for w in ["defeat", "failed", "lost"]) else "win"

        if continue_selector:
            await self.browser.safe_click(continue_selector)

        # Record
        await self.memory.record_match(match_type="pve", result=result, zone=zone, xp_gained=xp)
        self._actions += 1

        return {"notes": f"PvE {zone}: {result}, +{xp}XP"}

    async def check_energy(self) -> int:
        """Read current energy from UI."""
        target = get_active_target_config()
        text = await self.browser.extract_text(get_target_selector(target, "pve", "energy_display"))
        if text:
            try:
                return int(text.split("/")[0].strip()) if "/" in text else int(text.strip())
            except ValueError:
                pass
        return 0

    async def _handle_metamask_if_present(self):
        if not self.wallet_manager:
            return
        for page in self.browser.context.pages:
            if "chrome-extension://" in page.url and "notification" in page.url:
                await self.wallet_manager.approve_transaction()
                break
