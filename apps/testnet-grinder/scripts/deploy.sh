#!/bin/bash
# Deploy PHANTOM to server via rsync
#
# Run from local machine:
#   PHANTOM_SSH_HOST=user@host PHANTOM_REMOTE_DIR=/path bash scripts/deploy.sh
#
# Both env vars default to placeholder values; the script aborts if they
# still look like the placeholders so an unconfigured run can't silently
# rsync to the wrong host.

set -euo pipefail

SERVER="${PHANTOM_SSH_HOST:-testnet@example.host}"
REMOTE_DIR="${PHANTOM_REMOTE_DIR:-/home/testnet/phantom}"
LOCAL_DIR="$(dirname "$0")/.."

case "$SERVER" in
    *example.host*|*your-host*|"")
        echo "❌ PHANTOM_SSH_HOST is not set or still uses the placeholder."
        echo "   Example: PHANTOM_SSH_HOST=testnet@10.0.0.5 bash scripts/deploy.sh"
        exit 2
        ;;
esac

echo "=== Deploying PHANTOM to ${SERVER}:${REMOTE_DIR} ==="

# Sync files (exclude runtime data, venv, browser profile, secrets)
rsync -avz --progress \
    --exclude='.venv/' \
    --exclude='archive/' \
    --exclude='data/' \
    --exclude='extensions/' \
    --exclude='config/.env' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.git/' \
    --exclude='.pytest_cache/' \
    --exclude='wiki/' \
    "${LOCAL_DIR}/" "${SERVER}:${REMOTE_DIR}/"

cat <<EOF

=== Deploy Complete ===

Next on server:
  ssh ${SERVER}
  cd ${REMOTE_DIR}
  bash scripts/setup.sh                # First time only
  cp config/.env.example config/.env   # Then edit secrets
  python setup_wallet.py               # Generate or import wallet
  sudo systemctl restart phantom
EOF
