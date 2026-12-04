#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
OUTPUT="${1:-$ROOT/downloads/Mandarine-x86_64.AppImage}"
APPDIR="${APPIMAGE_APPDIR:-$ROOT/build/appimage-generated/Mandarine.AppDir}"
WORKPATH="${PYINSTALLER_WORKPATH:-$ROOT/build/pyinstaller}"
DISTPATH="${PYINSTALLER_DISTPATH:-$ROOT/dist}"
APPIMAGETOOL="${APPIMAGETOOL_PATH:-$ROOT/build/appimagetool-x86_64.AppImage}"
PYTHON="${PYTHON:-python3}"

if [[ "$(uname -m)" != "x86_64" ]]; then
    printf 'La construction AppImage est prévue pour Linux x86_64.\n' >&2
    exit 1
fi

if [[ ! -x "$APPIMAGETOOL" ]]; then
    mkdir -p "$(dirname "$APPIMAGETOOL")"
    curl --fail --location --retry 3 \
        https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage \
        --output "$APPIMAGETOOL"
    chmod +x "$APPIMAGETOOL"
fi

"$PYTHON" -m PyInstaller \
    --noconfirm \
    --clean \
    --workpath "$WORKPATH" \
    --distpath "$DISTPATH" \
    "$ROOT/Mandarine.spec"

rm -rf -- "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/icons/hicolor/512x512/apps"
install -m 755 "$DISTPATH/Mandarine" "$APPDIR/usr/bin/Mandarine"
install -m 755 "$ROOT/packaging/linux/AppRun" "$APPDIR/AppRun"
install -m 644 "$ROOT/packaging/linux/mandarine.desktop" "$APPDIR/mandarine.desktop"
install -m 644 "$ROOT/logo.png" "$APPDIR/mandarine.png"
install -m 644 "$ROOT/logo.png" \
    "$APPDIR/usr/share/icons/hicolor/512x512/apps/mandarine.png"

mkdir -p "$(dirname "$OUTPUT")"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$APPIMAGETOOL" "$APPDIR" "$OUTPUT"
chmod 755 "$OUTPUT"
printf 'AppImage créé : %s\n' "$OUTPUT"
