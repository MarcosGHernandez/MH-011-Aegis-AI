"""
Sentinel Edge AI Security System
RTSP Stream Simulation Script
"""

import os
import sys
import subprocess
import urllib.request

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VIDEO_DIR = os.path.join(BASE_DIR, "data", "samples")
os.makedirs(VIDEO_DIR, exist_ok=True)

# Video test (Gente caminando)
SAMPLE_VIDEO_URL = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/person-bicycle-car-detection.mp4"
SAMPLE_VIDEO_PATH = os.path.join(VIDEO_DIR, "simulation_feed.mp4")

def download_sample_video():
    if not os.path.exists(SAMPLE_VIDEO_PATH):
        print(f"Downloading sample video to {SAMPLE_VIDEO_PATH}...")
        try:
            req = urllib.request.Request(SAMPLE_VIDEO_URL, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response, open(SAMPLE_VIDEO_PATH, 'wb') as out_file:
                out_file.write(response.read())
            print("Download complete.")
        except Exception as e:
            print(f"Failed to download video: {e}")
            sys.exit(1)

def start_backend_with_simulator():
    """Starts the FastAPI backend with the local video file as the stream source."""
    print("==================================================")
    print("   SENTINEL LIVE DASHBOARD SIMULATOR STARTING     ")
    print("==================================================")
    print(f"Video Source: {SAMPLE_VIDEO_PATH}")
    
    env = os.environ.copy()
    env["SENTINEL_STREAM_URL"] = SAMPLE_VIDEO_PATH

    uvicorn_cmd = [
        sys.executable, "-m", "uvicorn", 
        "backend.main:app", 
        "--host", "0.0.0.0", 
        "--port", "8000"
    ]
    
    print("Starting FastAPI Backend Server...")
    try:
        subprocess.run(uvicorn_cmd, env=env, cwd=BASE_DIR, check=True)
    except KeyboardInterrupt:
        print("\nSimulator stopped by user.")
    except subprocess.CalledProcessError as e:
        print(f"\nBackend server crashed: {e}")

if __name__ == "__main__":
    download_sample_video()
    start_backend_with_simulator()
