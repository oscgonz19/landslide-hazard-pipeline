"""Tests for core analysis modules."""

import numpy as np
import pytest
from hazard_engine.core.classification import (
    fs_to_hazard_class,
    hazard_class_to_label,
    INVIAS_THRESHOLDS,
)
from hazard_engine.core.interpolation import idw_interpolate, reclassify_fs_to_hazard


class TestClassification:
    """Tests for hazard classification functions."""

    def test_fs_to_hazard_class_scalar(self):
        """Test single value classification."""
        assert fs_to_hazard_class(0.5) == 5  # Very High
        assert fs_to_hazard_class(1.0) == 5  # Very High (boundary)
        assert fs_to_hazard_class(1.1) == 4  # High
        assert fs_to_hazard_class(1.3) == 3  # Medium
        assert fs_to_hazard_class(1.7) == 2  # Low
        assert fs_to_hazard_class(2.5) == 1  # Very Low

    def test_fs_to_hazard_class_array(self):
        """Test array classification."""
        fs_values = np.array([0.8, 1.1, 1.4, 1.8, 2.5])
        expected = np.array([5, 4, 3, 2, 1])
        result = fs_to_hazard_class(fs_values)
        np.testing.assert_array_equal(result, expected)

    def test_hazard_class_to_label(self):
        """Test label generation."""
        assert hazard_class_to_label(5, "en") == "VERY HIGH"
        assert hazard_class_to_label(1, "en") == "VERY LOW"
        assert hazard_class_to_label(5, "es") == "MUY ALTA"


class TestInterpolation:
    """Tests for IDW interpolation."""

    def test_idw_interpolate_exact_points(self):
        """IDW should return exact values at sample points."""
        points = np.array([[0, 0], [1, 0], [0, 1]])
        values = np.array([1.0, 2.0, 3.0])

        xi, yi = np.meshgrid([0, 1], [0, 1])
        result = idw_interpolate(points, values, xi, yi, power=2, k_neighbors=3)

        # At exact points, values should be close to original
        assert abs(result[0, 0] - 1.0) < 0.01  # Point (0,0)
        assert abs(result[0, 1] - 2.0) < 0.01  # Point (1,0)
        assert abs(result[1, 0] - 3.0) < 0.01  # Point (0,1)

    def test_reclassify_fs_to_hazard(self):
        """Test reclassification of continuous FS to hazard classes."""
        fs_continuous = np.array([0.8, 1.1, 1.35, 1.75, 2.5])
        result = reclassify_fs_to_hazard(fs_continuous)

        expected = np.array([5, 4, 3, 2, 1], dtype=np.uint8)
        np.testing.assert_array_equal(result, expected)


class TestINVIASThresholds:
    """Tests for INVIAS threshold configuration."""

    def test_thresholds_structure(self):
        """Verify threshold dictionary structure."""
        assert "bins" in INVIAS_THRESHOLDS
        assert "classes" in INVIAS_THRESHOLDS
        assert "labels" in INVIAS_THRESHOLDS

    def test_thresholds_values(self):
        """Verify threshold values are correct."""
        bins = INVIAS_THRESHOLDS["bins"]
        assert bins[0] == 0
        assert bins[1] == 1.0
        assert bins[2] == 1.2
        assert bins[3] == 1.5
        assert bins[4] == 2.0
