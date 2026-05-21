"""Quick verification that all PHANTOM components load correctly."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("=== PHANTOM Installation Verification ===\n")

# 1. Types
from src.utils.types import AgentName, CycleReport
print(f"[OK] Types: {[a.value for a in AgentName]}")

# 2. Config
from src.utils.config import load_config, load_agents_config, load_schedule_config
cfg = load_agents_config()
print(f"[OK] Models: {list(cfg.get('models', {}).keys())}")
sched = load_schedule_config()
print(f"[OK] Cycles: {list(sched.get('cycles', {}).keys())}")

# 3. LLM (multi-provider)
from src.llm.providers import PROVIDERS, split_model_id, MultiProviderClient
from src.llm.client import LLMClient
from src.llm.model_router import ModelRouter
print(f"[OK] LLM providers: {sorted(PROVIDERS.keys())}")
print("[OK] LLMClient + MultiProviderClient + ModelRouter loaded")

# 4. Memory
from src.memory.sqlite import MemoryBackend
print("[OK] MemoryBackend loaded")

# 5. Strategy
from src.strategy.engine import StrategyEngine
from src.strategy.meta import MetaAnalyzer
from src.strategy.audit import SelfAudit
print("[OK] StrategyEngine + MetaAnalyzer + SelfAudit loaded")

# 5b. Research
from src.research.methodology import MethodologyFinder
print("[OK] MethodologyFinder loaded")

# 6. Agents
from src.agents import (
    GrinderAgent, FighterAgent, QuesterAgent,
    WatcherAgent, SocializerAgent,
)
print("[OK] All 5 agents loaded")

# 7. Orchestrator
from src.orchestrator import PhantomOrchestrator, PhantomScheduler, TelegramInterface
print("[OK] Orchestrator + Scheduler + Telegram loaded")

# 8. Tools
from src.tools.browser import BrowserHarness
from src.tools.rpc import RpcClient
from src.tools.notifier import TelegramNotifier
from src.tools.faucet import FaucetClaimer
from src.tools.wallet_manager import WalletManager
print("[OK] All tools loaded")

# 9. v2.1 utilities
from src.utils.errors import (
    PhantomError, LLMError, BudgetExhausted, ProviderUnavailable,
    WalletError, RpcError, BrowserError, StrategyError,
)
from src.utils.retry import async_retry
from src.utils.cycle_format import format_cycle_log, append_cycle_log
from src.utils.debug import build_debug_payload
from src.utils.wallet_security import write_keystore, read_keystore
print("[OK] utils.errors + retry + cycle_format + debug + wallet_security loaded")

# 10. Tests
import unittest
loader = unittest.TestLoader()
suite = loader.discover("tests")
runner = unittest.TextTestRunner(verbosity=0)
result = runner.run(suite)
print(
    f"\n[OK] Tests: {result.testsRun} run, "
    f"{len(result.failures)} failures, {len(result.errors)} errors"
)

print("\n=== PHANTOM v2.8.0 — Ready ===")
