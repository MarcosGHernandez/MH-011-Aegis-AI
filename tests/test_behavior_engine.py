"""
MH-011 Aegis AI - BehaviorEngine & Threat Heuristics Unit Tests
"""

import pytest
from sentinel_core.behavior_engine import BehaviorEngine, ThreatEvaluation
from sentinel_core.detector import DetectionResult
from sentinel_core.pose_estimator import PersonPose, KEYPOINT_RIGHT_SHOULDER, KEYPOINT_RIGHT_ELBOW, KEYPOINT_RIGHT_WRIST


def test_calculate_angle_3pts():
    """Tests 3-point angle computation in degrees."""
    engine = BehaviorEngine()
    
    # 90 Degree Angle (Right triangle)
    p1 = (0.0, 1.0)
    p2 = (0.0, 0.0) # Vertex
    p3 = (1.0, 0.0)
    angle = engine.calculate_angle_3pts(p1, p2, p3)
    assert pytest.approx(angle, 0.1) == 90.0

    # 180 Degree Angle (Straight Line)
    p1 = (-1.0, 0.0)
    p2 = (0.0, 0.0) # Vertex
    p3 = (1.0, 0.0)
    angle_straight = engine.calculate_angle_3pts(p1, p2, p3)
    assert pytest.approx(angle_straight, 0.1) == 180.0


def test_is_point_in_polygon():
    """Tests ray-casting algorithm for point inclusion in restricted polygon (RoI)."""
    engine = BehaviorEngine()
    square_poly = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]

    # Point inside polygon
    assert engine.is_point_in_polygon((0.5, 0.5), square_poly) is True

    # Point outside polygon
    assert engine.is_point_in_polygon((0.1, 0.1), square_poly) is False
    assert engine.is_point_in_polygon((0.9, 0.5), square_poly) is False


def test_is_arm_extended():
    """Tests aggressive horizontal arm extension vector detection."""
    engine = BehaviorEngine()
    
    # Construct straight horizontal arm pose
    kpts = [[0.0, 0.0, 0.0] for _ in range(17)]
    kpts[KEYPOINT_RIGHT_SHOULDER] = [0.2, 0.3, 0.9] # Shoulder
    kpts[KEYPOINT_RIGHT_ELBOW]    = [0.4, 0.3, 0.9] # Elbow
    kpts[KEYPOINT_RIGHT_WRIST]    = [0.6, 0.3, 0.9] # Wrist (Straight out)

    pose = PersonPose(keypoints=kpts, bbox=(0.1, 0.1, 0.7, 0.9), confidence=0.95)
    assert engine.is_arm_extended(pose, "right") is True


def test_threat_evaluation_only_weapons_trigger_alert():
    """Tests that weapon category triggers threat score, while person/vehicle detections do not."""
    engine = BehaviorEngine(alert_threshold=0.70)

    person_det = DetectionResult(
        bbox=(0, 0, 10, 10),
        bbox_normalized=(0.1, 0.1, 0.5, 0.5),
        confidence=0.90,
        class_id=0,
        class_name="person",
        category="person"
    )

    vehicle_det = DetectionResult(
        bbox=(0, 0, 10, 10),
        bbox_normalized=(0.6, 0.6, 0.9, 0.9),
        confidence=0.88,
        class_id=2,
        class_name="car",
        category="vehicle"
    )

    # 1. Evaluation with ONLY Person and Vehicle -> Must be SAFE (threat_level < alert_threshold)
    eval_safe = engine.evaluate(detections=[person_det, vehicle_det], poses=[])
    assert eval_safe.is_alert_triggered is False
    assert eval_safe.threat_level < 0.70

    # 2. Evaluation WITH Weapon Detection -> Must Trigger ALERT
    weapon_det = DetectionResult(
        bbox=(0, 0, 10, 10),
        bbox_normalized=(0.2, 0.2, 0.4, 0.4),
        confidence=0.92,
        class_id=1,
        class_name="pistol",
        category="weapon"
    )

    eval_threat = engine.evaluate(detections=[person_det, weapon_det], poses=[])
    assert eval_threat.is_alert_triggered is True
    assert eval_threat.threat_level >= 0.70
