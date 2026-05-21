---
name: browser-harness
version: 1.0.0
type: playwright
language: python
dependencies: [playwright, asyncio]
---

# Browser Harness Tool

## Overview

Playwright-based browser automation for web3 dApp interaction. Supports persistent sessions, MetaMask extension loading, anti-detection, and screenshot capture.

## Installation

```bash
pip install playwright
playwright install chromium
```

## Configuration

```yaml
browser:
  engine: chromium
  headless: false
  viewport: [1920, 1080]
  user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
  state_path: "./data/browser_state.json"
  screenshots_dir: "./data/screenshots/"
  extensions:
    - path: "./extensions/metamask-flask"
  args:
    - "--disable-blink-features=AutomationControlled"
    - "--disable-features=IsolateOrigins,site-per-process"
```

## API

```python
from playwright.async_api import async_playwright

class BrowserHarness:
    async def launch(config) -> BrowserHarness
    async def navigate(url: str) -> None
    async def click(selector: str) -> None
    async def type(selector: str, text: str) -> None
    async def screenshot(name: str) -> str  # returns path
    async def extract_text(selector: str) -> str
    async def extract_number(selector: str) -> float
    async def wait_for(selector: str, timeout: int) -> Element
    async def wait_for_navigation() -> None
    async def save_state() -> None
    async def close() -> None
```

## Extension Loading (MetaMask Flask)

```python
# Launch with extension
context = await browser.new_context(
    # Persistent context with extension
    args=[
        f"--disable-extensions-except={ext_path}",
        f"--load-extension={ext_path}",
    ]
)
```

## Key Patterns

- Persistent state (cookies survive restart)
- Anti-detection (no webdriver flag, natural timing)
- Screenshot audit trail (before/after critical actions)
- Graceful error handling (retry on element not found)
- Rate limiting (self-imposed to avoid detection)
