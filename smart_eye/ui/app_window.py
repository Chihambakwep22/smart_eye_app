from datetime import timedelta

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from smart_eye.config import APP_NAME, BREAK_DURATION_SECONDS, BREAK_INTERVAL_MINUTES
from smart_eye.database import Database
from smart_eye.services.locker import ScreenLocker
from smart_eye.services.notifier import Notifier
from smart_eye.services.reminder import ReminderEngine
from smart_eye.services.tracker import ScreenTimeTracker
from smart_eye.ui.lock_screen import BreakLockDialog
from smart_eye.ui.reports import ReportsWidget


class SmartEyeMainWindow(QMainWindow):
    reminder_due = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(980, 680)

        self.database = Database()
        self.tracker = ScreenTimeTracker(self.database)
        self.notifier = Notifier(self)
        self.locker = ScreenLocker()
        self.reminder_engine = ReminderEngine(
            interval_seconds=BREAK_INTERVAL_MINUTES * 60,
            on_reminder=self._emit_reminder,
        )

        self._build_ui()
        self._wire_events()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._refresh_dashboard)
        self.refresh_timer.start(1000)

    def _build_ui(self) -> None:
        self.tabs = QTabWidget()

        self.dashboard_widget = QWidget()
        dash_layout = QVBoxLayout()

        self.status_label = QLabel("Status: Idle")
        self.screen_time_label = QLabel("Screen Time Today: 00:00:00")
        self.system_snapshot_label = QLabel("CPU: 0% | RAM: 0%")

        self.start_button = QPushButton("Start Monitoring")
        self.stop_button = QPushButton("Stop Monitoring")
        self.stop_button.setEnabled(False)
        self.lock_after_reminder_checkbox = QCheckBox("Lock screen on reminder")

        button_row = QHBoxLayout()
        button_row.addWidget(self.start_button)
        button_row.addWidget(self.stop_button)

        dash_layout.addWidget(self.status_label)
        dash_layout.addWidget(self.screen_time_label)
        dash_layout.addWidget(self.system_snapshot_label)
        dash_layout.addLayout(button_row)
        dash_layout.addWidget(self.lock_after_reminder_checkbox)
        dash_layout.addStretch()
        self.dashboard_widget.setLayout(dash_layout)

        self.reports_widget = ReportsWidget(self.database)

        self.tabs.addTab(self.dashboard_widget, "Dashboard")
        self.tabs.addTab(self.reports_widget, "Reports")

        self.setCentralWidget(self.tabs)

    def _wire_events(self) -> None:
        self.start_button.clicked.connect(self.start_monitoring)
        self.stop_button.clicked.connect(self.stop_monitoring)
        self.reminder_due.connect(self._on_reminder_due)

    def _emit_reminder(self) -> None:
        self.reminder_due.emit()

    def start_monitoring(self) -> None:
        self.tracker.start()
        self.reminder_engine.start()
        self.status_label.setText("Status: Monitoring")
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

    def stop_monitoring(self) -> None:
        self.reminder_engine.stop()
        self.tracker.stop()
        self.status_label.setText("Status: Stopped")
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.reports_widget.refresh()

    def _on_reminder_due(self) -> None:
        self.notifier.send("Smart Eye Reminder", "Time for your 20-20-20 break.")

        if self.lock_after_reminder_checkbox.isChecked():
            self.locker.lock_screen()

        choice = QMessageBox.question(
            self,
            "Break Reminder",
            "Take a 20-second eye break now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if choice == QMessageBox.StandardButton.Yes:
            dialog = BreakLockDialog(BREAK_DURATION_SECONDS, self)
            dialog.break_completed.connect(lambda: self.tracker.mark_break(True))
            dialog.break_skipped.connect(lambda: self.tracker.mark_break(False))
            dialog.start()
            dialog.exec()
        else:
            self.tracker.mark_break(False)

        self.reports_widget.refresh()

    def _refresh_dashboard(self) -> None:
        elapsed = self.tracker.get_elapsed_seconds()
        self.screen_time_label.setText(f"Screen Time Today: {self._format_seconds(elapsed)}")

        snapshot = self.tracker.get_system_snapshot()
        self.system_snapshot_label.setText(
            f"CPU: {snapshot['cpu_percent']:.0f}% | RAM: {snapshot['memory_percent']:.0f}%"
        )

    @staticmethod
    def _format_seconds(seconds: int) -> str:
        return str(timedelta(seconds=seconds))

    def closeEvent(self, event) -> None:  # noqa: N802
        self.stop_monitoring()
        event.accept()
