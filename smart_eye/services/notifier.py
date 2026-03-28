from typing import Optional

from PyQt6.QtWidgets import QMessageBox, QWidget

try:
    from plyer import notification
except ImportError:  # pragma: no cover
    notification = None


class Notifier:
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        self.parent = parent

    def send(self, title: str, message: str) -> None:
        if notification is not None:
            notification.notify(title=title, message=message, app_name="Smart Eye", timeout=5)
            return

        QMessageBox.information(self.parent, title, message)
