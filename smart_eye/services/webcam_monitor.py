import importlib
import threading
import time
from datetime import date, datetime
from pathlib import Path
from types import ModuleType

from smart_eye.database import Database


class WebcamMonitor:
    def __init__(self, database: Database) -> None:
        self.database = database
        self._lock = threading.Lock()
        self._running = False
        self._paused = False
        self._thread: threading.Thread | None = None
        self._session_start: datetime | None = None
        self._detected_seconds = 0
        self._cv2: ModuleType | None = self._load_cv2()

    @property
    def available(self) -> bool:
        return self._cv2 is not None

    def start(self) -> None:
        with self._lock:
            if self._running or not self.available:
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
            session_duration = self._detected_seconds

        if self._thread is not None:
            self._thread.join(timeout=2)

        if self._session_start is not None and session_duration > 0:
            end = datetime.now()
            self.database.log_webcam_usage(
                day=date.today().isoformat(),
                start_time=self._session_start.isoformat(),
                end_time=end.isoformat(),
                duration=session_duration,
            )
        with self._lock:
            self._detected_seconds = 0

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

    def get_detected_seconds(self) -> int:
        with self._lock:
            return self._detected_seconds

    def _run(self) -> None:
        if self._cv2 is None:
            return

        cv2 = self._cv2
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            with self._lock:
                self._running = False
            return

        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        face_cascade = cv2.CascadeClassifier(str(cascade_path))

        try:
            while True:
                with self._lock:
                    running = self._running
                    paused = self._paused
                if not running:
                    break
                if paused:
                    time.sleep(0.5)
                    continue

                ok, frame = cap.read()
                if not ok:
                    time.sleep(1)
                    continue

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
                if len(faces) > 0:
                    with self._lock:
                        self._detected_seconds += 1

                time.sleep(1)
        finally:
            cap.release()

    @staticmethod
    def _load_cv2() -> ModuleType | None:
        try:
            return importlib.import_module("cv2")
        except ImportError:
            return None
