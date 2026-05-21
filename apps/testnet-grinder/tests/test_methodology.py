"""Unit tests for the R&D methodology analysis module."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.research.methodology import ExecutionBlueprint, MethodologyFinder


class TestMethodologyFinder(unittest.TestCase):
    def setUp(self):
        self.finder = MethodologyFinder()

    def test_build_search_queries_adds_lenses(self):
        queries = self.finder.build_search_queries(
            "Zeta",
            chain="Base",
            target_type="quest-campaign",
            surface="web-app",
        )
        self.assertTrue(any("official docs" in query for query in queries))
        self.assertTrue(any("daily reset" in query for query in queries))
        self.assertTrue(any("connect wallet" in query for query in queries))
        self.assertTrue(all("Zeta" in query for query in queries))

    def test_extract_signals_detects_multiple_patterns(self):
        observations = [
            "Leaderboard resets weekly and top 100 get whitelist",
            "Users earn points from bridge, swap, and liquidity actions",
        ]
        signals = self.finder.extract_signals(observations)
        signal_types = {signal.signal_type for signal in signals}
        self.assertIn("leaderboard", signal_types)
        self.assertIn("defi", signal_types)
        self.assertIn("points", signal_types)

    def test_synthesize_ranks_hypotheses(self):
        observations = [
            "Leaderboard top players get rewards",
            "Leaderboard snapshot happens each season",
            "Users earn points from quests and missions",
        ]
        hypotheses = self.finder.synthesize(observations)
        self.assertGreaterEqual(len(hypotheses), 2)
        self.assertGreaterEqual(hypotheses[0].score, hypotheses[1].score)
        self.assertTrue(hypotheses[0].next_checks)
        self.assertTrue(hypotheses[0].executor_focus)
        self.assertTrue(hypotheses[0].automation_risks)

    def test_classify_surface_detects_mobile(self):
        surface = self.finder.classify_surface([
            "Android APK available via TestFlight equivalent",
            "Install the app and connect wallet",
        ])
        self.assertEqual(surface, "mobile-app")

    def test_gamefi_blueprint_guides_executor(self):
        analysis = self.finder.analyze_target(
            "Arcadia",
            [
                "Players spend energy to enter dungeon battles and boss fights",
                "Arena leaderboard resets weekly and top ranks get rewards",
                "Gear upgrades change combat outcomes",
            ],
            chain="Base",
            target_type="competitive-game",
        )
        blueprint = analysis["blueprint"]
        self.assertIsInstance(blueprint, ExecutionBlueprint)
        self.assertEqual(blueprint.primary_methodology, "gameplay-progression")
        self.assertEqual(blueprint.surface, "web-app")
        self.assertIn("stateful", blueprint.interaction_traits)
        self.assertTrue(any("scene transition" in item.lower() for item in blueprint.research_tracks))
        self.assertTrue(any("wallet" in item.lower() for item in blueprint.validation_steps))

    def test_governance_target_gets_non_gamefi_blueprint(self):
        analysis = self.finder.analyze_target(
            "Agora",
            [
                "Users must delegate before voting on Snapshot proposals",
                "Forum discussion and governance participation determine rewards",
                "Voting windows close at the end of each epoch",
            ],
            chain="Ethereum",
            target_type="governance",
        )
        blueprint = analysis["blueprint"]
        self.assertEqual(blueprint.primary_methodology, "governance-participation")
        self.assertIn("snapshot-sensitive", blueprint.interaction_traits)
        self.assertTrue(any("voting" in item.lower() for item in blueprint.validation_steps))

    def test_infra_target_gets_service_workflow(self):
        analysis = self.finder.analyze_target(
            "Forge",
            [
                "Developers deploy workers and submit proofs through the API",
                "Node uptime and inference jobs are scored weekly",
                "Attestation receipts appear after asynchronous settlement",
            ],
            target_type="infra-tooling",
        )
        blueprint = analysis["blueprint"]
        self.assertEqual(blueprint.primary_methodology, "infrastructure-usage")
        self.assertIn("async-proof", blueprint.interaction_traits)
        self.assertTrue(any("setup" in item.lower() for item in blueprint.executor_workstreams))

    def test_rank_methodology_returns_blueprint(self):
        ranked = self.finder.rank_methodology([
            "Complete quests, claim points, and invite friends",
            "Discord link is mandatory before rewards unlock",
        ])
        self.assertIn("blueprint", ranked)
        self.assertIn("surface", ranked)
        self.assertTrue(ranked["search_queries"])


if __name__ == "__main__":
    unittest.main()
