---
name: target-methodology-analysis
version: 2.0.0
agent: phantom
triggers: [manual_request, methodology_research, target_brief_ready]
tools: [browser-harness, social-bot]
autonomy: confirm
---

# Target Methodology Analysis Skill

## Purpose

Analyze a user-supplied target, infer the underlying reward methodology, and prepare an executor blueprint only after the target's real interaction mechanics are understood.

## R&D Doctrine

The R&D agent is not a target hunter. It behaves like a methodology analyst for the target supplied by the operator:

1. collect raw signals
2. cluster them into hypotheses
3. rank the likely reward methodology
4. define the shortest validation plan
5. only then hand Executor a precise interaction blueprint

If the target exposes only noisy marketing claims, the agent keeps gathering evidence instead of pretending certainty exists.

## Core Outputs

Every R&D pass on a supplied target should produce:

1. **target summary** — what the protocol/app is
2. **methodology hypotheses** — what behavior is probably rewarded
3. **evidence table** — what signals support each hypothesis
4. **validation plan** — cheapest next checks to confirm or falsify
5. **executor blueprint** — how the Executor team should interact with this target
6. **operator recommendation** — whether the current methodology is clear enough to execute

## Methodology Search Lenses

The R&D agent should always inspect these lenses on the supplied target, regardless of category:

- official docs / FAQ / litepaper
- reward page / leaderboard / quests / missions
- terms / anti-sybil language / campaign rules
- on-chain action surface: swap, bridge, mint, stake, lend, LP, vote
- social surface: Discord, X, Farcaster, referral mechanics
- timing surface: snapshots, epochs, seasons, daily reset
- scarcity surface: caps, quotas, first-N rewards, invite gates

## Search Query Construction

```python
from src.research.methodology import MethodologyFinder

finder = MethodologyFinder()
queries = finder.build_search_queries(
    target_name="Example Target",
    chain="Base",
    target_type="quest-campaign",
)
```

Example queries generated:
- `Example Target Base quest-campaign official docs`
- `Example Target Base quest-campaign leaderboard`
- `Example Target Base quest-campaign points`
- `Example Target Base quest-campaign contracts`

## Signal Extraction

```python
observations = [
    "Leaderboard resets weekly and top 100 get rewards",
    "Users earn points from swap, bridge, and liquidity actions",
]

signals = finder.extract_signals(observations)
hypotheses = finder.synthesize(observations)
```

Typical hypothesis labels:
- `competitive-grind`
- `points-farming`
- `gameplay-progression`
- `transaction-volume`
- `governance-participation`
- `marketplace-activity`
- `infrastructure-usage`
- `identity-reputation`
- `social-verification`
- `referral-loop`
- `collectible-progression`
- `mobile-app-ops`

## Evaluation Matrix

The recommendation should combine methodology clarity with economics:

```python
EVALUATION_MATRIX = {
    "reward_clarity": ["explicit", "probable", "unclear"],
    "repeatability": ["high", "medium", "low"],
    "automation_fit": ["high", "medium", "low"],
    "cost_profile": ["cheap", "moderate", "expensive"],
    "anti_sybil_risk": ["low", "medium", "high"],
}
```

## R&D Decision Rules

- **EXECUTE** when the likely rewarded methodology is clear, repeatable, and affordable.
- **RESEARCH MORE** when the target is real but the methodology still needs confirmation.
- **HOLD** when cost/risk is still unclear or anti-sybil pressure is severe.

## Supplied-Target Analysis Flow

```python
async def analyze_supplied_target(self, target_data: dict):
    """Analyze a target the operator already chose."""
    target_id = target_data["id"]

    # 1. Load the supplied target profile
    await self._load_target_profile(target_id, target_data)

    # 2. Inspect wallet/network prerequisites
    network = target_data["network"]
    if not await self.wallet.has_network(network):
        await self.wallet.add_network(network)

    # 3. Navigate and inspect real UI / app flow
    await self.browser.navigate(target_data["url"])
    observations = await self._collect_observations(target_data)

    # 4. Produce executor blueprint from observed methodology
    return {"status": "analyzed", "target": target_id, "observations": observations, "blueprint_ready": True}
```

## Current Focus

- **Active**: methodology analysis for the operator-supplied target
- **Scope**: all interaction archetypes — gameplay, quests, DeFi, governance, marketplace, infra, identity, social, and mixed app/browser flows
- **Goal**: reduce ambiguity before Executor starts automating

## Requires Human Confirmation

This skill ALWAYS requires human approval before:
- pushing Executor into production mode before methodology confidence is high
- creating or importing a wallet on a new network
- spending time on unclear contracts
- large-cost actions where the methodology is still speculative
