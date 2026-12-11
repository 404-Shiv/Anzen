"""
ANZEN Camera Module
===================
Handles webcam / IP camera video capture using OpenCV.

Key concepts:
- Uses cv2.VideoCapture to connect to the camera source
- Runs a background thread to continuously grab frames (reduces latency)
- Thread-safe: the latest frame is stored and returned on demand
- Designed for easy extension to RTSP / IP camera streams
"""

import cv2
import threading
import logging
import time

logger = logging.getLogger(__name__)


class CameraManager:
    """
    Manages video capture from a webcam or IP camera.

    Usage:
        camera = CameraManager(source=0)  # 0 = default webcam
        camera.start()
        frame = camera.get_frame()        # Returns latest frame or None
        camera.stop()
    """

    def __init__(self, source=0):
        """
        Initialize the camera manager.

        Args:
            source: Camera source — integer for webcam index (0, 1, ...),
                    or string for RTSP/IP camera URL.
        """
        self.source = source
        self._capture: cv2.VideoCapture | None = None
        self._frame = None                  # Latest captured frame
        self._lock = threading.Lock()       # Thread safety for frame access
        self._running = False               # Flag to control capture thread
        self._thread: threading.Thread | None = None
        self._is_opened = False

    def start(self) -> bool:
        """
        Open the camera and start the background capture thread.
        Returns True if camera opened successfully, False otherwise.
        """
        try:
            # Open the video capture device
            self._capture = cv2.VideoCapture(self.source)

            if not self._capture.isOpened():
                logger.error(
                    f"Cannot open camera source: {self.source}. "
                    "Check that no other application is using the camera."
                )
                self._is_opened = False
                return False

            self._is_opened = True
            self._running = True

            # Start background thread for continuous frame capture.
            # This keeps the buffer fresh and reduces latency when
            # get_frame() is called from the processing pipeline.
            self._thread = threading.Thread(
                target=self._capture_loop,
                daemon=True,
                name="CameraCapture",
            )
            self._thread.start()

            logger.info(f"Camera started successfully (source: {self.source})")
            return True

        except Exception as e:
            logger.error(f"Failed to start camera: {e}")
            self._is_opened = False
            return False

    def _capture_loop(self):
        """
        Background thread: continuously reads frames from the camera.
        Stores the latest frame in self._frame (thread-safe via lock).
        """
        while self._running:
            if self._capture is None or not self._capture.isOpened():
                logger.warning("Camera disconnected, attempting to reconnect...")
                time.sleep(1.0)
                try:
                    self._capture = cv2.VideoCapture(self.source)
                except Exception:
                    continue
                continue

            # Read a frame from the camera
            ret, frame = self._capture.read()

            if not ret:
                logger.warning("Failed to read frame from camera")
                time.sleep(0.1)
                continue

            # Store the latest frame (thread-safe)
            with self._lock:
                self._frame = frame

            # Small sleep to prevent excessive CPU usage
            # ~30 FPS capture rate is sufficient for PPE checking
            time.sleep(0.01)

    def get_frame(self):
        """
        Get the latest captured frame.
        Returns the frame as a numpy array, or None if no frame is available.
        """
        with self._lock:
            if self._frame is None:
                return None
            return self._frame.copy()

    def is_active(self) -> bool:
        """Check if the camera is currently active and capturing."""
        return self._is_opened and self._running

    def stop(self):
        """Stop the camera capture and release resources."""
        self._running = False

        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

        if self._capture is not None:
            self._capture.release()
            self._capture = None

        self._is_opened = False
        self._frame = None
        logger.info("Camera stopped")

    def __del__(self):
        """Ensure resources are released when the object is destroyed."""
        self.stop()
