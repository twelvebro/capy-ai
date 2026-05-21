"""Unit tests for async retry decorator."""

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.retry import async_retry


class TestAsyncRetry(unittest.TestCase):
    def test_success_first_try(self):
        calls = {"n": 0}

        @async_retry(attempts=3, base_delay=0.01)
        async def ok():
            calls["n"] += 1
            return 42

        result = asyncio.run(ok())
        self.assertEqual(result, 42)
        self.assertEqual(calls["n"], 1)

    def test_retries_then_succeeds(self):
        calls = {"n": 0}

        @async_retry(attempts=3, base_delay=0.01)
        async def flaky():
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("transient")
            return "ok"

        result = asyncio.run(flaky())
        self.assertEqual(result, "ok")
        self.assertEqual(calls["n"], 3)

    def test_all_attempts_fail(self):
        calls = {"n": 0}

        @async_retry(attempts=2, base_delay=0.01)
        async def always_fail():
            calls["n"] += 1
            raise ValueError("nope")

        with self.assertRaises(ValueError):
            asyncio.run(always_fail())
        self.assertEqual(calls["n"], 2)

    def test_unmatched_exception_not_retried(self):
        calls = {"n": 0}

        @async_retry(attempts=3, base_delay=0.01, exceptions=(ValueError,))
        async def raises_runtime():
            calls["n"] += 1
            raise RuntimeError("not caught")

        with self.assertRaises(RuntimeError):
            asyncio.run(raises_runtime())
        self.assertEqual(calls["n"], 1)


if __name__ == "__main__":
    unittest.main()
