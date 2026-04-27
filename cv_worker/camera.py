"""
camera.py — OpenCV capture abstraction.
Supports webcam index, RTSP URL, or video file path.
"""
import cv2
import time
import logging

log = logging.getLogger(__name__)


class CameraCapture:
    """
    Wraps cv2.VideoCapture with auto-reconnect.

    Parameters
    ----------
    source : int | str
        0       → default webcam
        "rtsp://..."  → IP camera
        "video.mp4"   → video file (loops continuously)
    """

    def __init__(self, source=0, fps_limit: int = 5):
        self.source    = source
        self.fps_limit = fps_limit           # process at most N frames/sec
        self._cap      = None
        self._is_file  = isinstance(source, str) and not source.startswith("rtsp")
        self._open()

    def _open(self):
        log.info(f"[camera] Opening source: {self.source}")
        self._cap = cv2.VideoCapture(self.source)
        if not self._cap.isOpened():
            raise IOError(f"Cannot open camera/video source: {self.source}")
        log.info("[camera] Source opened successfully.")

    def frames(self):
        """
        Generator that yields BGR numpy frames.
        Respects fps_limit by sleeping between reads.
        Loops video files; auto-reconnects RTSP on failure.
        """
        interval = 1.0 / self.fps_limit
        while True:
            t0 = time.time()
            ret, frame = self._cap.read()

            if not ret:
                if self._is_file:
                    # loop video file
                    log.info("[camera] End of video file — looping.")
                    self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                else:
                    log.warning("[camera] Frame read failed — attempting reconnect in 2s.")
                    time.sleep(2)
                    self._cap.release()
                    self._open()
                    continue

            yield frame

            elapsed = time.time() - t0
            if elapsed < interval:
                time.sleep(interval - elapsed)

    def release(self):
        if self._cap:
            self._cap.release()
