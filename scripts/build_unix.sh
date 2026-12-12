#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt pyinstaller
python3 scripts/make_icons.py
python3 -m PyInstaller packaging/VideosDownloaderBT2.spec --noconfirm --clean

echo
echo "Built into dist/"
