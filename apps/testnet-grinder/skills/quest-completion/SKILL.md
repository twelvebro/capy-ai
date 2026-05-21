---
name: quest-completion
version: 1.0.0
agent: phantom
triggers: [quest_check, daily_reset, quest_available]
tools: [browser-harness]
autonomy: auto
---

# Quest Completion Skill

## Purpose

Track, prioritize, and complete all available quests (daily, milestone, social) to maximize leaderboard points and testnet rewards.

## Capabilities

- `check_quests()` — Read all quest states from UI
- `complete_daily_pve()` — Ensure 1 PvE match done today
- `complete_daily_pvp()` — Ensure 1 PvP match done today
- `complete_social(type)` — Like/RT/Share today's post
- `claim_completed()` — Claim rewards for completed quests
- `get_progress()` — Return quest completion summary

## Quest Priority Matrix

```python
QUEST_PRIORITY = [
    # (quest_type, priority, reason)
    ("daily_training", 1, "PvE match — feeds milestone + safe"),
    ("daily_battle", 2, "PvP match — feeds milestone but has risk"),
    ("social_like", 3, "Cheapest social action"),
    ("social_share", 4, "Easy social action"),
    ("social_retweet", 5, "Easy social action"),
    ("milestone_pve", 6, "Progresses naturally with daily"),
    ("milestone_pvp", 7, "Progresses naturally with daily"),
    ("milestone_level", 8, "Passive — happens via grinding"),
    ("social_link_twitter", 9, "One-time setup"),
    ("social_join_discord", 10, "One-time setup"),
    ("social_referral", 11, "Opportunistic"),
]
```

## Implementation

```python
class QuestManager:
    def __init__(self, browser, game_execution, social, memory):
        self.browser = browser
        self.game = game_execution
        self.social = social
        self.memory = memory
    
    async def check_and_complete_all(self):
        """Main quest sweep — check and complete everything available."""
        # Navigate to leaderboard/quest page
        await self.browser.navigate(active_target["pages"].get("quests") or active_target["pages"].get("leaderboard"))
        await self.browser.page.wait_for_timeout(3000)
        
        # Screenshot current quest state
        await self.browser.screenshot("quests_state")
        
        # Read quest statuses
        quests = await self._parse_quest_states()
        
        # Complete in priority order
        for quest in sorted(quests, key=lambda q: q["priority"]):
            if quest["status"] == "incomplete":
                await self._complete_quest(quest)
        
        # Claim any completed rewards
        await self._claim_all_completed()
        
        # Update memory
        await self.memory.update_quest_progress(quests)
    
    async def _parse_quest_states(self) -> list:
        """Parse quest UI to determine which are incomplete."""
        quests = []
        
        # Check each quest category tab
        for category in ["DAILY QUESTS", "PLAY PVP", "PLAY PVE", "AGENT LEVEL", "SOCIAL"]:
            # Click tab
            tab = await self.browser.page.query_selector(
                f'[role="tab"]:has-text("{category}"), button:has-text("{category}")'
            )
            if tab:
                await tab.click()
                await self.browser.page.wait_for_timeout(1000)
            
            # Extract quest items
            quest_items = await self.browser.page.query_selector_all('.quest-item, [data-quest]')
            for item in quest_items:
                text = await item.inner_text()
                # Determine if completed (checkmark, "completed" text, greyed out)
                is_complete = await item.query_selector('.completed, .check, [data-done]')
                
                quests.append({
                    "category": category,
                    "text": text,
                    "status": "complete" if is_complete else "incomplete",
                    "priority": self._get_priority(text),
                })
        
        return quests
    
    async def _complete_quest(self, quest: dict):
        """Route quest to appropriate completion method."""
        text = quest["text"].lower()
        
        if "pve" in text or "training" in text:
            # Need to do a PvE match
            if not await self.memory.did_pve_today():
                zone = "airdrop"  # Cheapest zone for quest completion
                await self.game.run_pve(zone)
        
        elif "pvp" in text or "battle" in text:
            # Need to do a PvP match
            if not await self.memory.did_pvp_today():
                await self.game.run_pvp()
        
        elif "like" in text:
            await self.social.like_today_post()
        
        elif "share" in text:
            await self.social.share_today_post()
        
        elif "retweet" in text or "rt" in text:
            await self.social.retweet_today_post()
        
        elif "twitter" in text or "link" in text:
            await self.social.link_twitter()
        
        elif "discord" in text:
            await self.social.join_discord()
    
    async def _claim_all_completed(self):
        """Click claim buttons for all completed quests."""
        claim_buttons = await self.browser.page.query_selector_all(
            'button:has-text("Claim"), [data-action="claim"]'
        )
        for btn in claim_buttons:
            if await btn.is_visible():
                await btn.click()
                await self.browser.page.wait_for_timeout(2000)
    
    def _get_priority(self, quest_text: str) -> int:
        """Map quest text to priority number."""
        text = quest_text.lower()
        if "training" in text or "pve" in text:
            return 1
        elif "battle" in text or "pvp" in text:
            return 2
        elif "like" in text:
            return 3
        elif "share" in text:
            return 4
        elif "retweet" in text:
            return 5
        return 10
```

## Daily Schedule Integration

```python
# Called by daemon every 6 hours
async def daily_quest_check(quest_manager):
    """Ensure all daily quests are on track."""
    summary = await quest_manager.check_and_complete_all()
    
    # If approaching daily reset and quests incomplete, alert
    hours_until_reset = get_hours_until_reset()
    if hours_until_reset < 2 and summary["incomplete"] > 0:
        alert(f"⚠️ {summary['incomplete']} quests incomplete, reset in {hours_until_reset}h")
```
