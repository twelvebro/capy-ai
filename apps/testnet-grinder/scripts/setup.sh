#!/bin/bash
# PHANTOM Testnet Grinder — Server Setup
# Run: bash scripts/setup.sh
# Target: testnet@192.168.1.9 (Ubuntu)

set -e

echo "=== PHANTOM Server Setup ==="
echo "[1/7] Updating system..."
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
source .venv/bin/activate

echo "[4/7] Installing Python dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo "[5/7] Installing Playwright browsers..."
playwright install chromium
playwright install-deps chromium

echo "[6/7] Creating data directories..."
mkdir -p data/screenshots data/backups extensions

echo "[7/7] Setting up systemd service..."
sudo cp systemd/phantom.service /etc/systemd/system/
sudo systemctl daemon-reload

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. cp config/.env.example config/.env"
echo "  2. nano config/.env  (fill in secrets)"
echo "  3. bash scripts/install_metamask.sh"
echo "  4. python setup_wallet.py  (or fill wallet manually)"
echo "  5. sudo systemctl start phantom"
echo ""
echo "Optional: VNC access for debugging"
echo "  x11vnc -display :99 -rfbport 5900 -passwd phantom &"
echo "  Connect VNC client to 192.168.1.9:5900"
