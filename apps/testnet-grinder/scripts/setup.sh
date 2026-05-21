#!/bin/bash
# PHANTOM Testnet Grinder — Server Setup
#
# Run: bash scripts/setup.sh
#
# Targets the LOCAL machine. The SSH host is decoupled from this script —
# `scripts/deploy.sh` handles the remote sync via PHANTOM_SSH_HOST.

set -euo pipefail

PHANTOM_DEFAULT_SSH_HOST="${PHANTOM_DEFAULT_SSH_HOST:-testnet@example.host}"

echo "=== PHANTOM Server Setup ==="
echo "[1/7] Updating apt index..."
sudo apt-get update -qq

echo "[2/7] Installing system dependencies..."
sudo apt-get install -y -qq \
    python3 python3-venv python3-dev python3-pip \
    xvfb x11vnc \
    wget unzip curl \
    libgbm1 libnss3 libatk-bridge2.0-0 libdrm2 libxkbcommon0 \
    libxcomposite1 libxdamage1 libxrandr2 libpango-1.0-0 libcairo2 \
    libasound2t64 || sudo apt-get install -y -qq libasound2

echo "[3/7] Creating Python virtual environment..."
cd "$(dirname "$0")/.."
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

echo "[4/7] Installing Python dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo "[5/7] Installing Playwright browsers..."
playwright install chromium
playwright install-deps chromium

echo "[6/7] Creating data directories..."
mkdir -p data/screenshots data/backups extensions wiki

echo "[7/7] Setting up systemd service..."
if [ -d /etc/systemd/system ]; then
    sudo cp systemd/phantom.service /etc/systemd/system/
    sudo systemctl daemon-reload
else
    echo "    Skipping (no /etc/systemd/system on this host)."
fi

cat <<EOF

=== Setup Complete ===

Next steps:
  1. cp config/.env.example config/.env
  2. nano config/.env  (fill in secrets — at minimum a WALLET_PASSWORD)
  3. bash scripts/install_metamask.sh
  4. python setup_wallet.py  (or pass --import-from stdin to import existing key)
  5. sudo systemctl start phantom

Deploy to remote host:
  PHANTOM_SSH_HOST="${PHANTOM_DEFAULT_SSH_HOST}" \\
  PHANTOM_REMOTE_DIR="/home/testnet/phantom" \\
  bash scripts/deploy.sh

Optional: VNC access for debugging
  x11vnc -display :99 -rfbport 5900 -passwd phantom &
  Connect VNC client to <server-ip>:5900
EOF
