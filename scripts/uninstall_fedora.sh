#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="/opt/smart-eye"
BIN_PATH="/usr/local/bin/smart-eye"
DESKTOP_FILE="/usr/share/applications/smart-eye.desktop"

if [[ $EUID -ne 0 ]]; then
  echo "Please run as root: sudo ./scripts/uninstall_fedora.sh"
  exit 1
fi

rm -f "$BIN_PATH"
rm -f "$DESKTOP_FILE"
rm -rf "$INSTALL_DIR"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi

echo "Smart Eye uninstalled."
