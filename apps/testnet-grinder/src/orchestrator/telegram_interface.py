"""Telegram operator interface for PHANTOM."""

from __future__ import annotations

import os

import httpx

from src.orchestrator.core import PhantomOrchestrator
from src.utils.logger import get_logger

log = get_logger("orchestrator.telegram")


class TelegramInterface:
    """Minimal Telegram bot for operator commands."""

    def __init__(self, orch: PhantomOrchestrator):
        self._orch = orch
        self._token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self._chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        self._client = httpx.AsyncClient(timeout=30)
        self._offset = 0
        self._running = False

    @property
    def api(self) -> str:
        return f"https://api.telegram.org/bot{self._token}"

    async def start(self) -> None:
        if not self._token:
            log.warning("No TELEGRAM_BOT_TOKEN — Telegram interface disabled")
            return
        self._running = True
        log.info("Telegram interface started")

        import asyncio
        asyncio.create_task(self._poll_loop())

    async def stop(self) -> None:
        self._running = False
        await self._client.aclose()

    async def _poll_loop(self) -> None:
        """Long-poll for Telegram updates."""
        import asyncio
        while self._running:
            try:
                resp = await self._client.get(
                    f"{self.api}/getUpdates",
                    params={"offset": self._offset, "timeout": 30},
                )
                data = resp.json()
                for update in data.get("result", []):
                    self._offset = update["update_id"] + 1
                    msg = update.get("message", {})
                    text = msg.get("text", "")
                    chat_id = str(msg.get("chat", {}).get("id", ""))

                    if chat_id != self._chat_id:
                        continue

                    response = await self._handle_command(text)
                    if response:
                        await self._send(chat_id, response)

            except Exception as e:
                log.error("Telegram poll error: %s", e)
                await asyncio.sleep(5)

    async def _handle_command(self, text: str) -> str | None:
        """Parse operator command."""
        cmd = text.strip().lower()

        if cmd == "/status":
            return await self._orch.get_status()
        elif cmd == "/pve":
            return await self._orch.trigger_pve()
        elif cmd == "/pvp":
            return await self._orch.trigger_pvp()
        elif cmd == "/quest":
            return await self._orch.trigger_quest()
        elif cmd == "/report":
            return await self._orch.trigger_report()
        elif cmd == "/pause":
            self._orch.pause()
            return "⏸ PHANTOM paused"
        elif cmd == "/resume":
            self._orch.resume()
            return "▶️ PHANTOM resumed"
        elif cmd == "/help":
            return (
                "🤖 *PHANTOM Commands*\n"
                "/status — System status\n"
                "/pve — Force PvE run\n"
                "/pvp — Force PvP match\n"
                "/quest — Quest sweep\n"
                "/report — Daily report\n"
                "/pause — Pause scheduler\n"
                "/resume — Resume scheduler\n"
                "/help — This message"
            )
        return None

    async def _send(self, chat_id: str, text: str) -> None:
        try:
            await self._client.post(
                f"{self.api}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            )
        except Exception as e:
            log.error("Telegram send failed: %s", e)
