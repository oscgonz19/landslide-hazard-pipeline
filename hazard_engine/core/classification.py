"""
Hazard classification module following INVIAS/SGC standards.

The Factor of Safety (FS) is a dimensionless ratio that expresses the
relationship between resisting forces and driving forces on a slope:

    FS = Resisting Forces / Driving Forces

Where:
    FS < 1.0  -> Slope is unstable (driving > resisting)
    FS = 1.0  -> Slope is at critical equilibrium
    FS > 1.0  -> Slope is stable (resisting > driving)

The INVIAS (Instituto Nacional de Vías - Colombian Road Institute) defines
standardized thresholds for translating FS values to hazard classes:

| FS Range      | Hazard Class | Level      | Action Required                  |
|---------------|--------------|------------|----------------------------------|
| FS <= 1.0     | 5            | VERY HIGH  | Immediate intervention           |
| 1.0 < FS <= 1.2 | 4          | HIGH       | Priority stabilization           |
| 1.2 < FS <= 1.5 | 3          | MEDIUM     | Engineering measures needed      |
| 1.5 < FS <= 2.0 | 2          | LOW        | Routine monitoring               |
| FS > 2.0      | 1            | VERY LOW   | Standard maintenance             |
"""

import numpy as np
import pandas as pd
from typing import Union, Optional

# Re-export from config for convenience
from ..config import INVIAS_THRESHOLDS, HAZARD_COLORS


def fs_to_hazard_class(
    fs_value: Union[float, np.ndarray, pd.Series],
    thresholds: Optional[dict] = None,
) -> Union[int, np.ndarray]:
    """
    Convert Factor of Safety value(s) to hazard class(es).

    Args:
        fs_value: Single FS value, numpy array, or pandas Series
        thresholds: Custom threshold dict (uses INVIAS defaults if None)

    Returns:
        Hazard class (1-5) or array of classes
    """
    if thresholds is None:
        thresholds = INVIAS_THRESHOLDS

    # Handle scalar input
    if isinstance(fs_value, (int, float)):
        if pd.isna(fs_value):
            return np.nan
        if fs_value <= 1.0:
            return 5
        elif fs_value <= 1.2:
            return 4
        elif fs_value <= 1.5:
            return 3
        elif fs_value <= 2.0:
            return 2
        else:
            return 1

    # Handle array/Series input
    fs_arr = np.asarray(fs_value)
    bins = thresholds["bins"]
    classes = thresholds["classes"]

    indices = np.digitize(fs_arr, bins, right=True)
    result = np.zeros_like(fs_arr, dtype=float)

    for i, hazard_class in enumerate(classes, start=1):
        mask = indices == i
        result[mask] = hazard_class

    # Preserve NaN values
    result[np.isnan(fs_arr)] = np.nan

    return result


def hazard_class_to_label(
    hazard_class: int,
    language: str = "en",
    thresholds: Optional[dict] = None,
) -> str:
    """
    Convert hazard class number to human-readable label.

    Args:
        hazard_class: Hazard class (1-5)
        language: "en" for English, "es" for Spanish
        thresholds: Custom threshold dict (uses INVIAS defaults if None)

    Returns:
        Hazard level label (e.g., "VERY HIGH" or "MUY ALTA")
    """
    if thresholds is None:
        thresholds = INVIAS_THRESHOLDS

    labels_key = "labels_es" if language == "es" else "labels"
    labels = thresholds.get(labels_key, thresholds["labels"])

    return labels.get(hazard_class, "UNKNOWN")


def get_hazard_color(hazard_class: int) -> str:
    """
    Get SGC-standard color for hazard class.

    Args:
        hazard_class: Hazard class (1-5)

    Returns:
        Hex color code (e.g., "#d7191c" for Very High)
    """
    return HAZARD_COLORS.get(hazard_class, "#808080")


def classify_critical_points(
    gdf,
    fs_field: str = "FS_min",
    critical_threshold: float = 1.0,
) -> tuple:
    """
    Identify critical points requiring immediate intervention.

    Args:
        gdf: GeoDataFrame with hazard points
        fs_field: Name of Factor of Safety field
        critical_threshold: FS value below which points are critical

    Returns:
        Tuple of (critical_gdf, non_critical_gdf)
    """
    if fs_field not in gdf.columns:
        raise ValueError(f"Field '{fs_field}' not found in GeoDataFrame")

    mask_critical = gdf[fs_field] < critical_threshold
    critical_gdf = gdf[mask_critical].copy()
    non_critical_gdf = gdf[~mask_critical].copy()

    return critical_gdf, non_critical_gdf


def summarize_hazard_distribution(
    gdf,
    hazard_field: str = "hazard_class",
    language: str = "en",
) -> pd.DataFrame:
    """
    Generate summary statistics of hazard distribution.

    Args:
        gdf: GeoDataFrame with hazard points or zones
        hazard_field: Name of hazard class field
        language: "en" or "es" for labels

    Returns:
        DataFrame with columns: hazard_class, label, count, percentage
    """
    if hazard_field not in gdf.columns:
        raise ValueError(f"Field '{hazard_field}' not found")

    distribution = gdf[hazard_field].value_counts().sort_index()
    total = len(gdf)

    records = []
    for hazard_class, count in distribution.items():
        records.append({
            "hazard_class": hazard_class,
            "label": hazard_class_to_label(hazard_class, language),
            "count": count,
            "percentage": (count / total) * 100,
            "color": get_hazard_color(hazard_class),
        })

    return pd.DataFrame(records)
