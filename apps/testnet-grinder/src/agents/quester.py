"""QuesterAgent — Quest detection, routing, and claiming.

v2.8 — explicit selector guards plus error logging on claim failures so
the cycle no longer silently swallows broken claim attempts.
"""

from __future__ import annotations

import asyncio
from typing import Any

from src.agents.base import BaseAgent
from src.utils.targets import (
    get_active_target_config,
    get_target_home_url,
    get_target_page,
    get_target_selector,
    has_target_capability,
)
from src.utils.types import AgentName


class QuesterAgent(BaseAgent):
    """Checks all quests, claims claimable ones, logs incomplete for routing."""

    agent_name = AgentName.QUESTER

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Check and complete all available quests."""
        target = get_active_target_config()
        if not has_target_capability(target, "quests"):
            return {"notes": "Active target does not enable quests"}
        quests_url = get_target_page(target, "quests") or get_target_home_url(target)
        if not quests_url:
            return {"notes": "Active target has no quest URL configured"}

        await self.browser.navigate(quests_url)
        await asyncio.sleep(2)

        entry_selector = get_target_selector(target, "quests", "entry")
        if entry_selector and not await self.browser.safe_click(entry_selector):
            return {"notes": "Quests button not found"}
        await asyncio.sleep(2)

        await self.browser.screenshot("quests_overview")

        # Parse quest list
        quests = await self._read_quests(target)
        self.log.info("Found %d quests", len(quests))

        claimed: list[str] = []
        for q in self._prioritize(quests):
            if q["status"] == "claimable":
                if await self._claim(target, q):
                    claimed.append(q["title"])
                    await self.memory.record_quest("daily", q["title"], "claimed")
                    self._actions += 1

        return {"notes": f"Claimed {len(claimed)} quests: {claimed}"}

    async def _read_quests(self, target: dict[str, Any]) -> list:
        quests: list[dict[str, Any]] = []
        item_selector = get_target_selector(target, "quests", "item")
        if not item_selector:
            return quests
        try:
            items = await self.browser.page.query_selector_all(item_selector)
        except Exception as exc:  # noqa: BLE001
            self.log.warning("Quest list query failed: %s", exc)
            return quests

        title_selector = get_target_selector(target, "quests", "title")
        for item in items:
            quest: dict[str, Any] = {
                "title": "", "status": "unknown", "type": "unknown", "element": item,
            }

            if title_selector:
                title_el = await item.query_selector(title_selector)
                if title_el:
                    quest["title"] = (await title_el.text_content() or "").strip()

            text = (await item.text_content() or "").lower()
            if "claim" in text or "ready" in text:
                quest["status"] = "claimable"
            elif "completed" in text or "done" in text:
                quest["status"] = "completed"
            else:
                quest["status"] = "incomplete"

            title_lower = quest["title"].lower()
            if any(w in title_lower for w in ["pve", "training"]):
                quest["type"] = "pve"
            elif any(w in title_lower for w in ["pvp", "battle"]):
                quest["type"] = "pvp"
            elif any(w in title_lower for w in ["like", "share", "retweet", "twitter"]):
                quest["type"] = "social"
            else:
                quest["type"] = "misc"

            quests.append(quest)
        return quests

    def _prioritize(self, quests: list) -> list:
        priority = {"claimable": 0, "incomplete": 1, "completed": 2, "unknown": 3}
        return sorted(quests, key=lambda q: priority.get(q["status"], 9))

    async def _claim(self, target: dict[str, Any], quest: dict) -> bool:
        claim_selector = get_target_selector(target, "quests", "claim")
        if not claim_selector:
            return False
        try:
            el = quest.get("element")
            if not el:
                return False
            btn = await el.query_selector(claim_selector)
            if btn:
                await btn.click()
                await asyncio.sleep(2)
                return True
        except Exception as exc:  # noqa: BLE001
            self.log.warning("Quest claim failed for %r: %s", quest.get("title"), exc)
            try:
                await self.memory.log_error("quest_claim", str(exc), context=quest.get("title"))
            except Exception:
                pass
        return False
