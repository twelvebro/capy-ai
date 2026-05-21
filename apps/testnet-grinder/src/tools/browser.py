"""BrowserHarness — Playwright browser with anti-detection and MetaMask extension."""

from __future__ import annotations

import asyncio
import random
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright, BrowserContext, Page

from src.utils.config import load_config, DATA_DIR, PROJECT_ROOT
from src.utils.logger import get_logger

log = get_logger("tools.browser")


class BrowserHarness:
    """Manages a persistent Playwright browser context with MetaMask extension."""

    def __init__(self):
        cfg = load_config()
        browser_cfg = cfg.get("browser", {})
        self._headless = browser_cfg.get("headless", False)
        self._viewport = browser_cfg.get("viewport", {"width": 1920, "height": 1080})
        self._user_agent = browser_cfg.get("user_agent", "")
        self._extension_path = str(PROJECT_ROOT / browser_cfg.get("extension_path", "extensions/metamask-flask"))
        self._state_path = str(DATA_DIR / "browser_state.json")
        self._screenshots_dir = DATA_DIR / "screenshots"
        self._screenshots_dir.mkdir(parents=True, exist_ok=True)

        self._playwright = None
        self._browser = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

    async def launch(self) -> None:
        """Launch browser with persistent context and MetaMask extension."""
        self._playwright = await async_playwright().start()

        args = [
            f"--disable-extensions-except={self._extension_path}",
            f"--load-extension={self._extension_path}",
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--disable-dev-shm-usage",
        ]

        self.context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(DATA_DIR / "browser_profile"),
            headless=False,  # Extensions require headed mode (Xvfb on server)
            args=args,
            viewport=self._viewport,
            user_agent=self._user_agent or None,
            locale="en-US",
            timezone_id="Asia/Jakarta",
        )

        # Anti-detection
        for page in self.context.pages:
            await self._apply_stealth(page)

        self.context.on("page", lambda p: asyncio.create_task(self._apply_stealth(p)))
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()

        log.info("Browser launched (pages=%d)", len(self.context.pages))

    async def _apply_stealth(self, page: Page) -> None:
        """Apply anti-detection patches."""
        try:
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.chrome = {runtime: {}};
            """)
        except Exception:
            pass

    async def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        """Navigate to URL with random delay."""
        await asyncio.sleep(0.5 + random.random() * 1.5)
        await self.page.goto(url, wait_until=wait_until, timeout=30000)
        log.info("Navigated to %s", url)

    async def safe_click(self, selector: str, timeout: int = 5000) -> bool:
        """Click element if exists, return success."""
        try:
            el = await self.page.wait_for_selector(selector, timeout=timeout)
            if el:
                await asyncio.sleep(0.2 + random.random() * 0.5)
                await el.click()
                return True
        except Exception:
            pass
        return False

    async def wait_for_selector(self, selector: str, timeout: int = 10000):
        """Wait for selector to appear."""
        try:
            return await self.page.wait_for_selector(selector, timeout=timeout)
        except Exception:
            return None

    async def extract_text(self, selector: str) -> str | None:
        """Extract text content from selector."""
        try:
            el = await self.page.query_selector(selector)
            if el:
                return await el.text_content()
        except Exception:
            pass
        return None

    async def get_page_text(self) -> str:
        """Get full page text content."""
        try:
            return await self.page.inner_text("body")
        except Exception:
            return ""

    async def screenshot(self, name: str) -> str:
        """Take screenshot, return path."""
        path = self._screenshots_dir / f"{name}.png"
        try:
            await self.page.screenshot(path=str(path), full_page=False)
            log.info("Screenshot: %s", path)
        except Exception as e:
            log.error("Screenshot failed: %s", e)
        return str(path)

    async def close(self) -> None:
        """Close browser gracefully."""
        if self.context:
            try:
                await self.context.close()
            except Exception:
                pass
        if self._playwright:
            await self._playwright.stop()
        log.info("Browser closed")
