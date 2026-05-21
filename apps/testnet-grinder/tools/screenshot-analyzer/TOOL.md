---
name: screenshot-analyzer
version: 1.0.0
type: vision-api
language: python
dependencies: [anthropic, pillow]
---

# Screenshot Analyzer Tool

## Overview

Uses Claude Vision API to analyze game screenshots — read UI elements, understand game state, extract data that's hard to parse via DOM. Critical for boss encounters and unfamiliar UI states.

## Use Cases

1. **Boss encounter**: Read boss HP, type, available commands
2. **Unknown UI state**: When DOM parsing fails, use vision
3. **Opponent analysis**: Read stat panels during tactical window
4. **Error detection**: Identify error modals, maintenance pages
5. **Gear inspection**: Read item stats from inventory UI

## API

```python
import anthropic
import base64
from pathlib import Path

class ScreenshotAnalyzer:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
    
    async def analyze(self, screenshot_path: str, question: str) -> str:
        """Ask a question about a screenshot."""
        image_data = base64.standard_b64encode(
            Path(screenshot_path).read_bytes()
        ).decode("utf-8")
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": image_data
                    }},
                    {"type": "text", "text": question}
                ]
            }]
        )
        
        return response.content[0].text
    
    async def read_game_state(self, screenshot_path: str) -> dict:
        """Extract structured game state from screenshot."""
        prompt = """Analyze this game screenshot and extract:
        1. Current page/screen name
        2. Any visible stats (HP, XP, level, energy)
        3. Available buttons/actions
        4. Any error messages or alerts
        5. Opponent info (if PvP)
        
        Return as JSON."""
        
        result = await self.analyze(screenshot_path, prompt)
        return json.loads(result)
    
    async def read_boss_state(self, screenshot_path: str) -> dict:
        """Extract boss encounter state."""
        prompt = """This is a boss fight screen. Extract:
        1. Boss name and type
        2. Boss HP (current/max or percentage)
        3. My agent HP
        4. Available commands/buttons
        5. Any status effects
        
        Return as JSON."""
        
        return json.loads(await self.analyze(screenshot_path, prompt))
    
    async def read_opponent_stats(self, screenshot_path: str) -> dict:
        """Extract PvP opponent stats from tactical window."""
        prompt = """This shows a PvP opponent's stats. Extract:
        1. Opponent name
        2. Level
        3. VIT stat value
        4. STR stat value
        5. AGI stat value
        6. INT stat value
        7. Equipped gear (if visible)
        8. Archetype/class
        
        Return as JSON."""
        
        return json.loads(await self.analyze(screenshot_path, prompt))
```

## Budget Management

```yaml
vision_api:
  max_calls_per_day: 50
  max_calls_per_hour: 10
  cost_per_call: ~$0.003 (sonnet, 1 image + short prompt)
  daily_budget: ~$0.15
```

## When to Use Vision vs DOM

| Situation | Method |
|-----------|--------|
| Known UI element (button, text) | DOM selector (faster, free) |
| Unknown/changed UI | Vision API (reliable fallback) |
| Boss encounter (complex state) | Vision API (rich understanding) |
| Simple number extraction | DOM selector |
| Error diagnosis | Vision API |
| First time on new page | Vision API (map the UI) |

## Fallback Chain

```
1. Try DOM selector → if found, use it (free, fast)
2. If not found → screenshot + Vision API (costs $, slower)
3. If Vision fails → alert human
```
