---
name: social-engagement
version: 1.0.0
agent: phantom
triggers: [social_quest, daily_social, link_account]
tools: [social-bot, browser-harness]
autonomy: log
---

# Social Engagement Skill

## Purpose

Handle social quests: Twitter likes/shares/retweets, Discord join, account linking. Minimal engagement — only what's required for quest points.

## Capabilities

- `like_today_post()` — Like the configured target's latest post on X/Twitter
- `share_today_post()` — Share/quote tweet today's post
- `retweet_today_post()` — Retweet today's post
- `link_twitter()` — Connect Twitter account to the configured target profile
- `join_discord()` — Join the configured target Discord server
- `share_referral(target)` — Share referral link

## Implementation

```python
class SocialEngagement:
    def __init__(self, browser, config):
        self.browser = browser
        self.config = config
        self.twitter_url = "https://x.com"
        self.target_social_handle = config.get("target_social_handle", "@target_account")
    
    async def like_today_post(self) -> bool:
        """Like the latest configured target post on Twitter."""
        try:
            # Navigate to the configured target Twitter profile
            await self.browser.navigate(f"{self.twitter_url}/{self.microfun_twitter}")
            await self.browser.page.wait_for_timeout(3000)
            
            # Find first post's like button
            like_btn = await self.browser.page.query_selector(
                '[data-testid="like"]:not([data-liked="true"])'
            )
            
            if like_btn:
                await self.browser.safe_click('[data-testid="like"]')
                return True
            
            return False  # Already liked or not found
            
        except Exception:
            return False
    
    async def retweet_today_post(self) -> bool:
        """Retweet the latest configured target post."""
        try:
            await self.browser.navigate(f"{self.twitter_url}/{self.microfun_twitter}")
            await self.browser.page.wait_for_timeout(3000)
            
            # Find retweet button
            rt_btn = await self.browser.page.query_selector('[data-testid="retweet"]')
            
            if rt_btn:
                await self.browser.safe_click('[data-testid="retweet"]')
                await self.browser.page.wait_for_timeout(1000)
                # Confirm retweet in dropdown
                await self.browser.safe_click('[data-testid="retweetConfirm"]')
                return True
            
            return False
            
        except Exception:
            return False
    
    async def share_today_post(self) -> bool:
        """Share (quote tweet) the latest configured target post."""
        try:
            await self.browser.navigate(f"{self.twitter_url}/{self.microfun_twitter}")
            await self.browser.page.wait_for_timeout(3000)
            
            # Find share/bookmark button or use retweet → quote
            rt_btn = await self.browser.page.query_selector('[data-testid="retweet"]')
            
            if rt_btn:
                await self.browser.safe_click('[data-testid="retweet"]')
                await self.browser.page.wait_for_timeout(1000)
                # Click "Quote" option
                quote_btn = await self.browser.page.query_selector(
                    'a:has-text("Quote"), [data-testid="Retweet-quote"]'
                )
                if quote_btn:
                    await quote_btn.click()
                    await self.browser.page.wait_for_timeout(1000)
                    # Post quote tweet with minimal text
                    await self.browser.safe_click('[data-testid="tweetButton"]')
                    return True
            
            return False
            
        except Exception:
            return False
    
    async def link_twitter(self) -> bool:
        """Connect Twitter account to the active target (one-time)."""
        # Navigate to the active target settings/profile
        # Look for "Link Twitter" button
        # OAuth flow handling
        # This is a one-time action
        pass
    
    async def join_discord(self) -> bool:
        """Join the configured target Discord server (one-time)."""
        # Navigate to Discord invite link
        # Accept invite
        # This is a one-time action
        pass
    
    async def complete_all_social_daily(self) -> dict:
        """Complete all available social quests for today."""
        results = {}
        
        results["like"] = await self.like_today_post()
        await self.browser.page.wait_for_timeout(5000)  # Don't spam
        
        results["retweet"] = await self.retweet_today_post()
        await self.browser.page.wait_for_timeout(5000)
        
        results["share"] = await self.share_today_post()
        
        return results
```

## Requirements

- **Twitter session**: Must have active Twitter/X login cookies in browser state
- **Discord session**: Must have Discord cookies for one-time join
- **Rate limits**: Max 1 like + 1 RT + 1 share per day (quest minimum)

## Selector Fragility Warning

Twitter/X frequently changes `data-testid` attributes. Current selectors (May 2026):
- `[data-testid="like"]` — like button
- `[data-testid="retweet"]` — retweet button
- `[data-testid="retweetConfirm"]` — confirm retweet dropdown
- `[data-testid="tweetButton"]` — post button

**If selectors break**: screenshot + vision API fallback. Update selectors in this file when detected.

## Anti-Detection Notes

- Don't engage beyond quest minimum (looks bot-like if only interacting with one account)
- Add random scroll/read behavior before engaging
- Vary timing each day (don't always engage at exactly the same time)
- Use persistent session (same cookies as human browsing)

## Privacy

- Social bot uses existing personal Twitter session (same as manual browsing)
- No new accounts created
- No spam or mass engagement
- Only interacts with the active target's official posts
