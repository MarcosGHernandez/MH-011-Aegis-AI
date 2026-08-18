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
    """
    bbox: Tuple[float, float, float, float]
    bbox_normalized: Tuple[float, float, float, float]
    confidence: float
    class_id: int
    class_name: str
    category: str = "weapon"


WEAPON_KEYWORDS = {"gun", "pistol", "rifle", "knife", "weapon", "handgun", "firearm", "cuchillo", "arma", "revolver"}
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
        self.model = self._load_model(model_path)
        self.class_names = self.model.names if hasattr(self.model, "names") else {0: "weapon"}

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

            cat = self.categorize_label(cls_name)

            # Strict false positive filter: if categorized as 'other' (e.g. watch/wallet) or low conf weapon, skip
            if cat == "other":
                continue

            if cat == "weapon" and conf < 0.40:
                continue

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
                category=cat
            )
            detections.append(det)

        return detections
