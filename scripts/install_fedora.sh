#!/usr/bin/env bash
set -euo pipefail

APP_NAME="Smart Eye"
INSTALL_DIR="/opt/smart-eye"
BIN_PATH="/usr/local/bin/smart-eye"
DESKTOP_FILE="/usr/share/applications/smart-eye.desktop"
ICON_SRC="smart eye icon/Screenshot_20260328_122405.png"
ICON_DST="$INSTALL_DIR/icons/smart-eye.png"

if [[ $EUID -ne 0 ]]; then
  echo "Please run as root: sudo ./scripts/install_fedora.sh"
  exit 1
fi

if [[ ! -x "dist/smart-eye" ]]; then
  echo "Build artifact not found. Run: ./scripts/build_linux.sh"
  exit 1
fi

mkdir -p "$INSTALL_DIR/icons"
install -m 755 "dist/smart-eye" "$INSTALL_DIR/smart-eye"
ln -sf "$INSTALL_DIR/smart-eye" "$BIN_PATH"

if [[ -f "$ICON_SRC" ]]; then
  install -m 644 "$ICON_SRC" "$ICON_DST"
fi

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Name=$APP_NAME
Comment=20-20-20 screen time monitor
Exec=$INSTALL_DIR/smart-eye
Icon=$ICON_DST
Terminal=false
Type=Application
Categories=Utility;Education;
StartupNotify=true
EOF

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi

if command -v dnf >/dev/null 2>&1; then
  dnf -y install python3-dbus >/dev/null 2>&1 || true
fi

echo "Installed $APP_NAME successfully."
echo "Run from app menu or terminal: smart-eye"
