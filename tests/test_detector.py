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
        category="weapon",
        sub_type="firearm",
        is_held=True
    )
    assert det.confidence == 0.85
    assert det.class_name == "pistol"
    assert det.category == "weapon"
    assert det.sub_type == "firearm"
    assert det.is_held is True
    assert det.bbox_normalized == (0.1, 0.1, 0.2, 0.2)


def test_determine_sub_type():
    """Tests subtype determination for firearms and bladed weapons."""
    detector = ThreatDetector.__new__(ThreatDetector)

    assert detector.determine_sub_type("pistol", "weapon", 50, 40) == "firearm"
    assert detector.determine_sub_type("rifle", "weapon", 120, 30) == "firearm"
    assert detector.determine_sub_type("knife", "weapon", 80, 20) == "bladed"
    assert detector.determine_sub_type("cuchillo", "weapon", 70, 15) == "bladed"
    assert detector.determine_sub_type("machete", "weapon", 110, 25) == "bladed"
    assert detector.determine_sub_type("person", "person", 50, 100) == "person"
    assert detector.determine_sub_type("car", "vehicle", 100, 80) == "vehicle"
