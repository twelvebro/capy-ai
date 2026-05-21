"""Telegram operator interface for PHANTOM.

v2.8 — top-level ``asyncio`` import (no mid-function imports), explicit
warning when ``TELEGRAM_CHAT_ID`` is missing so the operator notices the
security gap, and new ``/audit`` / ``/debug`` / ``/jobs`` commands that
expose the SUPERAGENT x1/x3 protocols and scheduler view.
"""

from __future__ import annotations

import asyncio
import os

import httpx

from src.orchestrator.core import PhantomOrchestrator
from src.utils.logger import get_logger

log = get_logger("orchestrator.telegram")


class TelegramInterface:
    """Minimal Telegram bot for operator commands."""

    HELP_TEXT = (
        "🤖 *PHANTOM Commands*\n"
        "/status — System status + LLM budget\n"
        "/pve — Force PvE run\n"
        "/pvp — Force PvP match\n"
        "/quest — Quest sweep\n"
        "/social — Run social cycle\n"
        "/report — Daily report\n"
        "/audit — Run x1 SelfAudit and return findings\n"
        "/debug — Snapshot x3 debug payload (recent matches, errors, wallet)\n"
        "/jobs — List scheduled jobs and next-run times\n"
        "/pause — Pause scheduler\n"
        "/resume — Resume scheduler\n"
        "/help — This message"
    )

    def __init__(self, orch: PhantomOrchestrator):
        self._orch = orch
        self._token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self._chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        self._client = httpx.AsyncClient(timeout=30)
        self._offset = 0
        self._running = False
        self._poll_task: asyncio.Task | None = None

    @property
    def api(self) -> str:
        return f"https://api.telegram.org/bot{self._token}"

    async def start(self) -> None:
        if not self._token:
            log.warning("No TELEGRAM_BOT_TOKEN — Telegram interface disabled")
            return
        if not self._chat_id:
            log.warning(
                "TELEGRAM_CHAT_ID is empty — every incoming message will be rejected. "
                "Set TELEGRAM_CHAT_ID to your operator chat to receive commands."
            )
        self._running = True
        log.info("Telegram interface started")
        self._poll_task = asyncio.create_task(self._poll_loop(), name="phantom-telegram")

    async def stop(self) -> None:
        self._running = False
        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except (asyncio.CancelledError, Exception):
                pass
            self._poll_task = None
        await self._client.aclose()

    async def _poll_loop(self) -> None:
        """Long-poll for Telegram updates."""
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

                    if not self._chat_id or chat_id != self._chat_id:
                        log.debug("Telegram message ignored (chat=%s)", chat_id)
                        continue

                    response = await self._handle_command(text)
                    if response:
                        await self._send(chat_id, response)

            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001
                log.error("Telegram poll error: %s", e)
                await asyncio.sleep(5)

    async def _handle_command(self, text: str) -> str | None:
        """Parse operator command."""
        cmd = text.strip().lower()
        if not cmd.startswith("/"):
            return None

        try:
            if cmd == "/status":
                return await self._orch.get_status()
            elif cmd == "/pve":
                return await self._orch.trigger_pve()
            elif cmd == "/pvp":
                return await self._orch.trigger_pvp()
            elif cmd == "/quest":
                return await self._orch.trigger_quest()
            elif cmd == "/social":
                return await self._orch.trigger_social()
            elif cmd == "/report":
                return await self._orch.trigger_report()
            elif cmd == "/audit":
                return await self._orch.trigger_audit()
            elif cmd == "/debug":
                return await self._orch.trigger_debug_payload()
            elif cmd == "/jobs":
                return self._orch.format_jobs()
            elif cmd == "/pause":
                self._orch.pause()
                return "⏸ PHANTOM paused"
            elif cmd == "/resume":
                self._orch.resume()
                return "▶️ PHANTOM resumed"
            elif cmd in {"/help", "/start"}:
                return self.HELP_TEXT
        except Exception as exc:  # noqa: BLE001 — never break the poll loop
            log.error("Command %s failed: %s", cmd, exc)
            return f"❌ `{cmd}` failed: {exc}"
        return None

    async def _send(self, chat_id: str, text: str) -> None:
        try:
            await self._client.post(
                f"{self.api}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            )
        except Exception as e:  # noqa: BLE001
            log.error("Telegram send failed: %s", e)
