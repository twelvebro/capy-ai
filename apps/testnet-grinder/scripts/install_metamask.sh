#!/bin/bash
# Download and extract MetaMask Flask extension for Playwright
set -e

cd "$(dirname "$0")/.."
EXTENSIONS_DIR="./extensions"
METAMASK_DIR="${EXTENSIONS_DIR}/metamask-flask"

if [ -d "$METAMASK_DIR" ]; then
    echo "MetaMask Flask already installed at ${METAMASK_DIR}"
    exit 0
fi

echo "=== Installing MetaMask Flask Extension ==="

# MetaMask Flask is the developer version that supports testnets better
# Download latest from GitHub releases
METAMASK_VERSION="12.4.1"
DOWNLOAD_URL="https://github.com/nicokant/metamask-chrome-extension/releases/download/${METAMASK_VERSION}/MetaMask_v${METAMASK_VERSION}.zip"

echo "[1/3] Downloading MetaMask v${METAMASK_VERSION}..."
mkdir -p "${EXTENSIONS_DIR}"
wget -q -O "/tmp/metamask.zip" "$DOWNLOAD_URL" || {
    echo "Direct download failed. Trying alternative..."
    # Alternative: use metamask from Chrome Web Store crx
    echo "Please manually download MetaMask extension and extract to ${METAMASK_DIR}"
    echo "Options:"
    echo "  1. https://github.com/nicokant/metamask-chrome-extension/releases"
    echo "  2. Download .crx from Chrome Web Store, rename to .zip, extract"
    exit 1
}

echo "[2/3] Extracting..."
mkdir -p "$METAMASK_DIR"
unzip -q "/tmp/metamask.zip" -d "$METAMASK_DIR"

echo "[3/3] Cleaning up..."
rm -f "/tmp/metamask.zip"

echo "MetaMask Flask installed to ${METAMASK_DIR}"
echo "Manifest: $(cat ${METAMASK_DIR}/manifest.json | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("name","?"), d.get("version","?"))')"
