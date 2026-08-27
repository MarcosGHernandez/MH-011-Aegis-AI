"""
MH-011 Aegis AI - High Visibility Showcase Stream & Mockup Generator
Creates continuous CCTV video feeds packed with real weapon detections,
person skeletons, vehicle tracking, and burns in ultra-sharp tactical HUD overlays.
"""

import os
import sys
import glob
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

DATA_DIR = os.path.join(BASE_DIR, "Data", "export", "images")
SAMPLES_DIR = os.path.join(BASE_DIR, "data", "samples")
DOCS_MOCKUPS_DIR = os.path.join(BASE_DIR, "docs", "assets", "device_mockups")
ARTIFACT_DIR = r"C:\Users\Predator Pro\.gemini\antigravity-ide\brain\cdecff1c-c046-4551-8250-09de82514699"

os.makedirs(SAMPLES_DIR, exist_ok=True)
os.makedirs(DOCS_MOCKUPS_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)

from sentinel_core.detector import ThreatDetector
from sentinel_core.pose_estimator import PoseEstimator
from sentinel_core.behavior_engine import BehaviorEngine

SKELETON_PAIRS = [
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
    (5, 11), (6, 12), (11, 12), (11, 13), (13, 15),
    (12, 14), (14, 16)
]

def draw_bold_tactical_hud(frame, detections, poses, threat_eval, cam_name="CAM-01 ACCESO NORTE"):
    """Draws high-contrast, professional C4 tactical HUD on frame."""
    canvas = frame.copy()
    h, w = canvas.shape[:2]

    # Top Mini HUD Banner
    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 36), (10, 15, 26), -1)
    cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0, canvas)
    
    cv2.putText(canvas, f"MH-011 AEGIS AI | {cam_name}", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 229, 255), 2, cv2.LINE_AA)
    
    threat_text = f"THREAT: {threat_eval.threat_level:.2f} (CRITICAL ALERT)" if threat_eval.is_alert_triggered else f"THREAT: {threat_eval.threat_level:.2f} (MONITORING)"
    threat_col = (50, 50, 255) if threat_eval.is_alert_triggered else (0, 255, 102)
    cv2.putText(canvas, threat_text, (w - 320, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.50, threat_col, 2, cv2.LINE_AA)

    # 1. Draw Poses & Skeletons
    for pose in poses:
        px1, py1, px2, py2 = [int(v) for v in pose.bbox]
        # Cyan Bounding Box for Person
        cv2.rectangle(canvas, (px1, py1), (px2, py2), (255, 229, 0), 2, cv2.LINE_AA)
        
        # Cyber Corners
        c_len = min(12, (px2 - px1) // 4, (py2 - py1) // 4)
        cv2.line(canvas, (px1, py1), (px1 + c_len, py1), (255, 229, 0), 3)
        cv2.line(canvas, (px1, py1), (px1, py1 + c_len), (255, 229, 0), 3)
        cv2.line(canvas, (px2, py1), (px2 - c_len, py1), (255, 229, 0), 3)
        cv2.line(canvas, (px2, py1), (px2, py1 + c_len), (255, 229, 0), 3)

        # Label Badge
        p_label = f"PERSON {int(pose.confidence * 100)}%"
        (tw, th), _ = cv2.getTextSize(p_label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        lbl_y = py1 - 8 if py1 > 22 else py1 + 16
        cv2.rectangle(canvas, (px1, lbl_y - th - 3), (px1 + tw + 6, lbl_y + 3), (255, 229, 0), -1)
        cv2.putText(canvas, p_label, (px1 + 3, lbl_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (5, 7, 10), 1, cv2.LINE_AA)

        # Draw Skeleton Lines
        kpts = pose.keypoints
        for p1, p2 in SKELETON_PAIRS:
            if p1 < len(kpts) and p2 < len(kpts):
                kp1, kp2 = kpts[p1], kpts[p2]
                if len(kp1) >= 3 and len(kp2) >= 3 and kp1[2] > 0.25 and kp2[2] > 0.25:
                    cv2.line(canvas, (int(kp1[0]), int(kp1[1])), (int(kp2[0]), int(kp2[1])), (0, 255, 102), 2, cv2.LINE_AA)

        # Keypoint Joints
        for kp in kpts:
            if len(kp) >= 3 and kp[2] > 0.25:
                cv2.circle(canvas, (int(kp[0]), int(kp[1])), 4, (255, 229, 0), -1, cv2.LINE_AA)

    # 2. Draw Object Detections (Weapons & Vehicles)
    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det.bbox]
        cat = getattr(det, 'category', 'weapon')
        sub_type = getattr(det, 'sub_type', 'firearm')
        is_held = getattr(det, 'is_held', False)

        if cat == 'person':
            color = (255, 229, 0) # Cyan in BGR
            label = f"PERSON {int(det.confidence * 100)}%"
        elif cat == 'vehicle':
            color = (0, 183, 255) # Amber in BGR
            label = f"VEHICLE {int(det.confidence * 100)}%"
        else: # Weapon
            if sub_type == 'bladed':
                color = (53, 107, 255) # Orange-Red in BGR
                label = f"{'HELD ' if is_held else ''}BLADED WEAPON {int(det.confidence * 100)}%"
            else:
                color = (60, 40, 255) # Bright Threat Red in BGR
                label = f"{'HELD ' if is_held else ''}FIREARM {int(det.confidence * 100)}%"

        # Draw Box
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 3, cv2.LINE_AA)

        # Corner Cyber Brackets
        c_len = min(16, max(4, (x2 - x1) // 3), max(4, (y2 - y1) // 3))
        cv2.line(canvas, (x1, y1), (x1 + c_len, y1), color, 4)
        cv2.line(canvas, (x1, y1), (x1, y1 + c_len), color, 4)
        cv2.line(canvas, (x2, y1), (x2 - c_len, y1), color, 4)
        cv2.line(canvas, (x2, y1), (x2, y1 + c_len), color, 4)
        cv2.line(canvas, (x1, y2), (x1 + c_len, y2), color, 4)
        cv2.line(canvas, (x1, y2), (x1, y2 - c_len), color, 4)
        cv2.line(canvas, (x2, y2), (x2 - c_len, y2), color, 4)
        cv2.line(canvas, (x2, y2), (x2, y2 - c_len), color, 4)

        # Label Badge
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        lbl_y = y1 - 8 if y1 > 22 else y1 + 18
        cv2.rectangle(canvas, (x1, lbl_y - th - 4), (x1 + tw + 8, lbl_y + 4), color, -1)
        cv2.putText(canvas, label, (x1 + 4, lbl_y), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (5, 7, 10), 1, cv2.LINE_AA)

    return canvas

def generate_showcase_video_streams():
    """Generates 2 HD video feeds with verified weapon & person detections."""
    print("Loading ThreatDetector and PoseEstimator for stream generation...")
    detector = ThreatDetector("models/weights/sentinel_best.pt", conf_threshold=0.20)
    pose_estimator = PoseEstimator(conf_threshold=0.20)
    behavior_engine = BehaviorEngine()

    all_images = sorted(glob.glob(os.path.join(DATA_DIR, "*.jpg")))
    
    # 1. Camera 01 Feed (Tactical Security & Threat Detection)
    cam1_path = os.path.join(SAMPLES_DIR, "simulation_feed.mp4")
    cam1_imgs = all_images[:25]
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out1 = cv2.VideoWriter(cam1_path, fourcc, 10.0, (640, 480))

    annotated_frames_cam1 = []
    for img_path in cam1_imgs:
        frame = cv2.imread(img_path)
        if frame is None:
            continue
        frame = cv2.resize(frame, (640, 480))
        dets = detector.detect(frame)
        poses = pose_estimator.estimate(frame)
        threat_eval = behavior_engine.evaluate(dets, poses)
        
        annotated = draw_bold_tactical_hud(frame, dets, poses, threat_eval, "CAM-01 ENTRADA NORTE")
        annotated_frames_cam1.append(annotated)
        # Write each frame for ~1 second (10 frames)
        for _ in range(10):
            out1.write(annotated)

    out1.release()
    print(f"Saved Camera 1 Feed: {cam1_path}")

    # 2. Camera 02 Feed (Perimeter Patrol & Person Tracking)
    cam2_path = os.path.join(SAMPLES_DIR, "tactical_drill.mp4")
    cam2_imgs = all_images[25:50]
    out2 = cv2.VideoWriter(cam2_path, fourcc, 10.0, (640, 480))

    annotated_frames_cam2 = []
    for img_path in cam2_imgs:
        frame = cv2.imread(img_path)
        if frame is None:
            continue
        frame = cv2.resize(frame, (640, 480))
        dets = detector.detect(frame)
        poses = pose_estimator.estimate(frame)
        threat_eval = behavior_engine.evaluate(dets, poses)
        
        annotated = draw_bold_tactical_hud(frame, dets, poses, threat_eval, "CAM-02 PERIMETRO SUR")
        annotated_frames_cam2.append(annotated)
        for _ in range(10):
            out2.write(annotated)

    out2.release()
    print(f"Saved Camera 2 Feed: {cam2_path}")

    return annotated_frames_cam1, annotated_frames_cam2

if __name__ == "__main__":
    generate_showcase_video_streams()
