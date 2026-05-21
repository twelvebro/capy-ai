---
name: chain-client
version: 1.0.0
type: rpc
language: python
dependencies: [web3, aiohttp]
---

# Chain Client Tool

## Overview

Multi-chain RPC client for direct blockchain interaction. Reads balances, token states, contract data. Used when browser interaction is unnecessary (faster, more reliable for data reads).

## Installation

```bash
pip install web3 aiohttp
```

## Configuration

```yaml
chains:
  base-sepolia:
    chain_id: 84532
    rpc_urls:
      - "https://sepolia.base.org"
      - "https://base-sepolia.g.alchemy.com/v2/${ALCHEMY_KEY}"
    explorer_api: "https://api-sepolia.basescan.org/api"
    
  ethereum-sepolia:
    chain_id: 11155111
    rpc_urls:
      - "https://sepolia.infura.io/v3/${INFURA_KEY}"
    explorer_api: "https://api-sepolia.etherscan.io/api"
```

## API

```python
from web3 import Web3
from web3.middleware import geth_poa_middleware

class ChainClient:
    def __init__(self, network: str):
        config = CHAINS[network]
        self.w3 = Web3(Web3.HTTPProvider(config["rpc_urls"][0]))
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
    
    async def get_eth_balance(address: str) -> float
    async def get_token_balance(address: str, token: str) -> float
    async def get_token_supply(token: str) -> int
    async def get_transaction(tx_hash: str) -> dict
    async def get_block_number() -> int
    async def call_contract(address: str, abi: list, method: str, args: list) -> any
    async def estimate_gas(tx: dict) -> int
    async def get_gas_price() -> int
```

## Usage Examples

```python
# Check wallet balances
client = ChainClient("base-sepolia")
eth = await client.get_eth_balance("0x...")
resource_balance = await client.get_token_balance("0x...", TARGET_TOKEN_ADDRESS)

# Check agent token reserve
supply = await client.get_token_supply(agent_token_address)
reserve = await client.get_token_balance(agent_wallet, agent_token_address)
reserve_pct = reserve / supply  # Should be > 3%
```

## Fallback Strategy

If primary RPC fails, rotate to next URL in list. If all fail, alert and pause operations.
