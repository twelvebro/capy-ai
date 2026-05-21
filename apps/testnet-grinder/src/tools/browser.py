"""BrowserHarness — Playwright browser with anti-detection and MetaMask extension.

v2.8 — broader anti-detection coverage (navigator.plugins/languages, WebGL
vendor masking, permissions stub), honour the ``browser.headless`` config
flag with a graceful auto-promotion when an extension path is configured,
and accept a target-level browser override so per-target onboarding can
flip viewport/locale/timezone without editing the global config.
"""

from __future__ import annotations

import asyncio
import random
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright, BrowserContext, Page

from src.utils.config import load_config, DATA_DIR, PROJECT_ROOT
from src.utils.logger import get_logger

log = get_logger("tools.browser")


_STEALTH_SCRIPT = """
(() => {
    try {
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
    } catch (e) {}
    try {
        // window.chrome must be a non-empty object for many heuristics.
        window.chrome = window.chrome || {runtime: {}, app: {}};
    } catch (e) {}
    try {
        // Populate navigator.plugins so the array length is non-zero.
        Object.defineProperty(navigator, 'plugins', {
            get: () => [
                { name: 'Chrome PDF Plugin' },
                { name: 'Chrome PDF Viewer' },
                { name: 'Native Client' },
            ],
        });
    } catch (e) {}
    try {
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en'],
        });
    } catch (e) {}
    try {
        // Mask the headless WebGL vendor/renderer combo Playwright exposes.
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function (parameter) {
            if (parameter === 37445) return 'Intel Inc.';            // UNMASKED_VENDOR_WEBGL
            if (parameter === 37446) return 'Intel Iris OpenGL Engine'; // UNMASKED_RENDERER_WEBGL
            return getParameter.call(this, parameter);
        };
    } catch (e) {}
    try {
        // Permissions.query for "notifications" returns the real state instead of `prompt`.
        const original = window.navigator.permissions && window.navigator.permissions.query;
        if (original) {
            window.navigator.permissions.query = (parameters) =>
                parameters && parameters.name === 'notifications'
                    ? Promise.resolve({ state: Notification.permission })
                    : original(parameters);
        }
    } catch (e) {}
})();
"""


class BrowserHarness:
    """Manages a persistent Playwright browser context with MetaMask extension."""

    def __init__(self, target_browser_cfg: dict[str, Any] | None = None):
        cfg = load_config()
        browser_cfg = {**cfg.get("browser", {}), **(target_browser_cfg or {})}
        self._headless = bool(browser_cfg.get("headless", False))
        self._viewport = browser_cfg.get("viewport", {"width": 1920, "height": 1080})
        self._user_agent = browser_cfg.get("user_agent", "")
        self._locale = browser_cfg.get("locale", "en-US")
        self._timezone = browser_cfg.get("timezone", "Asia/Jakarta")
        self._extension_path = str(
            PROJECT_ROOT / browser_cfg.get("extension_path", "extensions/metamask-flask")
        )
        self._state_path = str(DATA_DIR / "browser_state.json")
        self._screenshots_dir = DATA_DIR / "screenshots"
        self._screenshots_dir.mkdir(parents=True, exist_ok=True)

        self._playwright = None
        self._browser = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None
        self._extension_available = Path(self._extension_path).is_dir()

    @property
    def effective_headless(self) -> bool:
        """Headless mode actually applied after extension override."""
        if self._extension_available:
            return False  # Extensions still need a real display surface.
        return self._headless

    async def launch(self) -> None:
        """Launch browser with persistent context and (optional) MetaMask extension."""
        self._playwright = await async_playwright().start()

        args: list[str] = [
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--disable-dev-shm-usage",
        ]
        if self._extension_available:
            args.extend(
                [
                    f"--disable-extensions-except={self._extension_path}",
                    f"--load-extension={self._extension_path}",
                ]
            )
        else:
            log.warning(
                "Extension path %s not found \u2014 launching without MetaMask. "
                "Wallet flows will need a browser-side wallet provided manually.",
                self._extension_path,
            )

        # Extensions force headed mode; document the divergence loudly so operators
        # noticing the config drift don't think the YAML setting is being honoured.
        headless = self.effective_headless
        if headless != self._headless:
            log.info(
                "browser.headless=%s overridden \u2192 headed (extension at %s requires a display)",
                self._headless, self._extension_path,
            )

        self.context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(DATA_DIR / "browser_profile"),
            headless=headless,
            args=args,
            viewport=self._viewport,
            user_agent=self._user_agent or None,
            locale=self._locale,
            timezone_id=self._timezone,
        )

        # Register the stealth script for ALL future page loads in this context
        # so the patches apply before any first-party JS runs.
        try:
            await self.context.add_init_script(_STEALTH_SCRIPT)
        except Exception as exc:  # noqa: BLE001
            log.warning("add_init_script failed: %s", exc)

        self.page = (
            self.context.pages[0] if self.context.pages else await self.context.new_page()
        )

        log.info(
            "Browser launched (pages=%d, headless=%s, extension=%s)",
            len(self.context.pages), headless, self._extension_available,
        )

    async def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        """Navigate to URL with random delay."""
        await asyncio.sleep(0.5 + random.random() * 1.5)
        await self.page.goto(url, wait_until=wait_until, timeout=30000)
        log.info("Navigated to %s", url)

    async def safe_click(self, selector: str, timeout: int = 5000) -> bool:
        """Click element if exists, return success."""
        if not selector:
            return False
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
        if not selector:
            return None
        try:
            return await self.page.wait_for_selector(selector, timeout=timeout)
        except Exception:
            return None

    async def extract_text(self, selector: str) -> str | None:
        """Extract text content from selector."""
        if not selector:
            return None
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
