---
title: Transaction Flow Patterns
created: 2026-05-18
---

# Transaction Flow Patterns

## Universal Transaction Lifecycle

```
1. PREPARE   → Build transaction parameters
2. SUBMIT    → Send to wallet for signing
3. APPROVE   → User/agent approves in wallet popup
4. BROADCAST → Tx submitted to network
5. CONFIRM   → Wait for block confirmation
6. VERIFY    → Check receipt for success/revert
7. RECORD    → Log result in memory
```

## Playwright Transaction Handling

```python
async def execute_transaction(page, wallet_controller, action_fn, timeout=60):
    """
    Execute a blockchain transaction with full lifecycle management.
    """
    # 1. Trigger the action (click button that initiates tx)
    await action_fn()
    
    # 2. Wait for wallet popup
    popup = await wallet_controller.wait_for_popup(timeout=15)
    
    if popup is None:
        raise TransactionError("No wallet popup appeared")
    
    # 3. Verify transaction details (screenshot for audit)
    tx_details = await wallet_controller.read_tx_details(popup)
    
    # 4. Safety check
    if not is_safe_transaction(tx_details):
        await wallet_controller.reject(popup)
        raise UnsafeTransactionError(tx_details)
    
    # 5. Approve
    await wallet_controller.approve(popup)
    
    # 6. Wait for confirmation on page
    # Most dApps show a toast/notification on success
    try:
        success = await page.wait_for_selector(
            '.tx-success, .toast-success, [data-tx-status="confirmed"]',
            timeout=timeout * 1000
        )
        return {"status": "success", "details": tx_details}
    except TimeoutError:
        # Check if tx failed
        failure = await page.query_selector('.tx-error, .toast-error')
        if failure:
            return {"status": "failed", "details": tx_details}
        return {"status": "timeout", "details": tx_details}
```

## Token Approval Pattern (ERC-20)

Many games require token approval before spending:

```python
async def ensure_token_approved(page, token_address, spender, amount):
    """
    Check and approve token spending if needed.
    First transaction: approve. Second: actual action.
    """
    # Some dApps handle this automatically with a two-step flow
    # Step 1: "Approve target resource token" button appears
    approve_btn = await page.query_selector('button:has-text("Approve")')
    
    if approve_btn:
        # Need to approve first
        await approve_btn.click()
        await execute_transaction(page, wallet, lambda: None)  # popup already triggered
        
        # Wait for approval to process
        await page.wait_for_timeout(3000)
        
        # Now the actual action button should be available
```

## Gas Management

```python
class GasManager:
    def __init__(self, rpc_url, min_balance=0.01):
        self.rpc_url = rpc_url
        self.min_balance = min_balance
    
    async def check_gas_budget(self, wallet_address):
        """Ensure sufficient gas before attempting transaction."""
        balance = await self.get_balance(wallet_address)
        
        if balance < self.min_balance:
            return {
                "can_transact": False,
                "balance": balance,
                "needed": self.min_balance,
                "action": "CLAIM_FAUCET"
            }
        return {"can_transact": True, "balance": balance}
    
    async def estimate_gas_cost(self, tx_type):
        """Estimate gas for common transaction types."""
        GAS_ESTIMATES = {
            "pve_enter": 200000,
            "pvp_queue": 150000,
            "gear_equip": 100000,
            "token_approve": 50000,
            "mint_agent": 500000,
        }
        gas_price = await self.get_gas_price()
        gas_limit = GAS_ESTIMATES.get(tx_type, 200000)
        return gas_limit * gas_price
```

## Error Recovery

| Error | Detection | Recovery |
|-------|-----------|----------|
| Tx reverted | Error toast / receipt status=0 | Log reason, retry if transient |
| Insufficient gas | Wallet error message | Claim faucet, retry |
| Nonce too low | Wallet error | Reset nonce, retry |
| Network congested | Timeout | Wait 30s, retry with higher gas |
| Popup blocked | No popup appears | Check extension, restart browser |
| Slippage | Tx reverted with slippage error | Increase slippage tolerance |

## Transaction Logging

```python
def log_transaction(tx_result, action_context):
    """Log every transaction for audit trail."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action_context,
        "status": tx_result["status"],
        "tx_hash": tx_result.get("hash"),
        "gas_used": tx_result.get("gas_used"),
        "error": tx_result.get("error"),
    }
    # Append to transaction log
    db.insert("transaction_log", entry)
```
