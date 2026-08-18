"""
MH-011 Aegis AI - ThreatDetector & False Positive Filter Unit Tests
"""

import pytest
import numpy as np
from sentinel_core.detector import ThreatDetector, DetectionResult, WEAPON_KEYWORDS, VEHICLE_KEYWORDS, PERSON_KEYWORDS, BENIGN_KEYWORDS


def test_categorize_label():
    """Tests label categorization logic for person, vehicle, weapon, and benign accessories."""
    detector = ThreatDetector.__new__(ThreatDetector)

    # Person tests
    assert detector.categorize_label("person") == "person"
    assert detector.categorize_label("Persona") == "person"
    assert detector.categorize_label("human") == "person"

    # Vehicle tests
    assert detector.categorize_label("car") == "vehicle"
    assert detector.categorize_label("truck") == "vehicle"
    assert detector.categorize_label("motorcycle") == "vehicle"
    assert detector.categorize_label("bus") == "vehicle"

    # Weapon tests
    assert detector.categorize_label("gun") == "weapon"
    assert detector.categorize_label("pistol") == "weapon"
    assert detector.categorize_label("rifle") == "weapon"
    assert detector.categorize_label("knife") == "weapon"
    assert detector.categorize_label("cuchillo") == "weapon"

    # Benign Accessories (Watches, Purses, Phones) -> Must be categorized as 'other'
    assert detector.categorize_label("watch") == "other"
    assert detector.categorize_label("handbag") == "other"
    assert detector.categorize_label("cell phone") == "other"
    assert detector.categorize_label("reloj") == "other"
    assert detector.categorize_label("cartera") == "other"
    assert detector.categorize_label("wallet") == "other"


def test_detection_result_dataclass():
    """Tests DetectionResult data structure instantiation."""
    det = DetectionResult(
        bbox=(100.0, 100.0, 200.0, 200.0),
        bbox_normalized=(0.1, 0.1, 0.2, 0.2),
        confidence=0.85,
        class_id=0,
        class_name="pistol",
        category="weapon"
    )
    assert det.confidence == 0.85
    assert det.class_name == "pistol"
    assert det.category == "weapon"
    assert det.bbox_normalized == (0.1, 0.1, 0.2, 0.2)
