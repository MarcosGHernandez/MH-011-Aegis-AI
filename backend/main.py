"""
Sentinel Edge AI Security System - Backend Server
FastAPI Async WebSocket & Lifecycle Management
"""

import os
import sys
import time
import cv2
import asyncio
import logging
from collections import deque
from typing import Dict, Any, List, Optional, Tuple
from contextlib import asynccontextmanager
import json
import torch

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse, FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import numpy as np

# Add project root to path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sentinel_core.rtsp_stream import RTSPStreamCapture
from sentinel_core.detector import ThreatDetector, DetectionResult
from sentinel_core.pose_estimator import PoseEstimator
from sentinel_core.behavior_engine import BehaviorEngine, ThreatEvaluation
from backend.api.auth import router as auth_router
from backend.core.database import SessionLocal
from backend.models.models import Camera
from backend.services.dispatcher import dispatcher

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("sentinel.backend")

# Global pipeline instances
ENGINE_WEIGHTS = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.engine")
PT_FALLBACK_WEIGHTS = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.pt")
CONFIG_DIR = os.path.join(BASE_DIR, "config")
ROI_CONFIG_PATH = os.path.join(CONFIG_DIR, "roi.json")

detector: Optional[ThreatDetector] = None
pose_estimator: Optional[PoseEstimator] = None
behavior_engine: Optional[BehaviorEngine] = None
inference_lock = asyncio.Lock()

video_save_queue: asyncio.Queue = asyncio.Queue()

# Multi-camera state
class ActiveCamera:
    def __init__(self, camera_id: int, url: str, name: str = "", location: str = ""):
        self.camera_id = camera_id
        self.url = url
        self.name = name or f"Camera {camera_id}"
        self.location = location or "Main Node"
        self.stream = RTSPStreamCapture(stream_url=url)
        self.latest_jpeg_frame: Optional[bytes] = None
        self.task: Optional[asyncio.Task] = None
        self.frame_buffer = deque(maxlen=150)
        self.last_evidence_time = 0

active_cameras: Dict[int, ActiveCamera] = {}


class SystemStatusResponse(BaseModel):
    status: str
    detector_engine: str
    zero_latency_mode: bool
    roi_configured: bool
    active_websockets: int


async def video_evidence_recorder_worker():
    """Background worker processing threat evidence clips without blocking main loop."""
    logger.info("Video evidence recorder worker active.")
    while True:
        try:
            item = await video_save_queue.get()
            timestamp = int(time.time())
            filename = item.get("filename", f"evidence_clip_{timestamp}.mp4")
            frames = item.get("frames", [])
            
            if not frames:
                video_save_queue.task_done()
                continue
                
            evidence_dir = os.path.join(BASE_DIR, "evidence")
            os.makedirs(evidence_dir, exist_ok=True)
            filepath = os.path.join(evidence_dir, filename)
            
            # Extract dimensions from first frame
            h, w = frames[0].shape[:2]
            
            # Initialize OpenCV VideoWriter with H264 codec
            # We use threading/blocking call here since it's an isolated worker thread, 
            # wait, it's an async function. To prevent blocking the event loop, we should use run_in_executor,
            # but for simplicity in this edge deployment, we'll write it directly (it's fast enough or we can use ThreadPool).
            def write_video():
                fourcc = cv2.VideoWriter_fourcc(*'mp4v') # mp4v is universally supported
                out = cv2.VideoWriter(filepath, fourcc, 20.0, (w, h))
                for frame in frames:
                    out.write(frame)
                out.release()
                
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, write_video)
                
            logger.info(f"Video evidence artifact saved to: {filepath}")
            
            # Also save metadata
            meta_path = os.path.join(evidence_dir, f"evidence_meta_{timestamp}.json")
            with open(meta_path, "w") as f:
                import json
                json.dump(item.get("metadata", {}), f, indent=2)
                
            video_save_queue.task_done()
        except asyncio.CancelledError:
            logger.info("Video evidence worker stopping...")
            break
        except Exception as e:
            logger.error(f"Error in evidence recorder worker: {e}")


@torch.inference_mode()
def _run_pipeline_sync(inp_frame: np.ndarray):
    """Executes YOLO detection & Pose estimation synchronously inside worker thread with GPU inference mode."""
    dets = detector.detect(inp_frame) if detector else []
    poses = pose_estimator.estimate(inp_frame) if pose_estimator else []
    return dets, poses


async def camera_inference_loop(camera_id: int):
    """Reads from a specific camera, runs AI pipeline in threads, encodes JPEG, and broadcasts metadata."""
    logger.info(f"Inference loop for Camera {camera_id} started.")
    
    if camera_id not in active_cameras:
        logger.error(f"Camera {camera_id} not found in active cameras.")
        return
        
    cam = active_cameras[camera_id]
    EVIDENCE_COOLDOWN = 10.0 # Wait 10s before recording another clip

    # Wait up to 3 seconds for stream to start
    retry_wait = 0
    while not cam.stream.is_running() and retry_wait < 6:
        await asyncio.sleep(0.5)
        retry_wait += 1

    while True:
        try:
            ret, frame = cam.stream.read()
            if not ret or frame is None:
                await asyncio.sleep(0.05)
                continue
            
            # --- AI PIPELINE (Non-blocking async worker thread + Thread-safe GPU Lock) ---
            async with inference_lock:
                detections, poses = await asyncio.to_thread(_run_pipeline_sync, frame)
                
            # 3. Behavior Analysis (Heuristics are very fast, outside lock)
            threat_eval = behavior_engine.evaluate(detections, poses)
            
            # Buffer current raw frame
            cam.frame_buffer.append(frame.copy())
            
            # Trigger Evidence Recording if Threat Detected
            current_time = time.time()
            if threat_eval.is_alert_triggered and (current_time - cam.last_evidence_time) > EVIDENCE_COOLDOWN:
                logger.warning(f"HIGH THREAT DETECTED ON CAM {camera_id} ({cam.name}). Dispatching frames to Evidence Recorder!")
                cam.last_evidence_time = current_time
                
                alert_meta = {
                    "camera_id": camera_id,
                    "camera_name": cam.name,
                    "timestamp": current_time,
                    "threat_level": threat_eval.threat_level,
                    "reasons": threat_eval.reasons
                }
                
                video_save_queue.put_nowait({
                    "filename": f"evidence_cam{camera_id}_{int(current_time)}.mp4",
                    "frames": list(cam.frame_buffer),
                    "metadata": alert_meta
                })
                
                # Asynchronously dispatch alert to webhooks / Telegram
                asyncio.create_task(dispatcher.dispatch_alert(alert_meta))
            
            # --- OUTPUT ENCODING WITH BURNED-IN TACTICAL HUD ---
            display_frame = frame.copy()
            h, w = display_frame.shape[:2]

            # 1. Draw 17-point COCO Skeletons & Person Bounding Boxes
            for pose in poses:
                if pose.confidence > 0.30:
                    px1, py1, px2, py2 = [int(v) for v in pose.bbox]
                    p_color = (255, 229, 0) # Cyan in BGR
                    # Draw clean person box & cyber corners
                    cv2.rectangle(display_frame, (px1, py1), (px2, py2), p_color, 2, cv2.LINE_AA)
                    c_len = min(14, max(4, (px2 - px1) // 4), max(4, (py2 - py1) // 4))
                    cv2.line(display_frame, (px1, py1), (px1 + c_len, py1), p_color, 3)
                    cv2.line(display_frame, (px1, py1), (px1, py1 + c_len), p_color, 3)
                    cv2.line(display_frame, (px2, py1), (px2 - c_len, py1), p_color, 3)
                    cv2.line(display_frame, (px2, py1), (px2, py1 + c_len), p_color, 3)
                    cv2.line(display_frame, (px1, py2), (px1 + c_len, py2), p_color, 3)
                    cv2.line(display_frame, (px1, py2), (px1, py2 - c_len), p_color, 3)
                    cv2.line(display_frame, (px2, py2), (px2 - c_len, py2), p_color, 3)
                    cv2.line(display_frame, (px2, py2), (px2, py2 - c_len), p_color, 3)

                    # Person Badge
                    p_label = f"PERSON {int(pose.confidence * 100)}%"
                    (ptw, pth), _ = cv2.getTextSize(p_label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                    p_lbl_y = py1 - 8 if py1 > 22 else py1 + 18
                    cv2.rectangle(display_frame, (px1, p_lbl_y - pth - 3), (px1 + ptw + 6, p_lbl_y + 3), p_color, -1)
                    cv2.putText(display_frame, p_label, (px1 + 3, p_lbl_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (5, 7, 10), 1, cv2.LINE_AA)

                kpts = pose.keypoints
                for p1, p2 in [
                    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
                    (5, 11), (6, 12), (11, 12), (11, 13), (13, 15),
                    (12, 14), (14, 16)
                ]:
                    if p1 < len(kpts) and p2 < len(kpts):
                        kp1, kp2 = kpts[p1], kpts[p2]
                        if len(kp1) >= 3 and len(kp2) >= 3 and kp1[2] > 0.3 and kp2[2] > 0.3:
                            pt1 = (int(kp1[0]), int(kp1[1]))
                            pt2 = (int(kp2[0]), int(kp2[1]))
                            cv2.line(display_frame, pt1, pt2, (0, 255, 102), 2, cv2.LINE_AA)
                for kp in kpts:
                    if len(kp) >= 3 and kp[2] > 0.3:
                        cv2.circle(display_frame, (int(kp[0]), int(kp[1])), 4, (255, 229, 0), -1, cv2.LINE_AA)

            # 2. Draw Object Detections (Persons, Vehicles, Weapons)
            for det in detections:
                x1, y1, x2, y2 = [int(v) for v in det.bbox]
                cat = getattr(det, 'category', 'weapon')
                sub_type = getattr(det, 'sub_type', 'firearm')
                is_held = getattr(det, 'is_held', False)

                if cat == 'person':
                    color = (255, 229, 0) # Cyan (BGR)
                    label = f"PERSON {int(det.confidence * 100)}%"
                elif cat == 'vehicle':
                    color = (0, 183, 255) # Amber (BGR)
                    label = f"VEHICLE {int(det.confidence * 100)}%"
                else: # Weapon
                    if sub_type == 'bladed':
                        color = (53, 107, 255) # Orange-Red (BGR)
                        label = f"{'HELD ' if is_held else ''}BLADED WEAPON {int(det.confidence * 100)}%"
                    else:
                        color = (75, 42, 255) # Threat Red (BGR)
                        label = f"{'HELD ' if is_held else ''}FIREARM {int(det.confidence * 100)}%"

                # Bounding Box
                cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)
                
                # Cyber Corner Markers
                corner_len = min(14, max(4, (x2 - x1) // 4), max(4, (y2 - y1) // 4))
                cv2.line(display_frame, (x1, y1), (x1 + corner_len, y1), color, 3)
                cv2.line(display_frame, (x1, y1), (x1, y1 + corner_len), color, 3)
                cv2.line(display_frame, (x2, y1), (x2 - corner_len, y1), color, 3)
                cv2.line(display_frame, (x2, y1), (x2, y1 + corner_len), color, 3)
                cv2.line(display_frame, (x1, y2), (x1 + corner_len, y2), color, 3)
                cv2.line(display_frame, (x1, y2), (x1, y2 - corner_len), color, 3)
                cv2.line(display_frame, (x2, y2), (x2 - corner_len, y2), color, 3)
                cv2.line(display_frame, (x2, y2), (x2, y2 - corner_len), color, 3)

                # Verification Badge
                label_y = y1 - 8 if y1 > 25 else y1 + 18
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                cv2.rectangle(display_frame, (x1, label_y - th - 4), (x1 + tw + 6, label_y + 4), color, -1)
                cv2.putText(display_frame, label, (x1 + 3, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (5, 7, 10), 1, cv2.LINE_AA)

            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]
            success, buffer = cv2.imencode('.jpg', display_frame, encode_param)
            if success:
                cam.latest_jpeg_frame = buffer.tobytes()
            
            # Broadcast metadata JSON with camera_id
            # Categorize counts for dashboard telemetry
            person_cnt = sum(1 for d in detections if getattr(d, 'category', '') == 'person') or len(poses)
            vehicle_cnt = sum(1 for d in detections if getattr(d, 'category', '') == 'vehicle')
            weapon_cnt = sum(1 for d in detections if getattr(d, 'category', '') == 'weapon')

            metadata = {
                "type": "telemetry",
                "camera_id": camera_id,
                "camera_name": cam.name,
                "timestamp": current_time,
                "threat_level": threat_eval.threat_level,
                "is_alert_triggered": threat_eval.is_alert_triggered,
                "reasons": threat_eval.reasons,
                "roi_violation": threat_eval.roi_violation,
                "extended_arms_detected": threat_eval.extended_arms_detected,
                "person_count": person_cnt,
                "vehicle_count": vehicle_cnt,
                "weapon_count": weapon_cnt,
                "detections": [
                    {
                        "box": [float(c) for c in d.bbox_normalized],
                        "confidence": float(d.confidence),
                        "class_id": int(d.class_id),
                        "label": d.class_name,
                        "category": getattr(d, 'category', 'weapon'),
                        "sub_type": getattr(d, 'sub_type', 'firearm'),
                        "is_held": getattr(d, 'is_held', False)
                    } for d in detections
                ],
                "poses": [
                    {
                        "box": [
                            max(0.0, min(1.0, float(p.bbox[0] / (frame.shape[1] or 640)))),
                            max(0.0, min(1.0, float(p.bbox[1] / (frame.shape[0] or 480)))),
                            max(0.0, min(1.0, float(p.bbox[2] / (frame.shape[1] or 640)))),
                            max(0.0, min(1.0, float(p.bbox[3] / (frame.shape[0] or 480))))
                        ],
                        "confidence": float(p.confidence),
                        "keypoints": [
                            [
                                max(0.0, min(1.0, float(kp[0] / (frame.shape[1] or 640)))),
                                max(0.0, min(1.0, float(kp[1] / (frame.shape[0] or 480)))),
                                float(kp[2])
                            ] for kp in p.keypoints
                        ]
                    } for p in poses
                ],
                "fps": float(cam.stream.get_fps())
            }
            await manager.broadcast(metadata)
            
            # Yield control
            await asyncio.sleep(0.001)
            
        except asyncio.CancelledError:
            logger.info(f"Inference loop for Camera {camera_id} cancelled.")
            break
        except Exception as e:
            logger.error(f"Error in inference loop for Camera {camera_id}: {e}")
            await asyncio.sleep(0.1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI Lifespan Context Manager to manage core motor lifecycles."""
    global detector, pose_estimator, behavior_engine

    logger.info("==================================================")
    logger.info("    INITIALIZING MH-011 AEGIS AI GPU PIPELINE     ")
    logger.info("==================================================")

    # Hardware Acceleration & Threading Optimizations
    cv2.setNumThreads(4)
    if torch.cuda.is_available():
        torch.backends.cudnn.benchmark = True
        logger.info(f"NVIDIA GPU Acceleration Enabled on CUDA Device 0 ({torch.cuda.get_device_name(0)})")

    # Initialize Threat Detector (.engine preferred, .pt fallback)
    weights_path = ENGINE_WEIGHTS if os.path.exists(ENGINE_WEIGHTS) else PT_FALLBACK_WEIGHTS
    logger.info(f"Loading {weights_path}...")
    detector = ThreatDetector(model_path=weights_path, conf_threshold=0.25)
    
    pose_estimator = PoseEstimator()
    behavior_engine = BehaviorEngine()
    
    # Load RoI configuration from disk if available
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if os.path.exists(ROI_CONFIG_PATH):
        try:
            with open(ROI_CONFIG_PATH, "r") as f:
                data = json.load(f)
                behavior_engine.roi_polygons = data.get("roi_polygons", [])
                logger.info(f"Loaded {len(behavior_engine.roi_polygons)} RoI polygons from {ROI_CONFIG_PATH}")
        except Exception as e:
            logger.error(f"Failed to load RoI config: {e}")
            
    # Load active cameras from DB
    db = SessionLocal()
    try:
        cameras = db.query(Camera).filter(Camera.is_active == True).all()
        for cam_db in cameras:
            cam_obj = ActiveCamera(camera_id=cam_db.id, url=cam_db.rtsp_url, name=cam_db.name, location=cam_db.location)
            cam_obj.stream.start()
            active_cameras[cam_db.id] = cam_obj
            # Start task for this camera
            cam_obj.task = asyncio.create_task(camera_inference_loop(cam_db.id))
            logger.info(f"Initialized Camera {cam_db.id}: {cam_db.name} @ {cam_db.rtsp_url}")
    except Exception as e:
        logger.error(f"Error loading cameras from DB: {e}")
    finally:
        db.close()

    # If no cameras found, maybe we still fallback to env var for testing? 
    # Or rely on DB seed. We will rely on DB.

    recorder_task = asyncio.create_task(video_evidence_recorder_worker())

    logger.info("Sentinel AI Core Pipeline successfully loaded and active!")
    yield

    logger.info("Shutting down Sentinel AI Core Pipeline...")
    for cam_id, cam in active_cameras.items():
        if cam.task:
            cam.task.cancel()
        if cam.stream and cam.stream.is_running():
            cam.stream.stop()
    recorder_task.cancel()
    logger.info("Pipeline teardown complete.")


app = FastAPI(
    title="Sentinel Edge AI Security System API",
    description="Real-time threat detection, pose estimation, and behavioral telemetry engine.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])

class ConnectionManager:
    """Manages active WebSocket connections for low-latency telemetry broadcast."""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Total clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Total clients: {len(self.active_connections)}")

    async def broadcast(self, message: Dict[str, Any]):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send telemetry to client: {e}")


manager = ConnectionManager()


@app.get("/api/health", response_model=SystemStatusResponse)
async def get_health_status():
    """Returns engine health, model precision mode, and telemetry status."""
    return SystemStatusResponse(
        status="ONLINE",
        detector_engine="TensorRT FP16 (.engine)" if os.path.exists(ENGINE_WEIGHTS) else "PyTorch (.pt)",
        zero_latency_mode=True,
        roi_configured=behavior_engine.roi_polygons is not None if behavior_engine else False,
        active_websockets=len(manager.active_connections)
    )

def generate_offline_placeholder(camera_name: str = "CAMERA", camera_id: int = 1) -> bytes:
    """Generates a 640x480 dark C4 placeholder frame when camera is connecting or offline."""
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    img[:] = (15, 23, 42)
    for x in range(0, 640, 40):
        cv2.line(img, (x, 0), (x, 480), (30, 41, 59), 1)
    for y in range(0, 480, 40):
        cv2.line(img, (0, y), (640, y), (30, 41, 59), 1)
    
    cv2.rectangle(img, (100, 140), (540, 340), (255, 42, 75), 2)
    cv2.putText(img, "MH-011 AEGIS AI | C4 SOC", (160, 185), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 229, 255), 2)
    cv2.putText(img, f"NODE #{camera_id}: {camera_name.upper()}", (140, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    cv2.putText(img, "STATUS: STREAM CONNECTING...", (160, 275), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 42, 75), 1)
    cv2.putText(img, "VERIFY DROIDCAM / RTSP NETWORK ENDPOINT", (135, 310), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (148, 163, 184), 1)

    _, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    return buf.tobytes()


async def video_generator(camera_id: int):
    """Generator function yielding compliant MJPEG multipart frames for a specific camera."""
    while True:
        if camera_id in active_cameras:
            cam = active_cameras[camera_id]
            current_frame = cam.latest_jpeg_frame
            if current_frame is not None:
                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n'
                    b'Content-Length: ' + str(len(current_frame)).encode() + b'\r\n\r\n' +
                    current_frame + b'\r\n'
                )
                await asyncio.sleep(0.03)
                continue
            else:
                placeholder = generate_offline_placeholder(cam.name, camera_id)
                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n'
                    b'Content-Length: ' + str(len(placeholder)).encode() + b'\r\n\r\n' +
                    placeholder + b'\r\n'
                )
                await asyncio.sleep(0.5)
                continue
        else:
            placeholder = generate_offline_placeholder("NODE UNREGISTERED", camera_id)
            yield (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n'
                b'Content-Length: ' + str(len(placeholder)).encode() + b'\r\n\r\n' +
                placeholder + b'\r\n'
            )
            await asyncio.sleep(1.0)
            break
        await asyncio.sleep(0.03)


@app.get("/api/video_feed/{camera_id}")
async def video_feed(camera_id: int):
    """Endpoint serving real-time MJPEG video stream for a specific camera."""
    return StreamingResponse(
        video_generator(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
            "Connection": "keep-alive"
        }
    )



class RoiConfig(BaseModel):
    roi_polygons: List[List[Tuple[float, float]]]


@app.get("/api/config/roi", response_model=RoiConfig)
async def get_roi_config():
    """Returns the current RoI polygons configuration."""
    polygons = behavior_engine.roi_polygons if behavior_engine else []
    return RoiConfig(roi_polygons=polygons)


class CameraCreate(BaseModel):
    name: str
    location: str = "Main Node"
    rtsp_url: str
    is_active: bool = True


@app.get("/api/config/cameras")
async def get_active_cameras():
    """Returns the list of active cameras registered in database and runtime."""
    db = SessionLocal()
    try:
        db_cams = db.query(Camera).all()
        result = []
        for c in db_cams:
            result.append({
                "id": c.id,
                "name": c.name,
                "location": c.location,
                "rtsp_url": c.rtsp_url,
                "is_active": c.is_active,
                "status": "ONLINE" if c.id in active_cameras and active_cameras[c.id].stream.is_running() else "OFFLINE"
            })
        return result
    finally:
        db.close()


@app.post("/api/config/cameras")
async def create_camera(cam_data: CameraCreate):
    """Creates a new camera in DB and initializes inference loop dynamically."""
    db = SessionLocal()
    try:
        new_cam = Camera(
            name=cam_data.name,
            location=cam_data.location,
            rtsp_url=cam_data.rtsp_url,
            is_active=cam_data.is_active
        )
        db.add(new_cam)
        db.commit()
        db.refresh(new_cam)
        
        if new_cam.is_active:
            cam_obj = ActiveCamera(camera_id=new_cam.id, url=new_cam.rtsp_url, name=new_cam.name, location=new_cam.location)
            cam_obj.stream.start()
            active_cameras[new_cam.id] = cam_obj
            cam_obj.task = asyncio.create_task(camera_inference_loop(new_cam.id))
            logger.info(f"Dynamically started Camera {new_cam.id}: {new_cam.name}")

        return {"status": "success", "id": new_cam.id, "name": new_cam.name}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Failed to add camera: {e}")
    finally:
        db.close()


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    rtsp_url: Optional[str] = None
    is_active: Optional[bool] = None


@app.put("/api/config/cameras/{camera_id}")
async def update_camera(camera_id: int, update_data: CameraUpdate):
    """Updates camera parameters (name, location, rtsp_url) in DB and hot-swaps active runtime stream if URL changed."""
    db = SessionLocal()
    try:
        c = db.query(Camera).filter(Camera.id == camera_id).first()
        if not c:
            raise HTTPException(status_code=404, detail="Camera not found")

        if update_data.name is not None:
            c.name = update_data.name
        if update_data.location is not None:
            c.location = update_data.location
        if update_data.is_active is not None:
            c.is_active = update_data.is_active

        url_changed = False
        if update_data.rtsp_url is not None and update_data.rtsp_url != c.rtsp_url:
            c.rtsp_url = update_data.rtsp_url
            url_changed = True

        db.commit()
        db.refresh(c)

        # Update runtime object if active
        if camera_id in active_cameras:
            cam_obj = active_cameras[camera_id]
            cam_obj.name = c.name
            cam_obj.location = c.location

            if url_changed:
                logger.info(f"Hot-swapping Camera {camera_id} stream to: {c.rtsp_url}")
                cam_obj.stream.stop()
                cam_obj.stream = RTSPStreamCapture(stream_url=c.rtsp_url)
                cam_obj.stream.start()

        return {"status": "success", "message": f"Camera {camera_id} updated", "camera": {"id": c.id, "name": c.name, "location": c.location, "rtsp_url": c.rtsp_url}}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Failed to update camera: {e}")
    finally:
        db.close()


@app.delete("/api/config/cameras/{camera_id}")
async def delete_camera(camera_id: int):
    """Stops camera inference and deletes camera from DB."""
    if camera_id in active_cameras:
        cam = active_cameras.pop(camera_id)
        if cam.task:
            cam.task.cancel()
        if cam.stream and cam.stream.is_running():
            cam.stream.stop()
            
    db = SessionLocal()
    try:
        c = db.query(Camera).filter(Camera.id == camera_id).first()
        if c:
            db.delete(c)
            db.commit()
            logger.info(f"Deleted Camera {camera_id} from database.")
        return {"status": "success", "message": f"Camera {camera_id} removed."}
    finally:
        db.close()


@app.get("/api/evidence")
async def list_evidence():
    """Lists saved video evidence artifacts and associated threat metadata."""
    evidence_dir = os.path.join(BASE_DIR, "evidence")
    if not os.path.exists(evidence_dir):
        return []

    items = []
    for fname in os.listdir(evidence_dir):
        if fname.endswith(".mp4"):
            fpath = os.path.join(evidence_dir, fname)
            size_bytes = os.path.getsize(fpath)
            ctime = os.path.getctime(fpath)

            # Look for metadata file
            meta_file = fname.replace(".mp4", ".json").replace("evidence_cam", "evidence_meta_")
            meta_path = os.path.join(evidence_dir, meta_file)

            meta = {}
            if os.path.exists(meta_path):
                try:
                    with open(meta_path, "r") as f:
                        meta = json.load(f)
                except Exception:
                    pass

            items.append({
                "filename": fname,
                "camera_id": meta.get("camera_id", 0),
                "camera_name": meta.get("camera_name", "Security Node"),
                "timestamp": meta.get("timestamp", ctime),
                "reasons": meta.get("reasons", ["Detección de amenaza"]),
                "size_bytes": size_bytes,
                "video_url": f"/api/evidence/stream/{fname}"
            })

    items.sort(key=lambda x: x["timestamp"], reverse=True)
    return items


@app.get("/api/evidence/stream/{filename}")
async def stream_evidence_video(filename: str):
    """Streams a saved MP4 evidence clip for inline web playback."""
    fpath = os.path.join(BASE_DIR, "evidence", filename)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Evidence clip not found")
    return FileResponse(fpath, media_type="video/mp4", filename=filename)


@app.delete("/api/evidence/{filename}")
async def delete_evidence_clip(filename: str):
    """Deletes an evidence clip MP4 and its associated JSON metadata file."""
    fpath = os.path.join(BASE_DIR, "evidence", filename)
    if os.path.exists(fpath):
        os.remove(fpath)

    meta_file = filename.replace(".mp4", ".json").replace("evidence_cam", "evidence_meta_")
    meta_path = os.path.join(BASE_DIR, "evidence", meta_file)
    if os.path.exists(meta_path):
        os.remove(meta_path)

    return {"status": "success", "message": f"Evidence clip {filename} deleted."}


class ThresholdsConfig(BaseModel):
    conf_threshold: float
    alert_threshold: float


@app.get("/api/config/thresholds", response_model=ThresholdsConfig)
async def get_thresholds_config():
    """Returns current detection and threat alert threshold values."""
    conf = detector.conf_threshold if detector else 0.25
    alert = behavior_engine.alert_threshold if behavior_engine else 0.70
    return ThresholdsConfig(conf_threshold=conf, alert_threshold=alert)


@app.post("/api/config/thresholds")
async def update_thresholds_config(config: ThresholdsConfig):
    """Updates detection confidence and alert thresholds live in runtime."""
    if detector:
        detector.conf_threshold = max(0.05, min(0.95, config.conf_threshold))
    if behavior_engine:
        behavior_engine.alert_threshold = max(0.10, min(0.95, config.alert_threshold))

    logger.info(f"AI Sensitivity Thresholds updated: conf={config.conf_threshold:.2f}, alert={config.alert_threshold:.2f}")
    return {"status": "success", "message": "Thresholds updated live", "thresholds": config}


@app.get("/api/reports/export")
async def export_audit_report():
    """Generates and downloads a CSV audit report of all recorded security incidents."""
    import csv
    import io

    evidence_dir = os.path.join(BASE_DIR, "evidence")
    output = io.StringIO()
    writer = csv.writer(output)

    # Write CSV Header
    writer.writerow([
        "TIMESTAMP_UTC",
        "DATE_TIME",
        "CAMERA_ID",
        "CAMERA_NAME",
        "THREAT_REASONS",
        "VIDEO_ARTIFACT_FILENAME"
    ])

    if os.path.exists(evidence_dir):
        for fname in os.listdir(evidence_dir):
            if fname.endswith(".mp4"):
                fpath = os.path.join(evidence_dir, fname)
                ctime = os.path.getctime(fpath)

                meta_file = fname.replace(".mp4", ".json").replace("evidence_cam", "evidence_meta_")
                meta_path = os.path.join(evidence_dir, meta_file)

                meta = {}
                if os.path.exists(meta_path):
                    try:
                        with open(meta_path, "r") as f:
                            meta = json.load(f)
                    except Exception:
                        pass

                ts = meta.get("timestamp", ctime)
                dt_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
                cam_id = meta.get("camera_id", 0)
                cam_name = meta.get("camera_name", "Security Node")
                reasons = " | ".join(meta.get("reasons", ["High Threat Alarm"]))

                writer.writerow([
                    ts,
                    dt_str,
                    cam_id,
                    cam_name,
                    reasons,
                    fname
                ])

    csv_content = output.getvalue()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=sent_ia_nel_audit_report_{int(time.time())}.csv"
        }
    )


@app.post("/api/config/roi")
async def update_roi_config(config: RoiConfig):
    """Updates RoI polygons and persists them to disk."""
    if behavior_engine is None:
        raise HTTPException(status_code=503, detail="Behavior Engine not ready.")
    
    behavior_engine.roi_polygons = config.roi_polygons
    
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(ROI_CONFIG_PATH, "w") as f:
        json.dump({"roi_polygons": config.roi_polygons}, f, indent=2)
        
    logger.info(f"Updated and saved {len(config.roi_polygons)} RoI polygons.")
    return {"status": "success", "message": "RoI updated"}


class StreamConfig(BaseModel):
    url: str

@app.post("/api/config/stream")
async def update_stream(config: StreamConfig):
    """Dynamically restarts the RTSP capture stream with a new source URL."""
    global rtsp_stream
    logger.info(f"Received request to change video source to: {config.url}")
    
    if rtsp_stream is not None:
        rtsp_stream.stop()
        
    rtsp_stream = RTSPStreamCapture(stream_url=config.url, reconnect_delay=2.0)
    rtsp_stream.start()
    
    logger.info(f"Stream hot-swapped to {config.url}")
    return {"status": "success", "message": f"Camera changed to {config.url}"}


@app.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    """High-speed WebSocket endpoint delivering frame-by-frame threat telemetry."""
    await manager.connect(websocket)
    try:
        while True:
            # Receive ping / keepalive or commands from frontend client
            data = await websocket.receive_text()
            # If client sends command like 'update_roi', we could handle it here
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


# Serve React Frontend Build (Production)
DIST_DIR = os.path.join(BASE_DIR, "frontend_react", "dist")
if os.path.exists(DIST_DIR):
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static")
else:
    logger.warning("React dist folder not found, static files not mounted.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
