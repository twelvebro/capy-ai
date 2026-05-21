---
title: PHANTOM Skill Registry
version: 2.0.0
agent: phantom
created: 2026-05-18
updated: 2026-05-21
---

# Skill Registry

## Routing Table

| Intent / Trigger | Skill | Priority | Autonomy |
|-----------------|-------|----------|----------|
| "energy available" / timer 4h | game-execution (PvE) | 1 | auto |
| "daily quest incomplete" / timer 6h | quest-completion | 2 | auto |
| "pvp window" / timer 2x daily | game-execution (PvP) | 3 | log |
| "social quest pending" | social-engagement | 4 | log |
| "health check" / timer 30min | progress-monitor | 0 | auto |
| "navigate to page" | browser-automation | — | auto |
| "connect wallet" / "sign tx" | wallet-operations | — | auto |
| "analyze matchup" / "pick class" | strategy-engine | — | auto |
| "find methodology" / R&D request | target-methodology-analysis | 5 | confirm |
| "target brief ready" / operator-supplied target | target-methodology-analysis | 5 | confirm |

## Skill Dependencies

```text
game-execution
  ├── browser-automation
  ├── wallet-operations
  └── strategy-engine

quest-completion
  ├── browser-automation
  ├── game-execution
  └── social-engagement

progress-monitor
  ├── browser-automation
  └── wallet-operations

target-methodology-analysis
  ├── browser-automation
  ├── social-engagement
  └── research.methodology (signal ranking + executor blueprint synthesis)
```

## R&D Methodology Loop

```text
TRIGGER
  → collect raw observations
  → extract signals
  → cluster methodology hypotheses
  → rank likely reward model
  → define cheapest validation checks
  → build executor blueprint
  → hand Executor a methodology-specific blueprint
```

## Example Methodology Outputs

- `competitive-grind` — leaderboard / seasons / placement rewards
- `points-farming` — repeatable quests, missions, XP, check-ins
- `gameplay-progression` — energy loops, battles, inventory, upgrades, scene transitions
- `transaction-volume` — swaps, bridges, liquidity, contract breadth
- `governance-participation` — proposals, delegation, voting windows, snapshot rules
- `marketplace-activity` — listing, bidding, fills, settlement loops
- `infrastructure-usage` — deploy, node, API, proofs, async settlement
- `identity-reputation` — profiles, attestations, reputation gates
- `social-verification` — follows, posts, Discord/Farcaster linking
- `referral-loop` — invite trees, code sharing, growth incentives
- `collectible-progression` — badges, NFTs, unlockable tiers

## Skill Versioning

| Skill | Version | Last Updated |
|-------|---------|--------------|
| browser-automation | 1.0.0 | 2026-05-18 |
| wallet-operations | 1.0.0 | 2026-05-18 |
| game-execution | 1.0.0 | 2026-05-18 |
| quest-completion | 1.0.0 | 2026-05-18 |
| strategy-engine | 1.0.0 | 2026-05-18 |
| social-engagement | 1.0.0 | 2026-05-18 |
| progress-monitor | 1.0.0 | 2026-05-18 |
| target-methodology-analysis | 2.1.0 | 2026-05-21 |
