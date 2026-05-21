---
name: social-bot
version: 1.0.0
type: browser-automation
language: python
dependencies: [playwright]
---

# Social Bot Tool

## Overview

Browser-based social media interaction for quest completion. Uses existing session cookies (personal account) to like, retweet, and share posts. Minimal interaction — only what quests require.

## Supported Platforms

- **Twitter/X**: Like, RT, Share (via existing session)
- **Discord**: Join server (via existing session)

## Configuration

```yaml
social:
  twitter:
    cookies_path: "./data/twitter_cookies.json"
    target_account: "target_account"  # Account to interact with
    max_actions_per_day: 3  # like + RT + share = quest minimum
    
  discord:
    cookies_path: "./data/discord_cookies.json"
    server_invite: "https://discord.gg/microfun"  # TBD
```

## API

```python
class SocialBot:
    async def setup(browser_context) -> SocialBot
    async def like_latest_post(account: str) -> bool
    async def retweet_latest_post(account: str) -> bool
    async def quote_tweet(account: str, text: str = "") -> bool
    async def join_discord(invite_url: str) -> bool
    async def check_session_valid() -> bool
```

## Session Setup (Manual, One-Time)

1. Open browser manually with `headless: false`
2. Navigate to Twitter, log in normally
3. Save browser state: `await context.storage_state(path="./data/twitter_cookies.json")`
4. Same for Discord if needed
5. Agent reuses these cookies — no need to log in again

## Anti-Detection

- Uses same session as human browsing (not a bot account)
- Only interacts with 1 specific account's posts
- Maximum 3 actions/day (quest minimum)
- Random timing (not at exact same time each day)
- Reads other posts/scrolls before engaging (looks natural)

## Rate Limits (Self-Imposed)

| Action | Max/Day | Reason |
|--------|---------|--------|
| Like | 1 | Quest minimum |
| Retweet | 1 | Quest minimum |
| Quote/Share | 1 | Quest minimum |
| Page loads | 5 | Browse + engage |

## Error Handling

- Session expired → Alert user to re-login manually
- Account suspended → Stop all social, alert immediately
- Element not found → Screenshot + skip (don't retry aggressively)
- Rate limited by platform → Wait 1h, try again
