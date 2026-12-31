#!/bin/bash
# Builds dist/SWMM5 Mac.app. Usage: build_app/build.sh [python with PySide6-Essentials and pyinstaller]
set -e; cd "$(dirname "$0")/.."; PY="${1:-python3}"; W="$(mktemp -d)"
"$PY" -m PyInstaller --noconfirm --distpath "$W/d" --workpath "$W/w" build_app/SWMM5Mac.spec
mkdir -p dist; rm -rf "dist/SWMM5 Mac.app"; ditto "$W/d/SWMM5 Mac.app" "dist/SWMM5 Mac.app"; rm -rf "$W"; codesign --force --deep -s - "dist/SWMM5 Mac.app"; du -sh "dist/SWMM5 Mac.app"
