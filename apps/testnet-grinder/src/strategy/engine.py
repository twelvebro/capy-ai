"""Strategy Engine — pure decision logic driven by the active target profile."""

from src.utils.config import load_config
from src.utils.targets import (
    get_active_target_config,
    get_resource_balance,
    has_target_capability,
)


class StrategyEngine:
    """Calculates optimal actions based on game state and memory patterns."""

    def __init__(self, memory, config: dict | None = None, target: dict | None = None):
        self.memory = memory
        self.config = config or load_config()
        self.target = target or get_active_target_config(self.config)

    @property
    def counter_map(self) -> dict[str, str]:
        return self.target.get("activities", {}).get("pvp", {}).get("counter_map", {})

    @property
    def zones(self) -> dict[str, dict]:
        return self.target.get("activities", {}).get("pve", {}).get("zones", {})

    def select_zone(self, wallet_state: dict) -> str:
        """Choose optimal PvE zone based on current resources and performance."""
        if not has_target_capability(self.target, "pve"):
            return ""
        zones = self.zones
        if not zones:
            return ""

        balance = get_resource_balance(
            wallet_state,
            self.target,
            default=wallet_state.get("micro_balance", 0) if wallet_state else 0,
        )
        min_multiple = self.target.get("activities", {}).get("pve", {}).get("min_balance_multiple", 3)

        # Safety: need at least 3x entry cost to not run dry
        affordable = [
            (zid, data)
            for zid, data in zones.items()
            if data.get("cost", 0) * min_multiple <= balance
        ]

        if not affordable:
            preferred = self.target.get("activities", {}).get("pve", {}).get("preferred_zones", [])
            if preferred:
                return preferred[0]
            cheapest = min(zones.items(), key=lambda item: item[1].get("cost", 0))
            return cheapest[0]

        # Pick highest affordable zone (best XP/run)
        # Later: factor in win rate and gear needs from memory
        best = max(
            affordable,
            key=lambda item: (
                item[1].get("xp_avg", 0),
                -item[1].get("cost", 0),
            ),
        )
        return best[0]

    def select_combat_class(self, opponent: dict) -> str:
        """Counter-pick combat class based on opponent's stats.
        
        Args:
            opponent: {"highest_stat": "AGI", "stats": {"VIT": 10, "STR": 8, ...}}
        
        Returns:
            Best counter stat to focus on (e.g., "INT" to counter AGI)
        """
        if not has_target_capability(self.target, "pvp"):
            return ""
        highest = opponent.get("highest_stat", "").upper()

        # Direct counter
        if highest in self.counter_map:
            return self.counter_map[highest]

        # If we can't determine opponent's build, use our strongest stat
        # (would need agent state here — for now use target default)
        return (
            self.target.get("activities", {})
            .get("pvp", {})
            .get("default_class", "INT")
        )

    def should_pvp(self, state: dict) -> bool:
        """Determine if we should enter PvP right now.
        
        Args:
            state: {
                "agent_wallet_pct": 0.20,
                "consecutive_losses": 1,
                "pvp_matches_today": 0,
                "daily_pvp_quest_incomplete": True,
            }
        """
        if not has_target_capability(self.target, "pvp"):
            return False
        reserve = state.get("agent_wallet_pct", 0.0)
        losses = state.get("consecutive_losses", 0)
        matches_today = state.get("pvp_matches_today", 0)
        pvp_cfg = self.target.get("activities", {}).get("pvp", {})
        thresholds = self.config.get("thresholds", {})
        reserve_floor = pvp_cfg.get("reserve_floor", thresholds.get("reserve_critical", 0.08))
        quest_reserve_floor = pvp_cfg.get(
            "quest_reserve_floor",
            pvp_cfg.get("min_wallet_reserve", 0.10),
        )
        comfortable_reserve = pvp_cfg.get(
            "comfortable_reserve",
            thresholds.get("reserve_comfortable", 0.15),
        )
        daily_cap = pvp_cfg.get("daily_cap", pvp_cfg.get("max_matches_per_day", 4))

        # Hard stops
        if reserve < reserve_floor:
            return False
        if losses >= 3:  # On tilt — stop
            return False
        if matches_today >= daily_cap:
            return False

        # Green light conditions
        if state.get("daily_pvp_quest_incomplete") and reserve >= quest_reserve_floor:
            return True  # Do at least 1 for daily quest

        # Comfortable: free to PvP
        if reserve >= comfortable_reserve:
            return True

        # Marginal: only if we have quest to complete
        return state.get("daily_pvp_quest_incomplete", False)

    def evaluate_gear(self, item: dict, current_equipped: dict) -> str:
        """Decide what to do with a gear drop.
        
        Returns: 'equip', 'burn', 'sell', or 'hold'
        """
        item_rarity = item.get("rarity", 0)  # 0=common, 5=mythic
        item_slot = item.get("slot", "weapon")
        current = current_equipped.get(item_slot)

        if current is None:
            return "equip"  # Always equip if slot is empty

        current_rarity = current.get("rarity", 0)

        if item_rarity > current_rarity:
            return "equip"  # Upgrade
        elif item_rarity < current_rarity - 1:
            return "burn"  # Much worse — burn for XP
        else:
            return "hold"  # Similar quality — keep for now

    def select_trait(self, options: list, build_focus: str = "pvp") -> int:
        """Choose trait at milestone level.
        
        Args:
            options: [{"name": "...", "description": "..."}, ...]
            build_focus: "pvp" or "pve"
        
        Returns:
            Index of chosen option (0 or 1)
        """
        # Without knowing exact traits, prefer:
        # PvP: anything with "damage", "crit", "attack"
        # PvE: anything with "defense", "hp", "healing"
        pvp_keywords = ["damage", "crit", "attack", "power", "pierce"]
        pve_keywords = ["defense", "hp", "heal", "resist", "block"]

        keywords = pvp_keywords if build_focus == "pvp" else pve_keywords

        scores = []
        for opt in options:
            desc = (opt.get("description", "") + " " + opt.get("name", "")).lower()
            score = sum(1 for kw in keywords if kw in desc)
            scores.append(score)

        # Return index of highest scoring option
        if scores:
            return scores.index(max(scores))
        return 0  # Default: first option

    def calculate_ev(self, win_probability: float, reserve_pct: float) -> float:
        """Calculate expected value of a PvP match.
        
        Positive EV → profitable to fight.
        """
        loss_cost = 0.10  # 10% of reserve on loss
        win_reward = 0.10  # Approximate drain gain (opponent's 10%)

        ev = win_probability * win_reward - (1 - win_probability) * (loss_cost * reserve_pct)
        return ev
