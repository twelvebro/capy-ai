#!/bin/bash
# Setup SSH public key auth + disable password login
# Run ON THE SERVER after copying your public key
#
# Usage:
#   1. From local: ssh-copy-id testnet@192.168.1.9
#   2. SSH in and run: bash scripts/setup_ssh_pubkey.sh
#   3. Test new SSH session BEFORE closing current one!

set -e

echo "=== SSH Public Key Only Setup ==="

# Verify authorized_keys exists
if [ ! -f ~/.ssh/authorized_keys ] || [ ! -s ~/.ssh/authorized_keys ]; then
    echo "❌ ERROR: No public keys found in ~/.ssh/authorized_keys"
    echo "   First run from your LOCAL machine:"
    echo "   ssh-copy-id testnet@192.168.1.9"
    exit 1
fi

echo "[1/4] Public key found:"
cat ~/.ssh/authorized_keys | awk '{print $3, $1}' | head -5
echo ""

# Fix permissions
echo "[2/4] Fixing SSH directory permissions..."
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys

# Harden sshd_config
echo "[3/4] Hardening SSH config..."
SSHD_CONFIG="/etc/ssh/sshd_config"

sudo cp "$SSHD_CONFIG" "${SSHD_CONFIG}.bak.$(date +%Y%m%d)"

# Disable password auth
sudo sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' "$SSHD_CONFIG"
sudo sed -i 's/^#\?ChallengeResponseAuthentication.*/ChallengeResponseAuthentication no/' "$SSHD_CONFIG"
sudo sed -i 's/^#\?UsePAM.*/UsePAM no/' "$SSHD_CONFIG"

# Ensure pubkey auth is enabled
sudo sed -i 's/^#\?PubkeyAuthentication.*/PubkeyAuthentication yes/' "$SSHD_CONFIG"

# Disable root login
sudo sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin no/' "$SSHD_CONFIG"

# Optional hardening
sudo sed -i 's/^#\?MaxAuthTries.*/MaxAuthTries 3/' "$SSHD_CONFIG"
sudo sed -i 's/^#\?X11Forwarding.*/X11Forwarding no/' "$SSHD_CONFIG"

# Validate config before restart
echo "[4/4] Validating & restarting SSH..."
sudo sshd -t
if [ $? -ne 0 ]; then
    echo "❌ SSH config invalid! Restoring backup..."
    sudo cp "${SSHD_CONFIG}.bak.$(date +%Y%m%d)" "$SSHD_CONFIG"
    exit 1
fi

sudo systemctl restart sshd

echo ""
echo "=== DONE ==="
echo ""
echo "⚠️  PENTING: JANGAN TUTUP SESSION INI!"
echo "   Buka terminal BARU dan test:"
echo "   ssh testnet@192.168.1.9"
echo ""
echo "   Kalau berhasil masuk tanpa password → aman."
echo "   Kalau gagal → revert dari session ini:"
echo "   sudo cp ${SSHD_CONFIG}.bak.* ${SSHD_CONFIG} && sudo systemctl restart sshd"
