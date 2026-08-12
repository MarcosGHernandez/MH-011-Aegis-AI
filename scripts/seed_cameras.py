import os
import sys

# Add project root to path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.core.database import SessionLocal, Base, engine
from backend.models.models import Camera

def seed_cameras():
    db = SessionLocal()
    try:
        # Check if cameras already exist
        existing = db.query(Camera).count()
        if existing > 0:
            print(f"Database already has {existing} cameras. Skipping seed.")
            return

        # Create two test cameras
        cam1 = Camera(
            name="Cámara Principal (Webcam)",
            location="Entrada Principal",
            rtsp_url="0", # 0 indicates webcam 0 in OpenCV
            is_active=True
        )
        
        # We will use '1' for the second webcam, or if not available, OpenCV will fail gracefully
        cam2 = Camera(
            name="Cámara Secundaria (Auxiliar)",
            location="Pasillo Trasero",
            rtsp_url="1",
            is_active=True
        )

        db.add(cam1)
        db.add(cam2)
        db.commit()
        print("Successfully seeded 2 test cameras in the database.")
        
    except Exception as e:
        print(f"Error seeding cameras: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_cameras()
