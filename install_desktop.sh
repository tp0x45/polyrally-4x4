#!/usr/bin/env bash
set -euo pipefail

APP_NAME="polyrally-4x4"
DISPLAY_NAME="Poly Rally 4x4"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_SRC="$SCRIPT_DIR/dist/$APP_NAME"
INSTALL_BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

if [ ! -f "$BIN_SRC" ]; then
    echo "Binary not found at $BIN_SRC. Running ./build.sh first..."
    "$SCRIPT_DIR/build.sh"
fi

mkdir -p "$INSTALL_BIN_DIR" "$DESKTOP_DIR" "$ICON_DIR"
cp -f "$BIN_SRC" "$INSTALL_BIN_DIR/$APP_NAME"
chmod +x "$INSTALL_BIN_DIR/$APP_NAME"

# Generate a crisp retro 4x4 SVG icon for the desktop launcher
cat > "$ICON_DIR/$APP_NAME.svg" << 'EOF'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <rect width="256" height="256" rx="44" fill="#101824"/>
  <rect x="16" y="138" width="224" height="102" rx="16" fill="#1c2c3e"/>
  <line x1="16" y1="138" x2="240" y2="138" stroke="#ffa532" stroke-width="5"/>
  <polygon points="46,142 66,92 178,92 208,142" fill="#ecf0f4" stroke="#ffc878" stroke-width="4"/>
  <polygon points="74,98 128,98 128,130 62,130" fill="#305676"/>
  <polygon points="136,98 172,98 192,130 136,130" fill="#305676"/>
  <circle cx="80" cy="154" r="24" fill="#1e2228" stroke="#ffc878" stroke-width="5"/>
  <circle cx="178" cy="154" r="24" fill="#1e2228" stroke="#ffc878" stroke-width="5"/>
  <text x="128" y="218" font-family="monospace" font-weight="bold" font-size="28" fill="#ffc34b" text-anchor="middle">POLY 4x4</text>
</svg>
EOF

cat > "$DESKTOP_DIR/$APP_NAME.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=$DISPLAY_NAME
Comment=Retro 3D Flat-Shaded & Wireframe 4x4 Stunts and Rally Simulator
Exec=$INSTALL_BIN_DIR/$APP_NAME
Icon=$ICON_DIR/$APP_NAME.svg
Terminal=false
Categories=Game;Simulation;
EOF

chmod +x "$DESKTOP_DIR/$APP_NAME.desktop"
update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true

echo "Installed $DISPLAY_NAME!"
echo "  Binary:   $INSTALL_BIN_DIR/$APP_NAME"
echo "  Launcher: $DESKTOP_DIR/$APP_NAME.desktop"
