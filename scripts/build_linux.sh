#!/usr/bin/env bash
set -euo pipefail

if [[ -x ".venv/bin/pyinstaller" ]]; then
	PYI=".venv/bin/pyinstaller"
elif command -v pyinstaller >/dev/null 2>&1; then
	PYI="pyinstaller"
else
	echo "PyInstaller not found. Activate your venv or install requirements first."
	exit 1
fi

"$PYI" --noconfirm --clean --onefile --windowed --name smart-eye --add-data "smart eye icon:smart eye icon" main.py
