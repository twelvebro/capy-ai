---
name: phantom-pve
description: "Trigger or debug PHANTOM PvE grinding runs for the active target."
tags: [phantom, pve, grinder, generic-target, zones]
platforms: [linux]
---
# PHANTOM PvE Grind

Manage PvE runs for the PHANTOM testnet grinder. v2.8 is fully
**target-agnostic** — zones, costs, and XP curves come from
`config/config.yaml → targets.catalog.<active_target>.activities.pve.zones`.

## When to Use

- User says "run pve", "grind", "phantom pve"
- User asks about PvE zones, XP, energy
- User wants to change zone or check PvE stats

## PvE Zones

PvE zones are declared per-target in `config/config.yaml`. Example shape:

```yaml
targets:
  catalog:
    my-target:
      capabilities:
        pve: true
      activities:
        pve:
          scenario_steps: 3
          boss_round_limit: 10
          preferred_zones: [tier-1, tier-2]
          zones:
            tier-1:
              label: "Tier I"     # text visible in UI
              cost: 70            # resource cost per run
              xp_avg: 30          # average XP reward
            tier-2:
              label: "Tier II"
              cost: 130
              xp_avg: 45
```

## Zone Selection Logic

`StrategyEngine.select_zone` chooses the highest-XP zone whose
`cost * activities.pve.min_balance_multiple` fits inside the wallet's
resource balance. If nothing is affordable, it falls back to the first
`preferred_zones` entry (or the absolute cheapest zone).

## Inspect PvE History

```bash
cd /home/testnet/phantom && source .venv/bin/activate
python - <<'PY'
import asyncio
from src.memory.sqlite import MemoryBackend

async def main():
    m = MemoryBackend()
    await m.connect()
    matches = await m.get_matches_today("pve")
    print(f"PvE today: {len(matches)} matches")
    for row in matches[-5:]:
        print(f"  {row['zone']} -> {row['result']} +{row['xp_gained']}XP")
    await m.close()

asyncio.run(main())
PY
```

## Force PvE via Telegram

Send `/pve` to the PHANTOM Telegram bot. The bot replies `ℹ️ Grinder
agent not registered` if the active target disables PvE.

## Screenshots

PvE screenshots are written to `data/screenshots/pve_*.png`:

- `pve_result_<zone>.png` — successful run, result screen captured.
- `pve_button_missing.png` — the PvE entry selector didn't match.
- `pve_zone_missing_<zone>.png` — zone label not in UI.
- `pve_result_missing_<zone>.png` — result screen never appeared.
