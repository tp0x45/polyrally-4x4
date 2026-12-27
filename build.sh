#!/usr/bin/env bash
set -euo pipefail

APP_NAME="polyrally-4x4"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt pyinstaller

echo "Building standalone binary for $APP_NAME..."
pyinstaller \
    --noconfirm \
    --clean \
    --onefile \
    --windowed \
    --name "$APP_NAME" \
    polyrally.py

echo ""
echo "Build complete: $SCRIPT_DIR/dist/$APP_NAME"
echo "Run ./install_desktop.sh to add Poly Rally 4x4 to your Linux Mint menu."
