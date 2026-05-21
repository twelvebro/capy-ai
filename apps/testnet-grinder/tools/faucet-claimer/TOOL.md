---
name: faucet-claimer
version: 1.0.0
type: http-automation
language: python
dependencies: [playwright, httpx]
---

# Faucet Claimer Tool

## Overview

Automatically claims testnet tokens from multiple faucets. Manages cooldowns, rotates between faucets, and ensures gas budget stays healthy.

## Supported Faucets (Base Sepolia)

| Faucet | URL | Amount | Cooldown | Method |
|--------|-----|--------|----------|--------|
| Alchemy | https://www.alchemy.com/faucets/base-sepolia | 0.1 ETH | 24h | Web form |
| QuickNode | https://faucet.quicknode.com/base/sepolia | 0.1 ETH | 12h | Web form |
| Chainlink | https://faucets.chain.link/base-sepolia | 0.1 ETH | 24h | Web form |

## API

```python
class FaucetClaimer:
    def __init__(self, browser, config):
        self.browser = browser
        self.faucets = config["faucets"]
        self.cooldowns = {}  # {faucet_id: last_claim_datetime}
    
    async def claim(faucet_id: str, address: str) -> bool
    async def claim_all_available(address: str) -> dict
    async def check_cooldowns() -> dict  # {faucet_id: ready: bool, next_claim: datetime}
    async def get_balance_after_claims(address: str) -> float
```

## Implementation Notes

- Most faucets require wallet connection or address input
- Some require captcha (may need human intervention or solver)
- Track cooldowns locally (don't rely on faucet UI)
- Claim proactively (don't wait until gas = 0)

## Claim Strategy

```python
async def ensure_gas_budget(wallet, faucet_claimer, min_balance=0.01):
    """Proactive gas management."""
    balance = await wallet.get_eth_balance()
    
    if balance < min_balance:
        # Try all available faucets
        results = await faucet_claimer.claim_all_available(wallet.address)
        
        # Wait for claims to arrive
        await asyncio.sleep(30)
        
        # Recheck
        new_balance = await wallet.get_eth_balance()
        if new_balance < min_balance:
            # All faucets on cooldown — alert user
            alert("⚠️ Low gas, faucets unavailable. Manual intervention needed.")
```

## Captcha Handling

Some faucets use captcha. Options:
1. **Skip** — use faucets without captcha first
2. **Manual** — alert user to solve captcha
3. **Solver service** — external API (costs money, overkill for testnet)

Recommended: prioritize captcha-free faucets, alert on captcha-required ones.
