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
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #1A2735,
                    stop: 0.5 #101F2A,
                    stop: 1 #0D1B2A
                );
                color: #E8EEF4;
                border: 2px solid rgba(57, 160, 237, 0.4);
                border-radius: 20px;
            }
            QLabel#PromptTitle {
                font-size: 22px;
                font-weight: 700;
                color: #5CB8FF;
                padding: 12px 0;
            }
            QLabel {
                font-size: 15px;
                color: #A0B8CC;
            }
            QPushButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #2D5AA0,
                    stop: 0.5 #1E4080,
                    stop: 1 #1A3A70
                );
                color: #E8F0FA;
                border: 1px solid rgba(93, 175, 255, 0.3);
                border-radius: 10px;
                font-size: 14px;
                font-weight: 700;
                padding: 10px 24px;
                min-width: 120px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #3D6AAA,
                    stop: 0.5 #2E5090,
                    stop: 1 #254080
                );
                border: 1px solid rgba(120, 190, 255, 0.5);
                box-shadow: 0 4px 15px rgba(57, 160, 237, 0.3);
            }
            QPushButton:pressed {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #1E3A70,
                    stop: 0.5 #153060,
                    stop: 1 #102850
                );
            }
            """
        )
        
        # Fade-in animation
        self.setWindowOpacity(0)
        from PyQt6.QtCore import QPropertyAnimation, QEasingCurve
        fade = QPropertyAnimation(self, b"windowOpacity")
        fade.setDuration(300)
        fade.setStartValue(0)
        fade.setEndValue(1)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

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
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #0F1A28,
                    stop: 0.5 #0A1520,
                    stop: 1 #081018
                );
                color: #E8EEF4;
                border: 2px solid rgba(222, 100, 100, 0.4);
                border-radius: 20px;
            }
            QLabel {
                font-size: 24px;
                font-weight: 700;
                color: #FFB86B;
            }
            QPushButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #7A3A3A,
                    stop: 0.5 #6A2A2A,
                    stop: 1 #5A2020
                );
                color: #E8F0FA;
                border: 1px solid rgba(222, 100, 100, 0.3);
                border-radius: 12px;
                font-size: 16px;
                font-weight: 700;
                padding: 12px 24px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #8A4A4A,
                    stop: 0.5 #7A3A3A,
                    stop: 1 #6A2A2A
                );
                box-shadow: 0 4px 15px rgba(222, 100, 100, 0.4);
            }
            QPushButton:disabled {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #2A2020,
                    stop: 1 #1A1515
                );
                color: #4A4040;
                border: 1px solid rgba(100, 80, 80, 0.2);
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
