"""
Data validation and normalization utilities.

These functions handle real-world data variability by:
- Auto-detecting and aligning CRS
- Finding ID/name columns with varying naming conventions
- Deriving missing fields from available data
- Converting geometries to expected types
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from typing import Tuple, List, Optional

from ..config import SiteConfig, DEFAULT_CONFIG
from ..core.classification import fs_to_hazard_class


def ensure_projected(
    corridor_gdf: gpd.GeoDataFrame,
    points_gdf: gpd.GeoDataFrame,
    target_epsg: Optional[int] = None,
) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """
    Ensure both GeoDataFrames are in a projected CRS (meters).

    IDW and distance-based operations require projected coordinates.
    If no target EPSG is specified, auto-detects appropriate UTM zone.

    Args:
        corridor_gdf: GeoDataFrame with corridor geometry
        points_gdf: GeoDataFrame with hazard points
        target_epsg: Target EPSG code (optional, auto-detects if None)

    Returns:
        Tuple of (corridor_gdf, points_gdf) in projected CRS
    """
    def _get_utm_epsg(gdf: gpd.GeoDataFrame) -> int:
        """Auto-detect UTM zone from geometry centroid."""
        centroid = gdf.unary_union.centroid
        lon, lat = centroid.x, centroid.y
        zone = int((lon + 180) / 6) + 1
        # Northern hemisphere: 326XX, Southern: 327XX
        return 32600 + zone if lat >= 0 else 32700 + zone

    # Determine target CRS
    if target_epsg is None:
        # Check if corridor already projected
        if corridor_gdf.crs and not corridor_gdf.crs.is_geographic:
            target_epsg = corridor_gdf.crs.to_epsg()
        else:
            # Auto-detect UTM
            ref_gdf = corridor_gdf if len(corridor_gdf) else points_gdf
            target_epsg = _get_utm_epsg(ref_gdf)

    # Reproject corridor if needed
    if corridor_gdf.crs is None or corridor_gdf.crs.is_geographic:
        corridor_gdf = corridor_gdf.to_crs(epsg=target_epsg)
        print(f"  Reprojected corridor to EPSG:{target_epsg}")

    # Align points to corridor CRS
    if points_gdf.crs != corridor_gdf.crs:
        points_gdf = points_gdf.to_crs(corridor_gdf.crs)
        print(f"  Aligned points to EPSG:{corridor_gdf.crs.to_epsg()}")

    return corridor_gdf, points_gdf


def ensure_id_column(
    gdf: gpd.GeoDataFrame,
    candidates: Optional[List[str]] = None,
    output_col: str = "ID",
) -> gpd.GeoDataFrame:
    """
    Ensure GeoDataFrame has a standardized ID column.

    Searches for ID-like columns using candidate names, or generates
    sequential IDs if none found.

    Args:
        gdf: Input GeoDataFrame
        candidates: List of candidate column names to search
        output_col: Name of output ID column

    Returns:
        GeoDataFrame with standardized ID column
    """
    if candidates is None:
        candidates = ["ID", "id", "point_id", "Sondeo", "SONDEO", "fid", "FID", "OBJECTID"]

    gdf = gdf.copy()

    # Find first matching candidate
    found = None
    for col in candidates:
        if col in gdf.columns:
            found = col
            break

    if found:
        gdf[output_col] = gdf[found]
    else:
        # Generate sequential IDs
        gdf[output_col] = np.arange(len(gdf))
        print(f"  Generated sequential IDs (no candidate columns found)")

    return gdf


def ensure_fs_min(
    gdf: gpd.GeoDataFrame,
    fs_field: str = "FS_min",
) -> gpd.GeoDataFrame:
    """
    Ensure Factor of Safety minimum field exists.

    If not present, calculates from all FS_* columns (minimum across
    different loading scenarios is the critical value).

    Args:
        gdf: Input GeoDataFrame
        fs_field: Name of FS_min field

    Returns:
        GeoDataFrame with FS_min column
    """
    if fs_field in gdf.columns:
        return gdf

    gdf = gdf.copy()

    # Find all FS columns
    fs_cols = [c for c in gdf.columns if c.upper().startswith("FS_") or c.upper().startswith("FS")]
    if not fs_cols:
        print(f"  Warning: No FS columns found, cannot derive {fs_field}")
        return gdf

    # Convert to numeric and compute minimum
    for col in fs_cols:
        gdf[col] = pd.to_numeric(gdf[col], errors="coerce")

    gdf[fs_field] = gdf[fs_cols].min(axis=1, skipna=True)
    print(f"  Derived {fs_field} from {len(fs_cols)} FS columns: {fs_cols}")

    return gdf


def ensure_hazard_class(
    gdf: gpd.GeoDataFrame,
    hazard_field: str = "hazard_class",
    fs_field: str = "FS_min",
    classification_field: Optional[str] = "CLASIFICACION",
) -> gpd.GeoDataFrame:
    """
    Ensure hazard class field exists.

    Derives from:
    1. Existing classification text field (if available)
    2. FS_min values using INVIAS thresholds

    Args:
        gdf: Input GeoDataFrame
        hazard_field: Name of output hazard class field
        fs_field: Name of Factor of Safety field
        classification_field: Name of text classification field (optional)

    Returns:
        GeoDataFrame with hazard_class column
    """
    if hazard_field in gdf.columns:
        return gdf

    gdf = gdf.copy()

    # Try to map from text classification first
    if classification_field and classification_field in gdf.columns:
        label_map = {
            "MUY BAJA": 1, "VERY LOW": 1,
            "BAJA": 2, "LOW": 2,
            "MEDIA": 3, "MEDIUM": 3,
            "ALTA": 4, "HIGH": 4,
            "MUY ALTA": 5, "VERY HIGH": 5,
        }
        gdf[hazard_field] = (
            gdf[classification_field]
            .astype(str)
            .str.upper()
            .str.strip()
            .map(label_map)
        )
        if gdf[hazard_field].notna().any():
            print(f"  Derived {hazard_field} from {classification_field}")
            return gdf

    # Derive from FS_min
    gdf = ensure_fs_min(gdf, fs_field)
    if fs_field in gdf.columns:
        gdf[hazard_field] = fs_to_hazard_class(gdf[fs_field])
        print(f"  Derived {hazard_field} from {fs_field} using INVIAS thresholds")

    return gdf


def validate_geometry_type(
    gdf: gpd.GeoDataFrame,
    expected_type: str = "Point",
    convert: bool = True,
    name: str = "",
) -> gpd.GeoDataFrame:
    """
    Validate and optionally convert geometry types.

    Args:
        gdf: Input GeoDataFrame
        expected_type: Expected geometry type ("Point", "Polygon", etc.)
        convert: If True, convert incompatible geometries (e.g., to centroids)
        name: Descriptive name for logging

    Returns:
        GeoDataFrame with validated/converted geometries
    """
    if len(gdf) == 0:
        return gdf

    actual_types = gdf.geometry.geom_type.unique().tolist()
    log_name = f" ({name})" if name else ""

    if expected_type in actual_types and len(actual_types) == 1:
        # All good
        return gdf

    if convert and expected_type == "Point":
        print(f"  Converting geometries{log_name} to centroids: {actual_types}")
        gdf = gdf.copy()
        gdf["geometry"] = gdf.geometry.centroid
        return gdf

    # Log warning but don't fail
    print(f"  Warning{log_name}: Expected {expected_type}, found {actual_types}")
    return gdf
