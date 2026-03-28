import warnings
from typing import Optional

from PyQt6.QtWidgets import QMessageBox, QWidget

from smart_eye.config import APP_ICON_PATH

try:
    from plyer import notification
except ImportError:  # pragma: no cover
    notification = None


class Notifier:
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        self.parent = parent

    def send(self, title: str, message: str) -> None:
        if notification is not None:
            kwargs = {
                "title": title,
                "message": message,
                "app_name": "Smart Eye",
                "timeout": 5,
            }
            if APP_ICON_PATH.exists():
                kwargs["app_icon"] = str(APP_ICON_PATH)
            try:
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=UserWarning, module=r"plyer\.platforms\.linux\.notification")
                    notification.notify(**kwargs)
                return
            except Exception:
                # If system notifications fail, always show the in-app fallback.
                pass

        QMessageBox.information(self.parent, title, message)
