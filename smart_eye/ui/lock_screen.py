from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout


class BreakLockDialog(QDialog):
    break_completed = pyqtSignal()
    break_skipped = pyqtSignal()

    def __init__(self, duration_seconds: int, parent=None) -> None:
        super().__init__(parent)
        self.duration_seconds = duration_seconds
        self.remaining = duration_seconds

        self.setWindowTitle("Break Time")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setModal(True)

        self.info_label = QLabel("Look 20 feet away for 20 seconds.")
        self.timer_label = QLabel(self._timer_text())
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer_label.setStyleSheet("font-size: 28px; font-weight: 700;")

        self.skip_button = QPushButton("Skip Break")
        self.skip_button.clicked.connect(self._skip)

        layout = QVBoxLayout()
        layout.addWidget(self.info_label)
        layout.addWidget(self.timer_label)
        layout.addWidget(self.skip_button)
        self.setLayout(layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def start(self) -> None:
        self.remaining = self.duration_seconds
        self.timer_label.setText(self._timer_text())
        self.timer.start(1000)
        self.showFullScreen()

    def _tick(self) -> None:
        self.remaining -= 1
        self.timer_label.setText(self._timer_text())
        if self.remaining <= 0:
            self.timer.stop()
            self.break_completed.emit()
            self.accept()

    def _skip(self) -> None:
        self.timer.stop()
        self.break_skipped.emit()
        self.reject()

    def _timer_text(self) -> str:
        return f"{self.remaining}s"
