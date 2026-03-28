import threading
import time
from collections.abc import Callable


class ReminderEngine:
    def __init__(self, interval_seconds: int, on_reminder: Callable[[], None]) -> None:
        self.interval_seconds = interval_seconds
        self.on_reminder = on_reminder
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1)

    def _run(self) -> None:
        while not self._stop_event.wait(self.interval_seconds):
            self.on_reminder()

    @staticmethod
    def countdown(seconds: int, on_tick: Callable[[int], None], is_cancelled: Callable[[], bool]) -> bool:
        for remaining in range(seconds, 0, -1):
            if is_cancelled():
                return False
            on_tick(remaining)
            time.sleep(1)
        return True
