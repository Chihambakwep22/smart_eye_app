from PyQt6.QtWidgets import QApplication

from smart_eye.ui.app_window import SmartEyeMainWindow


def main() -> None:
    app = QApplication([])
    window = SmartEyeMainWindow()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
