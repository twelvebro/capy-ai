---
title: Wallet Connect Patterns
created: 2026-05-18
---

# Wallet Connection Patterns

## MetaMask Connection Flow (Playwright)

### Standard Web3 dApp Connection
```python
async def connect_wallet(page, wallet_extension):
    """
    Standard wallet connection flow for web3 dApps.
    """
    # 1. Find and click "Connect Wallet" button
    connect_btn = await page.wait_for_selector(
        'button:has-text("Connect"), [data-testid="connect-wallet"]',
        timeout=10000
    )
    await connect_btn.click()
    
    # 2. Wait for wallet selection modal
    await page.wait_for_selector('.wallet-modal, [role="dialog"]')
    
    # 3. Select MetaMask option
    metamask_btn = await page.wait_for_selector(
        'button:has-text("MetaMask"), [data-wallet="metamask"]'
    )
    await metamask_btn.click()
    
    # 4. Handle MetaMask popup (separate window/extension)
    popup = await wallet_extension.handle_connect_popup()
    
    # 5. Approve connection in MetaMask
    await popup.click('button:has-text("Connect"), #approve')
    
    # 6. Verify connection on dApp
    await page.wait_for_selector('[data-connected="true"], .wallet-address')
```

### MetaMask Extension Automation
```python
class MetaMaskController:
    """
    Control MetaMask browser extension via Playwright.
    """
    
    def __init__(self, browser_context):
        self.context = browser_context
        self.extension_id = None  # Detected at runtime
    
    async def setup(self, seed_phrase, password):
        """Initial MetaMask setup (first time only)."""
        # Navigate to extension page
        page = await self.context.new_page()
        await page.goto(f'chrome-extension://{self.extension_id}/home.html')
        
        # Import wallet
        await page.click('text=Import an existing wallet')
        # ... fill seed phrase, set password
    
    async def switch_network(self, chain_id):
        """Switch to target network."""
        pass
    
    async def approve_transaction(self, max_wait_seconds=30):
        """Approve pending transaction in MetaMask popup."""
        pass
    
    async def reject_transaction(self):
        """Reject suspicious transaction."""
        pass
```

## Connection State Management

```python
class WalletState:
    connected: bool = False
    address: str = None
    network: str = None
    last_connected: datetime = None
    
    def is_stale(self):
        """Check if connection might have expired."""
        if not self.last_connected:
            return True
        return (datetime.now() - self.last_connected).hours > 2

async def ensure_connected(page, wallet):
    """Ensure wallet is connected before any action."""
    # Check if already connected (look for address display)
    connected_indicator = await page.query_selector('.wallet-address, [data-connected]')
    
    if connected_indicator:
        return True
    
    # Reconnect
    await connect_wallet(page, wallet)
```

## Common Issues & Fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| Popup doesn't appear | Extension not loaded | Ensure extension path in browser args |
| Wrong network | MetaMask on different chain | Switch network before dApp interaction |
| Connection rejected | User didn't approve | Auto-approve in extension |
| Session expired | Cookie/session timeout | Reconnect wallet |
| Multiple popups | Rapid actions | Wait between transactions |

## Anti-Detection for Wallet

- Don't create fresh wallet every session (looks bot-like)
- Use persistent browser profile (keeps MetaMask state)
- Keep session alive (occasional page refresh)
- Don't switch networks rapidly (human behavior)
