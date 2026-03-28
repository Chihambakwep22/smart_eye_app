# Smart Eye App

Smart Eye is a Python desktop application that helps users follow the 20-20-20 rule by tracking screen time, reminding for eye breaks, and showing weekly analytics.

## Stack

- Frontend: PyQt6
- Backend: Python (`threading`, `time`, `datetime`, `psutil`)
- Database: SQLite
- Reports: Matplotlib
- Notifications: `plyer` with PyQt fallback
- Packaging: PyInstaller

## Features

- Dashboard with live screen-time tracking
- 20-20-20 reminder popups
- Optional screen lock command on reminder
- Full-screen break dialog with countdown
- SQLite logging for sessions and breaks
- Weekly reports with screen-time and compliance trends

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

3. Run:

```bash
python main.py
```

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

## Presentation Summary

"This system is built using Python with PyQt for the user interface, SQLite for data storage, and Matplotlib for analytics. The backend handles screen tracking, reminders, and screen locking, while PyInstaller is used to package the system into a standalone application."
