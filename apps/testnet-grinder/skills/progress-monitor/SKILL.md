---
name: progress-monitor
version: 1.0.0
agent: phantom
triggers: [timer_30min, session_start, after_match, daily_report]
tools: [browser-harness, chain-client]
autonomy: auto
---

# Progress Monitor Skill

## Purpose

Continuous monitoring of agent health, leaderboard position, wallet state, and overall progress. Generates alerts on critical conditions and daily summary reports.

## Capabilities

- `health_check()` — Quick wallet + energy + status check (every 30min)
- `leaderboard_snapshot()` — Record current position and nearby competitors
- `daily_report()` — End-of-day summary with recommendations
- `detect_anomaly()` — Flag unexpected changes (UI, balance, etc.)

## Implementation

```python
from datetime import datetime, date

class ProgressMonitor:
    def __init__(self, browser, wallet, memory, notifier):
        self.browser = browser
        self.wallet = wallet
        self.memory = memory
        self.notifier = notifier  # Telegram bot
    
    async def health_check(self) -> dict:
        """Quick 30-min health check. Alert on critical conditions."""
        status = {}
        
        # 1. Wallet health
        eth = await self.wallet.get_eth_balance()
        status["eth_balance"] = eth
        
        if eth < 0.005:
            await self.notifier.alert("⚠️ Gas critically low: {:.4f} ETH".format(eth))
            status["gas_critical"] = True
        
        # 2. Agent wallet reserve (game-specific)
        # Read from game UI or chain
        agent_state = await self.memory.get_latest_wallet_state()
        if agent_state:
            reserve_pct = agent_state.get("agent_wallet_pct", 1.0)
            status["reserve_pct"] = reserve_pct
            
            if reserve_pct < 0.05:
                await self.notifier.alert(
                    f"🚨 CRITICAL: Agent wallet at {reserve_pct*100:.1f}%! PvP disabled."
                )
            elif reserve_pct < 0.10:
                await self.notifier.alert(
                    f"⚠️ WARNING: Agent wallet at {reserve_pct*100:.1f}%. Limit PvP."
                )
        
        # 3. Energy status
        # (Read from UI on next page visit)
        status["timestamp"] = datetime.now().isoformat()
        
        # Save snapshot
        await self.memory.save_wallet_snapshot(status)
        
        return status
    
    async def leaderboard_snapshot(self) -> dict:
        """Check leaderboard position and competitors."""
        await self.browser.navigate(active_target["pages"].get("leaderboard"))
        await self.browser.page.wait_for_timeout(3000)
        
        # Extract leaderboard data
        rows = await self.browser.page.query_selector_all(
            '.leaderboard-row, [data-rank], tr'
        )
        
        leaderboard = []
        our_position = None
        
        for row in rows[:20]:  # Top 20
            text = await row.inner_text()
            # Parse: rank, name, level, mcap, xp
            entry = self._parse_leaderboard_row(text)
            if entry:
                leaderboard.append(entry)
                # Check if this is us
                if entry.get("name") == self.memory.get_agent_name():
                    our_position = entry["rank"]
        
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "our_rank": our_position,
            "top_10": leaderboard[:10],
            "leaderboard_size": len(leaderboard),
        }
        
        # Check for position changes
        prev = await self.memory.get_previous_leaderboard()
        if prev and prev.get("our_rank"):
            delta = prev["our_rank"] - (our_position or 999)
            if delta > 0:
                snapshot["direction"] = "up"
            elif delta < 0:
                snapshot["direction"] = "down"
                if abs(delta) >= 3:
                    await self.notifier.alert(
                        f"📉 Dropped {abs(delta)} positions! Now #{our_position}"
                    )
        
        await self.memory.save_leaderboard_snapshot(snapshot)
        return snapshot
    
    async def daily_report(self) -> dict:
        """Generate comprehensive daily summary."""
        today = date.today()
        
        # Aggregate today's data
        matches = await self.memory.get_matches_today()
        quests = await self.memory.get_quests_completed_today()
        wallet = await self.memory.get_wallet_state_history(days=1)
        
        pve_wins = sum(1 for m in matches if m["type"] == "pve" and m["result"] == "win")
        pve_losses = sum(1 for m in matches if m["type"] == "pve" and m["result"] == "loss")
        pvp_wins = sum(1 for m in matches if m["type"] == "pvp" and m["result"] == "win")
        pvp_losses = sum(1 for m in matches if m["type"] == "pvp" and m["result"] == "loss")
        
        total_xp = sum(m.get("xp_gained", 0) for m in matches)
        energy_used = sum(1 for m in matches if m["type"] == "pve")
        energy_efficiency = energy_used / 6.0  # 6 max per day
        
        report = {
            "date": today.isoformat(),
            "pve": {"wins": pve_wins, "losses": pve_losses},
            "pvp": {"wins": pvp_wins, "losses": pvp_losses},
            "xp_gained": total_xp,
            "quests_completed": len(quests),
            "energy_efficiency": energy_efficiency,
            "wallet_health": wallet[-1] if wallet else None,
        }
        
        # Generate recommendation
        if energy_efficiency < 0.8:
            report["alert"] = "⚡ Energy waste! Only used {}/6 PvE runs.".format(energy_used)
        
        # Send summary to Telegram
        await self.notifier.send_daily_report(report)
        
        # Save to memory
        await self.memory.save_daily_report(report)
        
        return report
    
    def _parse_leaderboard_row(self, text: str) -> dict:
        """Parse leaderboard row text into structured data."""
        import re
        # Expected format varies — adapt to actual UI
        # Example: "1  MORI  4 $1.06M  XP 560"
        parts = text.strip().split()
        if len(parts) >= 4:
            try:
                return {
                    "rank": int(parts[0]),
                    "name": parts[1],
                    "level": int(parts[2]) if parts[2].isdigit() else None,
                    "xp": int(parts[-1]) if parts[-1].isdigit() else None,
                }
            except (ValueError, IndexError):
                pass
        return None
```

## Alert Conditions

| Condition | Severity | Action |
|-----------|----------|--------|
| Gas < 0.005 ETH | Critical | Claim faucet immediately |
| Reserve < 5% | Critical | Stop PvP, alert user |
| Reserve < 10% | Warning | Limit PvP to quest-only |
| 3+ consecutive losses | Warning | Pause PvP, review strategy |
| Energy wasted (ran <4/day) | Info | Adjust schedule |
| Dropped 3+ ranks | Info | Analyze competitors |
| UI changed significantly | Warning | Pause, screenshot, alert |

## Notification Format (Telegram)

```
📊 PHANTOM Daily Report — 2026-05-18

⚔️ PvE: 5W/1L | PvP: 2W/0L
📈 XP Gained: +320 | Total: 1,240
🏆 Rank: #5 (↑2)
💰 Wallet: 22.3% reserve
⚡ Energy: 6/6 used (100%)
✅ Quests: 5/5 daily completed

💡 Recommendation: Keep pushing — strong day!
```
