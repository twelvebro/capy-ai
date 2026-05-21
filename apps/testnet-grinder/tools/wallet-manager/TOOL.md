---
name: wallet-manager
version: 1.0.0
type: extension-automation
language: python
dependencies: [playwright, web3, eth-account]
---

# Wallet Manager Tool

## Overview

Automates MetaMask Flask browser extension for testnet wallet operations: connect to dApps, approve transactions, switch networks, sign messages.

## Why MetaMask Flask?

- Supports experimental networks (testnets)
- Compatible with Playwright extension loading
- Same UX as regular MetaMask but testnet-friendly
- Can be controlled programmatically via extension pages

## Setup

```bash
pip install web3 eth-account
# Download MetaMask Flask extension (unzipped)
# Place in ./extensions/metamask-flask/
```

## Configuration

```yaml
wallet:
  type: metamask-flask
  extension_path: "./extensions/metamask-flask"
  seed_phrase_encrypted: "${WALLET_SEED_ENC}"  # AES-256-GCM encrypted
  password: "${WALLET_PASSWORD}"
  networks:
    base-sepolia:
      chain_id: 84532
      rpc: "https://sepolia.base.org"
      symbol: "ETH"
      explorer: "https://sepolia.basescan.org"
```

## API

```python
class WalletManager:
    async def setup(seed_phrase: str, password: str) -> None
    async def connect_to_dapp() -> bool
    async def approve_transaction() -> dict
    async def reject_transaction() -> None
    async def switch_network(chain_id: int) -> bool
    async def sign_message(msg: str) -> str
    async def get_address() -> str
    async def add_network(config: dict) -> bool
```

## Direct RPC (Fallback)

For balance checks and read operations, bypass MetaMask UI:

```python
from web3 import Web3

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
balance = w3.eth.get_balance(address)
```

## Security

- Seed phrase stored encrypted (AES-256-GCM)
- Key derived from user password via Argon2id
- Never logged, never in plaintext
- Wallet only used for testnet (zero real value)
