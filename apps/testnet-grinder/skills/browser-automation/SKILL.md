---
name: browser-automation
version: 1.0.0
agent: phantom
triggers: [navigate, click, screenshot, extract, wait]
tools: [browser-harness, screenshot-analyzer]
autonomy: auto
---

# Browser Automation Skill

## Purpose

Core Playwright-based browser control. All web interactions route through this skill. Handles navigation, element interaction, state capture, and anti-detection.

## Capabilities

### Navigation
- `navigate(url)` — Go to URL, wait for load
- `switch_tab(tab_name)` — Click tab element
- `go_back()` — Browser back button
- `refresh()` — Reload current page

### Interaction
- `safe_click(selector)` — Human-like click with random delay
- `type_text(selector, text)` — Human-speed typing
- `select_option(dropdown, option)` — Dropdown selection
- `scroll_to(element)` — Smooth scroll to element
- `hover(selector)` — Mouse hover for tooltips

### State Capture
- `screenshot(context)` — Capture current viewport
- `extract_text(selector)` — Get text content
- `extract_number(selector)` — Parse numeric value
- `extract_table(selector)` — Parse HTML table to data
- `page_state()` — Full page state snapshot (URL, title, key elements)

### Waiting
- `wait_for_element(selector, timeout)` — Wait for element to appear
- `wait_for_navigation()` — Wait for page load
- `wait_for_idle()` — Wait for network idle
- `wait_for_absence(selector)` — Wait for element to disappear (loading)

## Implementation

```python
from playwright.async_api import async_playwright, Page, BrowserContext
import random
import asyncio
from datetime import datetime

class BrowserAutomation:
    def __init__(self, config):
        self.config = config
        self.page: Page = None
        self.context: BrowserContext = None
        self.rate_limiter = RateLimiter()
        self.screenshots_dir = "./data/screenshots/"
    
    async def init(self):
        """Initialize browser with persistent context."""
        pw = await async_playwright().start()
        browser = await pw.chromium.launch(
            headless=self.config.get("headless", False),
            args=["--disable-blink-features=AutomationControlled"]
        )
        
        # Load persistent state if exists
        state_path = self.config.get("state_path", "./data/browser_state.json")
        if os.path.exists(state_path):
            self.context = await browser.new_context(storage_state=state_path)
        else:
            self.context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=self.config["user_agent"],
                locale="en-US",
                timezone_id="Asia/Jakarta",
            )
        
        self.page = await self.context.new_page()
    
    async def navigate(self, url: str):
        """Navigate to URL with human-like behavior."""
        await self.rate_limiter.wait_if_needed("page_loads_per_hour")
        await self.page.goto(url, wait_until="networkidle")
        await asyncio.sleep(random.uniform(1.0, 3.0))
    
    async def safe_click(self, selector: str):
        """Click with anti-detection delays and mouse movement."""
        await self.rate_limiter.wait_if_needed("clicks_per_minute")
        
        element = await self.page.wait_for_selector(selector, state='visible')
        box = await element.bounding_box()
        
        if box:
            # Move mouse naturally
            x = box['x'] + box['width'] * random.uniform(0.3, 0.7)
            y = box['y'] + box['height'] * random.uniform(0.3, 0.7)
            await self.page.mouse.move(x, y, steps=random.randint(8, 20))
        
        await asyncio.sleep(random.uniform(0.3, 1.0))
        await element.click()
        await asyncio.sleep(random.uniform(0.5, 1.5))
    
    async def screenshot(self, context: str = "") -> str:
        """Take screenshot, return path."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = f"{self.screenshots_dir}/{context}_{timestamp}.png"
        await self.page.screenshot(path=path)
        return path
    
    async def extract_text(self, selector: str) -> str:
        """Extract text content from element."""
        element = await self.page.query_selector(selector)
        if element:
            return await element.inner_text()
        return None
    
    async def save_state(self):
        """Persist browser state (cookies, localStorage)."""
        state = await self.context.storage_state()
        with open(self.config["state_path"], 'w') as f:
            import json
            json.dump(state, f)
    
    async def close(self):
        """Save state and close browser."""
        await self.save_state()
        await self.context.close()
```

## Error Handling

| Error | Action |
|-------|--------|
| Element not found | Screenshot → wait 5s → retry (max 3) |
| Navigation timeout | Refresh → retry |
| Page crash | Restart browser → restore state |
| Extension popup | Handle popup → continue |

## Anti-Detection Integration

This skill integrates `knowledge-base/patterns/anti-detection.md`:
- Random delays between all actions
- Natural mouse movement curves
- Persistent session (no fresh profile each time)
- Rate limiting on all operations
- Viewport consistency with micro-variations
