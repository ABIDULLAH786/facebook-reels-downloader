#!/usr/bin/env bash
# Run this ONCE to add a real double-clickable icon for the app on Linux
# (GNOME, KDE, etc). A plain .sh file doesn't double-click-launch reliably
# on Linux the way a .bat does on Windows - this creates a proper .desktop
# shortcut instead, on your Desktop and in your applications menu.
set -e
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
ICON="utilities-terminal"

make_shortcut() {
    local target="$1"
    mkdir -p "$(dirname "$target")"
    cat > "$target" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Facebook Reels Downloader
Comment=Download Facebook reels with a simple window - no command line needed
Exec=bash "$REPO_DIR/run_gui.sh"
Path=$REPO_DIR
Icon=$ICON
Terminal=false
Categories=Utility;
EOF
    chmod +x "$target"
    # Quiets GNOME's "untrusted app" warning on first launch, if gio is available.
    gio set "$target" metadata::trusted true 2>/dev/null || true
}

make_shortcut "$HOME/.local/share/applications/facebook-reels-downloader.desktop"
echo "Added to your applications menu."

if [ -d "$HOME/Desktop" ]; then
    make_shortcut "$HOME/Desktop/facebook-reels-downloader.desktop"
    echo "Added an icon on your Desktop too."
fi

echo
echo "Done! Look for \"Facebook Reels Downloader\" in your applications menu"
echo "or on your Desktop. If double-clicking the Desktop icon still asks"
echo "whether to trust it, right-click it and choose \"Allow Launching\" once."
