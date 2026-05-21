---
title: Counter-Play Patterns
created: 2026-05-18
---

# Counter-Play & Meta Analysis

## Universal RPS Counter Framework

Most competitive games have some form of Rock-Paper-Scissors dynamic. The key is:
1. **Identify** the dominant strategy in current meta
2. **Select** the counter to that strategy
3. **Adapt** when meta shifts (others start countering too)

## Single-Target Counter Example

```
INT → beats AGI (Super Crit unavoidable, can't be reflected)
AGI → beats STR (dodge + damage reflection)
STR → beats VIT (% max HP bonus = anti-tank)
VIT → beats INT (reduce crit multiplier + Enraged retaliation)
```

### Counter Selection Algorithm

```python
def select_counter(opponent_stats):
    """
    Given opponent's stat distribution, pick optimal combat class.
    """
    highest_stat = max(opponent_stats, key=opponent_stats.get)
    
    COUNTER_MAP = {
        "AGI": "INT",  # INT Super Crit can't be dodged/reflected
        "STR": "AGI",  # AGI dodges + reflects STR damage
        "VIT": "STR",  # STR does % HP damage, shreds tanks
        "INT": "VIT",  # VIT reduces crits + retaliates
    }
    
    counter_class = COUNTER_MAP.get(highest_stat)
    
    # If opponent is balanced (no clear dominant stat)
    if is_balanced(opponent_stats):
        # Play our strongest class
        return "OWN_HIGHEST"
    
    return counter_class

def is_balanced(stats, threshold=0.15):
    """Balanced = no stat is >15% above average."""
    values = list(stats.values())
    avg = sum(values) / len(values)
    return all(abs(v - avg) / avg < threshold for v in values)
```

## Pre-Match Analysis Checklist

Before selecting combat class in tactical window:

1. **Read opponent's primary stat** (highest visible stat)
2. **Check opponent's archetype** → implies natural build tendency
3. **Review match history** (if we've fought them before)
4. **Check their gear** (visible during tactical window)
5. **Counter-pick class** based on dominant stat
6. **Equip supporting gear** for chosen class
7. **Lock in** before timer expires

## Meta Shift Detection

```python
def detect_meta_shift(recent_matches, lookback_days=7):
    """
    Analyze recent opponent builds to detect meta changes.
    """
    from collections import Counter
    
    recent_opponents = get_matches(days=lookback_days)
    build_distribution = Counter(m.opponent_primary_stat for m in recent_opponents)
    
    total = sum(build_distribution.values())
    percentages = {k: v/total for k, v in build_distribution.items()}
    
    # If any single build type > 40% → meta is concentrated
    dominant = max(percentages, key=percentages.get)
    if percentages[dominant] > 0.40:
        return {
            "meta": "concentrated",
            "dominant": dominant,
            "counter": COUNTER_MAP[dominant],
            "recommendation": f"Prioritize {COUNTER_MAP[dominant]} class selection"
        }
    
    return {"meta": "diverse", "recommendation": "Play own strongest class"}
```

## Adaptation Cycles

```
Week 1: Observe meta → identify dominant builds
Week 2: Counter dominant → climb leaderboard
Week 3: Others adapt → detect shift → re-counter
Week 4: Stabilize at equilibrium OR new cycle
```

## Cross-Game Counter Principles

1. **Never mirror popular strategy** — too many mirrors = coin flips
2. **Counter the counter** — if meta shifts to counter your counter, go one level deeper
3. **Mixed strategy** — sometimes play unpredictably to prevent being read
4. **Information advantage** — inspect opponent BEFORE committing (use tactical window fully)
5. **Gear as counter** — even if class is neutral, right gear tips the matchup
