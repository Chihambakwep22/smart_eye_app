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
from smart_eye.services.webcam_monitor import WebcamMonitor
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
        self.webcam_monitor = WebcamMonitor(self.database)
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
        self.webcam_time_label = QLabel("Webcam Active Time Today: 00:00:00")
        self.period_totals_label = QLabel("Daily: 00:00:00 | Weekly: 00:00:00 | Monthly: 00:00:00")
        self.webcam_period_totals_label = QLabel("Webcam Daily: 00:00:00 | Weekly: 00:00:00 | Monthly: 00:00:00")
        self.system_snapshot_label = QLabel("CPU: 0% | RAM: 0%")
        self.lock_status_label = QLabel("Lock Status: Not triggered")

        self.tips_label = QLabel(
            "Ways to reduce screen time:\n"
            "- Follow 20-20-20 every reminder\n"
            "- Use focused 25-minute work blocks\n"
            "- Keep non-essential tabs closed\n"
            "- Add 5-minute walk breaks every hour"
        )

        self.start_button = QPushButton("Start Monitoring")
        self.start_button.setEnabled(False)
        self.stop_button = QPushButton("Stop Monitoring")
        self.stop_button.setEnabled(False)
        self.consent_checkbox = QCheckBox("I allow Smart Eye monitoring on this device")
        self.lock_after_reminder_checkbox = QCheckBox("Lock screen on reminder")
        self.strict_webcam_checkbox = QCheckBox("Strict mode: require webcam tracking")
        self.strict_webcam_checkbox.setChecked(True)
        self.use_webcam_checkbox = QCheckBox("Track active usage with webcam")
        self.use_webcam_checkbox.setChecked(True)
        if not self.webcam_monitor.available:
            self.use_webcam_checkbox.setChecked(False)
            self.use_webcam_checkbox.setEnabled(False)
            self.use_webcam_checkbox.setText("Track active usage with webcam (OpenCV/camera unavailable)")

        button_row = QHBoxLayout()
        button_row.addWidget(self.start_button)
        button_row.addWidget(self.stop_button)

        dash_layout.addWidget(self.status_label)
        dash_layout.addWidget(self.screen_time_label)
        dash_layout.addWidget(self.webcam_time_label)
        dash_layout.addWidget(self.period_totals_label)
        dash_layout.addWidget(self.webcam_period_totals_label)
        dash_layout.addWidget(self.system_snapshot_label)
        dash_layout.addWidget(self.lock_status_label)
        dash_layout.addLayout(button_row)
        dash_layout.addWidget(self.consent_checkbox)
        dash_layout.addWidget(self.lock_after_reminder_checkbox)
        dash_layout.addWidget(self.strict_webcam_checkbox)
        dash_layout.addWidget(self.use_webcam_checkbox)
        dash_layout.addWidget(self.tips_label)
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
        self.consent_checkbox.stateChanged.connect(self._refresh_start_availability)
        self.strict_webcam_checkbox.stateChanged.connect(self._on_strict_webcam_changed)
        self.use_webcam_checkbox.stateChanged.connect(self._refresh_start_availability)
        self._on_strict_webcam_changed()

    def _emit_reminder(self) -> None:
        self.reminder_due.emit()

    def start_monitoring(self) -> None:
        if not self.consent_checkbox.isChecked():
            QMessageBox.warning(self, "Permission Required", "Please allow monitoring before starting the app.")
            return

        if self.strict_webcam_checkbox.isChecked() and not self.webcam_monitor.available:
            QMessageBox.warning(
                self,
                "Webcam Required",
                "Strict webcam mode is enabled, but webcam tracking is unavailable on this device.",
            )
            return

        self.tracker.start()
        if self.use_webcam_checkbox.isChecked():
            self.webcam_monitor.start()
        self.reminder_engine.start()
        self.status_label.setText("Status: Monitoring")
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

    def stop_monitoring(self) -> None:
        self.reminder_engine.stop()
        self.webcam_monitor.stop()
        self.tracker.stop()
        self.status_label.setText("Status: Stopped")
        self.stop_button.setEnabled(False)
        self._refresh_start_availability()
        self.reports_widget.refresh()

    def _on_reminder_due(self) -> None:
        # Pause app tracking while break/lock flow is active.
        self.reminder_engine.stop()
        self.tracker.pause()
        self.webcam_monitor.pause()

        self.notifier.send("Smart Eye Reminder", "Time for your 20-20-20 break.")

        lock_ok = True
        if self.lock_after_reminder_checkbox.isChecked():
            lock_ok = self.locker.lock_screen()
            if lock_ok:
                self.lock_status_label.setText("Lock Status: Screen lock command succeeded")
            else:
                self.lock_status_label.setText("Lock Status: Screen lock command failed on this setup")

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

        self.tracker.resume()
        self.webcam_monitor.resume()
        if self.start_button.isEnabled() is False:
            self.reminder_engine.start()

        self.reports_widget.refresh()

    def _refresh_dashboard(self) -> None:
        elapsed = self.tracker.get_elapsed_seconds()
        webcam_elapsed = self.webcam_monitor.get_detected_seconds()

        self.screen_time_label.setText(f"Screen Time Today: {self._format_seconds(elapsed)}")
        self.webcam_time_label.setText(f"Webcam Active Time Today: {self._format_seconds(webcam_elapsed)}")

        screen_totals = self.database.get_screen_period_totals()
        webcam_totals = self.database.get_webcam_period_totals()
        screen_totals["daily"] += elapsed
        screen_totals["weekly"] += elapsed
        screen_totals["monthly"] += elapsed
        webcam_totals["daily"] += webcam_elapsed
        webcam_totals["weekly"] += webcam_elapsed
        webcam_totals["monthly"] += webcam_elapsed

        self.period_totals_label.setText(
            "Daily: "
            f"{self._format_seconds(screen_totals['daily'])} | Weekly: {self._format_seconds(screen_totals['weekly'])} | "
            f"Monthly: {self._format_seconds(screen_totals['monthly'])}"
        )
        self.webcam_period_totals_label.setText(
            "Webcam Daily: "
            f"{self._format_seconds(webcam_totals['daily'])} | Weekly: {self._format_seconds(webcam_totals['weekly'])} | "
            f"Monthly: {self._format_seconds(webcam_totals['monthly'])}"
        )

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

    def _on_strict_webcam_changed(self) -> None:
        if self.strict_webcam_checkbox.isChecked():
            self.use_webcam_checkbox.setChecked(True)
            self.use_webcam_checkbox.setEnabled(False)
            if not self.webcam_monitor.available:
                self.status_label.setText("Status: Webcam required by strict mode, but not available")
        else:
            if self.webcam_monitor.available:
                self.use_webcam_checkbox.setEnabled(True)

        self._refresh_start_availability()

    def _refresh_start_availability(self) -> None:
        if self.stop_button.isEnabled():
            return

        has_consent = self.consent_checkbox.isChecked()
        strict_requires_webcam = self.strict_webcam_checkbox.isChecked()
        webcam_ok = self.webcam_monitor.available

        can_start = has_consent and ((not strict_requires_webcam) or webcam_ok)
        self.start_button.setEnabled(can_start)

        if not has_consent:
            self.status_label.setText("Status: Waiting for user consent")
        elif strict_requires_webcam and not webcam_ok:
            self.status_label.setText("Status: Connect/enable webcam or disable strict mode")
        else:
            self.status_label.setText("Status: Ready")
