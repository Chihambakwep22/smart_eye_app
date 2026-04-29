import os
import platform
import sys
from pathlib import Path

APP_NAME = "Smart Eye"
BREAK_INTERVAL_MINUTES = 20
BREAK_DURATION_SECONDS = 20
LOCK_AFTER_MINUTES = 20

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from a local .env file when available (optional)
try:
	from dotenv import load_dotenv
	load_dotenv()
except Exception:
	pass

def _get_data_dir() -> Path:
	os_name = platform.system().lower()
	if os_name == "windows":
		base = Path(os.getenv("APPDATA", str(Path.home() / "AppData" / "Roaming")))
		return base / "SmartEye"

	base = Path(os.getenv("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
	return base / "smart_eye"


def _get_resource_dir() -> Path:
	if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
		return Path(sys._MEIPASS)
	return BASE_DIR


DATA_DIR = _get_data_dir()
DB_PATH = DATA_DIR / "smart_eye.db"
RESOURCE_DIR = _get_resource_dir()
APP_ICON_PATH = RESOURCE_DIR / "smart eye icon" / "Screenshot_20260328_122405.png"

# API keys: prefer `SMART_EYE_GEMINI_API_KEY`, then `GEMINI_API_KEY`, then `GOOGLE_API_KEY`.
GEMINI_API_KEY = os.getenv("SMART_EYE_GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
