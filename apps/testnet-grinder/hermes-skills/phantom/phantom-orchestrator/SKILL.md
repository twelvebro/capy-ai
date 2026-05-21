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
- User wants to check PHANTOM health/wallet/schedule
- User says "phantom report", "daily report"

## Project Location
/home/testnet/phantom

## Architecture
PHANTOM is a Hermes Framework multi-agent system with:
- **GrinderAgent** — PvE zone runner (every 4h)
- **FighterAgent** — PvP arena (08:00/20:00 UTC)
- **QuesterAgent** — Quest detection + claiming (every 6h)
- **WatcherAgent** — Health + wallet monitoring (every 30min)
- **SocializerAgent** — Twitter social quests (every 8h)
- **PhantomOrchestrator** — Coordinates all agents via APScheduler
- **TelegramInterface** — Operator commands (/status, /pve, /pvp, /pause)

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
python -m unittest discover tests -v
```

## Configuration
- **config/config.yaml** — Game settings, thresholds, networks
- **config/agents.yaml** — LLM model assignments (sonnet/haiku/glm)
- **config/schedule.yaml** — Cycle timing
- **config/.env** — Wallet, Telegram tokens (secrets)

## Telegram Commands
- /status — System status + LLM budget
- /pve — Force PvE grind run
- /pvp — Force PvP match
- /quest — Quest sweep
- /report — Daily report
- /pause — Pause scheduler
- /resume — Resume scheduler

## VNC Debug
```bash
x11vnc -display :99 -rfbport 5900 -passwd phantom &
# Connect VNC to 192.168.1.9:5900
```

## Wallet Setup
```bash
cd /home/testnet/phantom && source .venv/bin/activate
python setup_wallet.py                              # Generate new
python setup_wallet.py --import-key 0xPRIVATE_KEY   # Import existing
```
