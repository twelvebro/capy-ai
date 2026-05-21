"""Meta Analyzer — Track patterns, adapt strategy over time."""

import json
from datetime import datetime, timedelta

from src.utils.time import utc_now


class MetaAnalyzer:
    """Analyzes performance patterns and recommends strategy adjustments."""

    def __init__(self, memory):
        self.memory = memory

    async def weekly_review(self) -> dict:
        """Comprehensive weekly strategy review."""
        recent = await self.memory.get_recent_matches(limit=100)
        reports = await self.memory.get_daily_reports(days=7)

        review = {
            "period": "7d",
            "timestamp": utc_now().isoformat(),
            "pvp": self._analyze_pvp(recent),
            "pve": self._analyze_pve(recent),
            "efficiency": self._analyze_efficiency(reports),
            "recommendations": [],
        }

        # Generate recommendations
        review["recommendations"] = self._generate_recommendations(review)

        # Save as pattern
        await self.memory.save_pattern(
            pattern_type="meta_review",
            data=json.dumps(review),
            effectiveness=review["pvp"].get("win_rate", 0),
        )

        return review

    def _analyze_pvp(self, matches: list) -> dict:
        """Analyze PvP performance patterns."""
        pvp = [m for m in matches if m.get("match_type") == "pvp"]
        if not pvp:
            return {"total": 0, "win_rate": 0}

        wins = sum(1 for m in pvp if m["result"] == "win")
        losses = sum(1 for m in pvp if m["result"] == "loss")

        # Counter-pick effectiveness
        counter_results = {}
        for m in pvp:
            my_class = m.get("my_class", "unknown")
            opp_class = m.get("opponent_class", "unknown")
            key = f"{my_class}_vs_{opp_class}"
            if key not in counter_results:
                counter_results[key] = {"wins": 0, "losses": 0}
            if m["result"] == "win":
                counter_results[key]["wins"] += 1
            else:
                counter_results[key]["losses"] += 1

        return {
            "total": len(pvp),
            "wins": wins,
            "losses": losses,
            "win_rate": wins / len(pvp) if pvp else 0,
            "counter_effectiveness": counter_results,
        }

    def _analyze_pve(self, matches: list) -> dict:
        """Analyze PvE performance by zone."""
        pve = [m for m in matches if m.get("match_type") == "pve"]
        if not pve:
            return {"total": 0}

        zone_stats = {}
        for m in pve:
            zone = m.get("zone", "unknown")
            if zone not in zone_stats:
                zone_stats[zone] = {"wins": 0, "losses": 0, "xp_total": 0}
            if m["result"] == "win":
                zone_stats[zone]["wins"] += 1
            else:
                zone_stats[zone]["losses"] += 1
            zone_stats[zone]["xp_total"] += m.get("xp_gained", 0)

        # XP efficiency per zone
        for zone, stats in zone_stats.items():
            total = stats["wins"] + stats["losses"]
            stats["win_rate"] = stats["wins"] / total if total > 0 else 0
            stats["avg_xp"] = stats["xp_total"] / total if total > 0 else 0

        return {
            "total": len(pve),
            "zone_stats": zone_stats,
            "best_zone": max(zone_stats.items(), key=lambda x: x[1]["avg_xp"])[0] if zone_stats else None,
        }

    def _analyze_efficiency(self, reports: list) -> dict:
        """Analyze energy usage efficiency."""
        if not reports:
            return {"avg_energy_use": 0, "avg_xp_per_day": 0}

        total_energy = sum(r.get("energy_used", 0) for r in reports)
        total_xp = sum(r.get("xp_gained", 0) for r in reports)
        days = len(reports)

        return {
            "avg_energy_use": total_energy / days if days > 0 else 0,
            "avg_xp_per_day": total_xp / days if days > 0 else 0,
            "energy_efficiency": (total_energy / days) / 6.0 if days > 0 else 0,  # /6 max
        }

    def _generate_recommendations(self, review: dict) -> list:
        """Generate actionable recommendations from review data."""
        recs = []

        # PvP win rate
        pvp_wr = review["pvp"].get("win_rate", 0)
        if pvp_wr < 0.4 and review["pvp"].get("total", 0) > 5:
            recs.append("PvP win rate below 40% — reduce PvP frequency, focus PvE grinding")
        elif pvp_wr > 0.7:
            recs.append("PvP win rate above 70% — can increase PvP frequency for faster progress")

        # Energy efficiency
        efficiency = review["efficiency"].get("energy_efficiency", 0)
        if efficiency < 0.7:
            recs.append(f"Energy utilization at {efficiency:.0%} — tighten schedule to not waste regen")

        # Zone recommendation
        pve_stats = review["pve"].get("zone_stats", {})
        for zone, stats in pve_stats.items():
            if stats.get("win_rate", 1) < 0.5:
                recs.append(f"Zone '{zone}' win rate below 50% — consider dropping to easier zone")

        if not recs:
            recs.append("Performance stable — maintain current strategy")

        return recs
