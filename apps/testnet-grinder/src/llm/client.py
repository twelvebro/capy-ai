"""LLM API client — multi-provider via MultiProviderClient.

Kept as a thin compatibility shim: existing callers still construct
`LLMClient()`, but the underlying request now flows through
`MultiProviderClient`, which dispatches on the model_id prefix
(see `src/llm/providers.py` for the full provider list).
"""

from __future__ import annotations

import os

from src.llm.providers import MultiProviderClient
from src.utils.errors import LLMError
from src.utils.logger import get_logger

log = get_logger("llm.client")

DEFAULT_ENDPOINT = "https://opencode.ai/zen/go/v1/chat/completions"


class LLMClient:
    """Async LLM client. Multi-provider behind a single chat() entry point.

    Construction args are accepted but ignored when they refer to OpenCode
    Go specifically — they're kept so older code can still pass them.
    Per-provider credentials live in environment variables (see providers.py).
    """

    def __init__(self, endpoint: str | None = None, api_key: str | None = None):
        # Honor explicit overrides (used by integration tests pointing at
        # OpenCode Go) by writing them to env so MultiProviderClient picks
        # them up without changing its protocol.
        if endpoint:
            os.environ.setdefault("OPENCODE_ENDPOINT", endpoint)
        if api_key:
            os.environ.setdefault("OPENCODE_API_KEY", api_key)
        self._mpc = MultiProviderClient()

    async def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **kwargs,
    ) -> str:
        """Send a chat completion request. `model` may be 'kr/...' (legacy)
        or '<provider>/<model>' (new)."""
        try:
            return await self._mpc.chat(
                model_id=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
        except LLMError:
            raise
        except Exception as e:  # noqa: BLE001 — last-resort wrap
            log.error("LLM call failed (unexpected): %s", e)
            raise LLMError(f"LLM call failed: {e}") from e

    async def close(self) -> None:
        await self._mpc.close()
