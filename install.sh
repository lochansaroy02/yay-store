#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 lochansaroy
# Yay Store installer: installs (or updates) Yay Store for the current user.
#
#   ./install.sh               install or update from this folder
#   ./install.sh --uninstall   remove Yay Store
#
# One-line install (downloads the repository first):
#   curl -fsSL https://raw.githubusercontent.com/lochansaroy02/yay-store/main/install.sh | sh
#
# Only the dependency step uses sudo, and only after asking. The app itself is
# installed into your home folder.
set -eu

REPO_URL="https://github.com/lochansaroy02/yay-store.git"
DEST="$HOME/.local/share/yay-store"
BIN="$HOME/.local/bin/yay-store"
DESKTOP="$HOME/.local/share/applications/yay-store.desktop"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/yay-store"

# Packages the app needs (Arch package names).
DEPS="python pyside6 kirigami kirigami-addons qqc2-desktop-style kimageformats archlinux-appstream-data polkit"

say()  { printf '\033[1m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m==> warning:\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m==> error:\033[0m %s\n' "$*" >&2; exit 1; }

# Ask a yes/no question even when the script is piped into sh.
ask() {
    if [ -r /dev/tty ]; then
        printf '%s [Y/n] ' "$1" > /dev/tty
        read -r reply < /dev/tty || reply=n
        case "$reply" in [nN]*) return 1 ;; *) return 0 ;; esac
    fi
    return 1
}

uninstall() {
    say "Removing Yay Store"
    rm -rf "$DEST"
    rm -f "$BIN" "$DESKTOP"
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
    if [ -d "$CACHE" ] && ask "Also delete cached app data and ratings ($CACHE)?"; then
        rm -rf "$CACHE"
    fi
    say "Yay Store has been removed."
    exit 0
}

[ "${1:-}" = "--uninstall" ] && uninstall
case "${1:-}" in -h|--help) sed -n '2,11p' "$0"; exit 0 ;; esac

[ "$(id -u)" -eq 0 ] && die "Run this as your normal user, not root (it installs into your home folder)."
command -v pacman >/dev/null 2>&1 || die "This installer is for Arch Linux and Arch-based distributions (pacman not found)."

# --------------------------------------------------------------- source files
SRC="$(cd "$(dirname "$0")" 2>/dev/null && pwd || echo "")"
TMP=""
if [ -z "$SRC" ] || [ ! -f "$SRC/yay_store.py" ]; then
    # Running from `curl ... | sh`: fetch the repository first.
    command -v git >/dev/null 2>&1 || die "git is needed for the one-line install (sudo pacman -S git), or clone the repository and run ./install.sh"
    TMP="$(mktemp -d)"
    trap 'rm -rf "$TMP"' EXIT
    say "Downloading Yay Store"
    git clone --quiet --depth 1 "$REPO_URL" "$TMP/yay-store"
    SRC="$TMP/yay-store"
fi

# --------------------------------------------------------------- dependencies
missing=""
for pkg in $DEPS; do
    pacman -Qq "$pkg" >/dev/null 2>&1 || missing="$missing $pkg"
done
if [ -n "$missing" ]; then
    warn "Missing packages:$missing"
    if ask "Install them now with: sudo pacman -S --needed$missing ?"; then
        # shellcheck disable=SC2086
        sudo pacman -S --needed $missing
    else
        die "Install them first:  sudo pacman -S --needed$missing"
    fi
fi
if ! command -v yay >/dev/null 2>&1; then
    warn "yay is not installed. Yay Store needs it. Install it with:"
    printf '      sudo pacman -S --needed git base-devel\n'
    printf '      git clone https://aur.archlinux.org/yay-bin.git && cd yay-bin && makepkg -si\n'
    printf '    (Manjaro, EndeavourOS and CachyOS also offer it directly: sudo pacman -S yay)\n'
    die "Install yay, then run this installer again."
fi

# --------------------------------------------------------------- install
if [ -d "$DEST" ]; then say "Updating Yay Store in $DEST"; else say "Installing Yay Store to $DEST"; fi
rm -rf "$DEST/qml"
mkdir -p "$DEST/qml" "$HOME/.local/bin" "$HOME/.local/share/applications"
install -m644 "$SRC/backend.py" "$SRC/m3color.py" "$DEST/"
install -m755 "$SRC/yay_store.py" "$DEST/yay_store.py"
install -m644 "$SRC"/qml/*.qml "$DEST/qml/"
ln -sf "$DEST/yay_store.py" "$BIN"
sed "s|^Exec=.*|Exec=$BIN|" "$SRC/yay-store.desktop" > "$DESKTOP"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

say "Done! Open \"Yay Store\" from your app menu, or run: yay-store"
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) warn "$HOME/.local/bin is not in your PATH, so the 'yay-store' command won't be found (the menu entry still works)." ;;
esac
