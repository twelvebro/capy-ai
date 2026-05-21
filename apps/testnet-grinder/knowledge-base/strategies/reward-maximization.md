---
title: Reward Maximization Strategy
created: 2026-05-18
---

# Reward Maximization

## Priority Matrix

Rank actions by: (Reward Value × Probability of Success) / Time Cost

| Priority | Action | Time Cost | Reward | Frequency |
|----------|--------|-----------|--------|-----------|
| 1 | PvE daily quest | 5 min | XP + quest points | Daily |
| 2 | PvP daily quest | 10 min | XP + quest points | Daily |
| 3 | Additional PvE runs | 5 min each | XP + loot | 6/day max |
| 4 | Social quests | 2 min | Points | Daily |
| 5 | Milestone completion | Varies | Large bonus | One-time |
| 6 | PvP ranking | 10 min | XP + drain | 2x daily |
| 7 | Gear optimization | 5 min | Stat increase | After loot |
| 8 | Leaderboard climbing | Cumulative | NFT/whitelist | End goal |

## Daily Routine (Optimal)

```
[T+0h] Wake → Check energy → Run PvE #1 (daily quest done)
[T+0h] Check PvP → If good matchup → Fight (daily quest done)
[T+1h] Social quests (Twitter like/RT/share)
[T+4h] PvE #2
[T+8h] PvE #3
[T+8h] PvP #2 (if wallet healthy)
[T+12h] PvE #4
[T+16h] PvE #5
[T+20h] PvE #6
[T+24h] Daily report → meta review → sleep
```

## XP/Hour Optimization

```python
def calculate_xp_per_hour(zone, win_rate, time_per_run_minutes):
    """
    Calculate expected XP per hour for a given zone.
    """
    xp_on_win = zone.xp_reward_win
    xp_on_loss = zone.xp_reward_loss
    
    expected_xp = (win_rate * xp_on_win) + ((1 - win_rate) * xp_on_loss)
    runs_per_hour = 60 / time_per_run_minutes
    
    return expected_xp * runs_per_hour

# Pick zone with highest XP/hour that's affordable
```

## Quest Completion Priority

### Daily Quests (Reset every 24h)
- **MUST complete**: PvE + PvP daily (these feed milestone quests too)
- **Should complete**: Social quests (low effort, compound over time)
- **Timing**: Complete early in the day → buffer for retry if something fails

### Milestone Quests (One-time)
- Check distance to next milestone
- If 1-2 actions away → prioritize completing it immediately
- Larger milestones: steady progress, don't rush

### Social Quests (One-time setup)
- Link Twitter: Do once → unlock social dailies
- Join Discord: Do once → unlock community quests
- Referral: Do once → bonus if friend joins

## Leaderboard Strategy

### Short-Term (Climb Fast)
- Maximize XP/day (PvE + PvP + quests)
- Don't miss any daily cycles
- Prioritize high-XP actions even if slightly riskier

### Long-Term (Maintain Position)
- Consistency > burst (6 runs/day every day)
- Don't take unnecessary PvP risks when already ranked high
- Monitor competitors — if they're grinding more, increase intensity

### Endgame (Secure Rewards)
- Close to testnet end → focus on maintaining rank
- If safely in reward tier → reduce risk (PvE only)
- If borderline → push harder (more PvP for XP)

## Multi-Testnet Portfolio

When managing multiple testnets simultaneously:

```python
def allocate_time(testnets):
    """
    Prioritize testnets by reward/time ratio.
    """
    scored = []
    for testnet in testnets:
        score = (
            testnet.reward_value *    # How valuable is the reward?
            testnet.probability *      # How likely to get it?
            testnet.competitive_edge   # How well are we positioned?
        ) / testnet.daily_time_minutes  # Time cost
        
        scored.append((testnet, score))
    
    # Sort by score descending
    scored.sort(key=lambda x: x[1], reverse=True)
    
    # Allocate time to highest-scoring testnets first
    # Until daily time budget exhausted
    return scored
```

## Compound Effects

- XP → Levels → Better stats → Higher PvP win rate → More XP
- PvE wins → Loot → Better gear → Higher PvP win rate → More drain
- Quests → Points → Leaderboard → NFT/whitelist → Mainnet advantage
- Early start → Level advantage → Match vs lower levels → Easy wins

**Key insight**: Everything compounds. Start early, be consistent, never miss cycles.
