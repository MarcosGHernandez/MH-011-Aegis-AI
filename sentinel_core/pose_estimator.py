"""
Sentinel Edge AI Security System
Skeletal Keypoint Pose Estimator Component (COCO 17 Keypoints)
"""

import os
import logging
import torch
import numpy as np
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from ultralytics import YOLO

logger = logging.getLogger("sentinel.pose_estimator")


# Standard COCO 17 Keypoint Indices
KEYPOINT_NOSE = 0
KEYPOINT_LEFT_SHOULDER = 5
KEYPOINT_RIGHT_SHOULDER = 6
KEYPOINT_LEFT_ELBOW = 7
KEYPOINT_RIGHT_ELBOW = 8
KEYPOINT_LEFT_WRIST = 9
KEYPOINT_RIGHT_WRIST = 10
KEYPOINT_LEFT_HIP = 11
KEYPOINT_RIGHT_HIP = 12


@dataclass
class PersonPose:
    """Dataclass holding extracted skeletal keypoints for a single person.

    Attributes:
        keypoints: Array of shape (17, 3) where each row is (x, y, confidence).
        bbox: Person bounding box (x1, y1, x2, y2).
        confidence: Detection confidence of person.
    """
    keypoints: np.ndarray
    bbox: Tuple[float, float, float, float]
    confidence: float


class PoseEstimator:
    """Skeletal pose estimation engine utilizing YOLO-Pose.

    Attributes:
        model_path: Path to pose estimation weights.
        device: CUDA device index or 'cpu'.
        conf_threshold: Keypoint confidence threshold.
    """

    def __init__(self, model_path: str = "yolov8m-pose.pt", conf_threshold: float = 0.4, device: str = "0"):
        """Initializes PoseEstimator.

        Args:
            model_path: Path to YOLO-Pose weights.
            conf_threshold: Minimum keypoint confidence.
            device: Target device string.
        """
        self.conf_threshold = conf_threshold
        self.device = device if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading PoseEstimator model: {model_path} on device {self.device}")
        self.model = YOLO(model_path)

    @torch.inference_mode()
    def estimate(self, frame: np.ndarray) -> List[PersonPose]:
        """Extracts 17 COCO keypoints for all detected persons in frame.

        Args:
            frame: Input BGR image numpy array.

        Returns:
            List of PersonPose dataclass instances.
        """
        if frame is None or frame.size == 0:
            return []

        results = self.model.predict(
            source=frame,
            conf=self.conf_threshold,
            device=self.device,
            verbose=False,
            half=True if self.device != "cpu" else False
        )

        poses: List[PersonPose] = []
        if not results or len(results) == 0:
            return poses

        res = results[0]
        if res.keypoints is None or len(res.keypoints) == 0:
            return poses

        kpts_data = res.keypoints.data.cpu().numpy()  # (N, 17, 3)
        boxes_data = res.boxes.xyxy.cpu().numpy()     # (N, 4)
        confs_data = res.boxes.conf.cpu().numpy()     # (N,)

        for i in range(len(kpts_data)):
            kpts = kpts_data[i]
            b = boxes_data[i]
            conf = float(confs_data[i])

            bbox = (float(b[0]), float(b[1]), float(b[2]), float(b[3]))
            poses.append(PersonPose(keypoints=kpts, bbox=bbox, confidence=conf))

        return poses
