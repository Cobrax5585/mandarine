#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
OUTPUT="${1:-$ROOT/dist/Mandarine-macos.dmg}"
PYTHON="${PYTHON:-python3}"

if [[ "$(uname -s)" != "Darwin" ]]; then
    printf 'Le paquet macOS doit être compilé sur un Mac.\n' >&2
    exit 1
fi

ARCH="$(uname -m)"
case "$ARCH" in
    arm64|x86_64) ;;
    *)
        printf 'Architecture macOS non prise en charge : %s\n' "$ARCH" >&2
        exit 1
        ;;
esac

ICONSET="$ROOT/build/macos/Mandarine.iconset"
mkdir -p "$ROOT/build/macos"
rm -rf -- "$ICONSET"
mkdir -p "$ICONSET"
"$PYTHON" - "$ROOT/logo.png" "$ICONSET" <<'PY'
import sys
from pathlib import Path
from PIL import Image

source = Path(sys.argv[1])
iconset = Path(sys.argv[2])
with Image.open(source) as image:
    image = image.convert("RGBA")
    image.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    canvas.alpha_composite(image, ((1024 - image.width) // 2, (1024 - image.height) // 2))
    sizes = {
        "16x16": 16,
        "16x16@2x": 32,
        "32x32": 32,
        "32x32@2x": 64,
        "128x128": 128,
        "128x128@2x": 256,
        "256x256": 256,
        "256x256@2x": 512,
        "512x512": 512,
        "512x512@2x": 1024,
    }
    for name, size in sizes.items():
        canvas.resize((size, size), Image.Resampling.LANCZOS).save(
            iconset / f"icon_{name}.png"
        )
PY
iconutil -c icns "$ICONSET" -o "$ROOT/build/macos/Mandarine.icns"

"$PYTHON" -m PyInstaller \
    --noconfirm \
    --clean \
    --windowed \
    --name Mandarine \
    --icon "$ROOT/build/macos/Mandarine.icns" \
    --add-data "$ROOT/logo.png:." \
    --hidden-import tkinterdnd2 \
    --hidden-import PIL.Image \
    --hidden-import PIL.ImageTk \
    --hidden-import PIL._tkinter_finder \
    "$ROOT/main.py"

mkdir -p "$(dirname "$OUTPUT")"
rm -f -- "$OUTPUT"
DMG_ROOT="$ROOT/build/macos/dmg-root"
rm -rf -- "$DMG_ROOT"
mkdir -p "$DMG_ROOT"
cp -R "$ROOT/dist/Mandarine.app" "$DMG_ROOT/Mandarine.app"
ln -s /Applications "$DMG_ROOT/Applications"
hdiutil create \
    -volname Mandarine \
    -srcfolder "$DMG_ROOT" \
    -ov \
    -format UDZO \
    "$OUTPUT"
printf 'DMG créé (%s) : %s\n' "$ARCH" "$OUTPUT"
