#!/bin/sh
# Installs Yay Store for the current user (no root needed).
set -e
cd "$(dirname "$0")"
DEST="$HOME/.local/share/yay-store"
mkdir -p "$DEST/qml" "$HOME/.local/bin"
install -m644 backend.py "$DEST/backend.py"
install -m644 m3color.py "$DEST/m3color.py"
install -m755 yay_store.py "$DEST/yay_store.py"
install -m644 qml/*.qml "$DEST/qml/"
ln -sf "$DEST/yay_store.py" "$HOME/.local/bin/yay-store"
install -Dm644 yay-store.desktop "$HOME/.local/share/applications/yay-store.desktop"
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Installed. Launch 'Yay Store' from your app menu, or run: yay-store"
