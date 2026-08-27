"""
MH-011 Aegis AI - Real Dataset Inference & Forensics Capture Generator
Runs live ThreatDetector and PoseEstimator on training/test dataset images
and renders authentic C4 HUD overlays for technical evidence demonstration.
"""

import os
import sys
import glob
import cv2
import numpy as np
import torch
import shutil

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sentinel_core.detector import ThreatDetector
from sentinel_core.pose_estimator import PoseEstimator
from sentinel_core.behavior_engine import BehaviorEngine
DATA_DIR = os.path.join(BASE_DIR, "Data", "export", "images")
OUTPUT_DIR = os.path.join(BASE_DIR, "docs", "assets", "real_inferences")
ARTIFACT_DIR = r"C:\Users\Predator Pro\.gemini\antigravity-ide\brain\cdecff1c-c046-4551-8250-09de82514699"

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)

# COCO Skeleton Connection Pairs
SKELETON_PAIRS = [
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
    (5, 11), (6, 12), (11, 12), (11, 13), (13, 15),
    (12, 14), (14, 16)
]

def draw_tactical_hud(img, detections, poses, threat_eval, frame_title="CAM-01 SEC-ENTRY"):
    """Renders authentic C4 tactical HUD overlay on real image."""
    h, w = img.shape[:2]
    canvas = img.copy()

    # 1. Top HUD Status Bar
    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 42), (15, 23, 42), -1)
    cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0, canvas)
    
    cv2.putText(canvas, f"MH-011 AEGIS AI | {frame_title}", (12, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 229, 255), 2)
    
    status_text = "THREAT LEVEL: CRITICAL (SIREN ACTIVE)" if threat_eval.is_alert_triggered else "STATUS: SECURE MONITORING"
    status_color = (42, 42, 255) if threat_eval.is_alert_triggered else (0, 255, 102)
    cv2.putText(canvas, status_text, (w - 380, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.55, status_color, 2)

    # 2. Draw Skeletons for detected persons
    for pose in poses:
        kpts = pose.keypoints
        # Lines
        for p1, p2 in SKELETON_PAIRS:
            if p1 < len(kpts) and p2 < len(kpts):
                kp1, kp2 = kpts[p1], kpts[p2]
                if kp1[2] > 0.3 and kp2[2] > 0.3:
                    pt1 = (int(kp1[0]), int(kp1[1]))
                    pt2 = (int(kp2[0]), int(kp2[1]))
                    cv2.line(canvas, pt1, pt2, (0, 255, 102), 2, cv2.LINE_AA)
        
        # Dots
        for kp in kpts:
            if kp[2] > 0.3:
                cv2.circle(canvas, (int(kp[0]), int(kp[1])), 4, (0, 229, 255), -1, cv2.LINE_AA)

    # 3. Draw Detections
    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det.bbox]
        cat = getattr(det, 'category', 'weapon')
        sub_type = getattr(det, 'sub_type', 'firearm')
        is_held = getattr(det, 'is_held', False)

        if cat == 'person':
            color = (255, 229, 0) # Cyan in BGR is (255, 229, 0)
            label = f"PERSON {int(det.confidence*100)}%"
        elif cat == 'vehicle':
            color = (0, 183, 255) # Amber/Yellow in BGR
            label = f"VEHICLE {int(det.confidence*100)}%"
        else: # Weapon
            if sub_type == 'bladed':
                color = (53, 107, 255) # Orange-Red in BGR
                label = f"{'HELD ' if is_held else ''}BLADED WEAPON {int(det.confidence*100)}%"
            else:
                color = (75, 42, 255) # Red in BGR
                label = f"{'HELD ' if is_held else ''}FIREARM {int(det.confidence*100)}%"

        # Box & Corners
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)
        corner_len = min(14, max(4, (x2 - x1) // 4), max(4, (y2 - y1) // 4))
        # Top-left
        cv2.line(canvas, (x1, y1), (x1 + corner_len, y1), color, 3)
        cv2.line(canvas, (x1, y1), (x1, y1 + corner_len), color, 3)
        # Top-right
        cv2.line(canvas, (x2, y1), (x2 - corner_len, y1), color, 3)
        cv2.line(canvas, (x2, y1), (x2, y1 + corner_len), color, 3)
        # Bottom-left
        cv2.line(canvas, (x1, y2), (x1 + corner_len, y2), color, 3)
        cv2.line(canvas, (x1, y2), (x1, y2 - corner_len), color, 3)
        # Bottom-right
        cv2.line(canvas, (x2, y2), (x2 - corner_len, y2), color, 3)
        cv2.line(canvas, (x2, y2), (x2, y2 - corner_len), color, 3)

        # Label background
        label_y = y1 - 8 if y1 > 25 else y1 + 18
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(canvas, (x1, label_y - th - 4), (x1 + tw + 6, label_y + 4), color, -1)
        cv2.putText(canvas, label, (x1 + 3, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (5, 7, 10), 1, cv2.LINE_AA)

    # 4. Bottom Info HUD
    bot_overlay = canvas.copy()
    cv2.rectangle(bot_overlay, (0, h - 28), (w, h), (15, 23, 42), -1)
    cv2.addWeighted(bot_overlay, 0.85, canvas, 0.15, 0, canvas)
    
    reasons_str = " | ".join(threat_eval.reasons) if threat_eval.reasons else "Normal telemetry activity"
    cv2.putText(canvas, f"TELEMETRY: {reasons_str[:90]}", (12, h - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1, cv2.LINE_AA)

    return canvas

def main():
    print("Loading ThreatDetector and PoseEstimator...")
    engine_weights = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.engine")
    pt_weights = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.pt")
    weights = engine_weights if os.path.exists(engine_weights) else pt_weights

    detector = ThreatDetector(model_path=weights, conf_threshold=0.35)
    pose_estimator = PoseEstimator()
    behavior_engine = BehaviorEngine(alert_threshold=0.65)

    image_files = sorted(glob.glob(os.path.join(DATA_DIR, "*.jpg")))[:15]
    print(f"Found {len(image_files)} sample dataset images in {DATA_DIR}")

    generated_files = []

    for idx, img_path in enumerate(image_files):
        frame = cv2.imread(img_path)
        if frame is None:
            continue

        # Run Real AI Pipeline
        dets = detector.detect(frame)
        poses = pose_estimator.estimate(frame)
        threat_eval = behavior_engine.evaluate(dets, poses)

        # Render tactical HUD
        annotated = draw_tactical_hud(
            frame, dets, poses, threat_eval, 
            frame_title=f"REAL-INFERENCE-NODE-0{idx+1} [720p HD]"
        )

        out_name = f"real_inference_evidence_0{idx+1}.jpg"
        out_path = os.path.join(OUTPUT_DIR, out_name)
        artifact_out_path = os.path.join(ARTIFACT_DIR, out_name)

        cv2.imwrite(out_path, annotated)
        cv2.imwrite(artifact_out_path, annotated)
        print(f"Saved real inference: {out_name} (Detections: {len(dets)}, Poses: {len(poses)}, Threat Score: {threat_eval.threat_level:.2f})")
        generated_files.append((out_name, len(dets), len(poses), threat_eval.threat_level))

    print(f"Successfully generated {len(generated_files)} real dataset inference images!")

if __name__ == "__main__":
    main()
