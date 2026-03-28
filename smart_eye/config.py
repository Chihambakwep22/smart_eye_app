from pathlib import Path

APP_NAME = "Smart Eye"
BREAK_INTERVAL_MINUTES = 20
BREAK_DURATION_SECONDS = 20
LOCK_AFTER_MINUTES = 20

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "smart_eye.db"
