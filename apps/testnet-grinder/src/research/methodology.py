"""Methodology analysis primitives for user-supplied targets.

Pure logic only: generate search plans, score signals, and synthesize
repeatable methodology hypotheses from messy observations.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SignalEvidence:
    source: str
    signal_type: str
    value: str
    confidence: float = 0.5
    weight: float = 1.0

    @property
    def score(self) -> float:
        return max(0.0, min(1.0, self.confidence)) * max(self.weight, 0.0)


@dataclass
class MethodologyHypothesis:
    label: str
    score: float
    evidence: list[SignalEvidence] = field(default_factory=list)
    rationale: str = ""
    next_checks: list[str] = field(default_factory=list)
    executor_focus: list[str] = field(default_factory=list)
    automation_risks: list[str] = field(default_factory=list)


@dataclass
class ExecutionBlueprint:
    surface: str
    primary_methodology: str
    interaction_traits: list[str] = field(default_factory=list)
    research_tracks: list[str] = field(default_factory=list)
    executor_workstreams: list[str] = field(default_factory=list)
    validation_steps: list[str] = field(default_factory=list)
    selector_priorities: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)


class MethodologyFinder:
    """Turns scattered target observations into actionable R&D hypotheses."""

    SEARCH_LENSES = [
        "official docs",
        "faq",
        "terms",
        "quests",
        "leaderboard",
        "points",
        "airdrop",
        "bridging",
        "contracts",
        "community",
        "referral",
        "timeline",
    ]

    TYPE_LENSES = {
        "competitive-game": ["arena", "energy", "inventory", "season rewards", "boss fight"],
        "quest-campaign": ["missions", "check-in", "claim", "tasks", "daily reset"],
        "defi": ["swap", "bridge", "stake", "liquidity", "contracts"],
        "nft": ["mint", "collection", "rarity", "marketplace", "badge"],
        "governance": ["vote", "delegate", "proposal", "snapshot", "forum"],
        "marketplace": ["bid", "list", "trade", "floor", "orderbook"],
        "infra-tooling": ["api", "deploy", "attest", "node", "worker"],
        "identity": ["passport", "credential", "attestation", "profile", "reputation"],
    }

    SURFACE_HINTS = {
        "web-app": ["website", "browser", "dashboard", "leaderboard", "connect wallet"],
        "mobile-app": ["android", "ios", "apk", "testflight", "app store"],
        "mixed": ["browser", "android", "ios", "qr", "deep link"],
    }

    SIGNAL_RULES = {
        "leaderboard": {
            "keywords": ["leaderboard", "rank", "top", "season", "snapshot"],
            "label": "competitive-grind",
            "weight": 1.2,
        },
        "points": {
            "keywords": ["points", "xp", "missions", "earn", "quests"],
            "label": "points-farming",
            "weight": 1.0,
        },
        "gameplay": {
            "keywords": [
                "energy", "stamina", "arena", "battle", "pve", "pvp",
                "boss", "inventory", "gear", "class", "raid", "dungeon",
            ],
            "label": "gameplay-progression",
            "weight": 1.25,
        },
        "referral": {
            "keywords": ["referral", "invite", "code", "share"],
            "label": "referral-loop",
            "weight": 0.8,
        },
        "social": {
            "keywords": ["twitter", "discord", "farcaster", "social", "follow"],
            "label": "social-verification",
            "weight": 0.7,
        },
        "defi": {
            "keywords": ["swap", "bridge", "lend", "stake", "liquidity", "vault", "borrow"],
            "label": "transaction-volume",
            "weight": 1.1,
        },
        "nft": {
            "keywords": ["mint", "badge", "collectible", "nft", "rarity"],
            "label": "collectible-progression",
            "weight": 0.9,
        },
        "mobile": {
            "keywords": ["android", "ios", "apk", "testflight", "app store", "install"],
            "label": "mobile-app-ops",
            "weight": 0.85,
        },
        "governance": {
            "keywords": ["vote", "proposal", "delegate", "snapshot", "forum", "governance"],
            "label": "governance-participation",
            "weight": 1.0,
        },
        "marketplace": {
            "keywords": ["bid", "listing", "list", "orderbook", "trade", "floor price", "marketplace"],
            "label": "marketplace-activity",
            "weight": 0.95,
        },
        "infrastructure": {
            "keywords": ["deploy", "rpc", "api", "node", "worker", "proof", "attest", "inference"],
            "label": "infrastructure-usage",
            "weight": 1.15,
        },
        "identity": {
            "keywords": ["credential", "passport", "profile", "reputation", "attestation", "verify"],
            "label": "identity-reputation",
            "weight": 0.9,
        },
    }

    EXECUTOR_PATTERNS = {
        "competitive-grind": {
            "focus": [
                "map scoring formula and reset cadence",
                "optimize highest-EV repeatable loop",
                "track rank-sensitive timing windows",
            ],
            "risks": ["leaderboard sniping near snapshot", "anti-bot scrutiny on repetitive loops"],
            "checks": [
                "Capture leaderboard before and after one cycle",
                "Measure score deltas for each activity",
                "Verify whether season snapshot rewards placement or volume",
            ],
        },
        "points-farming": {
            "focus": [
                "enumerate all repeatable missions and claim actions",
                "separate passive accrual from claim-gated steps",
                "find caps, cooldowns, and cheapest daily route",
            ],
            "risks": ["daily caps hidden in backend", "points credited asynchronously"],
            "checks": [
                "Run one low-cost quest and verify point posting latency",
                "Document daily and weekly reset boundaries",
                "Identify whether tasks stack or must be claimed immediately",
            ],
        },
        "gameplay-progression": {
            "focus": [
                "model the gameplay loop from lobby → match → reward → upgrade",
                "discover stateful surfaces: energy, loadout, inventory, cooldowns",
                "separate deterministic flows from tactic-dependent combat decisions",
            ],
            "risks": ["UI state explosion", "combat logic may require per-scene selectors", "wallet popups mid-run"],
            "checks": [
                "Record every scene transition in one full run",
                "List wallet-signing moments and cost gates",
                "Measure energy consumption, regen rules, and failure penalties",
            ],
        },
        "transaction-volume": {
            "focus": [
                "identify cheapest contract interaction set",
                "measure whether unique contracts or repeated volume matters",
                "sequence executor tasks to minimize gas and bridge churn",
            ],
            "risks": ["gas bleed", "anti-sybil heuristics on repetitive tx patterns"],
            "checks": [
                "Benchmark minimum viable tx bundle",
                "Verify eligibility rules for unique days or unique contracts",
                "Check whether balance must remain deposited until snapshot",
            ],
        },
        "social-verification": {
            "focus": [
                "map one-time account linking versus repeatable daily social actions",
                "identify official channels and proof requirements",
            ],
            "risks": ["platform rate limits", "OAuth/linking fragility"],
            "checks": [
                "Confirm which social links are mandatory",
                "Test whether actions must be completed in-app or externally",
            ],
        },
        "referral-loop": {
            "focus": [
                "model invite depth, unlock thresholds, and reward asymmetry",
                "determine whether executor work should optimize invitations or core usage",
            ],
            "risks": ["high sybil sensitivity", "manual verification gates"],
            "checks": [
                "Find referral payout thresholds",
                "Verify whether referral rewards depend on downstream activity",
            ],
        },
        "collectible-progression": {
            "focus": [
                "map collectible unlock path, badge dependencies, and milestone gating",
                "identify whether collectibles are cosmetic or unlock higher-EV tasks",
            ],
            "risks": ["rare-drop randomness", "hidden prerequisite chains"],
            "checks": [
                "Trace one collectible path end-to-end",
                "Check whether collectibles unlock new quests or tiers",
            ],
        },
        "mobile-app-ops": {
            "focus": [
                "map install/login/device-binding flow before executor work starts",
                "separate app-native actions from wallet/browser handoffs",
            ],
            "risks": ["device fingerprinting", "deep-link jumps between app and wallet/browser"],
            "checks": [
                "Document login and recovery flow",
                "Check whether device binding blocks account rotation",
            ],
        },
        "governance-participation": {
            "focus": [
                "map proposal/voting lifecycle and eligibility gates",
                "determine whether voting power, delegation, or forum activity drives rewards",
                "sequence wallet signatures, forum proof, and snapshot timing",
            ],
            "risks": ["snapshot cutoff mistakes", "forum and wallet identity mismatch"],
            "checks": [
                "Verify voting eligibility requirements",
                "Check whether off-chain forum tasks are required before voting",
                "Measure reward dependency on participation count versus voting weight",
            ],
        },
        "marketplace-activity": {
            "focus": [
                "model listing, bidding, and fill lifecycle",
                "identify whether volume, unique items, or successful fills matter most",
                "separate browsing events from economically meaningful actions",
            ],
            "risks": ["capital lockup in listings", "order expiry and fill randomness"],
            "checks": [
                "Benchmark minimum viable listing/bid cycle",
                "Verify whether canceled orders still count",
                "Check whether rewards depend on fill completion or raw activity",
            ],
        },
        "infrastructure-usage": {
            "focus": [
                "map technical workload: deploy, invoke, attest, or prove",
                "identify off-chain proof submission versus on-chain confirmation",
                "separate one-time setup from repeatable reward-bearing usage",
            ],
            "risks": ["API quotas", "hidden infrastructure costs", "asynchronous proof settlement"],
            "checks": [
                "Run one end-to-end infra task from setup to reward confirmation",
                "Measure latency between job completion and credit assignment",
                "Verify whether usage breadth or sustained uptime matters more",
            ],
        },
        "identity-reputation": {
            "focus": [
                "map profile, credential, and attestation prerequisites",
                "determine which identity proofs unlock higher-value tasks",
                "separate one-time reputation setup from repeatable maintenance actions",
            ],
            "risks": ["irreversible identity binding", "manual review or KYC gates"],
            "checks": [
                "List mandatory attestations and proof documents",
                "Verify whether identity score decays or compounds over time",
                "Check which downstream tasks require verified reputation status",
            ],
        },
    }

    def build_search_queries(
        self,
        target_name: str,
        chain: str | None = None,
        target_type: str | None = None,
        surface: str | None = None,
    ) -> list[str]:
        base = [target_name.strip()]
        if chain:
            base.append(chain.strip())
        if target_type:
            base.append(target_type.strip())
        prefix = " ".join(part for part in base if part)

        lenses = list(self.SEARCH_LENSES)
        lenses.extend(self.TYPE_LENSES.get(target_type or "", []))
        lenses.extend(self.SURFACE_HINTS.get(surface or "", []))

        deduped_lenses: list[str] = []
        for lens in lenses:
            if lens not in deduped_lenses:
                deduped_lenses.append(lens)

        return [f"{prefix} {lens}".strip() for lens in deduped_lenses]

    def classify_surface(self, observations: list[str], surface_hint: str | None = None) -> str:
        if surface_hint:
            return surface_hint

        lowered = " ".join(observations).lower()
        mobile_hits = sum(1 for word in self.SIGNAL_RULES["mobile"]["keywords"] if word in lowered)
        web_hits = sum(1 for word in self.SURFACE_HINTS["web-app"] if word in lowered)

        if mobile_hits >= 2 and web_hits <= 1:
            return "mobile-app"
        if mobile_hits and web_hits:
            return "mixed"
        if mobile_hits:
            return "mobile-app"
        return "web-app"

    def extract_signals(self, observations: list[str]) -> list[SignalEvidence]:
        signals: list[SignalEvidence] = []
        for observation in observations:
            lowered = observation.lower()
            for signal_type, rule in self.SIGNAL_RULES.items():
                hits = [keyword for keyword in rule["keywords"] if keyword in lowered]
                if hits:
                    confidence = 0.55 + min(0.4, 0.06 * len(hits))
                    signals.append(
                        SignalEvidence(
                            source="observation",
                            signal_type=signal_type,
                            value=observation,
                            confidence=confidence,
                            weight=rule["weight"],
                        )
                    )
        return signals

    def synthesize(self, observations: list[str]) -> list[MethodologyHypothesis]:
        signals = self.extract_signals(observations)
        grouped: dict[str, list[SignalEvidence]] = {}
        for signal in signals:
            label = self.SIGNAL_RULES[signal.signal_type]["label"]
            grouped.setdefault(label, []).append(signal)

        hypotheses: list[MethodologyHypothesis] = []
        for label, evidence in grouped.items():
            score = round(sum(item.score for item in evidence), 2)
            hypotheses.append(
                MethodologyHypothesis(
                    label=label,
                    score=score,
                    evidence=evidence,
                    rationale=self._build_rationale(label, evidence),
                    next_checks=self._build_next_checks(label),
                    executor_focus=self._build_executor_focus(label),
                    automation_risks=self._build_risk_flags(label),
                )
            )

        hypotheses.sort(key=lambda item: item.score, reverse=True)
        return hypotheses

    def build_execution_blueprint(
        self,
        observations: list[str],
        *,
        target_type: str | None = None,
        surface_hint: str | None = None,
    ) -> ExecutionBlueprint:
        hypotheses = self.synthesize(observations)
        primary = hypotheses[0].label if hypotheses else (target_type or "unknown")
        surface = self.classify_surface(observations, surface_hint=surface_hint)
        pattern = self.EXECUTOR_PATTERNS.get(primary, {})

        research_tracks = [
            f"Classify target as `{primary}` on `{surface}` surface",
            "Prove the reward loop with one cheapest successful cycle",
            "Document state gates, cooldowns, and reward posting latency",
            "Identify what counts as proof-of-completion for this target",
        ]
        if primary == "gameplay-progression":
            research_tracks.extend([
                "Map every scene transition and precondition",
                "Separate tactical combat decisions from rote UI automation",
            ])
        elif primary == "transaction-volume":
            research_tracks.extend([
                "Enumerate contract/action breadth requirements",
                "Measure gas-normalized reward velocity",
            ])
        elif primary == "infrastructure-usage":
            research_tracks.extend([
                "Separate provisioning/setup from repeatable rewarded usage",
                "Trace async proof or job-settlement surfaces",
            ])
        elif primary == "governance-participation":
            research_tracks.extend([
                "Map proposal lifecycle and voting window dependencies",
                "Identify off-chain and on-chain identity linkage requirements",
            ])
        elif primary == "marketplace-activity":
            research_tracks.extend([
                "Track listing, bid, fill, and settlement states separately",
                "Measure inventory/capital lockup side effects",
            ])
        elif primary == "identity-reputation":
            research_tracks.extend([
                "Model prerequisite attestations and irreversible identity steps",
                "Identify which later tasks depend on reputation score or badges",
            ])

        selector_priorities = {
            "web-app": ["entry CTA", "wallet connect", "reward confirmation", "state panels"],
            "mobile-app": ["login gate", "deep-link handoff", "reward screen", "navigation tabs"],
            "mixed": ["web entry", "mobile handoff", "wallet approval", "reward state"],
        }.get(surface, ["entry CTA", "reward confirmation"])

        return ExecutionBlueprint(
            surface=surface,
            primary_methodology=primary,
            interaction_traits=self._build_interaction_traits(primary, surface),
            research_tracks=research_tracks,
            executor_workstreams=pattern.get("focus", ["Map interaction flow", "Validate one minimal cycle"]),
            validation_steps=pattern.get("checks", ["Collect more evidence", "Run one cheap validation loop"]),
            selector_priorities=selector_priorities,
            risk_flags=pattern.get("risks", ["Unknown reward mechanics"]),
        )

    def analyze_target(
        self,
        target_name: str,
        observations: list[str],
        *,
        chain: str | None = None,
        target_type: str | None = None,
        surface_hint: str | None = None,
    ) -> dict[str, object]:
        surface = self.classify_surface(observations, surface_hint=surface_hint)
        hypotheses = self.synthesize(observations)
        blueprint = self.build_execution_blueprint(
            observations,
            target_type=target_type,
            surface_hint=surface,
        )
        return {
            "surface": surface,
            "hypotheses": hypotheses,
            "primary": hypotheses[0] if hypotheses else None,
            "alternatives": hypotheses[1:3],
            "search_queries": self.build_search_queries(
                target_name=target_name,
                chain=chain,
                target_type=target_type,
                surface=surface,
            ),
            "blueprint": blueprint,
        }

    def analyze_supplied_target(
        self,
        target_name: str,
        observations: list[str],
        *,
        chain: str | None = None,
        target_type: str | None = None,
        surface_hint: str | None = None,
    ) -> dict[str, object]:
        return self.analyze_target(
            target_name=target_name,
            observations=observations,
            chain=chain,
            target_type=target_type,
            surface_hint=surface_hint,
        )

    def rank_methodology(self, observations: list[str]) -> dict[str, object]:
        analysis = self.analyze_target(
            target_name=" ".join(observations[:1]) or "target",
            observations=observations,
        )
        return {
            "primary": analysis["primary"],
            "alternatives": analysis["alternatives"],
            "search_queries": analysis["search_queries"],
            "blueprint": analysis["blueprint"],
            "surface": analysis["surface"],
        }

    def _build_rationale(self, label: str, evidence: list[SignalEvidence]) -> str:
        strongest = sorted(evidence, key=lambda item: item.score, reverse=True)[:2]
        joined = "; ".join(item.value for item in strongest)
        return f"{label} is likely because the strongest signals mention: {joined}"

    def _build_next_checks(self, label: str) -> list[str]:
        pattern = self.EXECUTOR_PATTERNS.get(label, {})
        return pattern.get("checks", ["Collect more evidence", "Re-rank hypotheses"])

    def _build_executor_focus(self, label: str) -> list[str]:
        pattern = self.EXECUTOR_PATTERNS.get(label, {})
        return pattern.get("focus", ["Map the minimal successful loop"])

    def _build_risk_flags(self, label: str) -> list[str]:
        pattern = self.EXECUTOR_PATTERNS.get(label, {})
        return pattern.get("risks", ["Unknown automation risks"])

    def _build_interaction_traits(self, label: str, surface: str) -> list[str]:
        traits = {
            "competitive-grind": ["ranking-sensitive", "time-windowed", "repeatable-loop"],
            "points-farming": ["task-batched", "claim-aware", "cooldown-sensitive"],
            "gameplay-progression": ["stateful", "scene-based", "upgrade-dependent"],
            "transaction-volume": ["on-chain", "cost-sensitive", "breadth-sensitive"],
            "social-verification": ["oauth-sensitive", "proof-based", "low-frequency"],
            "referral-loop": ["graph-dependent", "sybil-sensitive", "growth-oriented"],
            "collectible-progression": ["unlock-gated", "inventory-aware", "milestone-based"],
            "mobile-app-ops": ["device-sensitive", "handoff-heavy", "session-fragile"],
            "governance-participation": ["snapshot-sensitive", "eligibility-gated", "proposal-windowed"],
            "marketplace-activity": ["inventory-sensitive", "capital-locking", "settlement-dependent"],
            "infrastructure-usage": ["async-proof", "setup-heavy", "service-backed"],
            "identity-reputation": ["identity-bound", "trust-gated", "compounding-access"],
        }.get(label, ["unknown-flow"])
        return [surface] + traits
