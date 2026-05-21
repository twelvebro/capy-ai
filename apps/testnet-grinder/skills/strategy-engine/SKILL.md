---
name: strategy-engine
version: 1.0.0
agent: phantom
triggers: [before_pve, before_pvp, gear_drop, milestone_reached, meta_review]
tools: []
autonomy: auto
---

# Strategy Engine Skill

## Purpose

Pure decision-making logic. Analyzes game state, memory patterns, and meta data to make optimal decisions for zone selection, combat class, gear management, and build path.

## Capabilities

- `select_zone(state)` — Choose optimal PvE zone
- `select_combat_class(opponent_stats)` — Counter-pick for PvP
- `evaluate_gear(item, current)` — Equip/burn/sell decision
- `should_pvp(state)` — Risk assessment: fight or skip
- `select_trait(options, build_path)` — Milestone trait choice
- `get_boss_strategy(state)` — Boss encounter command strategy
- `meta_review()` — Analyze overall strategy effectiveness
- `optimize_build(stats, available)` — Stat allocation recommendation

## Implementation

```python
class StrategyEngine:
    """Pure logic — no I/O, no browser, no wallet. Just decisions."""
    
    # Rock-Paper-Scissors counter map
    COUNTER_MAP = {
        "AGI": "INT",   # INT Super Crit can't be dodged
        "STR": "AGI",   # AGI dodges + reflects
        "VIT": "STR",   # STR does % HP damage
        "INT": "VIT",   # VIT reduces crit + retaliates
    }
    
    ZONE_DATA = {
        "airdrop": {"cost": 70, "difficulty": 1, "xp_avg": 30},
        "pending-transaction": {"cost": 130, "difficulty": 2, "xp_avg": 45},
        "rugville": {"cost": 270, "difficulty": 3, "xp_avg": 65},
        "snipebot": {"cost": 400, "difficulty": 4, "xp_avg": 90},
        "ponzi": {"cost": 670, "difficulty": 5, "xp_avg": 120},
        "failed-launchpad": {"cost": 1000, "difficulty": 6, "xp_avg": 160},
    }
    
    def __init__(self, memory):
        self.memory = memory
    
    def select_zone(self, state: dict) -> str:
        """
        Choose optimal PvE zone.
        
        Factors: wallet balance, agent level, stress, gear needs, win rate per zone
        """
        micro_balance = state.get("micro_balance", 0)
        level = state.get("level", 1)
        stress = state.get("stress", 0)
        
        # Filter affordable zones (need at least 3x cost as buffer)
        affordable = {
            name: data for name, data in self.ZONE_DATA.items()
            if data["cost"] * 3 <= micro_balance
        }
        
        if not affordable:
            return "airdrop"  # Fallback to cheapest
        
        # If high stress, go lower (boss will be harder)
        if stress >= 2:
            return min(affordable, key=lambda z: affordable[z]["difficulty"])
        
        # Calculate XP efficiency (xp / cost) weighted by win rate
        best_zone = None
        best_efficiency = 0
        
        for zone, data in affordable.items():
            win_rate = self.memory.get_zone_win_rate(zone) or 0.7  # Default 70%
            expected_xp = data["xp_avg"] * win_rate
            efficiency = expected_xp / data["cost"]
            
            # Don't attempt zones way above our level
            if data["difficulty"] > level + 2:
                continue
            
            if efficiency > best_efficiency:
                best_efficiency = efficiency
                best_zone = zone
        
        return best_zone or "airdrop"
    
    def select_combat_class(self, opponent_stats: dict) -> str:
        """
        Counter-pick based on opponent's highest stat.
        """
        if not opponent_stats:
            return self._own_strongest()
        
        # Find opponent's dominant stat
        stat_values = {k: v for k, v in opponent_stats.items() 
                       if k in ("vit", "str", "agi", "int") and v is not None}
        
        if not stat_values:
            return self._own_strongest()
        
        opponent_primary = max(stat_values, key=stat_values.get).upper()
        
        # Check if opponent is balanced (no clear dominant)
        values = list(stat_values.values())
        avg = sum(values) / len(values)
        spread = max(values) - min(values)
        
        if spread < avg * 0.15:  # Within 15% = balanced
            return self._own_strongest()
        
        # Counter-pick
        return self.COUNTER_MAP.get(opponent_primary, self._own_strongest())
    
    def should_pvp(self, state: dict) -> bool:
        """
        Risk assessment: should we enter PvP right now?
        """
        wallet_pct = state.get("agent_wallet_pct", 0)
        recent_losses = state.get("consecutive_losses", 0)
        pvp_today = state.get("pvp_matches_today", 0)
        
        # Hard stops
        if wallet_pct < 0.08:  # Below 8% = too risky
            return False
        if recent_losses >= 3:  # Loss streak = take a break
            return False
        if pvp_today >= 4:  # Don't overdo it
            return False
        
        # Soft factors
        score = 0
        if wallet_pct > 0.15:
            score += 2  # Healthy wallet
        if recent_losses == 0:
            score += 1  # On a streak or fresh
        if state.get("daily_pvp_quest_incomplete"):
            score += 3  # Quest incentive
        
        return score >= 2
    
    def evaluate_gear(self, new_item: dict, current_equipped: dict) -> str:
        """
        Decide: EQUIP, BURN, SELL, or STORE.
        """
        slot = new_item.get("slot")
        current = current_equipped.get(slot)
        
        if current is None:
            return "EQUIP"  # Always equip if empty slot
        
        # Compare stat value
        new_value = new_item.get("stat_value", 0)
        current_value = current.get("stat_value", 0)
        
        if new_value > current_value:
            # New item is upgrade
            if current.get("rarity", 0) >= 4:
                return "EQUIP"  # Equip new, sell old
            else:
                return "EQUIP"  # Equip new, burn old
        
        # Not an upgrade
        rarity = new_item.get("rarity", 1)
        if rarity <= 2:
            return "BURN"  # Low rarity — convert to XP
        elif rarity <= 3:
            return "STORE"  # Might be useful later
        else:
            return "SELL"  # High rarity but wrong build — sell
    
    def get_boss_strategy(self, state: dict = None) -> str:
        """Determine boss fight approach."""
        stress = state.get("stress", 0) if state else 0
        
        if stress >= 2:
            return "defensive"  # High stress = hard boss, play safe
        elif stress == 0:
            return "aggressive"  # Low stress = easy boss, maximize damage
        else:
            return "balanced"
    
    def meta_review(self, daily_reports: list) -> dict:
        """
        Analyze recent performance and recommend adjustments.
        """
        if len(daily_reports) < 3:
            return {"recommendation": "CONTINUE", "reason": "insufficient_data"}
        
        recent = daily_reports[-7:]  # Last 7 days
        
        avg_winrate = sum(r.get("pvp_wins", 0) / max(r.get("pvp_wins", 0) + r.get("pvp_losses", 0), 1) for r in recent) / len(recent)
        
        energy_efficiency = sum(r.get("energy_efficiency", 0) for r in recent) / len(recent)
        
        recommendations = []
        
        if avg_winrate < 0.4:
            recommendations.append("PvP win rate low — review counter-pick logic or pause PvP")
        if energy_efficiency < 0.8:
            recommendations.append("Energy waste detected — tighten schedule")
        if avg_winrate > 0.7:
            recommendations.append("Strong win rate — consider higher-risk PvP for faster climb")
        
        return {
            "avg_winrate": avg_winrate,
            "energy_efficiency": energy_efficiency,
            "recommendations": recommendations
        }
    
    def _own_strongest(self) -> str:
        """Return agent's own highest stat as combat class."""
        stats = self.memory.get_agent_stats()
        if stats:
            return max(stats, key=stats.get).upper()
        return "STR"  # Default fallback
```
