# Smart Eye App

Smart Eye is a Python desktop application that helps users follow the 20-20-20 rule by tracking screen time, reminding for eye breaks, optionally locking the screen, and showing analytics.

## Stack

- Frontend: PyQt6
- Backend: Python (`threading`, `time`, `datetime`, `psutil`)
- Database: SQLite
- Reports: Matplotlib
- Webcam Monitoring: OpenCV (`opencv-python`)
- Notifications: `plyer` with PyQt fallback
- Packaging: PyInstaller

## Features

- User consent gate: monitoring can only start after user enables consent checkbox
- Refined, modern dashboard UI with styled metric cards and improved readability
- Dashboard with live statistics:
    - Current session screen time
    - Current session webcam active time
    - Daily/weekly/monthly totals for screen usage
    - Daily/weekly/monthly totals for webcam active usage
    - CPU and RAM snapshot
    - Lock status feedback
- 20-20-20 reminder flow with break prompt
- Reminder prompt appears above other apps during break time (always-on-top)
- Optional screen lock on reminder
- Lock/break flow pauses app tracking and reminder timing until break flow completes
- Full-screen break countdown dialog
- Hard control mode:
    - Enforces full break countdown with no skip
    - Keeps break dialog on top in full-screen mode
    - Automatically enforces screen lock on each reminder (cannot be disabled while hard control is on)
- Strict webcam mode:
    - Requires webcam tracking to be available before start
    - Forces webcam usage tracking when enabled
- SQLite logging for:
    - Screen sessions
    - Break logs (taken/skipped)
    - Daily summaries
    - Webcam usage sessions
- Reports tab with graphs for:
    - Daily screen time trend
    - Webcam active time trend
    - Break compliance trend
- Built-in tips on ways to reduce screen time
- Offline adaptive suggestions based on daily time spent and active webcam ratio

## Supported Operating Systems (Current)

- Fedora Linux
- Kali Linux
- Windows 10/11

Screen lock support includes fallback commands for common Linux desktop environments and Windows lock APIs.

Linux lock command fallbacks include `loginctl`, `gnome-screensaver-command`, `qdbus`, `xdg-screensaver`, `dm-tool`, `xscreensaver-command`, `mate-screensaver-command`, and `cinnamon-screensaver-command`.

## Project Structure

```
smart_eye_app/
├── main.py
├── requirements.txt
├── README.md
├── scripts/
│   ├── build_linux.sh
│   ├── build_kali.sh
│   └── build_windows.bat
│   ├── install_fedora.sh
│   └── uninstall_fedora.sh
├── data/
└── smart_eye/
    ├── config.py
    ├── database.py
    ├── services/
    └── ui/
```

## How To Run

### Fedora / Kali Linux

```bash
cd smart_eye_app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Windows (PowerShell)

```powershell
cd smart_eye_app
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

### First Launch

1. Enable `I allow Smart Eye monitoring on this device`.
2. Keep strict webcam mode enabled (recommended) or disable it if webcam is not required.
3. Click `Start Monitoring`.

### Gemini API Setup
Put your Gemini key in an environment variable or a local `.env` file before launching the app. The app will read any of these names (in priority order):

- `SMART_EYE_GEMINI_API_KEY`
- `GEMINI_API_KEY`
- `GOOGLE_API_KEY`

Quick options:

- Using a `.env` file (recommended for local development): copy `.env.example` to `.env` and fill the value:

```bash
cp .env.example .env
# then edit .env and add your key, e.g.
# SMART_EYE_GEMINI_API_KEY=your-gemini-key-here
python main.py
```

- Using shell environment variables (temporary for the session):

```bash
export SMART_EYE_GEMINI_API_KEY="your-gemini-key-here"
python main.py
```

To persist across shells, add the export line to your shell profile (e.g., `~/.bashrc` or `~/.zshrc`).

### Stop The App

- Close the window normally, or press `Ctrl + C` in the terminal where it is running.

## Build (PyInstaller)

Linux:

```bash
bash scripts/build_linux.sh
```

Kali Linux:

```bash
bash scripts/build_kali.sh
```

Windows:

```bat
scripts\build_windows.bat
```

Windows build output:
- `dist\\smart-eye.exe` (standalone app)
- `dist\\smart-eye-setup.exe` (installer, if Inno Setup 6 is installed)

Note: A Windows `.exe`/setup must be built on Windows (or a dedicated Windows toolchain). Linux hosts cannot natively generate a Windows installer without extra cross-build tooling.

## Fedora Install (One Command)

1. Build first:

```bash
bash scripts/build_linux.sh
```

2. Install system-wide:

```bash
sudo bash scripts/install_fedora.sh
```

3. Launch:
- App menu: `Smart Eye`
- Terminal: `smart-eye`

### Fedora Uninstall

```bash
sudo bash scripts/uninstall_fedora.sh
```

## Final Release Checklist

### Fedora Release Checklist

1. Activate environment and install dependencies.
2. Build:

```bash
bash scripts/build_linux.sh
```

3. Verify artifact exists: `dist/smart-eye`.
4. Smoke test:

```bash
timeout 10s ./dist/smart-eye || true
```

5. Confirm local data persistence path:
    - `~/.local/share/smart_eye/smart_eye.db`

### Kali Release Checklist

1. On Kali machine, install dependencies.
2. Build:

```bash
bash scripts/build_kali.sh
```

3. Verify artifact exists: `dist/smart-eye`.
4. Smoke test:

```bash
timeout 10s ./dist/smart-eye || true
```

5. Confirm local data persistence path:
    - `~/.local/share/smart_eye/smart_eye.db`

### Windows Release Checklist

1. On Windows machine, install Python and dependencies.
2. Build:

```bat
scripts\build_windows.bat
```

3. Verify artifacts:
    - `dist\\smart-eye.exe`
    - `dist\\smart-eye-setup.exe` (if Inno Setup is installed)
4. Run app and confirm monitoring, reminders, reports, and icon behavior.
5. Confirm local data persistence path:
    - `%APPDATA%\\SmartEye\\smart_eye.db`

## Git Workflow

```bash
git init
git add .
git commit -m "Initial Smart Eye project scaffold"
```

## Notes

- The app pauses all internal monitoring services it controls during lock/break flow.
- It does not force-pause unrelated third-party apps/processes system-wide.
- It is fully offline-first. Core tracking, reminders, suggestions, and reports run locally without internet.
- All data is saved on the installed PC in a local SQLite database (`smart_eye.db`).
- Data location by OS:
    - Linux (Fedora/Kali): `~/.local/share/smart_eye/smart_eye.db` (or `$XDG_DATA_HOME/smart_eye/smart_eye.db`)
    - Windows: `%APPDATA%\\SmartEye\\smart_eye.db`
- Webcam tracking requires camera permission and a working webcam device.
- In hard control mode, lock-on-reminder is policy-enforced and cannot be turned off from the UI.

## Presentation Summary

"This system is built using Python with PyQt for the user interface, SQLite for data storage, and Matplotlib for analytics. The backend handles screen tracking, reminders, and screen locking, while PyInstaller is used to package the system into a standalone application."
