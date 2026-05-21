## Addendum — v2.8 audit hardening + SUPERAGENT hooks (2026-05-21)

Full audit pass on the v2.7 source. The addendum below records every
finding, the change applied, and where the proof lives. Tests grew from
91 → 106; every existing test still passes.

### TL;DR

| Area | v2.7 state | v2.8 action |
|------|-----------|-------------|
| Memory day boundary | Lexicographic prefix on `YYYY-MM-DD` vs. ISO timestamp | Half-open UTC interval via `_utc_day_bounds`; tests guard yesterday & tomorrow |
| Browser headless flag | YAML setting silently ignored — always `headless=False` | Honours `browser.headless` unless an extension is loaded; logs override explicitly |
| Browser stealth | navigator.webdriver + window.chrome only | Adds navigator.plugins, languages, WebGL vendor/renderer, permissions.query stubs |
| Watcher reserve alert | Triggered CRITICAL whenever supply == 0 (always, pre-mint) | Skips reserve threshold entirely when `total_supply == 0` or holder balance == 0 |
| Agent UI flows | `wait_for_selector` could return None and the cycle kept going | Each agent now guards every selector and returns structured `notes` |
| ModelRouter | Typo'd fallback key crashed with KeyError; caught generic RuntimeError | Filters chain to known keys; catches only `LLMError` |
| Telegram interface | `import asyncio` mid-function; missing `/audit` / `/debug` / `/jobs` | Top-level import, lifecycle-safe poll task, four new commands |
| MetaMask installer | Hard-coded third-party fork URL, not idempotent | Env-overridable URL, idempotent install, manifest verification |
| Deploy scripts | Hard-coded `testnet@192.168.1.9` | `PHANTOM_SSH_HOST` / `PHANTOM_REMOTE_DIR`; refuses placeholders |
| Wallet password (plaintext mode) | Random `secrets.token_urlsafe` written to .env (unrecoverable) | Prompts for a real password with confirmation |
| `.env` permissions | World-readable on default umask | `chmod 0600` after every write |
| Memory schema doc | Described tables/columns code never created | Realigned to the actual SQLite schema |
| Hermes-skills docs | Referenced an old project's zone names | Target-agnostic with placeholder shape |
| Security claim | `aes-256-gcm` (incorrect) | `web3-secret-storage-v3` (aes-128-ctr + scrypt) |
| pyproject / requirements | `web3[async]>=6.0.0` (extra deprecated on 7.x) | `web3>=7.0.0` |
| `load_system_prompt` | Keyword filter chopped real prompts to ~15 lines of fragments | Returns the verbatim AGENT.md, capped at 4 KB |

### Findings (v2.7 → v2.8)

#### F1 — Memory `_today` queries used lexicographic date prefix (HIGH)

`MemoryBackend.get_matches_today` compared `timestamp` to the literal
string `utc_now().strftime("%Y-%m-%d")`. Works *most* of the time because
`"2026-05-21" < "2026-05-21T16:13:49+00:00"` is true lexicographically,
but also returned tomorrow's matches whenever a future-dated row landed
in the DB (clock skew, manual seed, time-travel test). The same trick
leaked into `get_quests_today`.

**Fix:** `_utc_day_bounds(now)` returns `[start_of_day, start_of_next_day)`
as ISO-8601 strings. Both `_today` queries use a half-open interval.
Guards: `tests/test_v28_changes.py::TestMemoryDayBoundary`
(`test_yesterday_match_excluded_from_today` and
`test_tomorrow_timestamp_excluded`).

#### F2 — `BrowserHarness` ignored `browser.headless` (HIGH)

The constructor read `browser.headless`, the `launch_persistent_context`
call hard-coded `headless=False`. Result: ops thought they were running
headless on production VPS, were actually opening a real browser
requiring Xvfb either way. Plus the stealth script was only patching
`navigator.webdriver` + `window.chrome.runtime`, which leaves obvious
fingerprints (empty `plugins`, default WebGL vendor, `permissions.query`
returning `prompt`).

**Fix:** new `effective_headless` property + explicit override log when
an extension forces headed mode, full stealth init script registered on
the `BrowserContext` so it applies before first-party JS on every page.
The extension path is checked for presence; missing extensions log a
warning and the context launches without the
`--disable-extensions-except=...` flags.

#### F3 — `WatcherAgent` spammed CRITICAL alerts pre-mint (HIGH)

`get_wallet_reserve_pct` returns `0.0` when `totalSupply == 0`, and the
old logic interpreted that as "reserve below 3%" → fired the
`🚨 Reserve` Telegram alert on every health cycle while the operator
was still onboarding.

**Fix:** WatcherAgent now reads balance and supply separately, skips the
reserve check when either is zero, and only computes the ratio when both
are positive. Three new tests:
`tests/test_watcher_reserve.py::TestWatcherReserveSkip` cover the zero,
low-reserve, and low-gas cases.

#### F4 — Agents hung silently on missing UI (HIGH)

Each of `grinder.py`, `fighter.py`, `quester.py`, `socializer.py` had
paths where `wait_for_selector` returned `None` and the next call still
tried to extract text from a non-existent element. The cycle would
either raise deep inside Playwright or return a misleading `notes`
string.

**Fix:** every selector lookup now goes through `wait_for_selector`,
`safe_click`, or `extract_text`, and the agent screenshots the failure
before returning a structured `notes` value naming the missing
selector. Empty / unconfigured selectors short-circuit to `False`
instead of being passed to Playwright (which would otherwise interpret
the empty string as a wildcard).

#### F5 — `ModelRouter` chain typos crashed (MEDIUM)

`_resolve_model_id(self._models_config[model_key]["id"])` raises
`KeyError` if any fallback entry isn't a registered model. The old
`except (LLMError, RuntimeError):` swallowed code bugs, which masked the
actual problem.

**Fix:** `_get_model_chain` filters out unknown keys; `chat()` now
catches only `LLMError` and raises `BudgetExhausted` with the full
chain echoed back. Test
`tests/test_v28_changes.py::TestModelRouterChainFiltering` covers the
filtered chain.

#### F6 — Telegram poll task wasn't tracked (MEDIUM)

`asyncio.create_task(self._poll_loop())` was created inside `start()`
with no reference held. Shutdown didn't cancel it, so on hot-reload the
old task would leak. Plus the mid-function `import asyncio` was just
untidy.

**Fix:** module-level `import asyncio`, the task is stored on the
instance and cancelled in `stop()`. Operator-facing `/audit` /
`/debug` / `/jobs` / `/social` commands added.

#### F7 — Hard-coded SSH host in shell scripts (MEDIUM)

`scripts/deploy.sh` rsync'd to `testnet@192.168.1.9` regardless of the
operator. `scripts/setup_ssh_pubkey.sh` referenced the same IP in its
guide text. Anyone copy-pasting the audit's defaults could write to the
wrong box.

**Fix:** both scripts read `PHANTOM_SSH_HOST` / `PHANTOM_REMOTE_DIR`
and abort with an explicit error when the values still look like
placeholders.

#### F8 — `install_metamask.sh` used an unofficial fork (MEDIUM)

The original script downloaded MetaMask from
`nicokant/metamask-chrome-extension`, a third-party mirror. The URL
hardcoded v12.4.1 with no fallback if the release moved or the mirror
went offline.

**Fix:** script defaults to the official `MetaMask/metamask-extension`
GitHub release URL, accepts `METAMASK_DOWNLOAD_URL` /
`METAMASK_VERSION` env overrides, reuses a cached `/tmp/metamask.zip`,
flattens nested archives, and verifies `manifest.json` is present
before declaring success. The script is now idempotent.

#### F9 — Plaintext-mode wallet password was unrecoverable (MEDIUM)

`setup_wallet.py --legacy-plaintext` wrote
`WALLET_PASSWORD=secrets.token_urlsafe(16)` to `.env`. Operators had no
way to know what that value was, so any future keystore migration
required regenerating the wallet.

**Fix:** plaintext mode now prompts the operator for a real password
with confirmation, same input flow as keystore mode. Both modes also
`chmod 0600` the `.env` after writing.

#### F10 — `BaseAgent.load_system_prompt` keyword filter broke prompts (LOW)

The v2.7 implementation grepped the agent markdown for lines matching
`mission|role|never|always|...` and stitched the first 15 hits into a
space-separated string. The actual AGENT.md is already terse — the
filter discarded section headers and code blocks, leaving an
incoherent half-sentence as the system prompt.

**Fix:** return the `AGENT.md` verbatim (capped at 4 KB). The phantom
fallback still applies when the per-agent override doesn't exist.

#### F11 — `MEMORY.md` schema didn't match SQLite (MEDIUM doc-drift)

The document claimed tables like `agent_state`, `match_history.game`,
and `daily_reports.UNIQUE(game, report_date)`. None of those existed in
`src/memory/sqlite.py`. Operators reading the doc would build queries
that returned empty results.

**Fix:** rewrote MEMORY.md to mirror `SCHEMA` exactly, called out the
document as canonical only after-the-fact, and documented the
day-boundary convention in F1.

#### F12 — hermes-skills docs were single-target (MEDIUM doc-drift)

`phantom-pve/SKILL.md` listed zone names from an old project. Anyone
onboarding a different testnet would copy them verbatim and wonder why
`select_zone` returned `airdrop`.

**Fix:** rewrote the three hermes-skills to be target-agnostic, with
placeholder YAML showing the per-target shape.

#### F13 — Wallet encryption claim was wrong (LOW)

`config/config.yaml.security.wallet_encryption` advertised
`aes-256-gcm`. The codebase uses `eth_account.Account.encrypt`, which
is Web3 Secret Storage v3 (aes-128-ctr + scrypt). Truth-in-docs matters
for downstream security review.

**Fix:** the field now reads `web3-secret-storage-v3`, with a SOUL.md
callout explaining the cipher / KDF combo.

#### F14 — `web3[async]` extra deprecated on web3 7.x (LOW)

pip prints `WARNING: web3 7.16.0 does not provide the extra 'async'`
on every install. Async support is now part of web3 core.

**Fix:** dropped the `[async]` suffix from both `pyproject.toml` and
`requirements.txt`.

#### F15 — RPC URL list could double-launch the same client (LOW)

`RpcClient.__init__` accepted `rpc_urls` without dedup. A config that
listed the same endpoint twice would build two `AsyncWeb3` instances
and the failover loop would visit the failing URL twice in a row.

**Fix:** dedup while preserving order in `__init__`.

#### F16 — Audit / debug protocols weren't reachable from Telegram (DESIGN)

SelfAudit + debug payload existed in `src/strategy/audit.py` and
`src/utils/debug.py` but had no operator entry point. The orchestrator
never scheduled them either.

**Fix:** scheduler now registers `audit_cycle` (weekly cron from
`cycles.audit.cron`, default `30 0 * * 1`). Telegram exposes `/audit`
and `/debug`. `PhantomOrchestrator.trigger_audit` returns the score and
pings Telegram with the findings table when any exist.

### Components NOT changed (intentional)

- `StrategyEngine` decision logic — the v2.7 EV / counter-pick / zone
  selection logic is correct given its inputs; the audit found no real
  bug there.
- `MetaAnalyzer` weekly review — same reasoning; report still saves a
  JSON pattern.
- LLM provider list / endpoints — the multi-provider client already
  covers the seven major endpoints; adding Together AI / Google is
  pure feature work.
- Single-account architecture — multi-account farming, hardware-wallet
  signing, and `selectors.yaml` extraction remain on the "open" list
  from v2.1.

### How to verify

```bash
cd apps/testnet-grinder
pip install -r requirements.txt
python verify_install.py            # 106 tests, 0 failures
python -m unittest discover tests   # same suite explicitly
```

The verify script reports `=== PHANTOM v2.8.0 — Ready ===` when
everything imports and the unit suite passes.

### Threat model note (unchanged)

PHANTOM still declares `security.testnet_only: true` and has no
sign-and-send path outside Base Sepolia (chain id 84532). This audit
did not add execution capabilities; it tightened resilience, anti-
detection, and operator UX. Any future move to mainnet must revisit
the threat model end-to-end — HSM signing, transaction simulation
pre-sign, gas-cap enforcement, and a different secret-storage tier.

---

## Addendum — v2.7 broad-spectrum interaction archetypes (2026-05-21)

- R&D methodology analysis now covers governance, marketplace, infrastructure, identity/reputation, and other non-GameFi patterns explicitly.
- Executor blueprints now carry interaction traits so the execution layer can reason about stateful, snapshot-sensitive, async-proof, or capital-locking targets.
- This reduces the risk of overfitting the system to any one target family.

## Addendum — v2.6 sharper R&D executor handoff (2026-05-21)

- Methodology synthesis now generates executor blueprints, not just ranked hypotheses.
- Different target families — gameplay, governance, marketplace, infrastructure, identity, DeFi, web-app, mobile-app, and mixed flows — now produce materially different research tracks, validation steps, selector priorities, and risk flags.
- This closes a real gap between R&D insight and Executor action planning for a supplied target.

## Addendum — v2.5 smarter R&D methodology analysis (2026-05-21)

- Added an explicit methodology-analysis module so R&D can infer likely reward models from noisy signals instead of only following known flows.
- Discovery skill and registry now emphasize evidence collection, hypothesis ranking, validation planning, and executor blueprint handoff.
- Methodology analysis now distinguishes gameplay-progression, mobile-app operations, and other interaction models that materially change executor behavior.

## Addendum — v2.4 fail-fast validation (2026-05-21)

- Active target configuration is now validated before browser startup, preventing silent no-op runs on blank template profiles.
- Runtime network selection now follows the active target profile and is propagated into RPC/faucet tools.
- Scheduler now accepts merged per-target schedule overrides, so onboarding can tune cadence without patching global defaults.

## Addendum — v2.3 capability-gated runtime (2026-05-21)

- Agent registration is now driven by target capabilities, so quest-only or social-only campaigns do not spawn irrelevant PvE/PvP agents.
- PvE flow counts are now configurable (`scenario_steps`, `boss_round_limit`) instead of silently inheriting one legacy combat loop.
- PvP stat extraction now reads configured stat names instead of assuming `VIT/STR/AGI/INT`.
- Main entrypoint now records target type and chain family at startup, making EVM-first scope explicit rather than implicit.

## Addendum — v2.2 generic-target refactor (2026-05-21)

- Removed runtime hard-coding to a single project in `grinder`, `fighter`, `quester`, `socializer`, and `watcher`.
- Introduced `src/utils/targets.py` so active behavior comes from `config/config.yaml`.
- Switched default repo state from a live project profile to `generic-evm-template`.
- Fixed a real execution bug: `WatcherAgent` now persists the target resource balance, so `StrategyEngine.select_zone()` no longer runs from a fake default balance.
- Fixed scheduler drift: `register_social_cycle()` now respects `config/schedule.yaml` instead of always forcing 8 hours.

# PHANTOM — Audit (v2.0 source) + Improvement Plan (v2.1)

Audit dilakukan 2026-05-21 berdasarkan upload `testnet-grinder.zip` (snapshot 2026-05-20). Semua perubahan implementatif sudah diterapkan di tree ini — file ini adalah catatan **mengapa** perubahan itu dilakukan dan **apa yang masih open**.

## TL;DR

| Area | Status v2.0 | Aksi v2.1 |
|------|------------|-----------|
| Dead parallel stack | ~30 file mati (`daemon.py`, `src/core/`, `src/browser/`, `src/wallet/`, `src/game/`, `src/social/`, `src/monitor/`, `src/notify/`, `automation/`) | Dihapus |
| Test sprawl | 33 script `test_*.py` eksplorasi di root | Dipindah ke `archive/exploration/` |
| LLM | Single endpoint (OpenCode Go) | Multi-provider (Anthropic, OpenAI, OpenRouter, Groq, DeepSeek, Kimi, OpenCode) |
| Wallet | Private key plaintext di `.env` | Enkripsi v3 keystore (default), legacy mode opt-in |
| RPC | Single URL, no retry, balance integer bug | Multi-URL fallback, exponential retry, decimal-correct balance |
| Error handling | Generic `Exception` everywhere | Hierarki `PhantomError` (LLM/RPC/Wallet/Browser/Strategy) |
| Audit/debug | Tidak ada | x1 SelfAudit + x3 debug payload + SUPERAGENT 3-block cycle log |
| System-prompt loader | Mengarah ke path yang tidak ada (`docs/agents/...`) | Fixed |
| Watcher wallet addr | Lookup salah | Fixed |
| Tests | ~35 | 71 (lulus semua) |

## Section 1 — Findings (v2.0)

### F1. Dua codebase paralel di satu repo (CRITICAL)

`main.py` (entry point per README) menggunakan stack baru: `src/agents/`, `src/orchestrator/`, `src/tools/`, `src/utils/`, `src/memory/`, `src/strategy/`, `src/llm/`.

`daemon.py` di root menggunakan stack lama: `src/core/`, `src/browser/`, `src/wallet/`, `src/game/`, `src/social/`, `src/monitor/`, `src/notify/`.

Bukti tidak terpakai: `grep -r 'from src.(core|browser|wallet|game|social|monitor|notify)'` hanya menemukan referensi di `daemon.py` itu sendiri dan file-file dalam stack lama. `main.py` tidak menyentuh apapun di sana.

**Risiko:** developer baru salah pilih stack, bug-fix split, deploy script (`scripts/start.sh`) memanggil `daemon.py` yang akan berhenti di-maintain.

**Fix v2.1:** stack lama dihapus, `start.sh` diarahkan ke `main.py`.

### F2. Test sprawl di root (HIGH)

33 file `test_*.py` di root (`test_phase2.py` … `test_phase12_battle.py`, `test_fight*.py`, `test_curve*.py`, dst.) adalah skrip eksplorasi manual ad-hoc — bukan unit test (tidak pakai `unittest`/`pytest`, tidak ada asserts). Akan ikut ter-pickup oleh `pytest` discovery atau membingungkan kontributor baru.

**Fix v2.1:** dipindah ke `archive/exploration/`. Skrip ini tetap dipertahankan karena berguna untuk dev/debug interaktif, tapi out-of-tree.

### F3. LLM single-vendor (HIGH)

`src/llm/client.py` menargetkan OpenCode Go saja. `ModelRouter` punya konsep fallback chain tapi semua fallback memanggil endpoint yang sama → kalau OpenCode Go down, seluruh sistem stop berpikir.

**Fix v2.1:** `src/llm/providers.py` dengan dispatcher per provider:

```python
"anthropic/claude-sonnet-4-5"     → Anthropic Messages API (x-api-key)
"openai/gpt-4o"                   → OpenAI Chat
"openrouter/anthropic/claude-..."  → OpenRouter
"groq/llama-3.3-70b"               → Groq
"deepseek/deepseek-chat"           → DeepSeek
"moonshot/moonshot-v1-128k"        → Kimi
"opencode/kr/claude-sonnet-4.6"   → OpenCode Go
"kr/..." (legacy)                 → routed to opencode/, ID preserved
```

Anthropic adapter handles native Messages-API shape (system prompt top-level, no `role=system` di array messages). Missing API key → `ProviderUnavailable` → router pindah ke fallback berikutnya tanpa crash.

### F4. Wallet plaintext (HIGH)

`setup_wallet.py` v2.0 menulis seed phrase + private key langsung ke `.env`:
```
WALLET_SEED_PHRASE="..."
WALLET_PRIVATE_KEY="0x..."
WALLET_PASSWORD="..."
```

`SOUL.md` mengklaim `wallet_encryption: aes-256-gcm` — tidak ada implementasi.

Juga: `--import-key 0xABCD...` lewat argv → key terlihat di `ps aux` selama proses jalan.

**Fix v2.1:**
- Default: v3 keystore (`eth_account.Account.encrypt`) di `data/keystore.json`, password di `.env` only.
- Mode `--import-from stdin` untuk import tanpa argv leak.
- File mode 0600 di keystore (best-effort `os.chmod`).
- Legacy plaintext masih ada via `--legacy-plaintext` agar tidak breaking.
- 2 unit test untuk roundtrip + wrong-password.

> Catatan: ini bukan bank-grade — testnet defense-in-depth. Mainnet flow harus pakai hardware wallet / kms.

### F5. RPC: single URL, no retry, decimals bug (MEDIUM)

```python
# v2.0
self._w3 = AsyncWeb3(AsyncWeb3.AsyncHTTPProvider(url))  # one URL only
return await contract.functions.balanceOf(...).call()    # integer wei
```

Bug konkret: `get_token_balance` mengembalikan int (smallest units), tapi caller `WatcherAgent` membandingkannya dengan float threshold tanpa decimals adjustment. `reserve_pct` kebetulan benar karena dibagi `totalSupply` (same units), tapi `micro_balance` di `wallet_state` saved as raw → strategy zone-selection lihat balance gigantic angka, salah pilih zona.

**Fix v2.1:** `src/tools/rpc.py` ditulis ulang:
- Konstruktor menerima semua URL di `config.networks.<net>.rpc_urls`, build satu `AsyncWeb3` per URL.
- Semua call melalui `_call_with_failover(action_name, fn)` yang iterasi URL.
- Setiap method dibungkus `@async_retry(attempts=3, base_delay=0.5)`.
- `get_token_decimals()` dipanggil sekali per token, hasil di-cache.
- `get_token_balance` & `get_total_supply` mengembalikan float (decimal-adjusted).
- `get_*_raw` methods tersedia untuk caller yang butuh uint256.

### F6. Error handling generic (MEDIUM)

`except Exception:` di mana-mana, return `0.0` / `None` / `False` tanpa membedakan transient vs. permanen. Caller tidak bisa tahu "do retry" vs. "do failover" vs. "alert human".

**Fix v2.1:** `src/utils/errors.py` dengan `PhantomError` ⊃ `{LLMError, RpcError, WalletError, BrowserError, StrategyError}` + sub-types `ProviderUnavailable`, `BudgetExhausted`, `SelectorMiss`. ModelRouter pakai `BudgetExhausted` untuk membedakan dari `LLMError`.

### F7. `BaseAgent.load_system_prompt` mengarah ke path mati (LOW)

```python
# v2.0
agent_dir = DOCS_DIR / "agents" / self.agent_name.value   # docs/agents/grinder/AGENT.md
```

`DOCS_DIR = PROJECT_ROOT / "docs"` di `utils/config.py`, tapi file aslinya di `agents/phantom/AGENT.md` (project root, bukan `docs/`).

**Fix v2.1:** path digeser ke `PROJECT_ROOT / "agents" / <name> / "AGENT.md"`; fallback ke `agents/phantom/AGENT.md` (sistem-wide identity) kalau per-agent override tidak ada.

### F8. `WatcherAgent.WALLET_ADDRESS` resolution salah (LOW)

```python
# v2.0
wallet_addr = cfg.get("WALLET_ADDRESS") or ""
if not wallet_addr:
    import os
    wallet_addr = os.environ.get("WALLET_ADDRESS", "")
```

`cfg` adalah dict dari `config.yaml` (lowercased nested keys), uppercase `WALLET_ADDRESS` tidak pernah ada di sana.

**Fix v2.1:** env-first lookup, fallback ke `cfg.get("wallet", {}).get("address", "")`.

### F9. Duplicate env example (LOW)

`config/.env.example` dan `config/env.example` hampir identik. **Fix v2.1:** delete `config/env.example`, kept `.env.example`. Rewrite isinya untuk include semua provider env keys.

### F10. Telegram interface uses `import asyncio` mid-function (NIT)

```python
# v2.0 (src/orchestrator/telegram_interface.py:36)
async def start(self) -> None:
    ...
    import asyncio
    asyncio.create_task(self._poll_loop())
```

Bukan bug, tapi messy. **Tidak diubah di v2.1** untuk meminimasi diff — bisa di-clean up nanti.

### F11. Multiple skill registries (NIT)

`skills/REGISTRY.md`, `hermes-skills/phantom/`, `tools/*/TOOL.md` — tiga sistem dokumentasi paralel untuk hal yang sama. Tidak ada konsumernya di runtime (purely human reference).

**v2.1:** dipertahankan apa adanya. Konsolidasi opsional untuk masa depan.

### F12. `extension_path` tidak portable (NIT)

`config.yaml`: `extension_path: "./extensions/metamask-flask"`. Hard-coded, harus diunduh manual via `scripts/install_metamask.sh`. Tidak idempotent (skrip tidak cek apakah sudah ada).

**v2.1:** dipertahankan; perubahan extension management di luar scope audit ini.

## Section 2 — SUPERAGENT components yang diintegrasikan

Dari paket SUPERAGENT (`docs/superagent/v2/openclaw/`), komponen yang **diadopsi sebagai pola implementasi** (bukan sebagai persona/identitas):

| SUPERAGENT module | Adopsi di PHANTOM v2.1 |
|---|---|
| **m7 — AI Builder Multi-Provider** | `src/llm/providers.py` — full multi-provider client (Anthropic native, OpenAI, OpenRouter, Groq, DeepSeek, Kimi, OpenCode Go) dengan auth header / payload shape per provider |
| **x1 — Self-Improve / audit** | `src/strategy/audit.py` — `SelfAudit` dengan 4 layer audit (output / execution / config / loss-streak), skor 0–1, structured findings |
| **x3 — Debug protocol** | `src/utils/debug.py` — `build_debug_payload(memory)` + `format_payload_for_alert` (compact Telegram-friendly snapshot saat error tak ter-recover) |
| **AGENTS.md R6 — Output format** | `src/utils/cycle_format.py` — `[OUTPUT] / [NEXT] / [🔧 UPGRADE]` 3-block format ditulis ke `wiki/cycle-log.md`. `BaseAgent.cycle_log(...)` helper |
| **m2 — VPS / DevOps patterns** | `scripts/start.sh` dirapikan (use `exec`, single-pass Xvfb cleanup); `scripts/deploy.sh` fix excludes |
| **m4 — Error handling** | `src/utils/retry.py` (exponential backoff + jitter, no extra deps), structured error types |

**Yang TIDAK diintegrasikan:**

- `IDENTITY.md` / `SOUL.md` "Flexibility Doctrine" — bukan policy file yang relevan untuk testnet automation; PHANTOM punya `agents/phantom/SOUL.md` sendiri yang sudah lebih spesifik.
- Intent-keyword router (`AGENTS.md` R7) — PHANTOM bukan general-purpose assistant, agen-agennya dispatched by APScheduler, bukan keyword.
- Skill auto-load — PHANTOM agents dimuat statis di `main.py` (5 fixed agents), tidak ada lazy skill router.
- `MEMORY.md` template — PHANTOM punya SQLite schema yang sudah jauh lebih ketat dari markdown memory.

## Section 3 — Yang masih open / opsional

Tidak diaplikasikan di v2.1 untuk menjaga diff manageable. Catatan untuk iterasi berikut:

1. **Hardware wallet support** — untuk graduasi ke mainnet, integrasikan ledger-via-eth-account atau hsm.
2. **Selector registry** — selector target masih hard-coded di tiap agent. Pindah ke `config/selectors.yaml` agar UI change satu file.
3. **Browser launch consistency** — `BrowserHarness` paksa `headless=False` karena extension, walau config `headless=True`. Komentar ada tapi behavior surprising. Bisa direkayasa via `chromium_persistent` + headless-chrome with extensions (eksperimen needed).
4. **Telegram webhook mode** — current `_poll_loop` long-polls 30s; webhook lebih hemat resource di server.
5. **Health-check HTTP endpoint** — untuk uptime monitoring eksternal; trivial FastAPI minimal.
6. **logrotate config** untuk `data/phantom.log` (tidak rotate sekarang).
7. **Concurrent multi-account farming** — current arch single browser, single wallet. Multi-account butuh per-agent profile + serialized RPC.
8. **Game-agnostic abstraction** — zone names / counter-pick map masih hard-coded untuk satu target. Onboarding game kedua = generalize `StrategyEngine`.
9. **`scripts/install_metamask.sh` idempotency** — belum dibaca, mungkin perlu fix.
10. **Datetime deprecation** — `datetime.utcnow()` di seluruh codebase deprecated di Python 3.12+. Migrasi ke `datetime.now(timezone.utc)` adalah swept change yang belum diambil.

## Section 4 — How to verify

```bash
cd apps/testnet-grinder
pip install -r requirements.txt
python verify_install.py            # 71 tests, 0 failures
python -m unittest discover tests   # same suite explicitly
```

Smoke check yang dilakukan saat audit:
- `python3 verify_install.py` → "PHANTOM v2.1.0 — Ready", 71/71 pass.
- Manual grep verifikasi tidak ada lagi import ke `src.core/.browser/.wallet/.game/.social/.monitor/.notify`.
- Setiap modul baru (`providers`, `retry`, `errors`, `cycle_format`, `debug`, `wallet_security`, `audit`) memiliki unit test atau ditest via import di `verify_install.py`.

## Section 5 — Threat model note (testnet only)

Project mendeklarasikan `security.testnet_only: true` dan `SOUL.md` melarang interaksi mainnet. PHANTOM tidak menyertakan jalur sign-and-send untuk apapun di luar Base Sepolia (chain_id 84532). Audit ini tidak menambah kemampuan eksekusi baru — hanya merapikan struktur, menambah resilience, mengamankan wallet at rest. Saat / jika user pindah ke mainnet, threat model harus di-revisit (HSM, gas limits, transaction simulation pre-sign).
