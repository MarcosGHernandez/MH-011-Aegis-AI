"""
Sent-ia-nel OS System Integrity & Verification Diagnostic Script
"""

import os
import sys
import logging

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger("sent-ia-nel.verify")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

def verify_system():
    logger.info("==================================================")
    logger.info("    VERIFYING SENT-IA-NEL OS SYSTEM INTEGRITY     ")
    logger.info("==================================================")
    
    passed = True
    
    # 1. Verify Imports
    logger.info("1. Testing Python Core Modules & Backend Imports...")
    try:
        from sentinel_core.rtsp_stream import RTSPStreamCapture
        from sentinel_core.detector import ThreatDetector
        from sentinel_core.pose_estimator import PoseEstimator
        from sentinel_core.behavior_engine import BehaviorEngine
        from backend.services.dispatcher import AlertDispatcher
        from backend.main import app
        logger.info("   [OK] All Python core modules imported successfully.")
    except Exception as e:
        logger.error(f"   [FAIL] Import error: {e}")
        passed = False

    # 2. Verify Weights
    logger.info("2. Checking AI Model Weights...")
    engine_weights = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.engine")
    pt_weights = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.pt")
    pose_weights = os.path.join(BASE_DIR, "yolov8m-pose.pt")
    
    if os.path.exists(engine_weights):
        logger.info(f"   [OK] TensorRT Engine Weights found: {engine_weights}")
    elif os.path.exists(pt_weights):
        logger.info(f"   [OK] PyTorch Fallback Weights found: {pt_weights}")
    else:
        logger.warning("   [WARN] No weapon detector weights found in models/weights!")
        
    if os.path.exists(pose_weights):
        logger.info(f"   [OK] Pose Estimator Weights found: {pose_weights}")
    else:
        logger.warning(f"   [WARN] Pose weights not at root: {pose_weights}")

    # 3. Verify Database
    logger.info("3. Checking SQLite Database & Cameras...")
    db_path = os.path.join(BASE_DIR, "sentinel.db")
    if os.path.exists(db_path):
        try:
            from backend.core.database import SessionLocal
            from backend.models.models import Camera, User
            db = SessionLocal()
            cam_count = db.query(Camera).count()
            usr_count = db.query(User).count()
            logger.info(f"   [OK] Database active. Registered Cameras: {cam_count}, Users: {usr_count}")
            db.close()
        except Exception as e:
            logger.error(f"   [FAIL] Database query error: {e}")
            passed = False
    else:
        logger.warning(f"   [WARN] Database file not found at: {db_path}")

    # 4. Verify React Production Build
    logger.info("4. Checking React Frontend Production Build (dist)...")
    dist_index = os.path.join(BASE_DIR, "frontend_react", "dist", "index.html")
    if os.path.exists(dist_index):
        logger.info(f"   [OK] React production bundle verified at: {dist_index}")
    else:
        logger.error(f"   [FAIL] React dist/index.html not found! Run 'npm run build' inside frontend_react.")
        passed = False

    logger.info("==================================================")
    if passed:
        logger.info("   STATUS: ALL SYSTEM CHECKS PASSED SUCCESSFULLY! ")
    else:
        logger.error("   STATUS: SYSTEM CHECKS COMPLETED WITH ERRORS.")
    logger.info("==================================================")

if __name__ == "__main__":
    verify_system()
