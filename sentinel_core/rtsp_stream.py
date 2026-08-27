"""
Sentinel Edge AI Security System
Zero-Latency Asynchronous RTSP Video Stream Capture Component
"""

import cv2
import time
import logging
import threading
import os
import numpy as np
from typing import Optional, Tuple

logger = logging.getLogger("sentinel.rtsp_stream")


class RTSPStreamCapture:
    """Bufferless asynchronous video stream reader supporting RTSP/HTTP protocols.

    Uses a dedicated background thread with FFMPEG 'nobuffer' flags to ensure frame drop
    of obsolete frames, delivering strict <=20ms latency per .read() call. Automatically
    reconnects on stream drops without interrupting the caller.

    Attributes:
        stream_url: RTSP/HTTP URL string or local camera ID/video file path.
        reconnect_delay: Seconds to wait before attempting reconnect.
    """

    def __init__(self, stream_url: str, reconnect_delay: float = 2.0):
        """Initializes the RTSP capture stream.

        Args:
            stream_url: RTSP camera endpoint or local video file path.
            reconnect_delay: Retry delay in seconds upon stream disconnection.
        """
        self.stream_url = stream_url
        self.reconnect_delay = reconnect_delay

        self._cap: Optional[cv2.VideoCapture] = None
        self._latest_frame: Optional[np.ndarray] = None
        self._frame_lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None

        self._last_frame_time: float = 0.0
        self._fps: float = 0.0

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        """Attempts to open OpenCV VideoCapture with FFMPEG bufferless options.

        Returns:
            OpenCV VideoCapture instance or None if failed.
        """
        logger.info(f"Opening RTSP Video Stream: {self.stream_url}")
        
        # Enforce TCP transport and zero buffer flags for FFMPEG backend
        os_flags = "rtsp_transport=tcp;fflags=nobuffer;flags=low_delay"
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = os_flags

        # For local webcams (0, 1), OpenCV requires an integer
        if str(self.stream_url).isdigit():
            source = int(self.stream_url)
            # Try DirectShow backend on Windows for local webcams
            cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                ret, test_frame = cap.read()
                if ret and test_frame is not None and test_frame.size > 0:
                    logger.info(f"Local webcam {source} connected via CAP_DSHOW ({test_frame.shape[1]}x{test_frame.shape[0]})")
                    return cap
                else:
                    logger.warning(f"CAP_DSHOW opened webcam {source} but failed to read frame. Trying fallback...")
                    cap.release()

            # Fallback to default backend
            cap = cv2.VideoCapture(source)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                ret, test_frame = cap.read()
                if ret and test_frame is not None and test_frame.size > 0:
                    logger.info(f"Local webcam {source} connected via default backend ({test_frame.shape[1]}x{test_frame.shape[0]})")
                    return cap
                else:
                    logger.warning(f"Default backend opened webcam {source} but failed to read frame.")
                    cap.release()
                    return None
            else:
                return None
        elif os.path.isfile(str(self.stream_url)):
            # Direct support for local test videos (.mp4, .avi, etc.)
            source = str(self.stream_url)
            cap = cv2.VideoCapture(source)
            if cap.isOpened():
                logger.info(f"Local video file opened for simulation: {source}")
                return cap
            else:
                logger.warning(f"Failed to open video file: {source}")
                return None
        else:
            url_str = str(self.stream_url).strip()
            if not url_str.startswith(("http://", "https://", "rtsp://", "rtsps://", "rtmp://")):
                if ":" in url_str:
                    host, port_path = url_str.split(":", 1)
                    if "/" not in port_path:
                        source = f"http://{host}:{port_path}/video"
                    else:
                        source = f"http://{url_str}"
                else:
                    source = f"http://{url_str}:4747/video"
                logger.info(f"Auto-formatted IP stream URL: '{url_str}' -> '{source}'")
            else:
                source = url_str
                # If it's a DroidCam HTTP URL without /video path, append /video
                if ":4747" in source and not source.endswith(("/video", "/mjpegfeed")):
                    source = source.rstrip("/") + "/video"
                    logger.info(f"Normalized DroidCam endpoint: '{url_str}' -> '{source}'")

            cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
            if not cap.isOpened():
                cap = cv2.VideoCapture(source)

        if cap.isOpened():
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            logger.info(f"Network video stream connected successfully: {self.stream_url}")
            return cap
        else:
            logger.warning(f"Failed to connect to stream: {self.stream_url}")
            return None

    def _capture_loop(self) -> None:
        """Background thread loop capturing frames and dropping obsolete ones."""
        is_file = os.path.isfile(str(self.stream_url))
        while self._running:
            if self._cap is None or not self._cap.isOpened():
                logger.info(f"Attempting reconnection to: {self.stream_url}")
                self._cap = self._open_capture()
                if self._cap is None:
                    time.sleep(self.reconnect_delay)
                    continue

            ret, frame = self._cap.read()
            if not ret or frame is None:
                if is_file and self._cap is not None:
                    # Seamlessly loop local video file
                    self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self._cap.read()
                    if not ret or frame is None:
                        time.sleep(self.reconnect_delay)
                        continue
                else:
                    logger.warning("Frame read failed or stream lost. Reconnecting...")
                    if self._cap is not None:
                        self._cap.release()
                        self._cap = None
                    time.sleep(self.reconnect_delay)
                    continue

            # Update latest frame in a thread-safe manner
            now = time.perf_counter()
            dt = now - self._last_frame_time
            if dt > 0:
                self._fps = 0.9 * self._fps + 0.1 * (1.0 / dt)
            self._last_frame_time = now

            with self._frame_lock:
                self._latest_frame = frame
                
            # Throttle file playback to ~30 FPS (33ms) so video plays at natural speed
            if is_file or str(self.stream_url).endswith(('.mp4', '.avi', '.mkv', '.mov')):
                time.sleep(0.033)

    def start(self) -> "RTSPStreamCapture":
        """Starts the asynchronous capture thread.

        Returns:
            Self instance.
        """
        if self._running:
            logger.warning("Capture thread is already running.")
            return self

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        logger.info("RTSP Capture background thread started.")
        return self

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Retrieves the latest available frame.

        Returns:
            Tuple of (success_flag, latest_bgr_frame_numpy_array).
        """
        with self._frame_lock:
            if self._latest_frame is None:
                return False, None
            # Return copy or direct reference of latest frame
            return True, self._latest_frame.copy()

    def get_fps(self) -> float:
        """Returns estimated current stream FPS.

        Returns:
            Current frames per second float.
        """
        return self._fps

    def is_running(self) -> bool:
        """Returns whether the capture thread is actively running."""
        return self._running

    def stop(self) -> None:
        """Stops the capture thread and releases video resources."""
        logger.info("Stopping RTSP Stream Capture...")
        self._running = False
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        logger.info("RTSP Stream Capture stopped successfully.")

    def __enter__(self) -> "RTSPStreamCapture":
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
