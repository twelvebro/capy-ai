---
name: phantom-pve
description: "Trigger or debug PHANTOM PvE grinding runs."
tags: [phantom, pve, grinder, generic-target, zones]
platforms: [linux]
---
# PHANTOM PvE Grind

Manage PvE runs for the PHANTOM testnet grinder.

## When to Use
- User says "run pve", "grind", "phantom pve"
- User asks about PvE zones, XP, energy
- User wants to change zone or check PvE stats

## PvE Zones (Configured Target)
| Zone | Cost | XP | Difficulty |
|------|------|-----|-----------|
| airdrop | Free | Low | Easy |
| pending-transaction | Low | Med | Med |
| rugville | Med | Med | Med |
| snipebot | Med | High | Hard |
| ponzi | High | High | Hard |
| failed-launchpad | High | Max | Boss |

## Zone Selection Logic
- Rich wallet (>0.15 reserve) -> highest XP zone
- Moderate wallet -> mid-tier zones
- Low wallet -> airdrop (free)
- Zero balance -> auto-faucet claim first

## Check PvE History
```bash
cd /home/testnet/phantom && source .venv/bin/activate
python -c "
import asyncio
from src.memory.sqlite import MemoryBackend
async def main():
    m = MemoryBackend()
    await m.connect()
    matches = await m.get_matches_today('pve')
    print(f'PvE today: {len(matches)} matches')
    for m2 in matches[-5:]:
        print(f'  {m2[\"zone\"]} -> {m2[\"result\"]} +{m2[\"xp_gained\"]}XP')
    await m.close()
asyncio.run(main())
"
```

## Force PvE via Telegram
Send `/pve` to the PHANTOM Telegram bot.

## Screenshots
PvE screenshots saved to `/home/testnet/phantom/data/screenshots/pve_result_*.png`
