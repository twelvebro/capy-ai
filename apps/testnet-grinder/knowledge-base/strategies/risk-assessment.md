---
title: Risk Assessment & Bankroll Management
created: 2026-05-18
---

# Risk Assessment Framework

## When to Fight (PvP)

### Green Light (GO)
- Wallet reserve > 15% — comfortable buffer
- Clear RPS counter-pick available
- Opponent stats visible and beatable
- Good gear equipped for chosen class
- Win rate trending up (last 5 matches)

### Yellow Light (CAUTION)
- Wallet reserve 8-15% — limited runway
- Counter-pick available but not perfect
- Opponent is similar level (coin-flip territory)
- Average gear
- Win rate flat

### Red Light (STOP)
- Wallet reserve < 8% — one loss could disable PvP
- No clear counter available
- Opponent has significant stat/gear advantage
- On a loss streak (3+ consecutive)
- UI/game behaving unexpectedly

## Bankroll Management (Testnet)

Even though testnet = free, wallet health matters for:
- Maintaining PvP eligibility (3% minimum reserve)
- Accumulating rewards/points
- Not getting disqualified

### Kelly Criterion (Adapted)
```python
def should_pvp(win_probability, wallet_reserve_pct, min_reserve=0.05):
    """
    Simplified Kelly: only fight if expected value is positive
    AND we can afford to lose.
    """
    loss_cost = 0.10  # 10% of reserve on loss (testnet)
    
    # Can we survive a loss?
    reserve_after_loss = wallet_reserve_pct * (1 - loss_cost)
    if reserve_after_loss < min_reserve:
        return False  # Can't afford to lose
    
    # Is expected value positive?
    # Win: XP + potential drain incoming
    # Loss: -10% reserve + opponent strengthens
    ev = win_probability * 1.0 - (1 - win_probability) * loss_cost
    
    return ev > 0.1  # Need clear positive EV, not marginal
```

## Risk Tiers by Action

| Action | Risk | Consequence of Failure |
|--------|------|----------------------|
| PvE (low zone) | Minimal | Lose entry fee, get reduced XP |
| PvE (high zone) | Low | Lose entry fee, no loot |
| PvP (good matchup) | Medium | Lose 10% wallet reserve |
| PvP (unclear matchup) | High | Lose 10% + strengthen opponent |
| Gear burn | Low | Permanent — but only burns low-value items |
| Gear sell | Low | Price might change — but testnet anyway |
| New testnet join | Time risk | Time invested may yield nothing |

## Loss Streak Protocol

```python
def handle_loss_streak(consecutive_losses):
    if consecutive_losses >= 3:
        # PAUSE PvP immediately
        # Analyze: are we being countered?
        # Check: did meta shift?
        # Action: switch to PvE-only for 24h
        # Review: build, gear, class selection patterns
        return "PAUSE_PVP"
    elif consecutive_losses >= 2:
        # Caution: switch to safer matchups only
        return "CONSERVATIVE_ONLY"
    else:
        return "CONTINUE_NORMAL"
```

## Recovery Strategy

When wallet drops below comfortable levels:
1. **Stop PvP** immediately
2. **PvE grind** only (no risk to wallet)
3. **Burn gear for XP** → level up → stronger stats
4. **Wait for refill** opportunity (buy tokens if needed)
5. **Resume PvP** only when reserve > 15%
