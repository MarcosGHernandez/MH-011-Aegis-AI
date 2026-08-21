"""
Sentinel Edge AI Security System
GPU Accelerated Object Threat Detector (TensorRT / PyTorch FP16)
"""

import os
import logging
import torch
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from ultralytics import YOLO

logger = logging.getLogger("sentinel.detector")


@dataclass
class DetectionResult:
    """Dataclass encapsulating a single object detection contract.

    Attributes:
        bbox: Bounding box in pixel coordinates (x1, y1, x2, y2).
        bbox_normalized: Normalized relative bounding box (x1, y1, x2, y2) in [0.0, 1.0].
        confidence: Detection confidence score [0.0, 1.0].
        class_id: Integer class identifier.
        class_name: Human readable label string.
        category: High level object category ('person', 'vehicle', 'weapon', 'other').
        sub_type: Specific threat subcategory ('firearm', 'bladed', 'vehicle', 'person', 'unknown').
        is_held: Flag indicating if the weapon is actively held by a person.
    """
    bbox: Tuple[float, float, float, float]
    bbox_normalized: Tuple[float, float, float, float]
    confidence: float
    class_id: int
    class_name: str
    category: str = "weapon"
    sub_type: str = "firearm"
    is_held: bool = False


FIREARM_KEYWORDS = {"gun", "pistol", "rifle", "handgun", "firearm", "revolver", "shotgun", "arma de fuego", "pistola", "fusil"}
BLADED_KEYWORDS = {"knife", "machete", "blade", "sword", "cuchillo", "navaja", "arma blanca", "daga", "punal"}
WEAPON_KEYWORDS = FIREARM_KEYWORDS | BLADED_KEYWORDS | {"weapon", "arma"}
VEHICLE_KEYWORDS = {"car", "truck", "bus", "motorcycle", "motorbike", "bicycle", "vehicle", "auto", "camion", "moto"}
PERSON_KEYWORDS = {"person", "persona", "human"}
BENIGN_KEYWORDS = {"watch", "handbag", "backpack", "suitcase", "cell phone", "reloj", "cartera", "bolsa", "wallet"}


class ThreatDetector:
    """High-performance TensorRT FP16 / PyTorch object threat detector.

    Encapsulates YOLO inference optimized for NVIDIA GPU Edge execution.

    Attributes:
        model_path: Path to .engine (TensorRT) or .pt (PyTorch) weights file.
        conf_threshold: Minimum confidence threshold.
        iou_threshold: NMS IOU threshold.
        device: CUDA device index or 'cpu'.
    """

    def __init__(
        self,
        model_path: str,
        conf_threshold: float = 0.40,
        iou_threshold: float = 0.45,
        device: str = "0"
    ):
        """Initializes the ThreatDetector module.

        Args:
            model_path: Path to TensorRT .engine or PyTorch .pt model file.
            conf_threshold: Minimum confidence threshold for detection.
            iou_threshold: Non-Maximum Suppression threshold.
            device: Target device ('0' for GPU 0, 'cpu' for fallback).
        """
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.device = device if torch.cuda.is_available() else "cpu"

        logger.info(f"Initializing ThreatDetector using device: {self.device}")
        self.model = self._load_model(self.model_path)
        self.class_names = self.model.names if hasattr(self.model, "names") else {}

    def _load_model(self, path: str) -> YOLO:
        """Loads YOLO model supporting TensorRT engine or PyTorch pt fallback.

        Args:
            path: Path to weights file.

        Returns:
            YOLO model instance.
        """
        if not os.path.exists(path) and not path.endswith(".pt"):
            logger.warning(f"Model weights file not found at: {path}, YOLO might attempt to download it.")

        is_engine = path.endswith(".engine")
        is_pt = path.endswith(".pt") or path.endswith(".onnx")

        if not (is_engine or is_pt):
            logger.warning(f"Unrecognized weights extension for {path}, attempting standard YOLO load...")

        logger.info(f"Loading weights (Engine mode: {is_engine}) from {path}")
        model = YOLO(path)
        return model

    def categorize_label(self, label: str) -> str:
        """Determines high level object category from label string."""
        lbl_lower = label.lower().strip()

        # Check Benign Accessories (watch, handbag, wallet, etc.) -> Ignore as weapon
        if any(b in lbl_lower for b in BENIGN_KEYWORDS):
            return "other"

        if any(p in lbl_lower for p in PERSON_KEYWORDS):
            return "person"

        if any(v in lbl_lower for v in VEHICLE_KEYWORDS):
            return "vehicle"

        if any(w in lbl_lower for w in WEAPON_KEYWORDS):
            return "weapon"

        # Default for custom single-class trained weapon detectors
        return "weapon"

    def determine_sub_type(self, label: str, cat: str, bw: float, bh: float) -> str:
        """Determines specific subtype (firearm, bladed, vehicle, person)."""
        lbl_lower = label.lower().strip()
        if cat == "person":
            return "person"
        if cat == "vehicle":
            return "vehicle"
        if cat == "weapon":
            if any(b in lbl_lower for b in BLADED_KEYWORDS):
                return "bladed"
            if any(f in lbl_lower for f in FIREARM_KEYWORDS):
                return "firearm"
            # Generic single-class 'weapon': infer by aspect ratio
            aspect = max(bw / bh, bh / bw) if bh > 0 and bw > 0 else 1.0
            return "bladed" if aspect > 2.8 else "firearm"
        return "unknown"

    @torch.inference_mode()
    def detect(self, frame: np.ndarray) -> List[DetectionResult]:
        """Runs object detection inference on a single BGR image frame.

        Args:
            frame: Input BGR image numpy array of shape (H, W, 3).

        Returns:
            List of DetectionResult dataclass instances.
        """
        if frame is None or frame.size == 0:
            return []

        h, w = frame.shape[:2]

        # Execute inference
        results = self.model.predict(
            source=frame,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            device=self.device,
            verbose=False,
            half=True if self.device != "cpu" else False
        )

        detections: List[DetectionResult] = []

        if not results or len(results) == 0:
            return detections

        res = results[0]
        boxes = res.boxes

        if boxes is None or len(boxes) == 0:
            return detections

        # Extract coordinates, scores, and class IDs
        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()
        clss = boxes.cls.cpu().numpy().astype(int)

        for i in range(len(clss)):
            x1, y1, x2, y2 = xyxy[i]
            conf = float(confs[i])
            cls_id = int(clss[i])
            cls_name = str(self.class_names.get(cls_id, "weapon"))

            bw = x2 - x1
            bh = y2 - y1

            # 1. Structural & Dimensional Noise Filtering
            if bw < 14 or bh < 14:
                continue

            aspect = max(bw / bh, bh / bw) if bh > 0 and bw > 0 else 1.0

            # Suppress extreme elongated artifacts (curtain tubes, table legs, wall edges)
            if aspect > 6.0 and conf < 0.70:
                continue

            # Suppress oversized boxes covering entire room borders
            if (bh / h) > 0.85 or (bw / w) > 0.85:
                continue

            cat = self.categorize_label(cls_name)

            # Strict false positive filter: if categorized as 'other' (e.g. watch/wallet) or low conf weapon, skip
            if cat == "other":
                continue

            if cat == "weapon" and conf < 0.40:
                continue

            sub_type = self.determine_sub_type(cls_name, cat, bw, bh)

            norm_x1 = max(0.0, min(1.0, float(x1 / w)))
            norm_y1 = max(0.0, min(1.0, float(y1 / h)))
            norm_x2 = max(0.0, min(1.0, float(x2 / w)))
            norm_y2 = max(0.0, min(1.0, float(y2 / h)))

            det = DetectionResult(
                bbox=(float(x1), float(y1), float(x2), float(y2)),
                bbox_normalized=(norm_x1, norm_y1, norm_x2, norm_y2),
                confidence=conf,
                class_id=cls_id,
                class_name=cls_name,
                category=cat,
                sub_type=sub_type,
                is_held=False
            )
            detections.append(det)

        return detections
