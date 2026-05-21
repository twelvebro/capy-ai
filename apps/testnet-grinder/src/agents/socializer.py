"""SocializerAgent — Twitter / X social quest automation.

v2.8 — defensive selector handling so missing config or missing UI no
longer crashes the cycle, target-config-driven Twitter base URL, and
consistent use of the BrowserHarness wait helper.
"""

from __future__ import annotations

import asyncio
import random
from typing import Any

from src.agents.base import BaseAgent
from src.utils.targets import get_active_target_config, get_target_selector, has_target_capability
from src.utils.types import AgentName


class SocializerAgent(BaseAgent):
    """Completes social quests: like, RT, share on Twitter/X."""

    agent_name = AgentName.SOCIALIZER

    DEFAULT_PLATFORM_URLS: dict[str, str] = {
        "x": "https://x.com",
        "twitter": "https://x.com",
        "warpcast": "https://warpcast.com",
        "farcaster": "https://warpcast.com",
    }

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Complete all social quests."""
        target = get_active_target_config()
        if not has_target_capability(target, "social"):
            return {"notes": "Active target does not enable social tasks"}

        social_cfg = target.get("social", {})
        handle = social_cfg.get("handle", "").strip("@")
        if not handle:
            return {"notes": "Active target has no social handle configured"}

        platform = social_cfg.get("platform", "x").lower()
        base_url = (
            social_cfg.get("base_url")
            or self.DEFAULT_PLATFORM_URLS.get(platform)
            or self.DEFAULT_PLATFORM_URLS["x"]
        )
        url = f"{base_url.rstrip('/')}/{handle}"

        await self.browser.navigate(url)
        await asyncio.sleep(3)

        # Check login status
        page_text = await self.browser.get_page_text()
        if "Log in" in page_text and "Sign up" in page_text:
            return {"notes": "Social platform not logged in"}

        article_selector = get_target_selector(target, "social", "tweet_article")
        if not article_selector:
            return {"notes": "Social article selector not configured"}

        try:
            articles = await self.browser.page.query_selector_all(article_selector)
        except Exception as exc:  # noqa: BLE001
            self.log.warning("Social article query failed: %s", exc)
            articles = []
        if not articles:
            return {"notes": "No posts found"}

        results: dict[str, bool] = {}
        like_selector = get_target_selector(target, "social", "like_button")
        liked_selector = get_target_selector(target, "social", "liked_button")

        # Like
        for article in articles[:3]:
            if liked_selector and await article.query_selector(liked_selector):
                continue
            if not like_selector:
                break
            like_btn = await article.query_selector(like_selector)
            if like_btn:
                await self._delay()
                try:
                    await like_btn.click()
                    results["like"] = True
                    self._actions += 1
                except Exception as exc:  # noqa: BLE001
                    self.log.warning("Like click failed: %s", exc)
                break

        await self._delay(3, 8)

        # Retweet
        rt_selector = get_target_selector(target, "social", "retweet_button")
        rt_confirm = get_target_selector(target, "social", "retweet_confirm")
        if rt_selector:
            for article in articles[:3]:
                rt_btn = await article.query_selector(rt_selector)
                if not rt_btn:
                    continue
                await self._delay()
                try:
                    await rt_btn.click()
                except Exception as exc:  # noqa: BLE001
                    self.log.warning("Retweet click failed: %s", exc)
                    break
                await asyncio.sleep(1)
                confirm = await self.browser.wait_for_selector(rt_confirm, timeout=5000) if rt_confirm else None
                if confirm:
                    try:
                        await confirm.click()
                        results["retweet"] = True
                        self._actions += 1
                    except Exception as exc:  # noqa: BLE001
                        self.log.warning("Retweet confirm failed: %s", exc)
                break

        await self._delay(3, 8)

        # Share (copy link)
        share_selector = get_target_selector(target, "social", "share_button")
        copy_selector = get_target_selector(target, "social", "copy_link")
        if share_selector and articles:
            share_btn = await articles[0].query_selector(share_selector)
            if share_btn:
                await self._delay()
                try:
                    await share_btn.click()
                except Exception as exc:  # noqa: BLE001
                    self.log.warning("Share click failed: %s", exc)
                else:
                    await asyncio.sleep(1)
                    copy = await self.browser.wait_for_selector(copy_selector, timeout=3000) if copy_selector else None
                    if copy:
                        try:
                            await copy.click()
                            results["share"] = True
                            self._actions += 1
                        except Exception as exc:  # noqa: BLE001
                            self.log.warning("Copy-link click failed: %s", exc)

        return {"notes": f"Social: {results}"}

    async def _delay(self, min_s: float = 1.0, max_s: float = 3.0):
        await asyncio.sleep(min_s + random.random() * (max_s - min_s))
