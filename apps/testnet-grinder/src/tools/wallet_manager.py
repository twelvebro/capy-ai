"""WalletManager — MetaMask popup automation via Playwright."""

from __future__ import annotations

import asyncio

from src.utils.logger import get_logger

log = get_logger("tools.wallet")


class WalletManager:
    """Automates MetaMask extension popups: approve/reject transactions."""

    def __init__(self, browser_context):
        self._ctx = browser_context

    SELECTORS = {
        "approve": 'button:has-text("Confirm"), button:has-text("Approve"), button[data-testid="confirm-footer-button"]',
        "reject": 'button:has-text("Reject"), button:has-text("Cancel"), button[data-testid="confirm-footer-cancel-button"]',
        "connect_approve": 'button:has-text("Connect"), button:has-text("Next")',
        "sign_approve": 'button:has-text("Sign"), button:has-text("Approve")',
        "switch_network": 'button:has-text("Switch network"), button:has-text("Approve")',
        "password_input": 'input[type="password"]',
        "unlock_button": 'button:has-text("Unlock")',
    }

    async def approve_transaction(self, timeout_ms: int = 10000) -> bool:
        """Find MetaMask popup and approve the pending transaction."""
        popup = await self._find_metamask_popup(timeout_ms)
        if not popup:
            return False

        try:
            await asyncio.sleep(1)
            for selector in [self.SELECTORS["approve"], self.SELECTORS["sign_approve"]]:
                btn = await popup.query_selector(selector)
                if btn:
                    await btn.click()
                    log.info("Transaction approved")
                    return True
        except Exception as e:
            log.error("Approve failed: %s", e)
        return False

    async def reject_transaction(self) -> bool:
        """Reject pending MetaMask transaction."""
        popup = await self._find_metamask_popup(5000)
        if not popup:
            return False
        try:
            btn = await popup.query_selector(self.SELECTORS["reject"])
            if btn:
                await btn.click()
                log.info("Transaction rejected")
                return True
        except Exception as e:
            log.error("Reject failed: %s", e)
        return False

    async def approve_connection(self) -> bool:
        """Approve wallet connection request."""
        popup = await self._find_metamask_popup(10000)
        if not popup:
            return False
        try:
            for _ in range(2):
                btn = await popup.query_selector(self.SELECTORS["connect_approve"])
                if btn:
                    await btn.click()
                    await asyncio.sleep(1)
            log.info("Connection approved")
            return True
        except Exception as e:
            log.error("Connection approve failed: %s", e)
        return False

    async def switch_network(self) -> bool:
        """Approve network switch popup."""
        popup = await self._find_metamask_popup(5000)
        if not popup:
            return False
        try:
            btn = await popup.query_selector(self.SELECTORS["switch_network"])
            if btn:
                await btn.click()
                log.info("Network switched")
                return True
        except Exception as e:
            log.error("Network switch failed: %s", e)
        return False

    async def unlock(self, password: str) -> bool:
        """Unlock MetaMask with password."""
        popup = await self._find_metamask_popup(5000)
        if not popup:
            return False
        try:
            inp = await popup.query_selector(self.SELECTORS["password_input"])
            if inp:
                await inp.fill(password)
                btn = await popup.query_selector(self.SELECTORS["unlock_button"])
                if btn:
                    await btn.click()
                    log.info("MetaMask unlocked")
                    return True
        except Exception as e:
            log.error("Unlock failed: %s", e)
        return False

    async def _find_metamask_popup(self, timeout_ms: int = 10000):
        """Find MetaMask extension popup page."""
        deadline = asyncio.get_event_loop().time() + timeout_ms / 1000
        while asyncio.get_event_loop().time() < deadline:
            for page in self._ctx.pages:
                if "chrome-extension://" in page.url:
                    return page
            await asyncio.sleep(0.5)
        return None
