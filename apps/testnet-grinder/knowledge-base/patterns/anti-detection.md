---
title: Anti-Detection Patterns
created: 2026-05-18
---

# Anti-Detection & Human-Like Behavior

## Core Principles

1. **Look human**: Random delays, natural mouse movement, varied patterns
2. **Be consistent**: Same browser fingerprint, same session, same wallet
3. **Don't spam**: Respect rate limits, add breathing room between actions
4. **Be invisible**: Don't trigger heuristic bot detection

## Timing Patterns

```python
import random
import asyncio

class HumanTimer:
    """Generate human-like delays between actions."""
    
    @staticmethod
    async def between_actions():
        """Delay between consecutive game actions (3-8 seconds)."""
        delay = random.uniform(3.0, 8.0)
        await asyncio.sleep(delay)
    
    @staticmethod
    async def before_click():
        """Short delay before clicking (0.5-2 seconds)."""
        delay = random.uniform(0.5, 2.0)
        await asyncio.sleep(delay)
    
    @staticmethod
    async def reading_page():
        """Simulating reading a page (5-15 seconds)."""
        delay = random.uniform(5.0, 15.0)
        await asyncio.sleep(delay)
    
    @staticmethod
    async def between_sessions():
        """Delay between major sessions (30-120 seconds)."""
        delay = random.uniform(30.0, 120.0)
        await asyncio.sleep(delay)
    
    @staticmethod
    async def typing(text):
        """Type with human-like speed (50-150ms per char)."""
        for char in text:
            await asyncio.sleep(random.uniform(0.05, 0.15))
            yield char
```

## Mouse Movement

```python
async def human_mouse_move(page, target_x, target_y):
    """
    Move mouse to target with natural curve (not straight line).
    Uses Bezier-like interpolation.
    """
    current = await page.evaluate('() => ({x: window.mouseX || 0, y: window.mouseY || 0})')
    
    # Generate control points for natural curve
    steps = random.randint(10, 25)
    
    # Add slight randomness to path (not perfectly linear)
    for i in range(steps):
        t = i / steps
        # Simple easing: faster in middle, slower at ends
        ease_t = t * t * (3 - 2 * t)  # smoothstep
        
        x = current['x'] + (target_x - current['x']) * ease_t
        y = current['y'] + (target_y - current['y']) * ease_t
        
        # Add micro-jitter (humans are never perfectly smooth)
        x += random.uniform(-2, 2)
        y += random.uniform(-2, 2)
        
        await page.mouse.move(x, y)
        await asyncio.sleep(random.uniform(0.01, 0.03))
```

## Browser Fingerprint Consistency

```python
BROWSER_CONFIG = {
    # Keep consistent across sessions
    "viewport": {"width": 1920, "height": 1080},
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "locale": "en-US",
    "timezone_id": "Asia/Jakarta",
    "color_scheme": "dark",
    
    # Use persistent context (keeps cookies, localStorage)
    "storage_state": "./data/browser_state.json",
    
    # Don't use obvious automation flags
    "args": [
        "--disable-blink-features=AutomationControlled",
        "--disable-features=IsolateOrigins,site-per-process",
    ]
}
```

## Session Management

```python
class SessionManager:
    """Maintain persistent browser sessions to avoid reconnection spam."""
    
    def __init__(self, state_path="./data/browser_state.json"):
        self.state_path = state_path
    
    async def save_state(self, context):
        """Save cookies, localStorage after each session."""
        state = await context.storage_state()
        with open(self.state_path, 'w') as f:
            json.dump(state, f)
    
    async def load_state(self, browser):
        """Restore previous session state."""
        if os.path.exists(self.state_path):
            context = await browser.new_context(storage_state=self.state_path)
        else:
            context = await browser.new_context(**BROWSER_CONFIG)
        return context
```

## Rate Limiting

```python
class RateLimiter:
    """Self-imposed rate limits to avoid detection."""
    
    LIMITS = {
        "page_loads_per_hour": 20,
        "transactions_per_hour": 10,
        "clicks_per_minute": 8,
        "screenshots_per_minute": 5,
    }
    
    def __init__(self):
        self.counters = defaultdict(list)
    
    async def wait_if_needed(self, action_type):
        """Block if we're approaching rate limit."""
        limit = self.LIMITS.get(action_type, 30)
        window = 3600 if "hour" in action_type else 60
        
        # Clean old entries
        cutoff = time.time() - window
        self.counters[action_type] = [
            t for t in self.counters[action_type] if t > cutoff
        ]
        
        # Check if at limit
        if len(self.counters[action_type]) >= limit:
            wait_time = self.counters[action_type][0] - cutoff
            await asyncio.sleep(wait_time + random.uniform(1, 5))
        
        # Record this action
        self.counters[action_type].append(time.time())
```

## Detection Signals to Avoid

| Signal | Detection Method | Our Mitigation |
|--------|-----------------|----------------|
| Headless browser | navigator.webdriver | Remove automation flags |
| Consistent timing | Click interval analysis | Random delays |
| Linear mouse | Movement pattern analysis | Bezier curves + jitter |
| Missing human events | No scroll, no hover | Add scroll/hover |
| Rapid actions | Action frequency | Rate limiter |
| Fresh profile | No cookies/history | Persistent context |
| Same viewport | Fixed resolution | Slight variation (±5px) |
| No focus/blur | Tab switching | Simulate occasional blur |

## Emergency Measures

If detection is suspected:
1. **Immediately pause** all automation
2. **Increase all delays** by 2x
3. **Add idle time** (5-10 min of doing nothing)
4. **Rotate user-agent** to latest version
5. **Clear cookies** only if forced (but prefer maintaining session)
6. **Manual session** — do 1-2 actions manually to "reset" pattern
