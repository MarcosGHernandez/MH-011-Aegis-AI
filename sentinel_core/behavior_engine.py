"""
Sentinel Edge AI Security System
Threat Behavior & Heuristic Analysis Engine
"""

import math
import logging
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from .detector import DetectionResult
from .pose_estimator import (
    PersonPose,
    KEYPOINT_LEFT_SHOULDER,
    KEYPOINT_RIGHT_SHOULDER,
    KEYPOINT_LEFT_ELBOW,
    KEYPOINT_RIGHT_ELBOW,
    KEYPOINT_LEFT_WRIST,
    KEYPOINT_RIGHT_WRIST
)

logger = logging.getLogger("sentinel.behavior_engine")


@dataclass
class ThreatEvaluation:
    """Dataclass containing threat evaluation output for a frame.

    Attributes:
        threat_level: Scaled float from 0.0 (Safe) to 1.0 (Critical Threat).
        is_alert_triggered: Boolean flag indicating if alert thresholds are exceeded.
        reasons: List of human readable strings explaining threat factors.
        detected_threats: List of associated DetectionResult objects.
        extended_arms_detected: Flag indicating horizontal arm extension aiming vector.
        roi_violation: Flag indicating intrusion into restricted polygon areas.
    """
    threat_level: float
    is_alert_triggered: bool
    reasons: List[str]
    detected_threats: List[DetectionResult]
    extended_arms_detected: bool
    roi_violation: bool


class BehaviorEngine:
    """Heuristic behavior analysis engine for industrial Edge security.

    Evaluates spatial relationship between detected weapon objects, skeletal body poses,
    and restricted region polygons (RoI).

    Attributes:
        environment_context: String flag ('general', 'kitchen', 'food_prep').
        roi_polygons: List of polygon vertex lists [(x1,y1), (x2,y2)...] normalized [0..1].
        alert_threshold: Minimum threat level score to fire alert (default 0.70).
    """

    def __init__(
        self,
        environment_context: str = "general",
        roi_polygons: Optional[List[List[Tuple[float, float]]]] = None,
        alert_threshold: float = 0.70
    ):
        """Initializes BehaviorEngine.

        Args:
            environment_context: Setting context ('general', 'kitchen').
            roi_polygons: Restricted region polygons in normalized coordinates.
            alert_threshold: Threat level threshold for alert triggering.
        """
        self.environment_context = environment_context
        self.roi_polygons = roi_polygons or []
        self.alert_threshold = alert_threshold

    def calculate_angle_3pts(
        self,
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        p3: Tuple[float, float]
    ) -> float:
        """Calculates angle at p2 formed by segment p1-p2 and p2-p3 in degrees.

        Args:
            p1: (x, y) point 1 (e.g. shoulder).
            p2: (x, y) vertex point (e.g. elbow).
            p3: (x, y) point 3 (e.g. wrist).

        Returns:
            Angle in degrees [0..180].
        """
        v1 = (p1[0] - p2[0], p1[1] - p2[1])
        v2 = (p3[0] - p2[0], p3[1] - p2[1])

        dot = v1[0] * v2[0] + v1[1] * v2[1]
        mag1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2)
        mag2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2)

        if mag1 == 0 or mag2 == 0:
            return 0.0

        cos_angle = max(-1.0, min(1.0, dot / (mag1 * mag2)))
        return math.degrees(math.acos(cos_angle))

    def is_arm_extended(self, pose: PersonPose, arm_side: str = "right") -> bool:
        """Verifies if an arm is extended horizontally aiming outwards (~180 degrees).

        Args:
            pose: PersonPose skeletal data.
            arm_side: 'left' or 'right'.

        Returns:
            Boolean True if arm is extended horizontally.
        """
        kpts = pose.keypoints
        if arm_side == "left":
            shoulder = kpts[KEYPOINT_LEFT_SHOULDER]
            elbow = kpts[KEYPOINT_LEFT_ELBOW]
            wrist = kpts[KEYPOINT_LEFT_WRIST]
        else:
            shoulder = kpts[KEYPOINT_RIGHT_SHOULDER]
            elbow = kpts[KEYPOINT_RIGHT_ELBOW]
            wrist = kpts[KEYPOINT_RIGHT_WRIST]

        # Require keypoint confidence > 0.3
        if shoulder[2] < 0.3 or elbow[2] < 0.3 or wrist[2] < 0.3:
            return False

        p1 = (shoulder[0], shoulder[1])
        p2 = (elbow[0], elbow[1])
        p3 = (wrist[0], wrist[1])

        angle = self.calculate_angle_3pts(p1, p2, p3)

        # Extended arm angle ~ 150 - 180 degrees
        is_straight = angle >= 145.0

        # Check horizontal vector alignment (small dy relative to dx)
        dx = abs(wrist[0] - shoulder[0])
        dy = abs(wrist[1] - shoulder[1])
        is_horizontal = dx > (1.2 * dy) if dy > 0 else True

        return is_straight and is_horizontal

    def is_point_in_polygon(self, point: Tuple[float, float], polygon: List[Tuple[float, float]]) -> bool:
        """Ray-casting algorithm to test point inclusion in polygon.

        Args:
            point: (x, y) point coordinates.
            polygon: List of (x, y) vertex points.

        Returns:
            True if point is inside polygon.
        """
        x, y = point
        inside = False
        n = len(polygon)
        p1x, p1y = polygon[0]
        for i in range(n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        return inside

    def check_roi_intrusion(self, detections: List[DetectionResult], poses: List[PersonPose]) -> bool:
        """Checks if any bounding box or keypoint falls inside configured RoI polygons.

        Args:
            detections: List of DetectionResult objects.
            poses: List of PersonPose objects.

        Returns:
            True if intrusion is detected.
        """
        if not self.roi_polygons:
            return False

        for det in detections:
            cx = (det.bbox_normalized[0] + det.bbox_normalized[2]) / 2.0
            cy = (det.bbox_normalized[1] + det.bbox_normalized[3]) / 2.0
            for poly in self.roi_polygons:
                if self.is_point_in_polygon((cx, cy), poly):
                    return True

        for pose in poses:
            for kpt in pose.keypoints:
                if kpt[2] > 0.4:
                    point = (kpt[0], kpt[1])
                    for poly in self.roi_polygons:
                        if self.is_point_in_polygon(point, poly):
                            return True

        return False

    def correlate_weapon_proximity(
        self,
        detections: List[DetectionResult],
        poses: List[PersonPose]
    ) -> None:
        """Correlates detected weapons with nearby person skeletal keypoints (wrists/hands).

        Tags detection.is_held = True if weapon is located near a person's wrist or body.
        """
        for det in detections:
            if getattr(det, "category", "") != "weapon":
                continue

            wx = (det.bbox_normalized[0] + det.bbox_normalized[2]) / 2.0
            wy = (det.bbox_normalized[1] + det.bbox_normalized[3]) / 2.0
            det.is_held = False

            for pose in poses:
                kpts = pose.keypoints
                # Check left wrist (idx 9) and right wrist (idx 10)
                l_wrist = kpts[KEYPOINT_LEFT_WRIST] if len(kpts) > KEYPOINT_LEFT_WRIST else None
                r_wrist = kpts[KEYPOINT_RIGHT_WRIST] if len(kpts) > KEYPOINT_RIGHT_WRIST else None

                wrist_near = False
                for wrist in [l_wrist, r_wrist]:
                    if wrist is not None and len(wrist) >= 3 and wrist[2] > 0.25:
                        dist = math.sqrt((wx - float(wrist[0])) ** 2 + (wy - float(wrist[1])) ** 2)
                        if dist < 0.20:
                            wrist_near = True
                            break

                # Also check bounding box overlap with person
                p_box = getattr(pose, "bbox_normalized", None)
                overlap = False
                if p_box:
                    # Check if weapon center is inside or immediately adjacent to person box
                    if (p_box[0] - 0.05 <= wx <= p_box[2] + 0.05 and
                        p_box[1] - 0.05 <= wy <= p_box[3] + 0.05):
                        overlap = True

                if wrist_near or overlap:
                    det.is_held = True
                    break

    def evaluate(self, detections: List[DetectionResult], poses: List[PersonPose]) -> ThreatEvaluation:
        """Evaluates overall threat level and generates alert metadata.

        Args:
            detections: Object detections from ThreatDetector.
            poses: Skeletal pose data from PoseEstimator.

        Returns:
            ThreatEvaluation dataclass instance.
        """
        base_threat = 0.0
        reasons = []
        extended_arms = False
        roi_violation = self.check_roi_intrusion(detections, poses)

        # 1. Correlate weapons with human hand/wrist keypoints
        self.correlate_weapon_proximity(detections, poses)

        # 2. Check arm extension in poses
        for pose in poses:
            if self.is_arm_extended(pose, "left") or self.is_arm_extended(pose, "right"):
                extended_arms = True
                break

        # 3. Object threat assessment - ONLY evaluate actual weapon detections
        weapon_detections = [d for d in detections if getattr(d, 'category', 'weapon') == 'weapon']

        if weapon_detections:
            held_weapons = [d for d in weapon_detections if getattr(d, 'is_held', False)]
            unheld_weapons = [d for d in weapon_detections if not getattr(d, 'is_held', False)]

            if held_weapons:
                max_conf = max(d.confidence for d in held_weapons)
                sub_type = getattr(held_weapons[0], 'sub_type', 'firearm')
                base_threat = max_conf * 0.85
                reasons.append(f"Active weapon in hand: {sub_type.upper()} (Confidence: {max_conf:.2f})")
            elif unheld_weapons:
                # If weapon is unheld (e.g. static furniture, tube or unattended weapon)
                max_unheld_conf = max(d.confidence for d in unheld_weapons)
                if max_unheld_conf >= 0.70:
                    base_threat = max_unheld_conf * 0.50
                    reasons.append(f"Unattended weapon object detected on surface (Confidence: {max_unheld_conf:.2f})")
                else:
                    # Suppress low-to-medium confidence static noise (tubes, furniture legs)
                    base_threat = 0.0

            # Contextual Filter: Reduce knife alert in kitchen/food environment if no aggressive arm vector
            for d in weapon_detections:
                if "knife" in d.class_name.lower() or "cuchillo" in d.class_name.lower():
                    if self.environment_context in ["kitchen", "food_prep"] and not extended_arms:
                        base_threat *= 0.3
                        reasons.append("Contextual Filter: Benign kitchen environment without aggressive aiming posture.")

        # 4. Aiming / Arm extension threat multiplier
        if extended_arms:
            if weapon_detections and any(getattr(d, 'is_held', False) for d in weapon_detections):
                base_threat = max(base_threat + 0.35, 0.95)
                reasons.append("Critical threat: Active weapon aiming posture (~180 deg) confirmed.")
            else:
                base_threat += 0.25
                reasons.append("Suspicious posture: Extended arm vector (~180 deg) detected.")

        # 5. RoI intrusion threat multiplier
        if roi_violation:
            base_threat += 0.25
            reasons.append("Restricted Zone (RoI) intrusion detected.")

        final_threat = float(max(0.0, min(1.0, base_threat)))
        is_alert = final_threat >= self.alert_threshold

        return ThreatEvaluation(
            threat_level=final_threat,
            is_alert_triggered=is_alert,
            reasons=reasons,
            detected_threats=detections,
            extended_arms_detected=extended_arms,
            roi_violation=roi_violation
        )
