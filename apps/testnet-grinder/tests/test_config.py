"""Unit tests for the YAML config loader (src.utils.config)."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils import config as config_mod
from src.utils.targets import get_active_target_config, get_resource_balance


class TestConfigLoader(unittest.TestCase):
    """Test YAML config loading via load_config + dot-notation get()."""

    YAML_CONTENT = """
agent:
  name: "TEST"
  active_target: "generic-template"
  active_network: "base-sepolia"

browser:
  headless: true
  viewport:
    width: 1920
    height: 1080

networks:
  base-sepolia:
    chain_id: 84532
    rpc_urls:
      - "https://sepolia.base.org"

thresholds:
  reserve_critical: 0.08
  gas_critical_eth: 0.005
  max_consecutive_losses: 3

targets:
  defaults:
    resource:
      balance_keys: ["resource_balance", "micro_balance"]
  catalog:
    generic-template:
      display_name: "Generic Template"
      pages:
        home: "https://example.testnet"
    """

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        )
        self.tmp.write(self.YAML_CONTENT)
        self.tmp.close()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_load_basic(self):
        cfg = config_mod.load_config(self.tmp.name)
        self.assertEqual(cfg["agent"]["name"], "TEST")
        self.assertEqual(cfg["agent"]["active_network"], "base-sepolia")

    def test_nested_access(self):
        cfg = config_mod.load_config(self.tmp.name)
        self.assertEqual(cfg["browser"]["viewport"]["width"], 1920)
        self.assertEqual(cfg["thresholds"]["reserve_critical"], 0.08)

    def test_missing_file_returns_empty_dict(self):
        cfg = config_mod.load_config("/nonexistent.yaml")
        self.assertEqual(cfg, {})

    def test_load_agents_default(self):
        cfg = config_mod.load_agents_config("/nonexistent.yaml")
        self.assertIn("models", cfg)
        self.assertIn("agents", cfg)
        self.assertIn("grinder", cfg["agents"])

    def test_active_target_resolution(self):
        cfg = config_mod.load_config(self.tmp.name)
        target = get_active_target_config(cfg)
        self.assertEqual(target["id"], "generic-template")
        self.assertEqual(target["display_name"], "Generic Template")
        self.assertEqual(target["pages"]["home"], "https://example.testnet")

    def test_resource_balance_resolution(self):
        cfg = config_mod.load_config(self.tmp.name)
        target = get_active_target_config(cfg)
        balance = get_resource_balance({"resource_balance": 42.5}, target)
        self.assertEqual(balance, 42.5)

    def test_load_schedule_default(self):
        cfg = config_mod.load_schedule_config("/nonexistent.yaml")
        # When the schedule file is missing, load_schedule_config falls
        # back to either the `schedule` section of config.yaml (flat keys)
        # or the built-in default (keyed under `cycles`).
        self.assertIsInstance(cfg, dict)
        self.assertTrue(
            "cycles" in cfg
            or any(k in cfg for k in ("pve_interval_hours", "pvp_times_utc"))
            or cfg == {}
        )


if __name__ == "__main__":
    unittest.main()
