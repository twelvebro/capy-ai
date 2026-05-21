"""Unit tests for target profile helpers and scheduler fixes."""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.orchestrator.scheduler import PhantomScheduler
from src.utils.targets import (
    TargetConfigError,
    ensure_valid_target_config,
    get_effective_schedule_config,
    get_active_target_config,
    get_target_flow_value,
    get_target_selector,
    get_target_stat_names,
    has_target_capability,
)


class TestTargets(unittest.TestCase):
    def test_legacy_games_are_mapped_to_target_profile(self):
        cfg = {
            "agent": {"active_game": "legacy-target"},
            "games": {
                "legacy-target": {
                    "url": "https://legacy.example",
                    "network": "base-sepolia",
                    "token_address": "0x1234",
                    "pve": {"preferred_zones": ["safe-zone"]},
                }
            },
        }
        target = get_active_target_config(cfg)
        self.assertEqual(target["id"], "legacy-target")
        self.assertEqual(target["pages"]["home"], "https://legacy.example")
        self.assertEqual(target["resource"]["token_address"], "0x1234")
        self.assertEqual(target["activities"]["pve"]["preferred_zones"], ["safe-zone"])

    def test_selector_lookup_uses_defaults(self):
        cfg = {
            "agent": {"active_target": "t1"},
            "targets": {
                "defaults": {
                    "selectors": {"social": {"like_button": "[data-testid='like']"}}
                },
                "catalog": {"t1": {}},
            },
        }
        target = get_active_target_config(cfg)
        self.assertEqual(
            get_target_selector(target, "social", "like_button"),
            "[data-testid='like']",
        )

    def test_capabilities_and_flow_values_merge_from_defaults(self):
        cfg = {
            "agent": {"active_target": "t1"},
            "targets": {
                "defaults": {
                    "capabilities": {"pve": False, "quests": True},
                    "activities": {"pve": {"scenario_steps": 2}},
                },
                "catalog": {
                    "t1": {
                        "capabilities": {"pve": True},
                        "activities": {"pvp": {"stat_names": ["SPD", "POW"]}},
                    }
                },
            },
        }
        target = get_active_target_config(cfg)
        self.assertTrue(has_target_capability(target, "pve"))
        self.assertTrue(has_target_capability(target, "quests"))
        self.assertEqual(get_target_flow_value(target, "pve", "scenario_steps"), 2)
        self.assertEqual(get_target_stat_names(target), ["SPD", "POW"])


class TestSchedulerSocialInterval(unittest.TestCase):
    def test_social_interval_comes_from_config(self):
        scheduler = PhantomScheduler()
        scheduler._config = {"cycles": {"social": {"interval_hours": 3}}}

        async def dummy():
            return None

        scheduler.register_social_cycle(dummy)
        job = scheduler._scheduler.get_job("social_cycle")
        self.assertIsNotNone(job)
        self.assertEqual(job.trigger.interval.total_seconds(), 3 * 3600)

    def test_scheduler_accepts_override_config(self):
        scheduler = PhantomScheduler({"cycles": {"health": {"interval_minutes": 5}}})

        async def dummy():
            return None

        scheduler.register_health_cycle(dummy)
        job = scheduler._scheduler.get_job("health_check")
        self.assertEqual(job.trigger.interval.total_seconds(), 5 * 60)


class TestTargetValidation(unittest.TestCase):
    def test_effective_schedule_merges_target_overrides(self):
        merged = get_effective_schedule_config(
            {"cycles": {"health": {"interval_minutes": 30}}},
            {"schedule": {"cycles": {"health": {"interval_minutes": 10}}}},
        )
        self.assertEqual(merged["cycles"]["health"]["interval_minutes"], 10)

    def test_validation_rejects_disabled_template_target(self):
        target = {
            "id": "generic-evm-template",
            "enabled": False,
            "chain_family": "evm",
            "capabilities": {"health": True},
            "network": "base-sepolia",
        }
        with self.assertRaises(TargetConfigError):
            ensure_valid_target_config(target, {"networks": {"base-sepolia": {}}})

    def test_validation_rejects_invalid_pvp_target(self):
        target = {
            "id": "bad-pvp",
            "enabled": True,
            "chain_family": "evm",
            "network": "base-sepolia",
            "pages": {"home": "https://example.testnet"},
            "capabilities": {"pvp": True},
            "selectors": {"pvp": {"entry": "button", "queue": "button"}},
            "activities": {"pvp": {"stat_names": []}},
        }
        with self.assertRaises(TargetConfigError):
            ensure_valid_target_config(target, {"networks": {"base-sepolia": {}}})


if __name__ == "__main__":
    unittest.main()
