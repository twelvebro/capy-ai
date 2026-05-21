---
name: phantom-wallet
description: "Monitor and manage PHANTOM wallet, gas, reserve, and faucets."
tags: [phantom, wallet, gas, reserve, faucet, metamask]
platforms: [linux]
---
# PHANTOM Wallet Management

Monitor wallet health, gas levels, token reserve, and auto-claim faucets.

## When to Use

- User asks about wallet balance, gas, reserve
- User says "check wallet", "faucet", "claim ETH"
- User asks about token supply or drain

## Check Wallet Status

```bash
cd /home/testnet/phantom && source .venv/bin/activate
python - <<'PY'
import asyncio
from src.memory.sqlite import MemoryBackend

async def main():
    m = MemoryBackend()
    await m.connect()
    state = await m.get_latest_wallet_state()
    if state:
        print(f"ETH: {state.get('eth_balance', 0):.4f}")
        print(f"Reserve: {state.get('reserve_pct', 0):.1%}")
    else:
        print("No wallet state recorded yet")
    await m.close()

asyncio.run(main())
PY
```

## Thresholds (defaults — override in `config/config.yaml.thresholds`)

| Metric | Default | Behavior |
|--------|---------|----------|
| Gas critical | < 0.005 ETH | Watcher auto-claims faucet + Telegram CRITICAL |
| Reserve critical | < 3% | PvP disabled by target protocol — alert |
| Reserve warning | < 8% | Strategy blocks PvP (configurable per target) |
| Reserve comfortable | ≥ 15% | Full operations green |

The Watcher **skips** the reserve check entirely when `token_balance` or
`total_supply` is zero (e.g. before the agent token is minted) so the
operator doesn't get spurious CRITICAL alerts during onboarding.

## Wallet Setup

```bash
cd /home/testnet/phantom && source .venv/bin/activate

# Generate new testnet wallet (encrypted keystore, recommended)
python setup_wallet.py

# Import existing private key (visible in argv — avoid on shared boxes)
python setup_wallet.py --import-key 0xYOUR_PRIVATE_KEY

# Import via stdin (preferred for production)
echo 0xYOUR_PRIVATE_KEY | python setup_wallet.py --import-from stdin

# Show current wallet address
python setup_wallet.py --show-address

# Plaintext fallback (testnet-only)
python setup_wallet.py --legacy-plaintext
```

`setup_wallet.py` chmod-0600's `config/.env` after every write so
co-tenants on the same box can't read the keystore password.

## Faucets

Configured per-network in `config/config.yaml.networks.<net>.faucets`. The
default Base Sepolia profile ships with `alchemy` and `quicknode`
entries with 24h / 12h cooldowns. Watcher auto-claims when gas crosses
the `gas_critical_eth` threshold.

## MetaMask

Extension lives at `extensions/metamask-flask/` (downloaded by
`scripts/install_metamask.sh`). Set `METAMASK_DOWNLOAD_URL` /
`METAMASK_VERSION` if the default release URL drifts. `WalletManager`
auto-approves transactions during PvE/PvP runs only when a popup is
already open — it never opens new tabs unprompted.
