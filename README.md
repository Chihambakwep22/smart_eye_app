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
- Dashboard with live statistics:
    - Current session screen time
    - Current session webcam active time
    - Daily/weekly/monthly totals for screen usage
    - Daily/weekly/monthly totals for webcam active usage
    - CPU and RAM snapshot
    - Lock status feedback
- 20-20-20 reminder flow with break prompt
- Optional screen lock on reminder
- Lock/break flow pauses app tracking and reminder timing until break flow completes
- Full-screen break countdown dialog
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
│   └── build_windows.bat
├── data/
└── smart_eye/
    ├── config.py
    ├── database.py
    ├── services/
    └── ui/
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python main.py
```

4. In the app UI:
- Enable `I allow Smart Eye monitoring on this device`.
- Keep strict webcam mode enabled (recommended) or disable if you want monitoring without webcam requirement.
- Click `Start Monitoring`.

## Build (PyInstaller)

Linux:

```bash
bash scripts/build_linux.sh
```

Windows:

```bat
scripts\build_windows.bat
```

## Git Workflow

```bash
git init
git add .
git commit -m "Initial Smart Eye project scaffold"
```

## Notes

- The app pauses all internal monitoring services it controls during lock/break flow.
- It does not force-pause unrelated third-party apps/processes system-wide.
- Webcam tracking requires camera permission and a working webcam device.

## Presentation Summary

"This system is built using Python with PyQt for the user interface, SQLite for data storage, and Matplotlib for analytics. The backend handles screen tracking, reminders, and screen locking, while PyInstaller is used to package the system into a standalone application."
