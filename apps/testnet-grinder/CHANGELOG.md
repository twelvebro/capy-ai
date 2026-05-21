## v2.8.0 — audit hardening + SUPERAGENT hooks (2026-05-21)

Broad audit pass on the v2.7 source. Twelve real bugs fixed (memory day
boundary, watcher reserve false-alarm, browser headless override, RPC
URL deduplication, model router fallback typo crash, mid-function
asyncio import, fragile keyword-extracted system prompt, etc.), thirteen
design improvements applied, and three new Telegram commands wired up.
Full AUDIT.md addendum lives alongside this file.

### Added
- weekly `SelfAudit` cycle registered in the scheduler (default
  `30 0 * * 1` UTC, overridable via `cycles.audit.cron`)
- `/audit`, `/debug`, `/jobs`, `/social` Telegram commands surfacing the
  x1 audit, x3 debug payload, scheduler view, and on-demand social
  cycle
- `BrowserHarness` stealth script now also masks navigator.plugins,
  navigator.languages, WebGL vendor/renderer, and the
  permissions.query API
- target profiles for `governance` and `infrastructure` flavours so
  non-GameFi onboarding has a starting template
- `agents/phantom/MEMORY.md` realigned with the actual SQLite schema
  (the old document described tables and columns that didn't exist in
  code)
- 15 new unit tests covering day boundaries, the watcher reserve
  skip-when-supply-zero behaviour, ModelRouter fallback filtering, the
  audit cycle registration, and the new orchestrator command surface

### Changed
- `MemoryBackend.get_matches_today` / `get_quests_today` now use an
  explicit half-open UTC interval `[start, start + 1d)` instead of
  lexicographic date-string comparison
- `BrowserHarness` honours `browser.headless` whenever no extension is
  configured, logs an explicit override when an extension forces headed
  mode, and accepts a per-target browser override dict
- `ModelRouter` silently drops unknown fallback keys (no more KeyError
  on a typo) and catches `LLMError` instead of the broader
  `RuntimeError`
- `WatcherAgent` skips the reserve threshold check entirely when
  `total_supply == 0` or `token_balance == 0`, so a fresh wallet on a
  not-yet-minted target stops spamming 🚨 alerts
- `GrinderAgent` / `FighterAgent` / `QuesterAgent` / `SocializerAgent`
  guard every selector lookup, screenshot the failure point, and return
  a structured `notes` line instead of silently hanging on a missing UI
  element
- `setup_wallet.py` prompts for a real password in `--legacy-plaintext`
  mode (the old behaviour generated a random `secrets.token_urlsafe`
  that the operator could never remember) and `chmod 0600`'s the
  resulting `.env`
- `scripts/install_metamask.sh` is now idempotent, accepts
  `METAMASK_DOWNLOAD_URL` / `METAMASK_VERSION` env overrides, falls
  back to a cached `/tmp/metamask.zip`, flattens nested archives, and
  verifies `manifest.json` before exiting success
- `scripts/deploy.sh` and `scripts/setup_ssh_pubkey.sh` no longer hard
  code `testnet@192.168.1.9`; both refuse to run with placeholder
  hostnames
- `BaseAgent.load_system_prompt` returns the agent's `AGENT.md` verbatim
  (capped at 4 KB) instead of the fragile keyword-filtered excerpt
- Telegram interface lifts the mid-function `import asyncio` to module
  scope, tracks the poll task for clean shutdown, and warns loudly when
  `TELEGRAM_CHAT_ID` is missing (every incoming message would otherwise
  be silently rejected)
- `pyproject.toml` / `requirements.txt` drop the dead `web3[async]`
  extra; web3 7+ ships async support natively
- `config/config.yaml` corrects the `security.wallet_encryption` claim
  from the inaccurate `aes-256-gcm` to the actually-shipped
  `web3-secret-storage-v3` (aes-128-ctr + scrypt)

### Fixed
- false CRITICAL reserve alert when onboarding a wallet against a token
  with zero supply or zero holder balance
- silent no-op when `result_screen` / `boss_fight` selectors fail to
  appear (now returns explicit `notes`, screenshots the failure)
- `ModelRouter.chat` raising `BudgetExhausted` with `last_error=None`
  when every chain entry was a typo
- `BrowserHarness` ignoring `browser.headless` (now respects it unless
  an extension is loaded, with a loud log line when overridden)
- hermes-skills SKILL.md docs referencing zone names from an old
  single-project case study (now target-agnostic with explicit
  placeholder shape)
- `MEMORY.md` describing tables and columns the SQLite backend never
  created

## v2.7.0 — broad-spectrum R&D methodology archetypes (2026-05-21)

### Added
- governance, marketplace, infrastructure, and identity/reputation methodology heuristics
- interaction traits in executor blueprints so Executor can distinguish stateful, async-proof, snapshot-sensitive, or capital-locking flows
- extra tests covering non-GameFi targets like governance and infrastructure usage

### Changed
- R&D framing is now explicitly cross-testnet rather than leaning on GameFi as the default mental model
- supplied-target analysis now spans gameplay, quests, DeFi, governance, marketplace, infra, identity, and social flows

## v2.6.0 — sharper R&D executor methodology handoff (2026-05-21)

### Added
- execution blueprints that translate R&D findings into executor workstreams, validation steps, selector priorities, interaction traits, and risk flags
- surface classification for web-app, mobile-app, and mixed interaction models
- richer methodology heuristics across gameplay, governance, marketplace, infrastructure, identity, DeFi, and mobile flows

### Changed
- R&D methodology synthesis now produces executor-facing guidance for operator-supplied targets instead of only ranked labels
- GameFi-like targets now get explicit scene-transition, inventory, cooldown, and wallet-interaction guidance

## v2.5.0 — smarter R&D methodology analysis (2026-05-21)

### Added
- `src/research/methodology.py` for signal extraction, hypothesis ranking, surface classification, and executor blueprint generation
- tests covering search query generation, methodology synthesis, and GameFi/mobile executor planning

### Changed
- R&D skill now behaves like a supplied-target methodology analyst, not a simple link collector

## v2.4.0 — fail-fast target validation (2026-05-21)

### Changed
- active target config is now validated before browser/tool startup, so blank templates fail loudly instead of running as silent no-ops
- runtime network selection is now taken from the active target profile and passed into RPC/faucet tools
- scheduler can now accept merged per-target schedule overrides

### Fixed
- new target onboarding no longer silently succeeds with missing home URL, missing stat names, or disabled template profiles

## v2.3.0 — capability-gated target runtime (2026-05-21)

### Changed
- added target capability flags (`pve`, `pvp`, `quests`, `social`) so agent registration and scheduler wiring follow the active profile
- added target flow settings for PvE (`scenario_steps`, `boss_round_limit`) and configurable PvP stat names
- main runtime now logs active target type and chain family

### Fixed
- removed remaining hidden gameplay assumptions from runtime setup by not spawning unsupported agents/cycles

## v2.2.0 — generic target refactor (2026-05-21)

### Changed
- runtime target selection moved to `config/config.yaml` via `targets.defaults` + `targets.catalog`
- removed hard-coded project URL / selector / social handle usage from core agents
- default configuration is now `generic-evm-template`, not a live single-project target

### Fixed
- `WatcherAgent` now stores the configured target resource balance for downstream strategy decisions
- social scheduler now respects the configured interval

# PHANTOM v2.1 — Changelog

## Summary

v2.0 → v2.1 is a structural cleanup + capability layer:
- Removed ~30 dead/duplicate source files.
- Added multi-provider LLM client (Anthropic native, OpenAI, OpenRouter, Groq, DeepSeek, Kimi, OpenCode Go).
- Added encrypted wallet keystore (v3) — `WALLET_PRIVATE_KEY` no longer required in `.env`.
- Added structured error types, async retry, RPC URL fallback, decimal-correct token balances.
- Added x1-style self-audit (`src/strategy/audit.py`) and x3-style debug payload (`src/utils/debug.py`).
- Added SUPERAGENT-style 3-block cycle log (`wiki/cycle-log.md`).
- Fixed system-prompt loader path bug (was reading from never-existing `docs/agents/...`).
- Test suite grew from ~35 → 71 tests.

## Deleted (dead parallel stack)

These were the v1 stack, abandoned when the project migrated to the Hermes-style `main.py` entry point. Nothing in the active code path imported them.

| Path | Reason |
|------|--------|
| `daemon.py` (root, 307 lines) | Superseded by `main.py` |
| `automation/daemon.py`, `health_check.py`, `scheduler.py` | Stub placeholders with no integration |
| `src/core/{config,logger,memory}.py` | Replaced by `src/utils/{config,logger}.py` + `src/memory/sqlite.py` |
| `src/browser/{actions,harness}.py` | Replaced by `src/tools/browser.py` |
| `src/wallet/{faucet,manager,rpc}.py` | Replaced by `src/tools/{faucet,wallet_manager,rpc}.py` |
| `src/game/{mint,pve,pvp,quests}.py` | Replaced by `src/agents/{grinder,fighter,quester}.py` |
| `src/social/twitter.py` | Replaced by `src/agents/socializer.py` |
| `src/monitor/{health,leaderboard}.py` | Replaced by `WatcherAgent` |
| `src/notify/telegram.py` | Replaced by `src/tools/notifier.py` + `src/orchestrator/telegram_interface.py` |
| `config/env.example` | Duplicate of `config/.env.example` (kept the dotfile) |

## Archived (kept under `archive/exploration/`)

30+ ad-hoc test scripts at root (`test_phase*.py`, `test_curve*.py`, `test_fight*.py`, etc.) and four exploration utilities (`explore.py`, `explore_live.py`, `intercept_api.py`, `discover_contracts.py`). Useful for debugging but not part of the runtime; moved out of the active tree to stop polluting CI / packaging.

## Added

### Multi-provider LLM (`src/llm/providers.py`)

- `MultiProviderClient` dispatches on the model-id prefix.
- Supported: `anthropic/`, `openai/`, `openrouter/`, `groq/`, `deepseek/`, `moonshot/`, `opencode/` (default), legacy `kr/` aliased to opencode.
- Anthropic uses the native Messages API (`x-api-key`, `anthropic-version` header, top-level `system` field).
- Per-provider httpx clients reused across calls.
- Missing API key → `ProviderUnavailable` → ModelRouter falls back.
- 12 new unit tests.

### Encrypted wallet (`src/utils/wallet_security.py`)

- v3 keystore (Web3 Secret Storage / scrypt) via `eth_account.Account.encrypt`.
- New `setup_wallet.py --keystore` (default) and `--import-from stdin` (avoid argv leakage).
- `--legacy-plaintext` opt-in to keep the old `WALLET_PRIVATE_KEY` flow working.
- `.env.example` updated: `WALLET_KEYSTORE_PATH` + `WALLET_PASSWORD` replace `WALLET_PRIVATE_KEY`.

### Resilience layer

- `src/utils/errors.py` — `PhantomError` hierarchy: `LLMError`, `BudgetExhausted`, `ProviderUnavailable`, `WalletError`, `RpcError`, `BrowserError`, `SelectorMiss`, `StrategyError`.
- `src/utils/retry.py` — `async_retry` decorator (exponential backoff + jitter, no extra deps).
- `src/tools/rpc.py` rewrite:
  - Multi-URL failover (uses every URL in `config.networks.<net>.rpc_urls`).
  - `@async_retry` on every read.
  - `get_token_balance` now returns a decimal-corrected float.
  - `get_token_decimals` cached per token.

### Audit + debug protocols (SUPERAGENT integration)

- `src/strategy/audit.py` — `SelfAudit(memory).run(hours=24)`:
  - Layer 1: output quality (matches in window).
  - Layer 2: execution stability (error rate).
  - Layer 3: wallet posture (gas + reserve).
  - Layer 4: loss streaks.
  - Returns structured `AuditReport` with severity-weighted health score.
- `src/utils/debug.py` — `build_debug_payload(memory)` produces a compact snapshot (recent matches, errors, wallet, last screenshot) for human/LLM review.
- `src/utils/cycle_format.py` — SUPERAGENT 3-block format (`[OUTPUT] / [NEXT] / [🔧 UPGRADE]`); agents call `self.cycle_log(...)` to append to `wiki/cycle-log.md`.

### Bug fixes

- `BaseAgent.load_system_prompt()` looked under `DOCS_DIR / "agents" / ...` which never existed. Now looks under `PROJECT_ROOT / "agents" / <name> / "AGENT.md"` with a phantom-wide fallback.
- `WatcherAgent` previously read `WALLET_ADDRESS` via `cfg.get("WALLET_ADDRESS")` which never resolved (the YAML doesn't carry top-level uppercase keys). Now env-first, then `wallet.address`.
- `ModelRouter.chat` raised `RuntimeError` on exhaustion; now raises `BudgetExhausted` so callers can distinguish budget vs. transient errors.
- `scripts/start.sh` was invoking the deleted `daemon.py`; now points at `main.py`.
- `scripts/deploy.sh` excluded `agents/`, `knowledge-base/`, `skills/`, `tools/`, `rtk/` from the rsync; those are required at runtime and now ship.

### Other

- `pyproject.toml` bumped to `2.1.0`.
- `config/agents.yaml` now uses provider-prefixed model IDs with legacy aliases preserved.
- `config/.env.example` enumerates every supported LLM provider's env key.
- `verify_install.py` extended to cover new modules.

## Not changed

- Strategy engine (`src/strategy/engine.py`) — counter-pick map, EV calc, zone selection logic unchanged. Existing 18 tests still pass.
- SQLite schema (`src/memory/sqlite.py`).
- Agent cycle lifecycle in `BaseAgent.run_cycle`.
- Telegram operator commands.
- APScheduler trigger configuration.
- Selectors / UI scraping logic for single-target game flows.
