#!/bin/bash
# Deploy PHANTOM to server via rsync
# Run from local machine: bash scripts/deploy.sh

set -e

SERVER="testnet@192.168.1.9"
REMOTE_DIR="/home/testnet/phantom"
LOCAL_DIR="$(dirname "$0")/.."

echo "=== Deploying PHANTOM to ${SERVER}:${REMOTE_DIR} ==="

# Sync files (exclude runtime data, venv, and browser profile)
rsync -avz --progress \
    --exclude='.venv/' \
    --exclude='archive/' \
    --exclude='data/*.db' \
    --exclude='data/screenshots/' \
    --exclude='data/backups/' \
    --exclude='data/browser_profile/' \
    --exclude='extensions/' \
    --exclude='config/.env' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.git/' \
    "${LOCAL_DIR}/" "${SERVER}:${REMOTE_DIR}/"

echo ""
echo "=== Deploy Complete ==="
echo ""
echo "Next on server:"
echo "  ssh ${SERVER}"
echo "  cd ${REMOTE_DIR}"
echo "  bash scripts/setup.sh     # First time only"
echo "  sudo systemctl restart phantom"
