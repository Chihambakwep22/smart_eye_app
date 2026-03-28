from datetime import timedelta

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from smart_eye.config import APP_ICON_PATH, APP_NAME, BREAK_DURATION_SECONDS, BREAK_INTERVAL_MINUTES
from smart_eye.database import Database
from smart_eye.services.locker import ScreenLocker
from smart_eye.services.notifier import Notifier
from smart_eye.services.reminder import ReminderEngine
from smart_eye.services.tracker import ScreenTimeTracker
from smart_eye.services.webcam_monitor import WebcamMonitor
from smart_eye.ui.lock_screen import BreakLockDialog, BreakPromptDialog
from smart_eye.ui.reports import ReportsWidget


class SmartEyeMainWindow(QMainWindow):
    reminder_due = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        if APP_ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(APP_ICON_PATH)))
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
        self._apply_styles()
        self._wire_events()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._refresh_dashboard)
        self.refresh_timer.start(1000)

    def _build_ui(self) -> None:
        self.tabs = QTabWidget()

        self.dashboard_widget = QWidget()
        dash_layout = QVBoxLayout()

        self.status_label = QLabel("Status: Idle")
        self.status_label.setObjectName("StatusLabel")
        self.screen_time_label = QLabel("Screen Time Today: 00:00:00")
        self.webcam_time_label = QLabel("Webcam Active Time Today: 00:00:00")
        self.period_totals_label = QLabel("Daily: 00:00:00 | Weekly: 00:00:00 | Monthly: 00:00:00")
        self.webcam_period_totals_label = QLabel("Webcam Daily: 00:00:00 | Weekly: 00:00:00 | Monthly: 00:00:00")
        self.system_snapshot_label = QLabel("CPU: 0% | RAM: 0%")
        self.lock_status_label = QLabel("Lock Status: Not triggered")
        self.suggestion_label = QLabel("Suggestion: Start monitoring to get personalized offline guidance.")
        self.suggestion_label.setWordWrap(True)
        self.suggestion_label.setObjectName("SuggestionLabel")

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
        self.hard_control_checkbox = QCheckBox("Hard control mode: enforce full break without skipping")
        self.hard_control_checkbox.setChecked(True)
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

        metrics_frame = QFrame()
        metrics_frame.setObjectName("MetricFrame")
        metrics_layout = QGridLayout()
        metrics_layout.addWidget(self.screen_time_label, 0, 0)
        metrics_layout.addWidget(self.webcam_time_label, 0, 1)
        metrics_layout.addWidget(self.period_totals_label, 1, 0)
        metrics_layout.addWidget(self.webcam_period_totals_label, 1, 1)
        metrics_layout.addWidget(self.system_snapshot_label, 2, 0)
        metrics_layout.addWidget(self.lock_status_label, 2, 1)
        metrics_frame.setLayout(metrics_layout)

        dash_layout.addWidget(self.status_label)
        dash_layout.addWidget(metrics_frame)
        dash_layout.addLayout(button_row)
        dash_layout.addWidget(self.consent_checkbox)
        dash_layout.addWidget(self.lock_after_reminder_checkbox)
        dash_layout.addWidget(self.hard_control_checkbox)
        dash_layout.addWidget(self.strict_webcam_checkbox)
        dash_layout.addWidget(self.use_webcam_checkbox)
        dash_layout.addWidget(self.suggestion_label)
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
        self.hard_control_checkbox.stateChanged.connect(self._on_hard_control_changed)
        self.strict_webcam_checkbox.stateChanged.connect(self._on_strict_webcam_changed)
        self.use_webcam_checkbox.stateChanged.connect(self._refresh_start_availability)
        self._on_hard_control_changed()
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
        should_lock = self.lock_after_reminder_checkbox.isChecked() or self.hard_control_checkbox.isChecked()
        if should_lock:
            lock_ok = self.locker.lock_screen()
            if lock_ok:
                if self.hard_control_checkbox.isChecked():
                    self.lock_status_label.setText("Lock Status: Hard control lock enforced")
                else:
                    self.lock_status_label.setText("Lock Status: Screen lock command succeeded")
            else:
                self.lock_status_label.setText("Lock Status: Screen lock command failed on this setup")

        prompt = BreakPromptDialog(self)
        choice_yes = prompt.ask_break()

        if choice_yes:
            dialog = BreakLockDialog(
                BREAK_DURATION_SECONDS,
                force_break=self.hard_control_checkbox.isChecked(),
                parent=self,
            )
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
        self.suggestion_label.setText(
            f"Suggestion: {self._build_offline_suggestion(screen_totals['daily'], webcam_totals['daily'])}"
        )

    @staticmethod
    def _format_seconds(seconds: int) -> str:
        return str(timedelta(seconds=seconds))

    def closeEvent(self, event) -> None:  # noqa: N802
        self.stop_monitoring()
        event.accept()

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0B1F2A,
                    stop:0.5 #123347,
                    stop:1 #1C4E66
                );
                color: #F7FAFC;
                font-family: "Poppins", "Segoe UI", sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 10px;
                background: rgba(8, 18, 28, 0.75);
            }
            QTabBar::tab {
                background: rgba(255, 255, 255, 0.08);
                color: #E2E8F0;
                padding: 8px 14px;
                margin-right: 4px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            QTabBar::tab:selected {
                background: #39A0ED;
                color: #06111A;
                font-weight: 700;
            }
            QLabel#StatusLabel {
                font-size: 20px;
                font-weight: 700;
                color: #C6F6D5;
                padding: 6px 0;
            }
            QFrame#MetricFrame {
                background: rgba(5, 17, 26, 0.65);
                border: 1px solid rgba(147, 197, 253, 0.35);
                border-radius: 12px;
                padding: 10px;
            }
            QLabel {
                font-size: 14px;
            }
            QLabel#SuggestionLabel {
                background: rgba(34, 197, 94, 0.12);
                border: 1px solid rgba(34, 197, 94, 0.45);
                border-radius: 10px;
                padding: 10px;
                font-weight: 600;
            }
            QPushButton {
                background: #39A0ED;
                color: #051923;
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: 700;
                padding: 9px 16px;
                min-width: 140px;
            }
            QPushButton:hover {
                background: #60B8F5;
            }
            QPushButton:disabled {
                background: #4B5563;
                color: #D1D5DB;
            }
            QCheckBox {
                spacing: 8px;
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
            """
        )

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

    def _on_hard_control_changed(self) -> None:
        if self.hard_control_checkbox.isChecked():
            self.lock_after_reminder_checkbox.setChecked(True)
            self.lock_after_reminder_checkbox.setEnabled(False)
            self.lock_after_reminder_checkbox.setText("Lock screen on reminder (enforced by hard control)")
        else:
            self.lock_after_reminder_checkbox.setEnabled(True)
            self.lock_after_reminder_checkbox.setText("Lock screen on reminder")

    @staticmethod
    def _build_offline_suggestion(screen_daily_seconds: int, webcam_daily_seconds: int) -> str:
        screen_hours = screen_daily_seconds / 3600
        webcam_ratio = 0.0
        if screen_daily_seconds > 0:
            webcam_ratio = webcam_daily_seconds / screen_daily_seconds

        if screen_hours < 2:
            return "Great balance today. Keep the 20-20-20 rhythm and maintain posture checks every 30 minutes."
        if screen_hours < 4:
            return "Good effort. Add one 5-minute walk break after every two reminders to prevent eye strain buildup."
        if screen_hours < 6:
            return "Moderate-heavy usage. Reduce continuous sessions by scheduling a 10-minute offline reset every hour."
        if webcam_ratio < 0.4:
            return "High screen time with low active presence. Consider pausing monitoring when away and reduce passive screen exposure."
        return "Very high usage today. Enforce hard control mode, dim screen brightness, and target a 20% reduction tomorrow."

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
