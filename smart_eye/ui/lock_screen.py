from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QKeyEvent
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class BreakPromptDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._accepted = False

        self.setWindowTitle("Smart Eye Break Reminder")
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        title = QLabel("Time for a 20-20-20 break")
        title.setObjectName("PromptTitle")
        message = QLabel("Look 20 feet away for 20 seconds. Start your break now?")
        message.setWordWrap(True)

        take_button = QPushButton("Start Break")
        skip_button = QPushButton("Skip")
        take_button.clicked.connect(self._accept_break)
        skip_button.clicked.connect(self._skip_break)

        button_row = QHBoxLayout()
        button_row.addWidget(take_button)
        button_row.addWidget(skip_button)

        layout = QVBoxLayout()
        layout.addWidget(title)
        layout.addWidget(message)
        layout.addLayout(button_row)
        self.setLayout(layout)

        self.setStyleSheet(
            """
            QDialog {
                background: #102230;
                color: #F7FAFC;
                border: 2px solid #39A0ED;
                border-radius: 12px;
            }
            QLabel#PromptTitle {
                font-size: 18px;
                font-weight: 700;
            }
            QPushButton {
                background: #39A0ED;
                color: #051923;
                border: none;
                border-radius: 8px;
                font-weight: 700;
                padding: 8px 12px;
            }
            QPushButton:hover {
                background: #5CB8FF;
            }
            """
        )

    def ask_break(self) -> bool:
        self.resize(450, 180)
        self.show()
        self.raise_()
        self.activateWindow()
        self.exec()
        return self._accepted

    def _accept_break(self) -> None:
        self._accepted = True
        self.accept()

    def _skip_break(self) -> None:
        self._accepted = False
        self.reject()


class BreakLockDialog(QDialog):
    break_completed = pyqtSignal()
    break_skipped = pyqtSignal()

    def __init__(self, duration_seconds: int, force_break: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.duration_seconds = duration_seconds
        self.force_break = force_break
        self.remaining = duration_seconds
        self._completed = False

        self.setWindowTitle("Break Time")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        self.info_label = QLabel("Look 20 feet away for 20 seconds.")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer_label = QLabel(self._timer_text())
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer_label.setStyleSheet("font-size: 52px; font-weight: 800;")

        self.skip_button = QPushButton("Skip Break")
        self.skip_button.clicked.connect(self._skip)
        if self.force_break:
            self.skip_button.setEnabled(False)
            self.skip_button.setText("Break required")

        layout = QVBoxLayout()
        layout.addWidget(self.info_label)
        layout.addWidget(self.timer_label)
        layout.addWidget(self.skip_button)
        self.setLayout(layout)

        self.setStyleSheet(
            """
            QDialog {
                background: #07141C;
                color: #EFF6FF;
            }
            QLabel {
                font-size: 24px;
                font-weight: 600;
            }
            QPushButton {
                background: #E63946;
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
                font-size: 16px;
                font-weight: 700;
                padding: 10px 14px;
            }
            QPushButton:disabled {
                background: #6B7280;
                color: #E5E7EB;
            }
            """
        )

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def start(self) -> None:
        self.remaining = self.duration_seconds
        self._completed = False
        self.timer_label.setText(self._timer_text())
        self.timer.start(1000)
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def _tick(self) -> None:
        self.remaining -= 1
        self.timer_label.setText(self._timer_text())
        if self.remaining <= 0:
            self.timer.stop()
            self._completed = True
            self.break_completed.emit()
            self.accept()

    def _skip(self) -> None:
        if self.force_break:
            return
        self.timer.stop()
        self.break_skipped.emit()
        self.reject()

    def _timer_text(self) -> str:
        return f"{self.remaining}s"

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if self.force_break and not self._completed:
            event.ignore()
            return
        super().closeEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if self.force_break and not self._completed:
            event.ignore()
            return
        super().keyPressEvent(event)
