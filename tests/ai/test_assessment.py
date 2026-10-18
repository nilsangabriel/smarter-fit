"""Unit and regression tests for biomechanical posture assessment."""

import numpy as np
import pytest

try:
    from smarter_fit.ai.assessment import Posture, PostureAssessment
except ImportError:
    from assessment import Posture, PostureAssessment


def test_calculate_angle_right_angle():
    posture = Posture()
    # Right angle: (1, 0) -> (0, 0) -> (0, 1)
    a = [1.0, 0.0]
    b = [0.0, 0.0]
    c = [0.0, 1.0]
    angle = posture.calculate_angle(a, b, c)
    assert pytest.approx(angle, 0.01) == 90.0


def test_calculate_angle_straight_line():
    posture = Posture()
    # Straight line: (-1, 0) -> (0, 0) -> (1, 0)
    a = [-1.0, 0.0]
    b = [0.0, 0.0]
    c = [1.0, 0.0]
    angle = posture.calculate_angle(a, b, c)
    assert pytest.approx(angle, 0.01) == 180.0


def test_calculate_angle_acute():
    posture = Posture()
    # 45-degree angle
    a = [1.0, 0.0]
    b = [0.0, 0.0]
    c = [1.0, 1.0]
    angle = posture.calculate_angle(a, b, c)
    assert pytest.approx(angle, 0.01) == 45.0


def test_posture_assessment_unrecognized_exercise():
    assessor = PostureAssessment()
    # Blank black image with no person
    dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    feedback = assessor.get_landmarks(dummy_frame, "UnknownExercise")
    assert feedback[0] in ("Whole body not detected", "No pose landmarks detected")
