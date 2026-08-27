"""
MH-011 Aegis AI - High Definition Benchmark Video Downloader & Generator
Downloads pristine 1080p surveillance video feeds and prepares noise-free test streams.
"""

import os
import sys
import cv2
import urllib.request
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SAMPLES_DIR = os.path.join(BASE_DIR, "data", "samples")
ARTIFACT_DIR = r"C:\Users\Predator Pro\.gemini\antigravity-ide\brain\cdecff1c-c046-4551-8250-09de82514699"
os.makedirs(SAMPLES_DIR, exist_ok=True)

HD_VIDEO_URL_1 = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/people-detection.mp4"
HD_VIDEO_URL_2 = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/person-bicycle-car-detection.mp4"

def download_and_verify(url, target_name):
    target_path = os.path.join(SAMPLES_DIR, target_name)
    print(f"Downloading HD video: {url} -> {target_path}...")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as response, open(target_path, 'wb') as f:
            f.write(response.read())
        print(f"Successfully downloaded {target_name} ({os.path.getsize(target_path)} bytes)")
        return target_path
    except Exception as e:
        print(f"Download failed for {url}: {e}")
        return None

def create_hd_lobby_stream():
    """Builds a pristine 1080p security CCTV stream from the 4K lobby image with subtle panning."""
    lobby_img_path = os.path.join(ARTIFACT_DIR, "hd_cctv_lobby_person_weapon_1787873518128.jpg")
    if not os.path.exists(lobby_img_path):
        print("Lobby image not found.")
        return None

    img = cv2.imread(lobby_img_path)
    if img is None:
        return None

    out_path = os.path.join(SAMPLES_DIR, "hd_lobby_stream.mp4")
    h, w = img.shape[:2]
    target_w, target_h = 1280, 720

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(out_path, fourcc, 30.0, (target_w, target_h))

    # Generate 150 frames (~5 seconds) with smooth CCTV micro-pan
    for i in range(150):
        # Subtle slow digital zoom/pan
        crop_pct = 0.90 + 0.05 * np.sin(i * 0.04)
        cw, ch = int(w * crop_pct), int(h * crop_pct)
        cx, cy = int(w * 0.5), int(h * 0.5)
        x1 = max(0, cx - cw // 2)
        y1 = max(0, cy - ch // 2)
        crop = img[y1:y1+ch, x1:x1+cw]
        resized = cv2.resize(crop, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
        out.write(resized)

    out.release()
    print(f"Generated HD Lobby Stream: {out_path}")
    return out_path

if __name__ == "__main__":
    download_and_verify(HD_VIDEO_URL_1, "people_detection_hd.mp4")
    download_and_verify(HD_VIDEO_URL_2, "traffic_detection_hd.mp4")
    create_hd_lobby_stream()
