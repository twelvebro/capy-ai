"""Structured error types for PHANTOM.

Replace bare `Exception` catches with these where domain semantics matter.
"""

from __future__ import annotations


class PhantomError(Exception):
    """Base class for all PHANTOM-specific errors."""


# --- LLM ---

class LLMError(PhantomError):
    """Generic LLM-side error (HTTP, network, bad response)."""


class ProviderUnavailable(LLMError):
    """The selected provider has no credentials configured."""


class BudgetExhausted(LLMError):
    """All models in the agent's fallback chain are over budget."""


# --- Wallet / Chain ---

class WalletError(PhantomError):
    """Wallet operation failed (unlock, sign, network switch)."""


class RpcError(PhantomError):
    """RPC call failed after all retries / fallback URLs."""


# --- Browser ---

class BrowserError(PhantomError):
    """Browser harness failed (launch, navigation, selector miss)."""


class SelectorMiss(BrowserError):
    """A required selector did not appear in time."""


# --- Strategy ---

class StrategyError(PhantomError):
    """Strategy decision could not be made (insufficient data, bad state)."""
