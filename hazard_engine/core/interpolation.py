"""
Inverse Distance Weighting (IDW) interpolation module.

This module implements spatial interpolation of continuous Factor of Safety (FS)
values, following INVIAS methodology. The key insight is to interpolate the
continuous FS field first, then reclassify to discrete hazard classes - this
produces smoother, more defensible hazard surfaces than interpolating categories.
"""

import numpy as np
from scipy.spatial import cKDTree
from rasterio.transform import from_bounds
from rasterio.features import geometry_mask
from typing import Tuple, Optional
import geopandas as gpd

from ..config import INVIAS_THRESHOLDS, SiteConfig, DEFAULT_CONFIG


def idw_interpolate(
    points: np.ndarray,
    values: np.ndarray,
    xi: np.ndarray,
    yi: np.ndarray,
    power: float = 2.0,
    k_neighbors: int = 10,
) -> np.ndarray:
    """
    Inverse Distance Weighting interpolation.

    IDW is recommended by INVIAS for geotechnical hazard mapping as it:
    - Preserves exact values at sample points
    - Produces smooth transitions between zones
    - Is computationally efficient for moderate datasets

    Args:
        points: Array of shape (N, 2) with [x, y] coordinates of sample points
        values: Array of shape (N,) with values to interpolate (e.g., FS_min)
        xi: 2D meshgrid of x-coordinates for output grid
        yi: 2D meshgrid of y-coordinates for output grid
        power: Distance weighting exponent (default=2, inverse square law)
        k_neighbors: Number of nearest neighbors to use (default=10)

    Returns:
        2D array of interpolated values with shape matching xi/yi
    """
    # Build KD-tree for efficient nearest neighbor queries
    tree = cKDTree(points)

    # Query k nearest neighbors for each grid point
    query_points = np.column_stack([xi.ravel(), yi.ravel()])
    k = min(k_neighbors, len(points))
    distances, indices = tree.query(query_points, k=k)

    # Avoid division by zero (exact point matches)
    distances = np.maximum(distances, 1e-10)

    # Calculate IDW weights: w_i = 1 / d_i^p
    weights = 1.0 / (distances ** power)
    weights_normalized = weights / weights.sum(axis=1)[:, np.newaxis]

    # Compute weighted average
    interpolated = np.sum(weights_normalized * values[indices], axis=1)

    return interpolated.reshape(xi.shape)


def reclassify_fs_to_hazard(
    fs_continuous: np.ndarray,
    thresholds: Optional[dict] = None,
) -> np.ndarray:
    """
    Reclassify continuous Factor of Safety values to discrete hazard classes.

    Uses INVIAS thresholds by default:
        FS <= 1.0  -> 5 (Very High hazard)
        1.0 < FS <= 1.2 -> 4 (High)
        1.2 < FS <= 1.5 -> 3 (Medium)
        1.5 < FS <= 2.0 -> 2 (Low)
        FS > 2.0  -> 1 (Very Low)

    Args:
        fs_continuous: Array of continuous FS values
        thresholds: Custom threshold dict with 'bins' and 'classes' keys

    Returns:
        Array of discrete hazard classes (uint8, values 1-5)
    """
    if thresholds is None:
        thresholds = INVIAS_THRESHOLDS

    bins = thresholds["bins"]
    classes = thresholds["classes"]

    # np.digitize returns index of bin (1-indexed with right=True)
    indices = np.digitize(fs_continuous, bins, right=True)

    # Map bin indices to hazard classes
    hazard = np.zeros_like(fs_continuous, dtype=np.uint8)
    for i, hazard_class in enumerate(classes, start=1):
        mask = indices == i
        hazard[mask] = hazard_class

    return hazard


def generate_hazard_raster(
    points_gdf: gpd.GeoDataFrame,
    corridor_gdf: gpd.GeoDataFrame,
    config: Optional[SiteConfig] = None,
    fs_field: str = "FS_min",
) -> Tuple[np.ndarray, any, Tuple[float, float, float, float]]:
    """
    Generate hazard raster by interpolating FS field and reclassifying.

    This is the main rasterization function that:
    1. Creates a buffered analysis area around the corridor
    2. Builds an interpolation grid at specified resolution
    3. Performs IDW interpolation of continuous FS values
    4. Reclassifies to discrete hazard classes using INVIAS thresholds
    5. Masks areas outside the corridor buffer

    Args:
        points_gdf: GeoDataFrame with hazard points (must have geometry and fs_field)
        corridor_gdf: GeoDataFrame with corridor geometry
        config: Site configuration (uses DEFAULT_CONFIG if None)
        fs_field: Name of Factor of Safety column to interpolate

    Returns:
        Tuple of (hazard_raster, rasterio_transform, bounds)
        - hazard_raster: 2D uint8 array with hazard classes (0=nodata, 1-5=hazard)
        - transform: Affine transform for georeferencing
        - bounds: (xmin, ymin, xmax, ymax) tuple
    """
    if config is None:
        config = DEFAULT_CONFIG

    # Validate input
    if fs_field not in points_gdf.columns:
        raise ValueError(f"Field '{fs_field}' not found in points. "
                        f"Available: {list(points_gdf.columns)}")

    # Create buffered analysis area
    corridor_union = corridor_gdf.unary_union
    analysis_area = corridor_union.buffer(config.buffer_distance)
    xmin, ymin, xmax, ymax = analysis_area.bounds

    # Calculate grid dimensions
    resolution = config.raster_resolution
    width = max(1, int(np.ceil((xmax - xmin) / resolution)))
    height = max(1, int(np.ceil((ymax - ymin) / resolution)))

    # Create interpolation grid
    x = np.linspace(xmin, xmax, width)
    y = np.linspace(ymin, ymax, height)
    xi, yi = np.meshgrid(x, y)

    # Extract point coordinates and values
    coords = np.array([
        (geom.x, geom.y) if geom.geom_type == "Point"
        else (geom.centroid.x, geom.centroid.y)
        for geom in points_gdf.geometry
    ])
    fs_values = points_gdf[fs_field].astype(float).values

    # Filter invalid values
    valid_mask = ~np.isnan(fs_values)
    if not np.any(valid_mask):
        raise ValueError(f"No valid values in '{fs_field}'")

    coords_valid = coords[valid_mask]
    fs_valid = fs_values[valid_mask]

    # Perform IDW interpolation on continuous FS values
    fs_interpolated = idw_interpolate(
        coords_valid, fs_valid, xi, yi,
        power=config.idw_power,
        k_neighbors=config.idw_neighbors
    )

    # Create spatial mask (exclude areas outside corridor buffer)
    transform = from_bounds(xmin, ymin, xmax, ymax, width, height)
    spatial_mask = geometry_mask(
        [analysis_area], transform=transform,
        out_shape=(height, width), invert=True
    )
    fs_interpolated[~spatial_mask] = np.nan

    # Reclassify to hazard classes
    hazard_raster = np.zeros_like(fs_interpolated, dtype=np.uint8)
    valid_pixels = ~np.isnan(fs_interpolated)
    if np.any(valid_pixels):
        hazard_raster[valid_pixels] = reclassify_fs_to_hazard(
            fs_interpolated[valid_pixels]
        )

    return hazard_raster, transform, (xmin, ymin, xmax, ymax)
