"""Unit tests for the multi-provider LLM client (no network)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.llm.providers import (
    PROVIDERS,
    MultiProviderClient,
    split_model_id,
)
from src.utils.errors import ProviderUnavailable


class TestSplitModelId(unittest.TestCase):
    def test_anthropic_prefix(self):
        self.assertEqual(
            split_model_id("anthropic/claude-sonnet-4-5"),
            ("anthropic", "claude-sonnet-4-5"),
        )

    def test_openrouter_with_nested_path(self):
        self.assertEqual(
            split_model_id("openrouter/anthropic/claude-sonnet-4"),
            ("openrouter", "anthropic/claude-sonnet-4"),
        )

    def test_legacy_kr_prefix_routes_to_opencode(self):
        provider, model = split_model_id("kr/claude-sonnet-4.6")
        self.assertEqual(provider, "opencode")
        # Full ID preserved so OpenCode Go still sees the kr/ prefix.
        self.assertEqual(model, "kr/claude-sonnet-4.6")

    def test_bare_id_falls_back_to_opencode(self):
        self.assertEqual(
            split_model_id("some-model"), ("opencode", "some-model"),
        )

    def test_unknown_prefix_falls_back_to_opencode(self):
        provider, model = split_model_id("foo/bar/baz")
        self.assertEqual(provider, "opencode")
        self.assertEqual(model, "foo/bar/baz")


class TestPayloadShape(unittest.TestCase):
    def test_openai_payload(self):
        spec = PROVIDERS["openai"]
        payload = MultiProviderClient._build_payload(
            spec, "gpt-4o",
            [{"role": "user", "content": "hi"}],
            temperature=0.2, max_tokens=128, extra={},
        )
        self.assertEqual(payload["model"], "gpt-4o")
        self.assertEqual(payload["messages"][0]["content"], "hi")
        self.assertEqual(payload["max_tokens"], 128)

    def test_anthropic_extracts_system(self):
        spec = PROVIDERS["anthropic"]
        payload = MultiProviderClient._build_payload(
            spec, "claude-sonnet-4-5",
            [
                {"role": "system", "content": "be terse"},
                {"role": "user", "content": "hi"},
            ],
            temperature=0.2, max_tokens=128, extra={},
        )
        self.assertEqual(payload["system"], "be terse")
        self.assertEqual(len(payload["messages"]), 1)
        self.assertEqual(payload["messages"][0]["role"], "user")
        self.assertEqual(payload["max_tokens"], 128)


class TestHeaders(unittest.TestCase):
    def test_anthropic_uses_x_api_key(self):
        headers = MultiProviderClient._build_headers(
            PROVIDERS["anthropic"], "sk-test"
        )
        self.assertEqual(headers["x-api-key"], "sk-test")
        self.assertEqual(headers["anthropic-version"], "2023-06-01")

    def test_openai_uses_bearer(self):
        headers = MultiProviderClient._build_headers(
            PROVIDERS["openai"], "sk-test"
        )
        self.assertEqual(headers["Authorization"], "Bearer sk-test")


class TestResponseParsing(unittest.TestCase):
    def test_openai_style(self):
        spec = PROVIDERS["openai"]
        data = {
            "choices": [{"message": {"content": "hello"}}]
        }
        self.assertEqual(MultiProviderClient._parse_response(spec, data), "hello")

    def test_anthropic_style(self):
        spec = PROVIDERS["anthropic"]
        data = {
            "content": [{"type": "text", "text": "world"}]
        }
        self.assertEqual(MultiProviderClient._parse_response(spec, data), "world")


class TestMissingCredentials(unittest.TestCase):
    def test_missing_key_raises_provider_unavailable(self):
        import os
        # Ensure env is clean for this provider.
        os.environ.pop("DEEPSEEK_API_KEY", None)
        with self.assertRaises(ProviderUnavailable):
            MultiProviderClient._resolve_key(PROVIDERS["deepseek"])


if __name__ == "__main__":
    unittest.main()
