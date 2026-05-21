---
name: phantom-orchestrator
description: "Start, stop, and manage the PHANTOM testnet grinder daemon."
tags: [phantom, testnet, grinder, generic-target, orchestrator, daemon]
platforms: [linux]
---
# PHANTOM Orchestrator

Manage the PHANTOM autonomous testnet grinder agent.

## When to Use

- User says "start phantom", "stop phantom", "phantom status"
- User asks about testnet grinding or configuring a new target profile
- User wants to check PHANTOM health / wallet / schedule
- User says "phantom report", "daily report", "audit", "debug"

## Project Location

`/home/testnet/phantom` (or wherever `scripts/deploy.sh` rsync'd the
tree — the path is **not** baked into the code, only the systemd unit).

## Architecture

PHANTOM is a Hermes Framework multi-agent system. Agents are registered
**only when the active target enables their capability** so a quest-only
campaign doesn't spawn a Fighter, etc.

- **GrinderAgent** — PvE zone runner (registered when `capabilities.pve`)
- **FighterAgent** — PvP arena (registered when `capabilities.pvp`)
- **QuesterAgent** — Quest detection + claiming (registered when `capabilities.quests`)
- **WatcherAgent** — Health + wallet monitoring (always)
- **SocializerAgent** — Twitter / Farcaster social quests (registered when `capabilities.social`)
- **PhantomOrchestrator** — Coordinates all agents via APScheduler, exposes operator commands, runs the weekly x1 SelfAudit
- **TelegramInterface** — Operator commands (see below)

## Starting PHANTOM

### Via systemd (recommended)

```bash
sudo systemctl start phantom
sudo systemctl enable phantom
```

### Manual (for debugging)

```bash
cd /home/testnet/phantom
source .venv/bin/activate
export DISPLAY=:99
Xvfb :99 -screen 0 1920x1080x24 &
python main.py
```

## Stopping

```bash
sudo systemctl stop phantom
```

## Status Check

```bash
sudo systemctl status phantom
journalctl -u phantom --no-pager -n 50
```

## Running Tests

```bash
cd /home/testnet/phantom
source .venv/bin/activate
python verify_install.py            # smoke + full unit suite
python -m unittest discover tests -v
```

## Configuration

- `config/config.yaml` — Target catalog, network endpoints, thresholds, schedule overrides per target
- `config/agents.yaml` — Agent → LLM model assignments (provider-prefixed IDs)
- `config/schedule.yaml` — Default cycle timings (health / pve / quest / pvp / social / report / audit)
- `config/.env` — Wallet password, Telegram tokens, LLM API keys (chmod 0600)

## Telegram Commands

| Command | Effect |
|---------|--------|
| `/status` | System status + LLM budget + last audit score |
| `/pve` | Force one PvE run (no-op if target has no PvE capability) |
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

## VNC Debug

```bash
x11vnc -display :99 -rfbport 5900 -passwd phantom &
# Connect VNC to <server-ip>:5900
```

## Wallet Setup

```bash
cd /home/testnet/phantom && source .venv/bin/activate
python setup_wallet.py                              # Generate new (encrypted keystore)
python setup_wallet.py --import-key 0xPRIVATE_KEY   # Import existing (testnet-only)
python setup_wallet.py --import-from stdin          # Import via stdin (safer)
python setup_wallet.py --show-address               # Print configured address
```
