# PHANTOM — Generic Autonomous Testnet Grinder

> Hermes-style multi-agent framework for browser-driven blockchain testnets.
> **v2.8** — operator-supplied targets, capability-gated runtime,
> SUPERAGENT-style x1 / x3 hooks wired into Telegram + scheduler.

## What this is

PHANTOM is a target-agnostic browser automation rig for EVM testnets.
The framework ships with no live project bias: agents only spawn when
the active target profile in `config/config.yaml` declares the
corresponding capability flag (`pve`, `pvp`, `quests`, `social`). Single
project research has been removed from this package — the default state
is an explicit "no real target" template that fails loudly until you
configure one.

## Architecture

```text
testnet-grinder/
├── main.py                   → Entry point (Orchestrator + Agents)
├── src/
│   ├── agents/               → grinder, fighter, quester, watcher, socializer
│   ├── orchestrator/         → coordinator + APScheduler + Telegram
│   ├── llm/                  → multi-provider client + ModelRouter
│   ├── memory/               → async SQLite backend
│   ├── strategy/             → config-driven zone / PvP decision logic, SelfAudit
│   ├── research/             → R&D methodology analysis (signal ranking + blueprint)
│   ├── tools/                → browser, wallet_manager, rpc, faucet, notifier
│   └── utils/                → config, targets, retry, errors, debug, wallet security
├── config/
│   ├── config.yaml           → active target + profile catalog + thresholds
│   ├── agents.yaml           → per-agent model/fallback chain
│   └── schedule.yaml         → scheduler intervals / cron windows / audit cadence
├── knowledge-base/           → reusable patterns, networks, templates
├── hermes-skills/            → operator-facing skill docs for the Hermes UI
├── skills/                   → agent-facing skill registry + per-skill SKILL.md
├── tools/                    → operator-facing tool docs (browser-harness, wallet, ...)
├── tests/                    → unit + integration suite (106 tests)
└── archive/                  → exploration scraps and one-off probes
```

## Target model

`config/config.yaml` uses an explicit target catalog with defaults that
inherit into every entry:

```yaml
agent:
  active_target: generic-evm-template

targets:
  defaults:
    enabled: false                # Templates ship disabled by design
    capabilities:
      pve: false
      pvp: false
      quests: false
      social: false
    selectors: {...}              # Sensible fallback selectors
    activities: {...}             # Per-mode flow knobs
  catalog:
    generic-evm-template: {...}   # Inert default
    competitive-game-template: {...}
    quest-only-template: {...}
    governance-template: {...}
    infrastructure-template: {...}
```

To run a real project, duplicate a template, fill in
URLs/selectors/resource metadata, set `enabled: true`, and point
`agent.active_target` to it. Validation runs before the browser starts
(`ensure_valid_target_config`), so blank templates fail with a
human-readable error rather than running as silent no-ops.

## Runtime behavior

- `GrinderAgent` is registered only when the target enables `pve`, and
  it reads flow counts / pages / selectors / zones from the active
  target profile.
- `FighterAgent` is registered only when the target enables `pvp`, and
  it reads selectors / counter map / stat names from the active target
  profile.
- `QuesterAgent` is registered only when the target enables `quests`.
- `SocializerAgent` is registered only when the target enables `social`.
- `WatcherAgent` is always registered; it persists wallet snapshots
  using the configured target resource keys and **skips the reserve
  alert** when the holder balance or total supply is still zero (so
  onboarding doesn't immediately page you).
- R&D follows a supplied-target methodology loop: collect signals → rank
  reward-model hypotheses across gameplay, quests, DeFi, governance,
  marketplace, infra, identity, and social flows → define cheapest
  validation checks → hand the Executor a target-specific blueprint.
- The orchestrator now schedules a **weekly x1 SelfAudit** (default
  Monday 00:30 UTC); operators can also trigger it on demand via
  Telegram `/audit`.

## Quick start

```bash
bash scripts/setup.sh
cp config/.env.example config/.env
python setup_wallet.py
bash scripts/install_metamask.sh
python main.py
```

`scripts/setup.sh` provisions the Python venv, installs Playwright +
Chromium, creates the runtime directories, and (if /etc/systemd/system
exists) drops the `phantom.service` unit. Deploy to a remote host with
the environment-driven `scripts/deploy.sh`:

```bash
PHANTOM_SSH_HOST=user@host PHANTOM_REMOTE_DIR=/home/testnet/phantom bash scripts/deploy.sh
```

Before running automation against a real target, configure
`config/config.yaml` with:

1. target URLs (`pages.home` / `pages.quests` / `pages.leaderboard`)
2. selector set under `selectors.<pve|pvp|quests|social>`
3. token / resource addresses
4. PvE zones / PvP stat names + counter map (when applicable)
5. social handle (when applicable)

## Operator commands (Telegram)

| Command | Effect |
|---------|--------|
| `/status` | System status + LLM budget + last audit score |
| `/pve` | Force one PvE run (no-op if PvE disabled) |
| `/pvp` | Force one PvP match (no-op if PvP disabled) |
| `/quest` | Quest sweep |
| `/social` | Run social cycle |
| `/report` | Send daily report |
| `/audit` | Run x1 SelfAudit and reply with the health score |
| `/debug` | Snapshot x3 debug payload (recent actions / errors / wallet) |
| `/jobs` | List scheduled jobs and next-run times |
| `/pause` | Pause scheduler |
| `/resume` | Resume scheduler |
| `/help` | Print this table |

## Running tests

```bash
python -m unittest discover tests -v
python verify_install.py            # 106 tests, 0 failures
```

## Notes

- Testnet only. `security.testnet_only: true` enforces this at config
  load time; the codebase has no sign-and-send path outside Base
  Sepolia.
- The default profile is intentionally inert until you supply a real
  target — `ensure_valid_target_config` will refuse to start otherwise.
- No single-project case study is bundled in this package.

## Where the security claims actually live

- Wallets at rest are encrypted as **Web3 Secret Storage v3** keystores
  (aes-128-ctr + scrypt via `eth_account.Account.encrypt`).
- `config/.env` is `chmod 0600`'d by `setup_wallet.py` after every
  write.
- `--legacy-plaintext` mode keeps the old plaintext flow alive for
  ergonomic dev iteration, but prompts for a real password instead of
  generating an unreachable random string.
- The Watcher cycle never logs the private key or seed phrase; only
  derived addresses and balances are persisted to `wallet_state`.

## Changelog

See `CHANGELOG.md` for the full version history. The latest entry,
`v2.8.0`, captures the broad audit + hardening pass: SUPERAGENT hooks
exposed on Telegram, defensive selector guards across every agent,
robust day-boundary handling in the memory backend, the
`config/.env` permission hardening, and the v3 keystore truth-in-docs
fix.
