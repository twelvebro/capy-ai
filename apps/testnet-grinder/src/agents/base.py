"""BaseAgent — abstract base class for all PHANTOM agents."""

from __future__ import annotations

import abc
from datetime import datetime
from pathlib import Path
from typing import Any

from src.llm.model_router import ModelRouter
from src.utils.config import PROJECT_ROOT, WIKI_DIR
from src.utils.cycle_format import append_cycle_log
from src.utils.logger import get_logger
from src.utils.time import utc_now
from src.utils.types import AgentName, CycleReport


class BaseAgent(abc.ABC):
    """Abstract base class that all PHANTOM agents inherit from.

    Provides:
    - LLM access via ModelRouter (auto-selects correct model + fallback)
    - Wiki access (read/write)
    - System prompt loading from AGENT.md
    - Cycle lifecycle (setup → run → teardown → report)
    - Structured logging
    """

    agent_name: AgentName

    def __init__(self, router: ModelRouter, **shared_tools):
        self._router = router
        self._log = get_logger(f"agent.{self.agent_name.value}")
        self._cycle_start: datetime | None = None
        self._llm_calls = 0
        self._actions = 0
        self._errors: list[str] = []

        # Shared tools injected by orchestrator
        self.browser = shared_tools.get("browser")
        self.memory = shared_tools.get("memory")
        self.rpc = shared_tools.get("rpc")
        self.notifier = shared_tools.get("notifier")
        self.strategy = shared_tools.get("strategy")
        self.wallet_manager = shared_tools.get("wallet_manager")
        self.faucet = shared_tools.get("faucet")

    @property
    def log(self):
        return self._log

    # --- LLM Access ---

    async def llm_chat(
        self,
        user_message: str,
        system_prompt: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """Send a chat completion request using this agent's assigned model."""
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_message})

        result = await self._router.chat(
            agent=self.agent_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        self._llm_calls += 1
        return result

    # --- Wiki Access ---

    def wiki_read(self, relative_path: str) -> str | None:
        """Read a wiki page. Returns None if not found."""
        path = WIKI_DIR / relative_path
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def wiki_write(self, relative_path: str, content: str) -> None:
        """Write content to a wiki page (create dirs if needed)."""
        path = WIKI_DIR / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self._log.info("Wiki write: %s (%d chars)", relative_path, len(content))

    def wiki_append(self, relative_path: str, content: str) -> None:
        """Append content to a wiki page."""
        path = WIKI_DIR / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n" + content)

    def wiki_exists(self, relative_path: str) -> bool:
        return (WIKI_DIR / relative_path).exists()

    def wiki_list(self, relative_dir: str) -> list[str]:
        path = WIKI_DIR / relative_dir
        if not path.exists():
            return []
        return [f.name for f in path.glob("*.md")]

    # --- System Prompt ---

    def load_system_prompt(self) -> str:
        """Load the agent's AGENT.md as system prompt.

        Looks for `agents/<name>/AGENT.md` under the project root. The
        old code looked under `docs/agents/...` which never existed.
        """
        agent_dir = PROJECT_ROOT / "agents" / self.agent_name.value
        agent_md = agent_dir / "AGENT.md"

        if agent_md.exists():
            content = agent_md.read_text(encoding="utf-8")
            lines = content.split("\n")
            key_lines = []
            for line in lines:
                if any(kw in line.lower() for kw in [
                    "mission", "role", "can decide", "must escalate",
                    "never", "always", "output", "priority",
                ]):
                    key_lines.append(line.strip())
            return " ".join(key_lines[:15])

        # Phantom-wide fallback: the orchestrator's AGENT.md applies
        # to every agent if there's no per-agent override.
        phantom_md = PROJECT_ROOT / "agents" / "phantom" / "AGENT.md"
        if phantom_md.exists():
            return phantom_md.read_text(encoding="utf-8")[:2000]

        return (
            f"You are the {self.agent_name.value} agent in the PHANTOM "
            "testnet grinder system."
        )

    # --- Cycle Lifecycle ---

    async def run_cycle(self, **kwargs) -> CycleReport:
        """Execute a full agent cycle with lifecycle management."""
        self._cycle_start = utc_now()
        self._llm_calls = 0
        self._actions = 0
        self._errors = []

        self._log.info("Cycle started")

        try:
            result = await self._execute(**kwargs)
        except Exception as e:
            self._errors.append(str(e))
            self._log.error("Cycle failed: %s", e, exc_info=True)
            result = {}

        finished = utc_now()
        duration = (finished - self._cycle_start).total_seconds()
        self._log.info(
            "Cycle done: %.1fs, %d actions, %d LLM calls, %d errors",
            duration, self._actions, self._llm_calls, len(self._errors),
        )

        return CycleReport(
            agent=self.agent_name,
            started_at=self._cycle_start,
            finished_at=finished,
            actions_taken=self._actions,
            errors=self._errors,
            llm_calls=self._llm_calls,
            notes=result.get("notes", ""),
        )

    @abc.abstractmethod
    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Agent-specific cycle logic. Must be implemented by subclass.

        Returns dict with optional keys:
        - actions_taken: int
        - notes: str
        """
        ...

    # --- Wiki Log ---

    def log_to_wiki(self, action: str, subject: str, details: str = "") -> None:
        """Append an entry to wiki/log.md."""
        now = utc_now().strftime("%Y-%m-%d %H:%M")
        entry = f"\n## [{now}] {action} | {subject}"
        if details:
            entry += f"\n- {details}"
        self.wiki_append("log.md", entry)

    def cycle_log(
        self, output: str, next_step: str = "", upgrade: str = ""
    ) -> None:
        """Append a SUPERAGENT-style 3-block summary to wiki/cycle-log.md.

        Use from `_execute` (or after it) when the cycle produced a
        meaningful result. Output is the user-visible deliverable.
        """
        append_cycle_log(
            agent=self.agent_name.value,
            output=output,
            next_step=next_step,
            upgrade=upgrade,
        )
