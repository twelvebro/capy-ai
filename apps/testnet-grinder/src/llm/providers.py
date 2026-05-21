"""Multi-provider LLM client — SUPERAGENT m7 integration.

Supports multiple LLM API providers behind a single OpenAI-compatible
chat() interface. Provider is selected by the model_id prefix:

    "anthropic/claude-sonnet-4.6"     → Anthropic Messages API
    "openai/gpt-4o"                   → OpenAI Chat Completions
    "openrouter/anthropic/claude-…"   → OpenRouter
    "groq/llama-3.3-70b"              → Groq
    "deepseek/deepseek-chat"          → DeepSeek
    "moonshot/moonshot-v1-128k"       → Kimi/Moonshot
    "opencode/kr/claude-sonnet-4.6"   → OpenCode Go (default for kr/* legacy IDs)
    "kr/…"                             → Legacy alias → opencode/

Each provider reads its own API key from environment variables:
    ANTHROPIC_API_KEY
    OPENAI_API_KEY
    OPENROUTER_API_KEY
    GROQ_API_KEY
    DEEPSEEK_API_KEY
    KIMI_API_KEY
    OPENCODE_API_KEY        (legacy, also used by the kr/* alias)

A missing API key raises ProviderUnavailable so ModelRouter can fall back.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

from src.utils.errors import LLMError, ProviderUnavailable
from src.utils.logger import get_logger

log = get_logger("llm.providers")


# ---------- Provider configuration ----------

@dataclass(frozen=True)
class ProviderSpec:
    """Static description of a provider's HTTP shape."""
    name: str
    endpoint: str
    env_key: str
    auth_header: str = "Authorization"
    auth_prefix: str = "Bearer "
    # If True, payload uses Anthropic-style messages (no role=system at top).
    anthropic_style: bool = False
    extra_headers: dict[str, str] | None = None


PROVIDERS: dict[str, ProviderSpec] = {
    "anthropic": ProviderSpec(
        name="anthropic",
        endpoint="https://api.anthropic.com/v1/messages",
        env_key="ANTHROPIC_API_KEY",
        auth_header="x-api-key",
        auth_prefix="",
        anthropic_style=True,
        extra_headers={"anthropic-version": "2023-06-01"},
    ),
    "openai": ProviderSpec(
        name="openai",
        endpoint="https://api.openai.com/v1/chat/completions",
        env_key="OPENAI_API_KEY",
    ),
    "openrouter": ProviderSpec(
        name="openrouter",
        endpoint="https://openrouter.ai/api/v1/chat/completions",
        env_key="OPENROUTER_API_KEY",
        extra_headers={
            "HTTP-Referer": "https://github.com/broxtwo/capy-ai",
            "X-Title": "PHANTOM Testnet Grinder",
        },
    ),
    "groq": ProviderSpec(
        name="groq",
        endpoint="https://api.groq.com/openai/v1/chat/completions",
        env_key="GROQ_API_KEY",
    ),
    "deepseek": ProviderSpec(
        name="deepseek",
        endpoint="https://api.deepseek.com/v1/chat/completions",
        env_key="DEEPSEEK_API_KEY",
    ),
    "moonshot": ProviderSpec(
        name="moonshot",
        endpoint="https://api.moonshot.cn/v1/chat/completions",
        env_key="KIMI_API_KEY",
    ),
    "opencode": ProviderSpec(
        name="opencode",
        endpoint=os.environ.get(
            "OPENCODE_ENDPOINT", "https://opencode.ai/zen/go/v1/chat/completions"
        ),
        env_key="OPENCODE_API_KEY",
    ),
}


def split_model_id(model_id: str) -> tuple[str, str]:
    """Split "<provider>/<model>" into its components.

    Backwards compat: a bare "kr/..." ID maps to provider="opencode" with
    the original ID preserved as the model name (since OpenCode Go expects
    "kr/..." prefixes).
    """
    if "/" not in model_id:
        # Unknown shape — assume OpenCode Go.
        return "opencode", model_id

    head, rest = model_id.split("/", 1)

    if head in PROVIDERS:
        return head, rest

    # Legacy: "kr/<model>" routed through OpenCode Go with full ID intact.
    if head == "kr":
        return "opencode", model_id

    # Otherwise treat the whole thing as opaque and send to OpenCode Go.
    return "opencode", model_id


# ---------- Multi-provider client ----------

class MultiProviderClient:
    """Async chat client that dispatches to the correct provider per call.

    Pools HTTP clients per provider so connections are reused.
    """

    def __init__(self, timeout: float = 60.0):
        self._timeout = timeout
        self._clients: dict[str, httpx.AsyncClient] = {}

    def _client_for(self, provider: str) -> httpx.AsyncClient:
        if provider not in self._clients:
            self._clients[provider] = httpx.AsyncClient(timeout=self._timeout)
        return self._clients[provider]

    @staticmethod
    def _resolve_key(spec: ProviderSpec) -> str:
        key = os.environ.get(spec.env_key, "")
        if not key:
            raise ProviderUnavailable(
                f"Provider '{spec.name}' missing {spec.env_key}"
            )
        return key

    @staticmethod
    def _build_headers(spec: ProviderSpec, api_key: str) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        headers[spec.auth_header] = f"{spec.auth_prefix}{api_key}".strip()
        if spec.extra_headers:
            headers.update(spec.extra_headers)
        return headers

    @staticmethod
    def _build_payload(
        spec: ProviderSpec,
        model: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        extra: dict[str, Any],
    ) -> dict[str, Any]:
        if not spec.anthropic_style:
            payload: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            payload.update(extra)
            return payload

        # Anthropic Messages API: system prompt is a top-level field,
        # remaining messages must alternate user/assistant.
        system_msg = ""
        chat = []
        for m in messages:
            if m.get("role") == "system":
                system_msg = (system_msg + "\n" + m.get("content", "")).strip()
            else:
                chat.append(
                    {"role": m.get("role", "user"), "content": m.get("content", "")}
                )
        payload = {
            "model": model,
            "messages": chat,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_msg:
            payload["system"] = system_msg
        payload.update({k: v for k, v in extra.items() if k != "system"})
        return payload

    @staticmethod
    def _parse_response(spec: ProviderSpec, data: dict[str, Any]) -> str:
        if spec.anthropic_style:
            content = data.get("content") or []
            if isinstance(content, list) and content:
                first = content[0]
                if isinstance(first, dict):
                    return first.get("text", "")
            return ""
        choices = data.get("choices") or []
        if not choices:
            return ""
        msg = choices[0].get("message", {})
        return msg.get("content", "") or ""

    async def chat(
        self,
        model_id: str,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> str:
        """Send a chat request to the provider implied by model_id."""
        provider_name, model_name = split_model_id(model_id)
        spec = PROVIDERS[provider_name]
        api_key = self._resolve_key(spec)
        headers = self._build_headers(spec, api_key)
        payload = self._build_payload(
            spec, model_name, messages, temperature, max_tokens, kwargs
        )

        client = self._client_for(provider_name)
        try:
            resp = await client.post(spec.endpoint, json=payload, headers=headers)
            resp.raise_for_status()
            return self._parse_response(spec, resp.json())
        except httpx.HTTPStatusError as e:
            body = e.response.text[:200]
            log.error(
                "Provider %s API error %d: %s",
                provider_name, e.response.status_code, body,
            )
            raise LLMError(
                f"{provider_name} {e.response.status_code}: {body}"
            ) from e
        except httpx.RequestError as e:
            log.error("Provider %s request failed: %s", provider_name, e)
            raise LLMError(f"{provider_name} request failed: {e}") from e

    async def close(self) -> None:
        for client in self._clients.values():
            try:
                await client.aclose()
            except Exception:
                pass
        self._clients.clear()
