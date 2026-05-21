"""Tests for keystore encryption helpers."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from eth_account import Account

from src.utils.wallet_security import (
    keystore_address, read_keystore, write_keystore,
)


class TestWalletSecurity(unittest.TestCase):
    def test_roundtrip(self):
        acct = Account.create()
        key_hex = acct.key.hex().removeprefix("0x")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "keystore.json"
            written_addr = write_keystore(path, key_hex, "hunter2-superlong")
            self.assertEqual(written_addr.lower(), acct.address.lower())

            decrypted = read_keystore(path, "hunter2-superlong")
            self.assertEqual(decrypted.lower(), key_hex.lower())

            addr_only = keystore_address(path).lower()
            self.assertEqual(addr_only, acct.address.lower())

    def test_wrong_password_fails(self):
        acct = Account.create()
        key_hex = acct.key.hex().removeprefix("0x")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ks.json"
            write_keystore(path, key_hex, "correct-horse-battery-staple")
            with self.assertRaises(ValueError):
                read_keystore(path, "wrong-password")


if __name__ == "__main__":
    unittest.main()
