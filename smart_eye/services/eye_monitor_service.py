from pathlib import Path
from urllib.request import urlretrieve

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    import mediapipe as mp
    from mediapipe.tasks.python.core.base_options import BaseOptions
    from mediapipe.tasks.python.vision import face_landmarker
    from mediapipe.tasks.python.vision.core.vision_task_running_mode import VisionTaskRunningMode
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False

import math
import time
from typing import Optional, Dict, Any

from smart_eye.config import DATA_DIR


FACE_LANDMARKER_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/latest/face_landmarker.task"
)
FACE_LANDMARKER_MODEL_PATH = DATA_DIR / "models" / "face_landmarker.task"


class EyeMonitorService:
    """Monitors eye state using the MediaPipe Face Landmarker task."""

    def __init__(self) -> None:
        if not CV2_AVAILABLE:
            raise ImportError(
                "OpenCV (cv2) is not installed. "
                "Install with: pip install opencv-python"
            )

        if not MEDIAPIPE_AVAILABLE:
            raise ImportError(
                "MediaPipe is not installed. "
                "Install with: pip install mediapipe"
            )

        self.cap = cv2.VideoCapture(0)
        self.face_landmarker = self._create_face_landmarker()

        self.ear_threshold = 0.2
        self.drowsy_seconds = 2.0
        self.min_blink_seconds = 0.12

        self.closed_since: float | None = None
        self.closed_frames = 0
        self.blink_count = 0
        self.drowsy = False
        self.active_seconds = 0.0
        self._last_frame_time: float | None = None
        self.running = False

    @staticmethod
    def _ensure_model_file() -> Path:
        FACE_LANDMARKER_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not FACE_LANDMARKER_MODEL_PATH.exists() or FACE_LANDMARKER_MODEL_PATH.stat().st_size == 0:
            urlretrieve(FACE_LANDMARKER_MODEL_URL, FACE_LANDMARKER_MODEL_PATH)
        return FACE_LANDMARKER_MODEL_PATH

    def _create_face_landmarker(self):
        model_path = self._ensure_model_file()
        options = face_landmarker.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=VisionTaskRunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        return face_landmarker.FaceLandmarker.create_from_options(options)

    @staticmethod
    def _single_eye_ear(landmarks: Any, top_idx: int, bottom_idx: int, left_idx: int, right_idx: int, w: int, h: int) -> float:
        top = landmarks[top_idx]
        bottom = landmarks[bottom_idx]
        left = landmarks[left_idx]
        right = landmarks[right_idx]

        vertical = math.hypot((top.y - bottom.y) * h, (top.x - bottom.x) * w)
        horizontal = math.hypot((left.y - right.y) * h, (left.x - right.x) * w)

        if horizontal == 0:
            return 0.0
        return vertical / horizontal

    def calculate_ear(self, landmarks: Any, w: int, h: int) -> float:
        """Calculate average Eye Aspect Ratio across both eyes."""
        left_eye = self._single_eye_ear(landmarks, 159, 145, 33, 133, w, h)
        right_eye = self._single_eye_ear(landmarks, 386, 374, 362, 263, w, h)
        return (left_eye + right_eye) / 2.0

    def process_frame(self) -> Optional[Dict[str, Any]]:
        """Process a single frame from the webcam."""
        if not self.running:
            return None

        ret, frame = self.cap.read()
        if not ret:
            return None

        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        now = time.monotonic()
        if self._last_frame_time is None:
            self._last_frame_time = now
        frame_delta = now - self._last_frame_time
        self._last_frame_time = now

        results = self.face_landmarker.detect_for_video(mp_image, int(now * 1000))

        if results.face_landmarks:
            face_landmarks = results.face_landmarks[0]
            ear = self.calculate_ear(face_landmarks, w, h)

            if ear < self.ear_threshold:
                self.closed_frames += 1
                if self.closed_since is None:
                    self.closed_since = now
                closed_duration = now - self.closed_since
                self.drowsy = closed_duration >= self.drowsy_seconds
            else:
                closed_duration = 0.0
                if self.closed_since is not None:
                    closed_duration = now - self.closed_since
                    if self.min_blink_seconds <= closed_duration < self.drowsy_seconds:
                        self.blink_count += 1
                self.closed_since = None
                self.closed_frames = 0
                self.drowsy = False

            if self.closed_since is None:
                self.active_seconds += frame_delta

            return {
                "ear": round(ear, 4),
                "blink_count": self.blink_count,
                "drowsy": self.drowsy,
                "closed_frames": self.closed_frames,
                "closed_duration_seconds": round(closed_duration, 2),
                "active_seconds": round(self.active_seconds, 1),
            }

        return None

    def start(self) -> None:
        """Start the eye monitor service."""
        self.running = True

    def stop(self) -> None:
        """Stop the eye monitor service and release webcam."""
        self.running = False
        if self.cap is not None:
            self.cap.release()
        if hasattr(self.face_landmarker, "close"):
            self.face_landmarker.close()

    def reset_blink_count(self) -> None:
        """Reset the blink counter (e.g., at start of a new session)."""
        self.blink_count = 0
        self.closed_frames = 0
        self.closed_since = None
        self.drowsy = False
        self.active_seconds = 0.0
        self._last_frame_time = None

    def get_status(self) -> Dict[str, Any]:
        """Get current status of the eye monitor."""
        return {
            "blink_count": self.blink_count,
            "drowsy": self.drowsy,
            "closed_frames": self.closed_frames,
            "active_seconds": self.active_seconds,
            "running": self.running,
        }

    def get_active_seconds(self) -> float:
        return self.active_seconds
