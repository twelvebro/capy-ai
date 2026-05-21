# PHANTOM — Generic Autonomous Testnet Grinder

> Hermes-style multi-agent framework for browser-driven blockchain testnets.
> v2.7 — broad-spectrum R&D methodology analysis for operator-supplied targets.

## What changed

PHANTOM is no longer opinionated around one live project. The default repo state is now a **global template** with explicit capability flags:

- no hard-coded runtime target
- no built-in social handle bound to a single project
- no fixed PvE/PvP URL assumptions in agent code
- target-specific selectors, pages, activity flow, and capability flags live in `config/config.yaml`

Single-project research has been removed from this package.

## Architecture

```text
testnet-grinder/
├── main.py                   → Entry point (Orchestrator + Agents)
├── src/
│   ├── agents/               → grinder, fighter, quester, watcher, socializer
│   ├── orchestrator/         → coordinator + APScheduler + Telegram
│   ├── llm/                  → multi-provider client + ModelRouter
│   ├── memory/               → async SQLite backend
│   ├── strategy/             → config-driven zone / PvP decision logic
│   ├── tools/                → browser, wallet_manager, rpc, faucet, notifier
│   └── utils/                → config, targets, retry, errors, debug, wallet security
├── config/
│   ├── config.yaml           → active target + profile catalog
│   ├── agents.yaml           → per-agent model/fallback chain
│   └── schedule.yaml         → scheduler intervals / cron windows
├── knowledge-base/           → reusable patterns, networks, templates, archived case studies
├── tests/                    → unit tests
└── archive/                  → exploration scraps and one-off probes
```

## Target model

`config/config.yaml` now uses an explicit target catalog:

```yaml
agent:
  active_target: generic-evm-template

targets:
  defaults:
    selectors:
      pve: ...
      pvp: ...
      quests: ...
      social: ...
    activities:
      pve:
        zones: {}
      pvp:
        counter_map: {}
  catalog:
    generic-evm-template:
      pages:
        home: ""
        quests: ""
        leaderboard: ""
      social:
        handle: ""
```

To run a real project, you supply the target profile first: fill in URLs/selectors/resource metadata, declare which capabilities are enabled (`pve`, `pvp`, `quests`, `social`), then point `agent.active_target` to it. Without a supplied target, the system intentionally does not run.

## Runtime behavior

- `GrinderAgent` is only registered when the target enables `pve`, and it reads flow counts/pages/selectors/zones from the active target profile.
- `FighterAgent` is only registered when the target enables `pvp`, and it reads selectors/counter maps/stat names from the active target profile.
- `QuesterAgent` is only registered when the target enables `quests`.
- `SocializerAgent` is only registered when the target enables `social`.
- R&D now follows a supplied-target methodology loop: collect signals → rank reward-model hypotheses across gameplay, quests, DeFi, governance, marketplace, infra, identity, and social flows → define cheapest validation checks → hand Executor a target-specific blueprint.
- `WatcherAgent` now persists the configured target resource balance instead of guessing from a stale default.

## Quick start

```bash
bash scripts/setup.sh
cp config/.env.example config/.env
python setup_wallet.py
bash scripts/install_metamask.sh
python main.py
```

Before running automation against a real target, configure `config/config.yaml` with:

1. target URLs
2. selector set
3. token/resource addresses
4. PvE zones / PvP rules
5. social handle if social quests exist

## Running tests

```bash
python -m unittest discover tests -v
python verify_install.py
```

## Notes

- Testnet only.
- Default profile is intentionally inert until you supply a real target.
- No single-project case study is bundled in this package.
