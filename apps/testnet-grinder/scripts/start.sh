#!/bin/bash
# PHANTOM Launcher — Xvfb + main.py
# Used by systemd or manual execution.
#
# Optional env knobs:
#   PHANTOM_DISPLAY_NUM   X display number (default: 99)
#   PHANTOM_SCREEN_RES    Xvfb screen geometry (default: 1920x1080x24)

set -euo pipefail

cd "$(dirname "$0")/.."
PROJECT_DIR="$(pwd)"

DISPLAY_NUM="${PHANTOM_DISPLAY_NUM:-99}"
SCREEN_RES="${PHANTOM_SCREEN_RES:-1920x1080x24}"

# Cleanup stale Xvfb lock.
if [ -f "/tmp/.X${DISPLAY_NUM}-lock" ]; then
    echo "Cleaning up existing Xvfb on :${DISPLAY_NUM}..."
    kill "$(cat "/tmp/.X${DISPLAY_NUM}-lock" 2>/dev/null)" 2>/dev/null || true
    rm -f "/tmp/.X${DISPLAY_NUM}-lock"
    sleep 1
fi

echo "Starting Xvfb on :${DISPLAY_NUM} (${SCREEN_RES})..."
Xvfb ":${DISPLAY_NUM}" -screen 0 "${SCREEN_RES}" -ac &
export DISPLAY=":${DISPLAY_NUM}"
sleep 2

# shellcheck disable=SC1091
if [ -f "${PROJECT_DIR}/.venv/bin/activate" ]; then
    source "${PROJECT_DIR}/.venv/bin/activate"
else
    echo "⚠️  ${PROJECT_DIR}/.venv not found — run scripts/setup.sh first" >&2
    exit 1
fi

echo "Starting PHANTOM main.py (parent PID: $$)..."
echo "  Display    : :${DISPLAY_NUM}"
echo "  Working dir: ${PROJECT_DIR}"
echo "  Entry      : main.py"

exec python "${PROJECT_DIR}/main.py" "$@"
