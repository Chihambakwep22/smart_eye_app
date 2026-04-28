import sys
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from smart_eye.config import APP_ICON_PATH
from smart_eye.ui.app_window import SmartEyeMainWindow


def main() -> None:
    app = QApplication(sys.argv)

    # Set app icon (global)
    if APP_ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(APP_ICON_PATH)))

    window = SmartEyeMainWindow()

    # Set window icon (redundant but safe)
    if APP_ICON_PATH.exists():
        window.setWindowIcon(QIcon(str(APP_ICON_PATH)))

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()