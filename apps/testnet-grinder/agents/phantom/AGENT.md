---
name: PHANTOM
framework: hermes-agent
version: 2.8.0
created: 2026-05-18
updated: 2026-05-21
---

# Agent Operational Configuration

## Models

| Role | Model | Usage |
|------|-------|-------|
| **Strategy** | anthropic/claude-sonnet-4-5 | PvP decisions, target planning, audits |
| **Routine** | anthropic/claude-haiku-4-5 | PvE execution, quest completion, monitoring |
| **Vision** | anthropic/claude-sonnet-4-5 | Screenshot analysis, selector discovery |
| **Fallback** | openrouter/zhipuai/glm-4.5-air | Backup when primary providers are unavailable |

## Behavior

```yaml
execution_mode: autonomous
log_level: info
retry_on_failure: true
max_retries: 3
retry_delay_ms: 5000
cooldown_between_actions_ms: [3000, 8000]
session_timeout_minutes: 120
crash_recovery: true
state_persistence: sqlite
```

## Approval Matrix

### auto_approve
- `pve_run`
- `quest_check`
- `quest_claim`
- `faucet_claim`
- `screenshot_capture`
- `balance_check`
- `energy_check`
- `leaderboard_check`

### log_only
- `pvp_match`
- `gear_equip`
- `gear_burn`
- `social_quest`
- `strategy_adjust`

### require_human
- `new_target_onboard`
- `wallet_create`
- `mainnet_action`
- `unknown_transaction`
- `ui_anomaly`
- `high_risk_pvp`

## Schedule

```yaml
cycles:
  pve:
    interval: "0 */4 * * *"
  quest_daily:
    interval: "0 */6 * * *"
  pvp:
    times: ["08:00", "20:00"]
  health_check:
    interval: "*/30 * * * *"
  social:
    interval: "0 */8 * * *"     # registered only when target enables `social`
  meta_review:
    interval: "0 0 * * *"
  self_audit:
    interval: "30 0 * * 1"      # weekly x1 SelfAudit (Monday 00:30 UTC)
  testnet_scan:
    interval: "0 12 * * 1"
```

## Platform Configuration

```yaml
browser:
  engine: chromium
  headless: false
  viewport: [1920, 1080]
  locale: en-US
  timezone: Asia/Jakarta

wallet:
  type: metamask-flask
  network: base-sepolia

notifications:
  platform: telegram
```

## Targeting Principle

Runtime behavior must be read from `config/config.yaml`:

- `agent.active_target`
- `targets.defaults`
- `targets.catalog.<target-id>`

Hard-coded project URLs, social handles, selectors, and PvP rules are forbidden unless they are generic fallbacks.
