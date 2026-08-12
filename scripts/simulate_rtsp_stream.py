"""
Sentinel Edge AI Security System
RTSP & Video Stream Simulator for Multi-Camera Stress Testing
"""

import os
import sys
import time
import cv2
import logging
import argparse
import requests
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("sentinel.simulator")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def register_simulated_camera(name: str, location: str, video_source: str, backend_url: str = "http://127.0.0.1:8000"):
    """Registers a new simulated camera node in Sentinel C4 DB."""
    endpoint = f"{backend_url}/api/config/cameras"
    payload = {
        "name": name,
        "location": location,
        "rtsp_url": video_source,
        "is_active": True
    }
    try:
        resp = requests.post(endpoint, json=payload, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            logger.info(f"Simulated camera node registered: ID {data.get('id')} ({name})")
            return data.get("id")
        else:
            logger.error(f"Failed to register camera: {resp.status_code} {resp.text}")
    except Exception as e:
        logger.error(f"Cannot reach Sentinel C4 Backend at {backend_url}: {e}")
    return None


def run_video_loop_stream(video_path: str, loop: bool = True):
    """Verifies and reads a local MP4 video file in a continuous loop."""
    if not os.path.exists(video_path):
        logger.error(f"Video file not found at: {video_path}")
        return

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error(f"Failed to open video file: {video_path}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_delay = 1.0 / fps

    logger.info(f"Streaming video loop from {video_path} at {fps:.1f} FPS...")

    frame_count = 0
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                if loop:
                    logger.info("End of video reached. Rewinding loop...")
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                else:
                    break

            frame_count += 1
            time.sleep(frame_delay)

    except KeyboardInterrupt:
        logger.info("Simulator stream interrupted by user.")
    finally:
        cap.release()
        logger.info("Simulator stream closed.")


def main():
    parser = argparse.ArgumentParser(description="Sentinel RTSP Video Stream Simulator")
    parser.add_argument("--video", type=str, default=None, help="Path to local MP4 video file to stream")
    parser.add_argument("--name", type=str, default="Simulador Sector C4", help="Camera display name")
    parser.add_argument("--location", type=str, default="Sector Pruebas", help="Camera location/sector")
    parser.add_argument("--register", action="store_true", help="Automatically register camera in Sentinel DB")
    parser.add_argument("--backend", type=str, default="http://127.0.0.1:8000", help="Sentinel Backend URL")

    args = parser.parse_args()

    video_src = args.video if args.video else "0"

    if args.register:
        register_simulated_camera(args.name, args.location, video_src, args.backend)

    if args.video:
        run_video_loop_stream(args.video)
    else:
        logger.info(f"Camera registered pointing to source: {video_src}")


if __name__ == "__main__":
    main()
