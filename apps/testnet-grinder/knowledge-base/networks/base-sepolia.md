---
title: Base Sepolia Testnet
network: base-sepolia
chain_id: 84532
created: 2026-05-18
---

# Base Sepolia Testnet

## Network Details

| Parameter | Value |
|-----------|-------|
| **Chain ID** | 84532 |
| **Currency** | ETH (testnet) |
| **RPC URL** | https://sepolia.base.org |
| **RPC Alt** | https://base-sepolia.g.alchemy.com/v2/{API_KEY} |
| **Explorer** | https://sepolia.basescan.org |
| **Bridge** | https://bridge.base.org (requires Sepolia ETH) |

## Faucets

| Source | URL | Amount | Cooldown |
|--------|-----|--------|----------|
| Alchemy | https://www.alchemy.com/faucets/base-sepolia | 0.1 ETH | 24h |
| QuickNode | https://faucet.quicknode.com/base/sepolia | 0.1 ETH | 12h |
| Chainlink | https://faucets.chain.link/base-sepolia | 0.1 ETH | 24h |
| Base Official | https://www.coinbase.com/faucets/base-ethereum-goerli-faucet | Varies | Varies |

## MetaMask Configuration

```json
{
  "chainId": "0x14A34",
  "chainName": "Base Sepolia",
  "nativeCurrency": {
    "name": "Ethereum",
    "symbol": "ETH",
    "decimals": 18
  },
  "rpcUrls": ["https://sepolia.base.org"],
  "blockExplorerUrls": ["https://sepolia.basescan.org"]
}
```

## Gas Estimates

- Typical gas price: ~0.001 gwei (very cheap on testnet)
- Simple transfer: ~21,000 gas
- Contract interaction: ~50,000-200,000 gas
- Complex game action: ~200,000-500,000 gas
- **Budget**: 0.01 ETH/day should be more than enough

## Getting Testnet ETH

### Strategy
1. Use multiple faucets (different cooldown timers)
2. Claim from each faucet at their reset time
3. Maintain buffer of 0.05 ETH minimum
4. Alert if balance drops below 0.02 ETH

### Automation
```python
FAUCETS = [
    {"name": "alchemy", "url": "...", "cooldown_hours": 24},
    {"name": "quicknode", "url": "...", "cooldown_hours": 12},
    {"name": "chainlink", "url": "...", "cooldown_hours": 24},
]

async def claim_faucets(wallet_address):
    for faucet in FAUCETS:
        if time_since_last_claim(faucet) >= faucet["cooldown_hours"]:
            await claim_from_faucet(faucet, wallet_address)
```

## Example / Archived Targets on This Network

- Add new targets here as they are onboarded

## Notes

- Base Sepolia is an L2 testnet — fast confirmations (~2 seconds)
- Free to use (testnet ETH has no real value)
- Contract verification on BaseScan requires standard Solidity compiler
- Some dApps may require Sepolia ETH on L1 first, then bridge to Base Sepolia
