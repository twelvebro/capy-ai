"""Helpers for loading the active target profile.

The repo used to hard-code a single target. These helpers
normalize the newer `targets.*` schema while preserving compatibility
with the legacy `games.*` layout.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from src.utils.config import load_config


class TargetConfigError(ValueError):
    """Raised when the active target profile is not runnable."""


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_dicts(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def _legacy_game_to_target(game_id: str, game_cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "display_name": game_cfg.get("display_name", game_id.replace("-", " ").title()),
        "capabilities": {
            "health": True,
            "pve": bool(game_cfg.get("pve")),
            "pvp": bool(game_cfg.get("pvp")),
            "quests": bool(game_cfg.get("quests")),
            "social": bool(game_cfg.get("quests", {}).get("social_enabled")),
        },
        "pages": {"home": game_cfg.get("url", "")},
        "network": game_cfg.get("network"),
        "resource": {
            "token_address": game_cfg.get("token_address"),
            "agent_address": game_cfg.get("agent_address"),
            "balance_keys": ["resource_balance", "game_token_balance", "micro_balance"],
            "symbol": game_cfg.get("symbol", "TEST"),
        },
        "activities": {
            "pve": game_cfg.get("pve", {}),
            "pvp": game_cfg.get("pvp", {}),
            "quests": game_cfg.get("quests", {}),
        },
    }


def get_active_target_config(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    agent_cfg = cfg.get("agent", {})
    active_target = agent_cfg.get("active_target") or agent_cfg.get("active_game")

    targets_cfg = cfg.get("targets", {})
    defaults = targets_cfg.get("defaults", {})
    catalog = targets_cfg.get("catalog", {})
    target_cfg = deepcopy(catalog.get(active_target, {}))

    if not target_cfg and active_target:
        legacy_game = cfg.get("games", {}).get(active_target)
        if legacy_game:
            target_cfg = _legacy_game_to_target(active_target, legacy_game)

    merged = _merge_dicts(defaults, target_cfg)
    merged.setdefault("id", active_target or "unconfigured")
    merged.setdefault("display_name", merged["id"].replace("-", " ").title())
    merged.setdefault("target_type", merged.get("kind", "testnet"))
    merged.setdefault("chain_family", "evm")
    merged.setdefault("capabilities", {})
    merged.setdefault("pages", {})
    merged.setdefault("selectors", {})
    merged.setdefault("activities", {})
    merged.setdefault("resource", {})
    merged.setdefault("social", {})
    return merged


def get_target_type(target_cfg: dict[str, Any]) -> str:
    return target_cfg.get("target_type") or target_cfg.get("kind", "testnet")


def get_target_capabilities(target_cfg: dict[str, Any]) -> dict[str, bool]:
    capabilities = target_cfg.get("capabilities", {})
    return {
        key: bool(value)
        for key, value in capabilities.items()
    }


def has_target_capability(target_cfg: dict[str, Any], capability: str) -> bool:
    return get_target_capabilities(target_cfg).get(capability, False)


def get_target_page(
    target_cfg: dict[str, Any],
    page_name: str,
    default: str = "",
) -> str:
    return target_cfg.get("pages", {}).get(page_name) or default


def get_target_home_url(target_cfg: dict[str, Any]) -> str:
    return (
        get_target_page(target_cfg, "home")
        or target_cfg.get("url", "")
        or ""
    )


def get_target_selector(
    target_cfg: dict[str, Any],
    *path: str,
    default: str = "",
) -> str:
    current: Any = target_cfg.get("selectors", {})
    for segment in path:
        if not isinstance(current, dict):
            return default
        current = current.get(segment)
    return current if isinstance(current, str) else default


def get_target_stat_names(target_cfg: dict[str, Any]) -> list[str]:
    stat_names = (
        target_cfg.get("activities", {})
        .get("pvp", {})
        .get("stat_names", [])
    )
    return [str(name) for name in stat_names if name]


def get_target_flow_value(
    target_cfg: dict[str, Any],
    activity: str,
    key: str,
    default: Any = None,
) -> Any:
    return (
        target_cfg.get("activities", {})
        .get(activity, {})
        .get(key, default)
    )


def get_effective_schedule_config(
    base_schedule: dict[str, Any] | None,
    target_cfg: dict[str, Any],
) -> dict[str, Any]:
    return _merge_dicts(base_schedule or {}, target_cfg.get("schedule", {}))


def get_resource_balance(
    wallet_state: dict[str, Any] | None,
    target_cfg: dict[str, Any],
    default: float = 0.0,
) -> float:
    if not wallet_state:
        return default

    resource_cfg = target_cfg.get("resource", {})
    balance_keys = resource_cfg.get("balance_keys") or [
        resource_cfg.get("balance_key"),
        "resource_balance",
        "game_token_balance",
        "micro_balance",
    ]

    for key in balance_keys:
        if key and wallet_state.get(key) is not None:
            return float(wallet_state[key])
    return default


def validate_target_config(
    target_cfg: dict[str, Any],
    cfg: dict[str, Any] | None = None,
) -> list[str]:
    cfg = cfg or load_config()
    errors: list[str] = []

    if not target_cfg.get("id") or target_cfg.get("id") == "unconfigured":
        errors.append("No active target is configured.")

    if not target_cfg.get("enabled", False):
        errors.append("Active target is disabled. Set `enabled: true` on a real target profile.")

    chain_family = target_cfg.get("chain_family", "evm")
    if chain_family != "evm":
        errors.append(
            f"Unsupported chain family `{chain_family}` for current runtime; only `evm` is implemented."
        )

    network = target_cfg.get("network") or cfg.get("agent", {}).get("active_network")
    if not network:
        errors.append("Active target has no network configured.")
    elif network not in cfg.get("networks", {}):
        errors.append(f"Target network `{network}` is missing from `networks` config.")

    home_url = get_target_home_url(target_cfg)
    capabilities = get_target_capabilities(target_cfg)

    if capabilities.get("pve"):
        if not home_url:
            errors.append("PvE target requires `pages.home`.")
        if not target_cfg.get("activities", {}).get("pve", {}).get("zones"):
            errors.append("PvE target requires at least one configured zone.")
        if not get_target_selector(target_cfg, "pve", "entry"):
            errors.append("PvE target requires `selectors.pve.entry`.")
        if not get_target_selector(target_cfg, "pve", "result_screen"):
            errors.append("PvE target requires `selectors.pve.result_screen`.")

    if capabilities.get("pvp"):
        if not home_url:
            errors.append("PvP target requires `pages.home`.")
        if not get_target_selector(target_cfg, "pvp", "entry"):
            errors.append("PvP target requires `selectors.pvp.entry`.")
        if not get_target_selector(target_cfg, "pvp", "queue"):
            errors.append("PvP target requires `selectors.pvp.queue`.")
        if not get_target_selector(target_cfg, "pvp", "result_screen"):
            errors.append("PvP target requires `selectors.pvp.result_screen`.")
        if not get_target_stat_names(target_cfg):
            errors.append("PvP target requires at least one configured `stat_names` entry.")

    if capabilities.get("quests"):
        if not (get_target_page(target_cfg, "quests") or home_url):
            errors.append("Quest-enabled target requires `pages.quests` or `pages.home`.")
        if not get_target_selector(target_cfg, "quests", "item"):
            errors.append("Quest-enabled target requires `selectors.quests.item`.")
        if not get_target_selector(target_cfg, "quests", "claim"):
            errors.append("Quest-enabled target requires `selectors.quests.claim`.")

    if capabilities.get("social"):
        handle = target_cfg.get("social", {}).get("handle", "").strip("@")
        if not handle:
            errors.append("Social-enabled target requires `social.handle`.")

    return errors


def ensure_valid_target_config(
    target_cfg: dict[str, Any],
    cfg: dict[str, Any] | None = None,
) -> None:
    errors = validate_target_config(target_cfg, cfg)
    if errors:
        raise TargetConfigError("Invalid active target profile:\n- " + "\n- ".join(errors))
