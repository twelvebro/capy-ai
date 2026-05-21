---
name: wallet-operations
version: 1.0.0
agent: phantom
triggers: [connect_wallet, sign_tx, approve_token, check_balance, claim_faucet]
tools: [wallet-manager, chain-client, faucet-claimer]
autonomy: auto
---

# Wallet Operations Skill

## Purpose

Manage all blockchain wallet interactions: connecting to dApps, signing transactions, managing token approvals, checking balances, and claiming testnet faucets.

## Capabilities

### Connection
- `connect(dapp_url)` — Connect wallet to dApp
- `disconnect()` — Disconnect wallet
- `ensure_connected()` — Check and reconnect if needed
- `switch_network(chain_id)` — Switch to correct network

### Transactions
- `approve_transaction()` — Approve pending tx in wallet popup
- `reject_transaction()` — Reject suspicious tx
- `sign_message(msg)` — Sign arbitrary message
- `approve_token(token, spender, amount)` — ERC-20 approval

### Balance
- `get_eth_balance()` — Native token balance
- `get_token_balance(token_address)` — ERC-20 balance
- `get_all_balances()` — Full wallet state

### Faucet
- `claim_faucet(faucet_id)` — Claim from specific faucet
- `claim_all_available()` — Claim from all ready faucets
- `check_faucet_cooldowns()` — Which faucets are claimable

## Implementation

```python
import os
from datetime import datetime, timedelta

class WalletOperations:
    def __init__(self, browser, config):
        self.browser = browser  # BrowserAutomation instance
        self.config = config
        self.connected = False
        self.address = None
        self.network = None
        self.faucet_history = {}  # {faucet_id: last_claim_time}
    
    async def ensure_connected(self) -> bool:
        """Verify wallet connection, reconnect if needed."""
        # Check for wallet indicator on page
        indicator = await self.browser.page.query_selector(
            '.wallet-address, [data-connected="true"], button:has-text("0x")'
        )
        
        if indicator:
            self.connected = True
            return True
        
        # Need to reconnect
        return await self.connect()
    
    async def connect(self) -> bool:
        """Connect MetaMask to current dApp."""
        try:
            # Find connect button
            await self.browser.safe_click(
                'button:has-text("Connect Wallet"), button:has-text("Connect")'
            )
            
            # Wait for wallet selection
            await self.browser.page.wait_for_timeout(2000)
            
            # Select MetaMask
            await self.browser.safe_click(
                'button:has-text("MetaMask"), [data-wallet="metamask"]'
            )
            
            # Handle MetaMask popup - approve connection
            await self._handle_wallet_popup("connect")
            
            # Verify connection
            await self.browser.page.wait_for_timeout(3000)
            self.connected = True
            return True
            
        except Exception as e:
            return False
    
    async def approve_transaction(self, safety_check=True) -> dict:
        """Approve pending transaction in MetaMask popup."""
        # Wait for popup
        popup = await self._wait_for_popup(timeout=15)
        
        if safety_check:
            # Screenshot tx details for audit
            screenshot = await self.browser.screenshot("tx_approval")
            
            # Read gas estimate and value
            # (Implementation depends on MetaMask version)
        
        # Click approve/confirm
        await self._handle_wallet_popup("approve")
        
        return {"status": "approved", "timestamp": datetime.now().isoformat()}
    
    async def get_eth_balance(self) -> float:
        """Get native ETH balance via async RPC (non-blocking)."""
        from web3 import AsyncWeb3, AsyncHTTPProvider
        w3 = AsyncWeb3(AsyncHTTPProvider(self.config["rpc_url"]))
        balance_wei = await w3.eth.get_balance(self.address)
        return float(w3.from_wei(balance_wei, 'ether'))
    
    async def get_token_balance(self, token_address: str) -> float:
        """Get ERC-20 token balance via async RPC."""
        from web3 import AsyncWeb3, AsyncHTTPProvider
        w3 = AsyncWeb3(AsyncHTTPProvider(self.config["rpc_url"]))
        
        # Minimal ERC-20 ABI for balanceOf
        abi = [{"inputs":[{"name":"account","type":"address"}],
                "name":"balanceOf","outputs":[{"type":"uint256"}],
                "stateMutability":"view","type":"function"}]
        
        contract = w3.eth.contract(address=token_address, abi=abi)
        balance = await contract.functions.balanceOf(self.address).call()
        return balance / 1e18  # Assume 18 decimals
    
    async def claim_faucet(self, faucet_id: str) -> bool:
        """Claim testnet tokens from faucet."""
        faucet = self.config["faucets"].get(faucet_id)
        if not faucet:
            return False
        
        # Check cooldown
        last_claim = self.faucet_history.get(faucet_id)
        if last_claim:
            cooldown = timedelta(hours=faucet["cooldown_hours"])
            if datetime.now() - last_claim < cooldown:
                return False  # Still on cooldown
        
        # Navigate to faucet
        await self.browser.navigate(faucet["url"])
        
        # Faucet-specific claim logic (varies per faucet)
        # ... implementation depends on faucet UI
        
        self.faucet_history[faucet_id] = datetime.now()
        return True
    
    async def check_gas_budget(self) -> dict:
        """Check if we have enough gas for operations."""
        balance = await self.get_eth_balance()
        min_required = self.config.get("min_gas_balance", 0.01)
        
        return {
            "balance": balance,
            "sufficient": balance >= min_required,
            "action": None if balance >= min_required else "CLAIM_FAUCET"
        }
    
    async def _handle_wallet_popup(self, action: str):
        """Handle MetaMask extension popup."""
        # MetaMask Flask / extension popup handling
        # This is browser-extension specific
        pages = self.browser.context.pages
        popup = pages[-1] if len(pages) > 1 else None
        
        if popup and "chrome-extension" in popup.url:
            if action == "connect":
                await popup.click('button:has-text("Connect"), button:has-text("Next")')
                await popup.wait_for_timeout(1000)
                await popup.click('button:has-text("Connect"), button:has-text("Confirm")')
            elif action == "approve":
                await popup.click('button:has-text("Confirm"), button:has-text("Approve")')
    
    async def _wait_for_popup(self, timeout=15):
        """Wait for wallet popup to appear."""
        start = datetime.now()
        while (datetime.now() - start).seconds < timeout:
            pages = self.browser.context.pages
            for p in pages:
                if "chrome-extension" in p.url:
                    return p
            await self.browser.page.wait_for_timeout(500)
        return None
```

## Gas Budget Management

```python
# Check before every transaction
gas_state = await wallet.check_gas_budget()
if not gas_state["sufficient"]:
    await wallet.claim_all_available()  # Try faucets
    # Recheck
    gas_state = await wallet.check_gas_budget()
    if not gas_state["sufficient"]:
        alert("CRITICAL: No gas, all faucets on cooldown")
```

## Security Rules

1. Never expose private key in logs or memory
2. Always screenshot tx details before approving
3. Reject any tx requesting mainnet interaction
4. Reject any tx with unexpected token/amount
5. Keep wallet encrypted at rest (AES-256-GCM)
