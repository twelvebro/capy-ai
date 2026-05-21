---
title: Energy Optimization (Cross-Game)
created: 2026-05-18
---

# Energy / Cooldown Optimization

Universal patterns for managing time-gated resources in testnet games.

## Core Principle

**Never waste energy**. If a game gives you 6 actions/day on a timer, use all 6. Consistency compounds — missing 1 run/day = 7 runs/week lost = massive XP deficit.

## Scheduling Strategy

### Fixed Interval Games (example: 1 energy per 4h)
```python
def optimal_schedule(regen_hours, max_energy, timezone_offset):
    """
    Generate optimal run times.
    """
    interval = timedelta(hours=regen_hours)
    runs_per_day = 24 // regen_hours
    
    # Anchor to a convenient start time
    start = datetime.now().replace(hour=0, minute=0) + timedelta(hours=timezone_offset)
    
    schedule = []
    for i in range(runs_per_day):
        run_time = start + (interval * i)
        # Add ±15min flexibility window
        schedule.append({
            "ideal": run_time,
            "window_start": run_time - timedelta(minutes=15),
            "window_end": run_time + timedelta(minutes=15),
        })
    return schedule
```

### Burst Cooldown Games (e.g., N actions, then wait X hours)
```python
def burst_schedule(actions_per_burst, cooldown_hours):
    """
    Execute all actions immediately, then sleep until cooldown expires.
    """
    # Do all actions back-to-back with minimal delay
    # Then set timer for cooldown_hours
    # This is simpler but requires being available for burst windows
    pass
```

## Anti-Waste Mechanisms

1. **Alarm system**: Alert 15min before energy reaches max (prevents overflow waste)
2. **Auto-queue**: If can't run manually, queue the action for auto-execution
3. **Flexible timing**: ±15min window — don't need exact precision
4. **Crash recovery**: If daemon crashes, first thing on restart = check energy state
5. **Timezone awareness**: Schedule in local time, convert to UTC for consistency

## Energy Efficiency Metrics

```python
efficiency = energy_used / energy_generated * 100
# Target: >95% efficiency
# Alert if: <80% (missing too many runs)
```

## Cross-Game Application

| Game Pattern | Strategy |
|-------------|----------|
| Fixed regen (4h) | Schedule every 4h, daemon wakes up |
| Daily cap (N/day) | Spread across day for even load |
| Burst + cooldown | Immediate burst, sleep, repeat |
| Event-triggered | Monitor for events, react immediately |
| No energy (unlimited) | Rate-limit ourselves to avoid detection |
