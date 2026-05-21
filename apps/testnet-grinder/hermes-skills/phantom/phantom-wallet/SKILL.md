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
python -c "
import asyncio
from src.memory.sqlite import MemoryBackend
async def main():
    m = MemoryBackend()
    await m.connect()
    state = await m.get_latest_wallet_state()
    if state:
        print(f'ETH: {state.get(\"eth_balance\", 0):.4f}')
        print(f'Reserve: {state.get(\"reserve_pct\", 0):.1%}')
    else:
        print('No wallet state recorded yet')
    await m.close()
asyncio.run(main())
"
```

## Thresholds
- **Gas critical**: < 0.005 ETH -> auto-claim faucet
- **Reserve critical**: < 3% -> PvP disabled by game
- **Reserve warning**: < 8% -> PvP blocked by strategy
- **Reserve comfortable**: > 15% -> full operations

## Wallet Setup
```bash
cd /home/testnet/phantom && source .venv/bin/activate

# Generate new testnet wallet
python setup_wallet.py

# Import existing private key
python setup_wallet.py --import-key 0xYOUR_PRIVATE_KEY

# Show current wallet address
python setup_wallet.py --show-address
```

## Faucets (Base Sepolia)
Configured in config/config.yaml under networks.base-sepolia.faucets.
WatcherAgent auto-claims when gas is critical.

## MetaMask
MetaMask Flask extension at ~/phantom/extensions/metamask-flask/.
WalletManager auto-approves transactions during PvE/PvP runs.
