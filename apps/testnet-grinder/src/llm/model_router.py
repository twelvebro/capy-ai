"""Model router — maps agents to models with fallback chains."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from src.llm.client import LLMClient
from src.utils.config import load_agents_config
from src.utils.errors import BudgetExhausted, LLMError, ProviderUnavailable
from src.utils.logger import get_logger
from src.utils.time import utc_now
from src.utils.types import AgentName

log = get_logger("llm.router")


class BudgetTracker:
    """Track LLM request counts per model per time window."""

    def __init__(self, models_config: dict[str, Any]):
        self._limits: dict[str, dict] = {}
        for model_key, model_cfg in models_config.items():
            self._limits[model_key] = model_cfg.get("limits", {})
        self._calls: dict[str, list[datetime]] = {}

    def record_call(self, model_key: str) -> None:
        if model_key not in self._calls:
            self._calls[model_key] = []
        self._calls[model_key].append(utc_now())

    def is_available(self, model_key: str, buffer_pct: float = 90.0) -> bool:
        """Check if model has capacity (strictly below ``buffer_pct`` of monthly limit)."""
        calls = self._calls.get(model_key, [])
        limit = self._limits.get(model_key, {}).get("per_month", 999999)
        cutoff = utc_now() - timedelta(days=30)
        used = sum(1 for t in calls if t >= cutoff)
        return (used / max(limit, 1) * 100) < buffer_pct

    def get_usage(self, model_key: str) -> dict[str, Any]:
        calls = self._calls.get(model_key, [])
        limit = self._limits.get(model_key, {}).get("per_month", 999999)
        cutoff = utc_now() - timedelta(days=30)
        used = sum(1 for t in calls if t >= cutoff)
        return {"used": used, "limit": limit, "pct": used / max(limit, 1) * 100}

    def get_summary(self) -> dict[str, str]:
        summary = {}
        for mk in self._limits:
            u = self.get_usage(mk)
            summary[mk] = f"{u['used']}/{u['limit']} ({u['pct']:.1f}%)"
        return summary


class ModelRouter:
    """Route agent LLM calls to the correct model with fallback."""

    def __init__(self, client: LLMClient | None = None):
        config = load_agents_config()
        self._models_config: dict[str, Any] = config.get("models", {})
        self._agents_config: dict[str, Any] = config.get("agents", {})
        self._client = client or LLMClient()
        self._budget = BudgetTracker(self._models_config)

    def _resolve_model_id(self, model_key: str) -> str:
        return self._models_config[model_key]["id"]

    def _get_model_chain(self, agent: AgentName) -> list[str]:
        agent_cfg = self._agents_config.get(agent.value, {})
        primary = agent_cfg.get("model", "haiku")
        fallbacks = agent_cfg.get("fallback", [])
        chain = [primary] + list(fallbacks)
        # Drop any keys that don't actually exist in the models config so
        # ``_resolve_model_id`` never KeyErrors on a typo'd fallback.
        return [key for key in chain if key in self._models_config]

    async def chat(
        self,
        agent: AgentName,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **kwargs,
    ) -> str:
        """Route a chat request for an agent to the appropriate model.

        Falls back through the configured chain on:
        - over-budget models
        - missing provider credentials (ProviderUnavailable)
        - upstream LLM errors (LLMError)
        """
        chain = self._get_model_chain(agent)
        if not chain:
            raise BudgetExhausted(
                f"No valid models configured for {agent.value}: "
                f"check `agents.{agent.value}.model` / fallback list in config/agents.yaml"
            )
        last_error: Exception | None = None

        for model_key in chain:
            if not self._budget.is_available(model_key):
                log.warning("Model %s over budget, trying fallback", model_key)
                continue

            model_id = self._resolve_model_id(model_key)
            try:
                result = await self._client.chat(
                    model=model_id, messages=messages,
                    temperature=temperature, max_tokens=max_tokens, **kwargs,
                )
                self._budget.record_call(model_key)
                return result
            except ProviderUnavailable as e:
                last_error = e
                log.warning(
                    "Model %s provider unavailable (%s); trying fallback",
                    model_key, e,
                )
                continue
            except LLMError as e:
                last_error = e
                log.warning("Model %s failed (%s); trying fallback", model_key, e)
                continue

        raise BudgetExhausted(
            f"All models exhausted for {agent.value}: tried {chain}; "
            f"last_error={last_error}"
        )

    def get_budget_summary(self) -> dict[str, str]:
        return self._budget.get_summary()

    async def close(self) -> None:
        await self._client.close()
