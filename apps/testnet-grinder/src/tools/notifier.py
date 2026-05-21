"""TelegramNotifier — alert and report delivery via Telegram Bot API."""

from __future__ import annotations

import os
from typing import Any

import httpx

from src.utils.logger import get_logger

log = get_logger("tools.notifier")


class TelegramNotifier:
    """Sends messages, alerts, and reports via Telegram."""

    def __init__(self):
        self._token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self._chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        self._client = httpx.AsyncClient(timeout=15)

    @property
    def api(self) -> str:
        return f"https://api.telegram.org/bot{self._token}"

    @property
    def enabled(self) -> bool:
        return bool(self._token and self._chat_id)

    async def send(self, text: str) -> bool:
        if not self.enabled:
            return False
        try:
            resp = await self._client.post(
                f"{self.api}/sendMessage",
                json={"chat_id": self._chat_id, "text": text, "parse_mode": "Markdown"},
            )
            return resp.status_code == 200
        except Exception as e:
            log.error("Telegram send failed: %s", e)
            return False

    async def alert(self, message: str) -> bool:
        return await self.send(f"⚠️ *PHANTOM Alert*\n{message}")

    async def send_photo(self, photo_path: str, caption: str = "") -> bool:
        if not self.enabled:
            return False
        try:
            with open(photo_path, "rb") as f:
                resp = await self._client.post(
                    f"{self.api}/sendPhoto",
                    data={"chat_id": self._chat_id, "caption": caption},
                    files={"photo": f},
                )
            return resp.status_code == 200
        except Exception as e:
            log.error("Telegram photo failed: %s", e)
            return False

    async def close(self) -> None:
        await self._client.aclose()
