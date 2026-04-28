from datetime import timedelta
import os
import time

from PyQt6.QtCore import QTimer, Qt, pyqtProperty, pyqtSignal, QPropertyAnimation, QSequentialAnimationGroup, QEasingCurve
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
from smart_eye.ui.lock_screen import BreakLockDialog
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

        # Eye monitoring services
        self.eye_monitor = None
        self.alert_service = None
        self.gemini_service = None
        self._init_eye_services()

        self.eye_timer = QTimer(self)
        self.eye_timer.setInterval(200)
        self.eye_timer.timeout.connect(self._process_eye_tracking)
        self._break_flow_active = False

        self._build_ui()
        self._apply_styles()
        self._wire_events()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._refresh_dashboard)
        self.refresh_timer.start(1000)

    def _init_eye_services(self) -> None:
        """Initialize eye monitoring, alert, and AI services."""
        try:
            from smart_eye.services.eye_monitor_service import EyeMonitorService
            self.eye_monitor = EyeMonitorService()
        except (ImportError, Exception) as e:
            print(f"Eye monitor service unavailable: {e}")
            self.eye_monitor = None

        try:
            from smart_eye.services.alert_service import AlertService
            self.alert_service = AlertService()
        except ImportError as e:
            print(f"Alert service unavailable: {e}")

        try:
            from smart_eye.services.gemini_service import GeminiService
            gemini_key = os.getenv("GOOGLE_API_KEY")
            self.gemini_service = GeminiService(gemini_key)
        except ImportError as e:
            print(f"Gemini service unavailable: {e}")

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

        # Eye monitoring status labels
        self.eye_status_label = QLabel("Eye Status: Not monitoring")
        self.eye_status_label.setObjectName("eyeStatusLabel")
        self.blink_count_label = QLabel("Blink Count: 0")
        self.blink_count_label.setObjectName("blinkCountLabel")
        self.drowsy_status_label = QLabel("Drowsy: No")
        self.drowsy_status_label.setObjectName("drowsyStatusLabel")
        self.ear_value_label = QLabel("EAR: N/A")
        self.ear_value_label.setObjectName("earValueLabel")

        self.tips_label = QLabel(
            "Ways to reduce screen time:\n"
            "- Follow 20-20-20 every reminder\n"
            "- Use focused 25-minute work blocks\n"
            "- Keep non-essential tabs closed\n"
            "- Add 5-minute walk breaks every hour"
        )

        self.start_button = QPushButton("Start Monitoring")
        self.start_button.setEnabled(False)
        self.start_button.setObjectName("startButton")
        self.stop_button = QPushButton("Stop Monitoring")
        self.stop_button.setEnabled(False)
        self.stop_button.setObjectName("stopButton")
        self.consent_checkbox = QCheckBox("I allow Smart Eye monitoring on this device")
        self.lock_after_reminder_checkbox = QCheckBox("Lock screen on reminder")
        self.hard_control_checkbox = QCheckBox("Hard control mode: enforce full break without skipping")
        self.hard_control_checkbox.setChecked(True)
        self.strict_webcam_checkbox = QCheckBox("Strict mode: require webcam tracking")
        self.strict_webcam_checkbox.setChecked(True)
        self.use_webcam_checkbox = QCheckBox("Track active usage with webcam")

        if not self.webcam_monitor.available:
            self.use_webcam_checkbox.setChecked(False)
            self.use_webcam_checkbox.setEnabled(False)
            self.use_webcam_checkbox.setText("Track active usage with webcam (OpenCV/camera unavailable)")

        self.track_eyes_checkbox = QCheckBox("Track eyes with MediaPipe (EAR & blink detection)")
        if self.eye_monitor is None:
            self.track_eyes_checkbox.setChecked(False)
            self.track_eyes_checkbox.setEnabled(False)
            self.track_eyes_checkbox.setText("Track eyes (MediaPipe unavailable)")
        else:
            self.track_eyes_checkbox.setChecked(True)

        self.ai_advice_checkbox = QCheckBox("Enable Gemini AI advice (needs API key)")
        if self.gemini_service is None or not self.gemini_service.available:
            self.ai_advice_checkbox.setChecked(False)
            self.ai_advice_checkbox.setEnabled(False)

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
        metrics_layout.addWidget(self.eye_status_label, 3, 0)
        metrics_layout.addWidget(self.blink_count_label, 3, 1)
        metrics_layout.addWidget(self.drowsy_status_label, 4, 0)
        metrics_layout.addWidget(self.ear_value_label, 4, 1)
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
        self.track_eyes_checkbox.stateChanged.connect(self._on_eye_tracking_changed)
        self._on_hard_control_changed()
        self._on_strict_webcam_changed()

    def _emit_reminder(self) -> None:
        self.reminder_due.emit()

    def start_monitoring(self) -> None:
        if not self.consent_checkbox.isChecked():
            QMessageBox.warning(self, "Permission Required", "Please allow monitoring before starting the app.")
            return

        camera_available = self.webcam_monitor.available or self.eye_monitor is not None
        if self.strict_webcam_checkbox.isChecked() and not camera_available:
            QMessageBox.warning(
                self,
                "Webcam Required",
                "Strict webcam mode is enabled, but webcam tracking is unavailable on this device.",
            )
            return

        self.tracker.start()
        if self.use_webcam_checkbox.isChecked() and not self.track_eyes_checkbox.isChecked():
            self.webcam_monitor.start()
        self.reminder_engine.start()

        # Start eye monitoring if available and enabled.
        if self.eye_monitor is not None and self.track_eyes_checkbox.isChecked():
            self.eye_monitor.start()
            self.eye_monitor.reset_blink_count()
            self.eye_timer.start()
            self.status_label.setText("Status: Monitoring (eye tracking active)")
        else:
            self.eye_timer.stop()
            self.status_label.setText("Status: Monitoring")
        
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

    def stop_monitoring(self) -> None:
        self.eye_timer.stop()
        self.reminder_engine.stop()
        self.webcam_monitor.stop()
        self.tracker.stop()
        
        # Stop eye monitoring
        if self.eye_monitor is not None:
            self.eye_monitor.stop()
        
        self.status_label.setText("Status: Stopped")
        self.stop_button.setEnabled(False)
        self._refresh_start_availability()
        self.reports_widget.refresh()

    def _on_reminder_due(self) -> None:
        self._start_forced_break_flow("Time for your 20-20-20 break.", drowsy=False)

    def _process_eye_tracking(self) -> None:
        if (
            self._break_flow_active
            or self.eye_monitor is None
            or not self.track_eyes_checkbox.isChecked()
            or self.start_button.isEnabled()
        ):
            return

        eye_data = self.eye_monitor.process_frame()
        if not eye_data:
            self.eye_status_label.setText("Eye Status: Detecting...")
            return

        is_drowsy = bool(eye_data["drowsy"])
        self.eye_status_label.setText(f"Eye Status: {'OPEN' if eye_data['ear'] > self.eye_monitor.ear_threshold else 'CLOSED'}")
        self.blink_count_label.setText(f"Blink Count: {eye_data['blink_count']}")
        self.drowsy_status_label.setText(f"Drowsy: {'Yes ⚠️' if is_drowsy else 'No'}")
        self.ear_value_label.setText(f"EAR: {eye_data['ear']:.3f}")

        if is_drowsy:
            self._pulse_drowsy_label()

        if eye_data["blink_count"] > 0 and eye_data["blink_count"] % 30 == 0:
            self.database.log_eye_metrics(
                blink_count=eye_data["blink_count"],
                ear=eye_data["ear"],
                drowsy=eye_data["drowsy"],
            )

        if is_drowsy:
            self._start_forced_break_flow("Drowsiness detected! Please take a break immediately.", drowsy=True)

    def _start_forced_break_flow(self, message: str, drowsy: bool = False) -> None:
        if self._break_flow_active:
            return

        self._break_flow_active = True
        self.eye_timer.stop()
        self.reminder_engine.stop()
        self.tracker.pause()
        self.webcam_monitor.pause()

        try:
            self.notifier.send("Smart Eye Reminder", message)

            if drowsy and self.alert_service is not None:
                self.alert_service.trigger_drowsy_alert()

            should_lock = self.lock_after_reminder_checkbox.isChecked() or self.hard_control_checkbox.isChecked() or drowsy
            if should_lock:
                lock_ok = self.locker.lock_screen()
                if lock_ok:
                    if drowsy:
                        self.lock_status_label.setText("Lock Status: Drowsiness lock enforced")
                    elif self.hard_control_checkbox.isChecked():
                        self.lock_status_label.setText("Lock Status: Hard control lock enforced")
                    else:
                        self.lock_status_label.setText("Lock Status: Screen lock command succeeded")
                else:
                    self.lock_status_label.setText("Lock Status: Screen lock command failed on this setup")

            dialog = BreakLockDialog(
                BREAK_DURATION_SECONDS,
                force_break=True,
                parent=self,
            )
            dialog.break_completed.connect(lambda: self.tracker.mark_break(True))
            dialog.start()
            dialog.exec()
        finally:
            self.tracker.resume()
            self.webcam_monitor.resume()
            if self.start_button.isEnabled() is False:
                self.reminder_engine.start()
            if self.eye_monitor is not None and self.track_eyes_checkbox.isChecked() and self.start_button.isEnabled() is False:
                self.eye_timer.start()
            self._break_flow_active = False
            self.reports_widget.refresh()

    def _refresh_dashboard(self) -> None:
        elapsed = self.tracker.get_elapsed_seconds()
        webcam_elapsed = self._get_camera_active_seconds()

        self.screen_time_label.setText(f"Screen Time Today: {self._format_seconds(elapsed)}")
        self.webcam_time_label.setText(f"Webcam Active Time Today: {self._format_seconds(webcam_elapsed)}")

        eye_tracking_active = (
            self.eye_monitor is not None
            and self.track_eyes_checkbox.isChecked()
            and self.start_button.isEnabled() is False
        )
        if not eye_tracking_active:
            self.eye_status_label.setText("Eye Status: Not tracking")
            self.blink_count_label.setText("Blink Count: N/A")
            self.drowsy_status_label.setText("Drowsy: N/A")
            self.ear_value_label.setText("EAR: N/A")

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
        new_suggestion = self._build_offline_suggestion(screen_totals['daily'], webcam_totals['daily'])
        if new_suggestion != self.suggestion_label.text().replace("Suggestion: ", ""):
            self.suggestion_label.setText(f"Suggestion: {new_suggestion}")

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
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #0A0F14,
                    stop: 0.15 #0D1318,
                    stop: 0.5 #0F1820,
                    stop: 0.85 #0C151E,
                    stop: 1 #0A0F14
                );
                color: #E8EEF4;
                font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
            }
            
            QTabWidget::pane {
                border: 1px solid rgba(57, 160, 237, 0.15);
                border-radius: 16px;
                background: rgba(10, 20, 30, 0.85);
                padding: 2px;
            }
            
            QTabBar::tab {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #141F2E,
                    stop: 1 #0D1620
                );
                color: #8B9BB4;
                padding: 12px 24px;
                margin-right: 4px;
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
                border: 1px solid rgba(57, 160, 237, 0.08);
                border-bottom: none;
                font-size: 13px;
                font-weight: 600;
                min-width: 100px;
            }
            
            QTabBar::tab:hover {
                color: #C5D4E8;
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #1A2838,
                    stop: 1 #121F2E
                );
            }
            
            QTabBar::tab:selected {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #2D5AA0,
                    stop: 0.5 #1E4080,
                    stop: 1 #2D5AA0
                );
                color: #FFFFFF;
                border: 1px solid rgba(93, 175, 255, 0.3);
                font-weight: 700;
            }
            
            QLabel#StatusLabel {
                font-size: 22px;
                font-weight: 700;
                color: #7EE3B7;
                padding: 8px 0;
            }
            
            QFrame#MetricFrame {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 rgba(20, 40, 60, 0.8),
                    stop: 1 rgba(10, 20, 40, 0.9)
                );
                border: 1px solid rgba(93, 175, 255, 0.2);
                border-radius: 16px;
                padding: 16px;
            }
            
            QLabel {
                font-size: 14px;
                color: #A0B8CC;
            }
            
            QLabel#SuggestionLabel {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #1A3A2A,
                    stop: 1 #0D2A20
                );
                border: 1px solid rgba(56, 189, 112, 0.3);
                border-radius: 12px;
                padding: 12px 16px;
                font-weight: 600;
                color: #6EE7B7;
                font-size: 14px;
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
                padding: 10px 20px;
                min-width: 140px;
            }
            
            QPushButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #3D6AAA,
                    stop: 0.5 #2E5090,
                    stop: 1 #254080
                );
                border: 1px solid rgba(120, 190, 255, 0.5);
            }
            
            QPushButton:pressed {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #1E3A70,
                    stop: 0.5 #153060,
                    stop: 1 #102850
                );
            }
            
            QPushButton:disabled {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #1A1F28,
                    stop: 1 #151A22
                );
                color: #3A4A58;
                border: 1px solid rgba(100, 120, 140, 0.15);
            }
            
            QPushButton#startButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #2A7A4A,
                    stop: 0.5 #1E6A38,
                    stop: 1 #155028
                );
                border: 1px solid rgba(67, 190, 126, 0.3);
            }
            
            QPushButton#startButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #3A8A5A,
                    stop: 0.5 #2E7A48,
                    stop: 1 #206038
                );
            }
            
            QPushButton#stopButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #7A3A3A,
                    stop: 0.5 #6A2A2A,
                    stop: 1 #5A2020
                );
                border: 1px solid rgba(222, 100, 100, 0.3);
            }
            
            QPushButton#stopButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #8A4A4A,
                    stop: 0.5 #7A3A3A,
                    stop: 1 #6A2A2A
                );
            }
            
            QCheckBox {
                spacing: 10px;
                font-size: 13px;
                color: #A0B8CC;
            }
            
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border: 2px solid rgba(93, 175, 255, 0.4);
                border-radius: 5px;
                background: rgba(20, 30, 40, 0.8);
            }
            
            QCheckBox::indicator:hover {
                border-color: rgba(93, 175, 255, 0.7);
            }
            
            QCheckBox::indicator:checked {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #2D8AFF,
                    stop: 1 #1E68E0
                );
                border-color: #3DAAFF;
                image: url(:/check.png);
            }
            
            QCheckBox::indicator:checked:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #3D9AFF,
                    stop: 1 #2E78F0
                );
            }
            
            QCheckBox::indicator:disabled {
                background: rgba(40, 50, 60, 0.5);
                border-color: rgba(80, 100, 120, 0.2);
            }
            
            QLabel#eyeStatusLabel {
                font-size: 15px;
                font-weight: 600;
                color: #5CB8FF;
                padding: 4px 0;
            }
            
            QLabel#blinkCountLabel {
                font-size: 15px;
                color: #7EE3B7;
            }
            
            QLabel#drowsyStatusLabel {
                font-size: 15px;
                font-weight: 600;
                color: #FFB86B;
            }
            
            QLabel#earValueLabel {
                font-size: 15px;
                color: #C792EA;
            }
            
            QScrollBar:vertical {
                border: none;
                background: rgba(10, 20, 30, 0.5);
                width: 10px;
                margin: 0;
            }
            
            QScrollBar::handle:vertical {
                background: rgba(93, 175, 255, 0.3);
                border-radius: 5px;
                min-height: 40px;
            }
            
            QScrollBar::handle:vertical:hover {
                background: rgba(93, 175, 255, 0.5);
            }
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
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

    def _on_eye_tracking_changed(self) -> None:
        """Handle eye tracking checkbox state change."""
        if self.track_eyes_checkbox.isChecked():
            if self.eye_monitor is None:
                self.track_eyes_checkbox.setChecked(False)
                self.track_eyes_checkbox.setText("Track eyes (MediaPipe unavailable)")
        self._refresh_start_availability()

    def _get_camera_active_seconds(self) -> float:
        if self.eye_monitor is not None and self.track_eyes_checkbox.isChecked() and self.start_button.isEnabled() is False:
            return self.eye_monitor.get_active_seconds()
        return float(self.webcam_monitor.get_detected_seconds())

    def _pulse_drowsy_label(self) -> None:
        """Apply a pulsing animation to the drowsy status label."""
        # Simple color flash effect using style sheet toggle
        current = self.drowsy_status_label.styleSheet()
        if "color: #FF4444" in current:
            self.drowsy_status_label.setStyleSheet("color: #FFB86B; font-weight: 600;")
        else:
            self.drowsy_status_label.setStyleSheet("color: #FF4444; font-weight: 700;")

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
        webcam_ok = self.webcam_monitor.available or self.eye_monitor is not None

        can_start = has_consent and ((not strict_requires_webcam) or webcam_ok)
        self.start_button.setEnabled(can_start)

        if not has_consent:
            self.status_label.setText("Status: Waiting for user consent")
        elif strict_requires_webcam and not webcam_ok:
            self.status_label.setText("Status: Connect/enable webcam or disable strict mode")
        else:
            self.status_label.setText("Status: Ready")
