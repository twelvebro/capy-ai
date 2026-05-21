#!/bin/bash
# PHANTOM — MetaMask extension installer
#
# Usage:
#   bash scripts/install_metamask.sh
#       Idempotent: if `extensions/metamask-flask` already has a manifest.json,
#       the script exits successfully without re-downloading.
#
# Notes:
# - MetaMask Flask is the developer build. The official source rotates URLs
#   frequently. To avoid stale links we let the operator point the script at
#   any zip / xpi / crx via env vars:
#       METAMASK_DOWNLOAD_URL — direct URL to a MetaMask zip release
#       METAMASK_VERSION      — used in default URL template (override at will)
# - Manual fallback: drop a release zip at /tmp/metamask.zip and re-run.

set -euo pipefail

cd "$(dirname "$0")/.."
EXTENSIONS_DIR="./extensions"
METAMASK_DIR="${EXTENSIONS_DIR}/metamask-flask"
METAMASK_VERSION="${METAMASK_VERSION:-12.4.1}"
DEFAULT_URL="https://github.com/MetaMask/metamask-extension/releases/download/v${METAMASK_VERSION}/metamask-flask-chrome-${METAMASK_VERSION}-flask.0.zip"
DOWNLOAD_URL="${METAMASK_DOWNLOAD_URL:-$DEFAULT_URL}"
TMP_ZIP="/tmp/metamask-${METAMASK_VERSION}.zip"

if [ -f "${METAMASK_DIR}/manifest.json" ]; then
    echo "MetaMask Flask already installed at ${METAMASK_DIR} (manifest detected)."
    exit 0
fi

echo "=== Installing MetaMask Flask Extension (v${METAMASK_VERSION}) ==="
mkdir -p "${EXTENSIONS_DIR}"

if [ -f "$TMP_ZIP" ] && [ "$(stat -c%s "$TMP_ZIP" 2>/dev/null || echo 0)" -gt 100000 ]; then
    echo "[1/3] Reusing cached download ${TMP_ZIP}"
else
    echo "[1/3] Downloading from ${DOWNLOAD_URL}..."
    if ! wget -q -O "${TMP_ZIP}" "${DOWNLOAD_URL}"; then
        echo ""
        echo "❌ Download failed."
        echo "   The MetaMask release index moves around. Workarounds:"
        echo "   1. Visit https://github.com/MetaMask/metamask-extension/releases"
        echo "      and grab any \"flask\" chrome zip release."
        echo "   2. Save it to ${TMP_ZIP} (or set METAMASK_DOWNLOAD_URL=<url>)"
        echo "   3. Re-run: bash scripts/install_metamask.sh"
        exit 1
    fi
fi

echo "[2/3] Extracting to ${METAMASK_DIR}..."
mkdir -p "${METAMASK_DIR}"
unzip -q -o "${TMP_ZIP}" -d "${METAMASK_DIR}"

# Some releases ship a single subdirectory; normalize so manifest.json sits at the root.
if [ ! -f "${METAMASK_DIR}/manifest.json" ]; then
    nested="$(find "${METAMASK_DIR}" -maxdepth 2 -name manifest.json -type f | head -n1)"
    if [ -n "${nested}" ]; then
        nested_dir="$(dirname "${nested}")"
        echo "    Flattening ${nested_dir} → ${METAMASK_DIR}"
        (cd "${nested_dir}" && tar -cf - .) | (cd "${METAMASK_DIR}" && tar -xf -)
    fi
fi

if [ ! -f "${METAMASK_DIR}/manifest.json" ]; then
    echo "❌ Extracted archive does not contain manifest.json. Inspect ${METAMASK_DIR}/ manually."
    exit 1
fi

echo "[3/3] Verifying manifest..."
python3 - <<PY
import json
from pathlib import Path
m = json.loads(Path("${METAMASK_DIR}/manifest.json").read_text())
print(f"    name   : {m.get('name','?')}")
print(f"    version: {m.get('version','?')}")
PY

echo "MetaMask Flask installed at ${METAMASK_DIR}"
