"""
MH-011 Aegis AI - Simulation Video Feeds Generator & Camera Seeder
Creates realistic looped video files for seamless C4 monitoring simulation without physical cameras.
"""

import os
import sys
import glob
import cv2
import numpy as np
import urllib.request

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

SAMPLES_DIR = os.path.join(BASE_DIR, "data", "samples")
DATASET_IMG_DIR = os.path.join(BASE_DIR, "Data", "export", "images")
os.makedirs(SAMPLES_DIR, exist_ok=True)

from backend.core.database import SessionLocal
from backend.models.models import Camera

def download_person_traffic_video():
    """Downloads public domain surveillance benchmark video."""
    video_path = os.path.join(SAMPLES_DIR, "simulation_feed.mp4")
    if not os.path.exists(video_path) or os.path.getsize(video_path) < 1000:
        url = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/person-bicycle-car-detection.mp4"
        print(f"Downloading benchmark video to {video_path}...")
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response, open(video_path, 'wb') as f:
                f.write(response.read())
            print("Download successful.")
        except Exception as e:
            print(f"Could not download sample video: {e}")
    return video_path

def create_tactical_drill_video():
    """Compiles training dataset images into a 30 FPS looping CCTV video."""
    video_path = os.path.join(SAMPLES_DIR, "tactical_drill.mp4")
    images = sorted(glob.glob(os.path.join(DATASET_IMG_DIR, "*.jpg")))[:30]
    
    if not images:
        print("No dataset images found to create tactical video.")
        return video_path

    target_w, target_h = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(video_path, fourcc, 15.0, (target_w, target_h))

    # Hold each image for ~15 frames (1 second per scene)
    for img_file in images:
        frame = cv2.imread(img_file)
        if frame is None:
            continue
        resized = cv2.resize(frame, (target_w, target_h))
        for _ in range(15):
            out.write(resized)

    out.release()
    print(f"Generated tactical video: {video_path} ({len(images)} scenes)")
    return video_path

def configure_database_cameras():
    """Configures sentinel.db to use the test video streams."""
    sim_video_1 = os.path.join(SAMPLES_DIR, "simulation_feed.mp4")
    sim_video_2 = os.path.join(SAMPLES_DIR, "tactical_drill.mp4")

    db = SessionLocal()
    try:
        cams = db.query(Camera).all()
        if len(cams) >= 1:
            cams[0].name = "Cámara 01 - Acceso Principal (Simulación)"
            cams[0].location = "Acceso Peatonal Norte"
            cams[0].rtsp_url = sim_video_1
            cams[0].is_active = True

        if len(cams) >= 2:
            cams[1].name = "Cámara 02 - Perímetro Táctico (Simulación)"
            cams[1].location = "Zona Perimetral Sur"
            cams[1].rtsp_url = sim_video_2
            cams[1].is_active = True
        elif len(cams) == 1:
            cam2 = Camera(
                name="Cámara 02 - Perímetro Táctico (Simulación)",
                location="Zona Perimetral Sur",
                rtsp_url=sim_video_2,
                is_active=True
            )
            db.add(cam2)

        db.commit()
        print("Successfully updated database cameras with simulation video feeds!")
    except Exception as e:
        print(f"Error configuring cameras in DB: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    download_person_traffic_video()
    create_tactical_drill_video()
    configure_database_cameras()
