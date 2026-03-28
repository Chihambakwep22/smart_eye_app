import threading
import time
from datetime import date, datetime

import psutil

from smart_eye.database import Database


class ScreenTimeTracker:
    def __init__(self, database: Database) -> None:
        self.database = database
        self._lock = threading.Lock()
        self._running = False
        self._thread: threading.Thread | None = None
        self._session_start: datetime | None = None
        self._elapsed_seconds = 0
        self._breaks_taken = 0
        self._breaks_skipped = 0
        self._paused = False

    def start(self) -> None:
        with self._lock:
            if self._running:
                return
            self._running = True
            self._paused = False
            self._session_start = datetime.now()
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        session_duration = 0
        with self._lock:
            if not self._running:
                return
            self._running = False
            self._paused = False
            session_duration = self._elapsed_seconds

        if self._thread is not None:
            self._thread.join(timeout=1)

        if self._session_start is not None:
            end = datetime.now()
            self.database.log_screen_session(
                day=date.today().isoformat(),
                start_time=self._session_start.isoformat(),
                end_time=end.isoformat(),
                duration=session_duration,
            )
        with self._lock:
            self._elapsed_seconds = 0
        self.persist_summary()

    def pause(self) -> None:
        with self._lock:
            if self._running:
                self._paused = True

    def resume(self) -> None:
        with self._lock:
            if self._running:
                self._paused = False

    def is_paused(self) -> bool:
        with self._lock:
            return self._paused

    def _run(self) -> None:
        while self._running:
            time.sleep(1)
            with self._lock:
                if self._running and not self._paused:
                    self._elapsed_seconds += 1

    def get_elapsed_seconds(self) -> int:
        with self._lock:
            return self._elapsed_seconds

    def mark_break(self, taken: bool) -> None:
        timestamp = datetime.now().isoformat()
        if taken:
            self._breaks_taken += 1
            self.database.log_break(timestamp, 20, "taken")
        else:
            self._breaks_skipped += 1
            self.database.log_break(timestamp, 0, "skipped")
        self.persist_summary()

    def persist_summary(self) -> None:
        self.database.update_daily_summary(
            day=date.today().isoformat(),
            screen_seconds=self._elapsed_seconds,
            breaks_taken=self._breaks_taken,
            breaks_skipped=self._breaks_skipped,
        )

    def get_system_snapshot(self) -> dict[str, float]:
        # psutil metrics help future enhancements, e.g., adaptive reminders.
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_percent": psutil.virtual_memory().percent,
        }
