"""x3-style debug payload generator (SUPERAGENT integration).

When an unrecoverable error happens, build a structured payload that
lets a human (or an LLM in debug mode) reason about it: recent actions,
last errors, current wallet state, last screenshot path. Intentionally
compact so it fits in a Telegram message + context window.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from src.utils.config import DATA_DIR
from src.utils.time import utc_now


SCREENSHOTS_DIR = DATA_DIR / "screenshots"


async def build_debug_payload(memory, *, recent_actions: int = 5) -> dict[str, Any]:
    """Snapshot the system state for debugging.

    `memory` is a `MemoryBackend` instance.
    """
    last_match: list[dict] = []
    recent_errors: list[dict] = []
    wallet_state: dict | None = None

    try:
        last_match = await memory.get_recent_matches(limit=recent_actions)
    except Exception:
        pass

    try:
        recent_errors = await memory.get_recent_errors(hours=24)
    except Exception:
        pass

    try:
        wallet_state = await memory.get_latest_wallet_state()
    except Exception:
        pass

    # Most recent screenshot, if any.
    last_screenshot: str | None = None
    if SCREENSHOTS_DIR.exists():
        shots = sorted(
            SCREENSHOTS_DIR.glob("*.png"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if shots:
            last_screenshot = str(shots[0])

    return {
        "timestamp": utc_now().isoformat(),
        "recent_actions": last_match,
        "recent_errors": recent_errors[:5],
        "wallet_state": wallet_state,
        "last_screenshot": last_screenshot,
    }


def format_payload_for_alert(payload: dict[str, Any]) -> str:
    """Render the payload as a compact Telegram-friendly Markdown block."""
    wallet = payload.get("wallet_state") or {}
    errs = payload.get("recent_errors") or []
    actions = payload.get("recent_actions") or []

    lines = ["🛠 *PHANTOM Debug Payload*"]
    lines.append(f"ts: `{payload.get('timestamp')}`")
    lines.append(
        f"ETH: {wallet.get('eth_balance', 0):.4f} | "
        f"reserve: {(wallet.get('reserve_pct') or 0):.1%}"
    )
    if errs:
        lines.append(f"errors (24h): {len(errs)}")
        for e in errs[:3]:
            msg = (e.get("message") or "")[:80]
            lines.append(f"  · {e.get('error_type', '?')}: {msg}")
    if actions:
        lines.append(f"recent: {len(actions)}")
        for a in actions[:3]:
            lines.append(
                f"  · {a.get('match_type', '?')}/"
                f"{a.get('result', '?')} z={a.get('zone') or '-'}"
            )
    shot = payload.get("last_screenshot")
    if shot:
        lines.append(f"screenshot: `{Path(shot).name}`")
    return "\n".join(lines)


def dump_payload_json(payload: dict[str, Any]) -> str:
    """Serialize the payload to JSON (default=str for datetimes)."""
    return json.dumps(payload, indent=2, default=str)
