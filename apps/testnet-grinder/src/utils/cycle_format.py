"""SUPERAGENT-style cycle log formatter.

Wraps an agent cycle result into the SUPERAGENT 3-block format and
appends it to the wiki. Optional — agents call `wiki_cycle_log` from
their `_execute` return path if they want machine-readable summaries.

Format:
    [OUTPUT]  → what was delivered (1 line, factual)
    [NEXT]    → immediate next action / what to watch
    [UPGRADE] → optional 1-line improvement note (omit if none)
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.utils.config import WIKI_DIR
from src.utils.time import utc_now


def format_cycle_log(
    *,
    agent: str,
    output: str,
    next_step: str = "",
    upgrade: str = "",
    ts: datetime | None = None,
) -> str:
    """Return a single SUPERAGENT-style log block."""
    ts = ts or utc_now()
    stamp = ts.strftime("%Y-%m-%d %H:%M UTC")
    parts = [f"## [{stamp}] {agent}", f"[OUTPUT] → {output.strip()}"]
    if next_step:
        parts.append(f"[NEXT]   → {next_step.strip()}")
    if upgrade:
        parts.append(f"[🔧 UPGRADE] → {upgrade.strip()}")
    return "\n".join(parts) + "\n"


def append_cycle_log(
    *,
    agent: str,
    output: str,
    next_step: str = "",
    upgrade: str = "",
    relative_path: str = "cycle-log.md",
) -> None:
    """Append a formatted cycle log entry to the wiki."""
    block = format_cycle_log(
        agent=agent, output=output, next_step=next_step, upgrade=upgrade
    )
    path = WIKI_DIR / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n" + block)
