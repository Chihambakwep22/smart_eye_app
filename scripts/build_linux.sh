#!/usr/bin/env bash
set -euo pipefail

pyinstaller --noconfirm --onefile --windowed --name smart-eye main.py
