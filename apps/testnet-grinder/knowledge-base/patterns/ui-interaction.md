---
title: Web3 dApp UI Interaction Patterns
created: 2026-05-18
---

# Common UI Interaction Patterns

## Web3 dApp Universal Elements

### Wallet Connection Area (Top-Right typically)
```python
WALLET_SELECTORS = [
    'button:has-text("Connect Wallet")',
    'button:has-text("Connect")',
    '[data-testid="connect-wallet"]',
    '.wallet-connect-btn',
    'button:has-text("Sign In")',
]
```

### Transaction Confirmation Modals
```python
TX_CONFIRM_SELECTORS = [
    'button:has-text("Confirm")',
    'button:has-text("Submit")',
    'button:has-text("Execute")',
    '[data-testid="confirm-tx"]',
]
```

### Loading/Processing States
```python
LOADING_SELECTORS = [
    '.loading', '.spinner', '[data-loading="true"]',
    'text=Processing', 'text=Confirming',
    '.skeleton', '.pulse',
]
```

### Success/Error Toasts
```python
SUCCESS_SELECTORS = [
    '.toast-success', '.notification-success',
    'text=Success', 'text=Confirmed',
    '[data-status="success"]',
]

ERROR_SELECTORS = [
    '.toast-error', '.notification-error',
    'text=Failed', 'text=Error', 'text=Reverted',
    '[data-status="error"]',
]
```

## Interaction Best Practices

### Wait Before Click
```python
async def safe_click(page, selector, delay_range=(3, 8)):
    """Human-like click with random delay."""
    import random
    
    # Wait for element to be visible and stable
    element = await page.wait_for_selector(selector, state='visible')
    
    # Random pre-click delay
    await page.wait_for_timeout(random.randint(*delay_range) * 1000)
    
    # Scroll element into view
    await element.scroll_into_view_if_needed()
    
    # Move mouse to element (human-like)
    box = await element.bounding_box()
    if box:
        # Click at slightly randomized position within element
        x = box['x'] + box['width'] * random.uniform(0.3, 0.7)
        y = box['y'] + box['height'] * random.uniform(0.3, 0.7)
        await page.mouse.move(x, y, steps=random.randint(5, 15))
    
    # Click
    await element.click()
    
    # Post-click delay
    await page.wait_for_timeout(random.randint(500, 1500))
```

### Wait for Page State
```python
async def wait_for_ready(page, timeout=30):
    """Wait for page to be fully loaded and interactive."""
    # Wait for network idle
    await page.wait_for_load_state('networkidle', timeout=timeout*1000)
    
    # Wait for any loading indicators to disappear
    for selector in LOADING_SELECTORS:
        try:
            await page.wait_for_selector(selector, state='hidden', timeout=5000)
        except:
            pass
```

### Screenshot for State Verification
```python
async def capture_state(page, context=""):
    """Take screenshot and return for analysis."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = f"./data/screenshots/{context}_{timestamp}.png"
    await page.screenshot(path=path, full_page=False)
    return path
```

## Common dApp Page Patterns

### Tab Navigation
```python
async def switch_tab(page, tab_name):
    """Switch between tabs in a dApp interface."""
    tab = await page.wait_for_selector(
        f'[role="tab"]:has-text("{tab_name}"), '
        f'.tab:has-text("{tab_name}"), '
        f'a:has-text("{tab_name}")'
    )
    await safe_click(page, tab)
    await page.wait_for_timeout(1000)
```

### Modal/Dialog Handling
```python
async def handle_modal(page, action="confirm"):
    """Handle popup modals (confirm/dismiss)."""
    modal = await page.wait_for_selector('[role="dialog"], .modal', timeout=5000)
    
    if action == "confirm":
        btn = await modal.query_selector('button:has-text("Confirm"), button:has-text("OK")')
    else:
        btn = await modal.query_selector('button:has-text("Cancel"), button:has-text("Close")')
    
    if btn:
        await btn.click()
```

### Dropdown/Select
```python
async def select_option(page, dropdown_selector, option_text):
    """Select from dropdown menu."""
    # Open dropdown
    await safe_click(page, dropdown_selector)
    await page.wait_for_timeout(500)
    
    # Select option
    option = await page.wait_for_selector(f'[role="option"]:has-text("{option_text}")')
    await option.click()
```

## Data Extraction

### Read Numeric Values
```python
async def extract_number(page, selector):
    """Extract numeric value from page element."""
    element = await page.query_selector(selector)
    if not element:
        return None
    text = await element.inner_text()
    # Remove currency symbols, commas, etc.
    import re
    numbers = re.findall(r'[\d.]+', text.replace(',', ''))
    return float(numbers[0]) if numbers else None
```

### Read Table Data
```python
async def extract_table(page, table_selector):
    """Extract table data as list of dicts."""
    rows = await page.query_selector_all(f'{table_selector} tr')
    headers = []
    data = []
    
    for i, row in enumerate(rows):
        cells = await row.query_selector_all('td, th')
        texts = [await c.inner_text() for c in cells]
        
        if i == 0:
            headers = texts
        else:
            data.append(dict(zip(headers, texts)))
    
    return data
```
