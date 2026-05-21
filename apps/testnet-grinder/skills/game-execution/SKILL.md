---
name: game-execution
version: 1.0.0
agent: phantom
triggers: [pve_run, pvp_match, boss_fight, gear_manage, mint_agent]
tools: [browser-harness, wallet-manager, screenshot-analyzer]
autonomy: auto (PvE) / log (PvP)
game: generic-target
---

# Game Execution Skill

## Purpose

Execute core target actions for any configured browser-driven testnet: PvE loops, PvP windows, boss encounters, gear management, and onboarding steps. This is the primary execution skill.

## Capabilities

### PvE
- `run_pve(zone)` — Full PvE cycle: enter zone → scenarios → boss → collect
- `handle_scenarios()` — Observe 3 tactical scenarios (AI-driven)
- `fight_boss(strategy)` — Manual Override boss encounter
- `collect_rewards()` — Claim XP + loot after boss

### PvP
- `queue_match()` — Enter matchmaking queue
- `inspect_opponent(address)` — Read opponent stats/gear during tactical window
- `select_class(class_name)` — Choose combat class
- `equip_for_match(gear_set)` — Equip optimal gear for chosen class
- `lock_and_fight()` — Finalize selections, initiate combat
- `collect_pvp_result()` — Read win/loss + drain result

### Gear
- `evaluate_drop(item)` — Assess new loot (equip/burn/sell?)
- `equip_gear(slot, item)` — Equip item to slot
- `unequip_gear(slot)` — Remove equipped item
- `burn_gear(item)` — Sacrifice for XP
- `list_gear(item, price)` — List on marketplace

### Agent
- `mint_agent(archetype)` — Create new agent (first time)
- `check_agent_state()` — Read current stats/level/XP

## PvE Implementation

```python
class PvERunner:
    def __init__(self, browser, wallet, strategy, memory):
        self.browser = browser
        self.wallet = wallet
        self.strategy = strategy
        self.memory = memory
    
    async def run_pve(self, zone: str) -> dict:
        """Execute full PvE cycle."""
        result = {"type": "pve", "zone": zone, "timestamp": datetime.now()}
        
        try:
            # 1. Navigate to PvE interface
            await self.browser.navigate(active_target["pages"]["home"])
            await self.wallet.ensure_connected()
            
            # 2. Navigate to agent page / PvE section
            # (Exact selectors TBD via UI exploration)
            await self.browser.safe_click('[data-action="pve"], button:has-text("Train")')
            
            # 3. Select zone
            await self._select_zone(zone)
            
            # 4. Pay entry fee
            await self.wallet.approve_transaction()
            
            # 5. Handle 3 tactical scenarios (observe only)
            scenarios = await self._observe_scenarios()
            result["scenarios"] = scenarios
            
            # 6. Boss encounter — Manual Override
            boss_result = await self._fight_boss()
            result["boss"] = boss_result
            
            # 7. Collect rewards
            rewards = await self._collect_rewards()
            result["rewards"] = rewards
            result["result"] = "win" if boss_result["won"] else "loss"
            
        except Exception as e:
            result["result"] = "error"
            result["error"] = str(e)
            await self.browser.screenshot("pve_error")
        
        # Record in memory
        await self.memory.record_match(result)
        return result
    
    async def _select_zone(self, zone: str):
        """Select PvE zone."""
        # Navigate to zone selection
        # Click on specific zone
        await self.browser.safe_click(f'[data-zone="{zone}"], button:has-text("{zone}")')
        await self.browser.page.wait_for_timeout(2000)
    
    async def _observe_scenarios(self) -> list:
        """Watch 3 tactical scenarios play out (AI-driven, no input)."""
        scenarios = []
        for i in range(3):
            # Wait for scenario to complete
            await self.browser.page.wait_for_timeout(5000)
            # Screenshot and extract result
            screenshot = await self.browser.screenshot(f"scenario_{i+1}")
            # Extract alignment result (if visible)
            scenarios.append({"screenshot": screenshot, "index": i+1})
        return scenarios
    
    async def _fight_boss(self) -> dict:
        """Boss encounter with Manual Override."""
        # Screenshot boss state
        await self.browser.screenshot("boss_start")
        
        # Determine boss strategy based on current state
        strategy = self.strategy.get_boss_strategy()
        
        # Execute commands based on strategy
        # (Exact implementation depends on UI — may be button clicks or text input)
        # Example: click "Attack", "Defend", "Special" buttons
        
        # Wait for boss fight to resolve
        await self.browser.page.wait_for_timeout(10000)
        
        # Check result
        won = await self._check_boss_result()
        await self.browser.screenshot("boss_end")
        
        return {"won": won, "strategy": strategy}
    
    async def _collect_rewards(self) -> dict:
        """Collect post-boss rewards."""
        # Screenshot rewards screen
        await self.browser.screenshot("rewards")
        
        # Extract XP gained
        xp = await self.browser.extract_number('[data-xp], .xp-gained')
        
        # Extract loot (if any)
        loot = await self._extract_loot()
        
        # Click claim/continue button
        await self.browser.safe_click('button:has-text("Claim"), button:has-text("Continue")')
        
        return {"xp": xp, "loot": loot}
```

## PvP Implementation

```python
class PvPRunner:
    def __init__(self, browser, wallet, strategy, memory):
        self.browser = browser
        self.wallet = wallet
        self.strategy = strategy
        self.memory = memory
    
    async def run_pvp(self) -> dict:
        """Execute full PvP cycle."""
        result = {"type": "pvp", "timestamp": datetime.now()}
        
        # 1. Pre-fight checks
        state = await self.memory.get_wallet_state()
        if state["agent_wallet_pct"] < 0.10:
            return {"result": "skipped", "reason": "wallet_too_low"}
        
        # 2. Queue for match
        opponent = await self._queue_match()
        result["opponent"] = opponent
        
        # 3. Tactical Window (20 min available)
        # Inspect opponent
        opponent_stats = await self._inspect_opponent(opponent)
        
        # 4. Counter-pick combat class
        my_class = self.strategy.select_combat_class(opponent_stats)
        await self._select_class(my_class)
        result["my_class"] = my_class
        
        # 5. Equip optimal gear
        gear = self.strategy.select_gear_for_class(my_class)
        await self._equip_gear(gear)
        
        # 6. Lock and fight
        await self._lock_selections()
        
        # 7. Wait for combat result
        combat_result = await self._wait_for_result()
        result["result"] = combat_result["outcome"]
        result["drain"] = combat_result.get("drain_amount")
        
        # Record
        await self.memory.record_match(result)
        return result
    
    async def _queue_match(self) -> dict:
        """Enter matchmaking queue."""
        await self.browser.safe_click('[data-action="pvp"], button:has-text("Fight")')
        await self.wallet.approve_transaction()  # target-specific entry fee
        
        # Wait for opponent found
        await self.browser.page.wait_for_selector(
            '.opponent-found, [data-match-found]', timeout=120000
        )
        
        # Extract opponent info
        return {"address": "...", "name": "...", "level": 0}
    
    async def _inspect_opponent(self, opponent: dict) -> dict:
        """Read opponent stats during tactical window."""
        # Navigate to opponent stats panel
        await self.browser.screenshot("opponent_stats")
        
        stats = {
            "vit": await self.browser.extract_number('[data-stat="vit"]'),
            "str": await self.browser.extract_number('[data-stat="str"]'),
            "agi": await self.browser.extract_number('[data-stat="agi"]'),
            "int": await self.browser.extract_number('[data-stat="int"]'),
        }
        
        # Determine highest stat
        stats["primary"] = max(stats, key=lambda k: stats[k] or 0)
        return stats
    
    async def _select_class(self, class_name: str):
        """Select combat class."""
        await self.browser.safe_click(f'[data-class="{class_name}"]')
    
    async def _lock_selections(self):
        """Finalize all selections before combat."""
        await self.browser.safe_click('button:has-text("Lock"), button:has-text("Ready")')
    
    async def _wait_for_result(self, timeout=120) -> dict:
        """Wait for combat to resolve."""
        # Combat is on-chain calculation — may take time
        await self.browser.page.wait_for_selector(
            '.match-result, [data-result]', timeout=timeout*1000
        )
        
        # Extract result
        result_text = await self.browser.extract_text('.match-result')
        won = "win" in result_text.lower() if result_text else False
        
        await self.browser.screenshot("pvp_result")
        
        return {"outcome": "win" if won else "loss"}
```

## Gear Management

```python
async def evaluate_and_manage_gear(self, loot_item):
    """Decide what to do with new gear drop."""
    if not loot_item:
        return
    
    current_gear = await self.memory.get_equipped_gear()
    decision = self.strategy.evaluate_gear(loot_item, current_gear)
    
    if decision == "EQUIP":
        await self._equip_item(loot_item)
    elif decision == "BURN":
        await self._burn_item(loot_item)
    elif decision == "SELL":
        await self._list_item(loot_item)
    else:  # STORE
        pass  # Leave in inventory
```
