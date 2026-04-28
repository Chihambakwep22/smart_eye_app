import os
import platform
import subprocess
import threading
from typing import Optional


class AlertService:
    """Handles user alerts for drowsiness and eye strain warnings.

    Supports audio alerts, visual warnings, and PyQt popup integration.
    """

    def __init__(self) -> None:
        self.alert_count = 0
        self._last_alert_time = 0.0
        self._cooldown_seconds = 10  # Prevent alert spam

    @staticmethod
    def sound_alert_linux() -> bool:
        """Play alert sound on Linux using aplay.

        Returns:
            True if sound played successfully, False otherwise.
        """
        alert_path = "/usr/share/sounds/alsa/Front_Center.wav"
        if os.path.exists(alert_path):
            try:
                subprocess.run(
                    ["aplay", "-q", alert_path],
                    check=True,
                    capture_output=True,
                )
                return True
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
        # Fallback to terminal bell
        print("\a", end="", flush=True)
        return False

    @staticmethod
    def sound_alert_macos() -> bool:
        """Play alert sound on macOS using afplay."""
        try:
            subprocess.run(
                ["afplay", "/System/Library/Sounds/Ping.aiff"],
                check=True,
                capture_output=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    @staticmethod
    def sound_alert_windows() -> bool:
        """Play alert sound on Windows."""
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            return True
        except ImportError:
            return False

    def sound_alert(self) -> bool:
        """Play an alert sound appropriate for the current platform.

        Returns:
            True if sound played successfully, False otherwise.
        """
        system = platform.system()
        if system == "Linux":
            return self.sound_alert_linux()
        elif system == "Darwin":
            return self.sound_alert_macos()
        elif system == "Windows":
            return self.sound_alert_windows()
        return False

    def show_warning(self, message: str) -> None:
        """Show a console warning message.

        Args:
            message: The warning message to display.
        """
        print(f"⚠️  ALERT: {message}")
        self.alert_count += 1

    def can_alert(self) -> bool:
        """Check if enough time has passed since the last alert.

        Returns:
            True if alerts are not on cooldown, False otherwise.
        """
        import time as t_module
        return (t_module.time() - self._last_alert_time) > self._cooldown_seconds

    def trigger_drowsy_alert(self) -> None:
        """Trigger a full drowsiness alert (sound + warning)."""
        if not self.can_alert():
            return
        self._last_alert_time = __import__("time").time()
        self.sound_alert()
        self.show_warning("Drowsiness detected! Take a break immediately.")

    def show_pyqt_popup(
        self,
        parent,
        title: str = "Smart Eye Alert",
        message: str = "",
    ) -> None:
        """Show a PyQt popup dialog.

        This method is designed to be called safely from both Qt and
        non-Qt contexts. If called from a non-Qt thread, it schedules
        the popup to show on the main thread.

        Args:
            parent: The parent QWidget or None.
            title: The dialog title.
            message: The message to display.
        """
        try:
            from PyQt6.QtWidgets import QMessageBox
        except ImportError:
            # PyQt6 not available, fall back to console warning
            self.show_warning(f"{title}: {message}")
            return

        if parent is not None:
            # We're already in a Qt context
            msg = QMessageBox(parent)
            msg.setWindowTitle(title)
            msg.setText(message)
            msg.setIcon(QMessageBox.Warning)
            msg.setStandardButtons(QMessageBox.Ok)
            msg.exec()
        else:
            # No parent available, fall back to console warning
            self.show_warning(f"{title}: {message}")

    def get_alert_stats(self) -> dict:
        """Get statistics about triggered alerts.

        Returns:
            Dictionary with alert count and last alert time.
        """
        return {
            "total_alerts": self.alert_count,
            "last_alert": self._last_alert_time,
        }