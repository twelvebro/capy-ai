# capy-ai

Globalized PHANTOM Testnet Grinder framework + SUPERAGENT reference
package, kept side-by-side in a monorepo layout.

## Layout

```text
capy-ai/
├── apps/
│   └── testnet-grinder/   ← PHANTOM v2.8 multi-agent framework (Python)
└── docs/
    ├── audits/            ← Cross-app audit notes
    └── superagent/        ← SUPERAGENT v2 reference brain (read-only)
```

## What lives where

### `apps/testnet-grinder/`

PHANTOM — Hermes-style multi-agent framework for browser-driven
blockchain testnets. Five agents (Grinder, Fighter, Quester, Watcher,
Socializer) coordinated by an orchestrator with APScheduler and a
Telegram operator interface. Target profiles are declared in
`config/config.yaml`; agents are only registered when the active target
exposes their capability. See
[`apps/testnet-grinder/README.md`](apps/testnet-grinder/README.md) for
quickstart, runtime behavior, and the v2.8 changelog.

### `docs/superagent/`

The SUPERAGENT v2 brain package — agent persona + skill modules + intent
router originally bundled as a system prompt for OpenClaw / Hermes /
Claude Projects. Stored here as **reference material**, not auto-loaded
by any code in this repo. The `m7` (multi-provider LLM), `x1`
(self-audit), and `x3` (debug payload) patterns inspired the
PHANTOM-specific implementations under `apps/testnet-grinder/src/llm/`,
`src/strategy/audit.py`, and `src/utils/debug.py`.

### `docs/audits/`

Cross-cutting audit notes. Each app gets its own file; the canonical
PHANTOM audit history (v2.0 → v2.8) lives in
`apps/testnet-grinder/AUDIT.md`.

## Quickstart

```bash
cd apps/testnet-grinder
bash scripts/setup.sh           # Local install (Python venv + Playwright + systemd)
cp config/.env.example config/.env
python setup_wallet.py          # Encrypted keystore + .env (chmod 0600)
bash scripts/install_metamask.sh
python main.py
```

Tests:

```bash
cd apps/testnet-grinder
python verify_install.py        # smoke + full unit suite (~100 tests)
python -m unittest discover tests -v
```

## License / Provenance

Source uploaded by the operator. No license declared. Treat as private
research code until otherwise stated.
