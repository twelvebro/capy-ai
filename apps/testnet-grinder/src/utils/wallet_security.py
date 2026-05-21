"""Wallet keystore helpers — encrypt private keys at rest.

Uses eth-account's keyfile format (Web3 Secret Storage v3 / scrypt).
Replaces plaintext WALLET_PRIVATE_KEY in `.env`.

Usage:
    >>> from src.utils.wallet_security import write_keystore, read_keystore
    >>> write_keystore("data/keystore.json", priv_key_hex, password)
    >>> priv = read_keystore("data/keystore.json", password)

`.env` then only needs:
    WALLET_KEYSTORE_PATH=data/keystore.json
    WALLET_PASSWORD=<strong-password>

Scope: testnet-only. Defense-in-depth, not bank-grade.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from eth_account import Account


def write_keystore(path: str | os.PathLike, private_key_hex: str, password: str) -> str:
    """Encrypt `private_key_hex` to a v3 keystore JSON file. Returns the address."""
    key = private_key_hex.removeprefix("0x")
    acct = Account.from_key(bytes.fromhex(key))
    encrypted = Account.encrypt(acct.key, password)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(encrypted), encoding="utf-8")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    return acct.address


def read_keystore(path: str | os.PathLike, password: str) -> str:
    """Decrypt a v3 keystore and return the private key as hex (no 0x)."""
    raw = Path(path).read_text(encoding="utf-8")
    encrypted = json.loads(raw)
    priv = Account.decrypt(encrypted, password)
    return priv.hex()


def keystore_address(path: str | os.PathLike) -> str:
    """Read the address out of a v3 keystore without decrypting."""
    raw = Path(path).read_text(encoding="utf-8")
    encrypted = json.loads(raw)
    return "0x" + encrypted.get("address", "").lower()
