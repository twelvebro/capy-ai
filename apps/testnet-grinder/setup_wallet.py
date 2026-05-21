"""
PHANTOM — Wallet Setup Utility

Generates or imports a testnet wallet. By default the private key is
encrypted at rest as a v3 keystore JSON file (`data/keystore.json`) so
the only secret in `.env` is the password.

Modes:
    python setup_wallet.py                       # Generate + encrypted keystore
    python setup_wallet.py --import-key 0x...    # Import existing key (visible in argv!)
    python setup_wallet.py --import-from stdin   # Read key from stdin (safer)
    python setup_wallet.py --show-address        # Show current wallet address
    python setup_wallet.py --legacy-plaintext    # Old behavior: key in .env (testnet-only)

Safety:
- Testnet wallets only — never use this for mainnet funds.
- --import-key writes the key to the process argv → visible in `ps`.
  Prefer --import-from stdin for production.
- `.env` is chmod 0600'd after every write so co-tenants on the same box
  can't read the keystore password / private key.
"""

from __future__ import annotations

import getpass
import os
import sys
from pathlib import Path

from eth_account import Account


def generate_wallet() -> dict:
    """Generate a new Ethereum wallet for testnet use."""
    Account.enable_unaudited_hdwallet_features()
    account, mnemonic = Account.create_with_mnemonic()
    return {
        "address": account.address,
        "private_key": account.key.hex(),
        "mnemonic": mnemonic,
    }


def _write_env_vars(env_path: Path, vars_to_set: dict, *, force: bool) -> None:
    """Merge ``vars_to_set`` into ``env_path`` and chmod 0600 the result."""
    existing = env_path.read_text() if env_path.exists() else ""
    if not force:
        for key in ("WALLET_PRIVATE_KEY", "WALLET_KEYSTORE_PATH"):
            for line in existing.splitlines():
                if line.startswith(f"{key}=") and line.split("=", 1)[1].strip('"\' '):
                    print(f"⚠️  {key} already set in {env_path}. Use --force to overwrite.")
                    sys.exit(2)

    lines = existing.splitlines() if existing else []
    new_lines: list[str] = []
    keys_written: set[str] = set()

    for line in lines:
        key = line.split("=", 1)[0].strip() if "=" in line else ""
        if key in vars_to_set:
            new_lines.append(f'{key}="{vars_to_set[key]}"')
            keys_written.add(key)
        else:
            new_lines.append(line)

    for key, value in vars_to_set.items():
        if key not in keys_written:
            new_lines.append(f'{key}="{value}"')

    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text("\n".join(new_lines) + "\n")
    try:
        os.chmod(env_path, 0o600)
    except OSError:
        pass


def _prompt_password(label: str) -> str:
    pw = getpass.getpass(f"{label}: ")
    if not pw:
        print("Empty password rejected.", file=sys.stderr)
        sys.exit(2)
    return pw


def _prompt_password_pair(label: str) -> str:
    pw = _prompt_password(label)
    confirm = _prompt_password(f"Confirm {label.lower()}")
    if pw != confirm:
        print("Passwords do not match.", file=sys.stderr)
        sys.exit(2)
    return pw


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="PHANTOM Wallet Setup")
    parser.add_argument(
        "--show-address", action="store_true",
        help="Show address of current wallet (env or keystore).",
    )
    parser.add_argument(
        "--import-key", metavar="HEX",
        help="Import existing private key (hex). Avoid on shared boxes.",
    )
    parser.add_argument(
        "--import-from", choices=["stdin"],
        help="Read private key from stdin (safer than --import-key).",
    )
    parser.add_argument("--env", default="config/.env", help="Path to .env file")
    parser.add_argument(
        "--keystore", default="data/keystore.json",
        help="Path to encrypted keystore.",
    )
    parser.add_argument(
        "--legacy-plaintext", action="store_true",
        help="Skip keystore encryption; write WALLET_PRIVATE_KEY to .env (testnet-only!).",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Overwrite existing wallet config without confirmation.",
    )
    args = parser.parse_args()

    env_path = Path(args.env)

    if args.show_address:
        from dotenv import load_dotenv
        load_dotenv(env_path)
        addr = os.environ.get("WALLET_ADDRESS", "")
        if not addr and Path(args.keystore).exists():
            from src.utils.wallet_security import keystore_address
            addr = keystore_address(args.keystore)
        print(f"Wallet address: {addr or 'Not configured'}")
        return

    # --- Acquire key ---
    if args.import_from == "stdin":
        print("Paste private key (hex), then Ctrl+D:", file=sys.stderr)
        key = sys.stdin.read().strip()
        if not key:
            print("No key provided.", file=sys.stderr)
            sys.exit(2)
        key = key.removeprefix("0x")
        acct = Account.from_key(bytes.fromhex(key))
        wallet = {"address": acct.address, "private_key": key, "mnemonic": ""}
        print(f"Address: {wallet['address']}")
    elif args.import_key:
        print("=== PHANTOM Wallet Import (Private Key) ===\n")
        key = args.import_key.removeprefix("0x")
        acct = Account.from_key(bytes.fromhex(key))
        wallet = {"address": acct.address, "private_key": key, "mnemonic": ""}
        print(f"Address: {wallet['address']}")
    else:
        print("=== PHANTOM Wallet Generator ===\n")
        print("⚠️  Testnet wallet only. Never send real funds.\n")
        wallet = generate_wallet()
        print(f"Address:  {wallet['address']}")
        print(f"Mnemonic: {wallet['mnemonic']}")
        print("    ↑ Write this down somewhere offline.\n")

    # --- Persist ---
    if args.legacy_plaintext:
        # Prompt for a real password rather than generating noise the
        # operator can't remember; keystore mode still uses a different
        # password but we share the same input flow for muscle-memory.
        password = _prompt_password_pair(
            "Choose .env protection password (used for future keystore upgrade)"
        )
        vars_to_set = {
            "WALLET_ADDRESS": wallet["address"],
            "WALLET_PRIVATE_KEY": wallet["private_key"],
            "WALLET_PASSWORD": password,
        }
        if wallet.get("mnemonic"):
            vars_to_set["WALLET_SEED_PHRASE"] = wallet["mnemonic"]
        _write_env_vars(env_path, vars_to_set, force=args.force)
        print(f"\n✅ Saved (plaintext mode) to {env_path}")
        print("   ⚠️  Plaintext mode is testnet-only. Re-run without `--legacy-plaintext` to upgrade.")
    else:
        # Encrypted keystore (recommended)
        password = _prompt_password_pair("Choose keystore password")

        sys.path.insert(0, str(Path(__file__).parent))
        from src.utils.wallet_security import write_keystore

        addr = write_keystore(args.keystore, wallet["private_key"], password)
        assert addr.lower() == wallet["address"].lower()

        vars_to_set = {
            "WALLET_ADDRESS": wallet["address"],
            "WALLET_KEYSTORE_PATH": args.keystore,
            "WALLET_PASSWORD": password,
        }
        _write_env_vars(env_path, vars_to_set, force=args.force)
        print(f"\n✅ Saved encrypted keystore to {args.keystore}")
        print(f"   Address + path written to {env_path}")

    print()
    print("Next steps:")
    print("  1. Fund testnet ETH: https://www.alchemy.com/faucets/base-sepolia")
    print(f"     Address: {wallet['address']}")
    print("  2. Import to MetaMask (extension flow handled by main.py)")
    print("  3. Start: python main.py")


if __name__ == "__main__":
    main()
