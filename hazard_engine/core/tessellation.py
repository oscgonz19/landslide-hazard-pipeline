"""
Voronoi tessellation module for hazard zonation.

Voronoi diagrams partition space into regions where each region contains
all points closer to one sample point than any other. This is useful for
hazard zonation because it:
- Creates non-overlapping hazard zones
- Assigns each location to its nearest measured point
- Produces polygons suitable for GIS analysis and reporting

The key implementation detail is the use of "phantom points" at the bounding
box corners to ensure all Voronoi cells are closed (finite) at the edges.
Without this, boundary cells would extend to infinity and cause clipping issues.
"""

import numpy as np
import geopandas as gpd
from scipy.spatial import Voronoi
from shapely.geometry import Polygon
from typing import Optional, List

from ..config import SiteConfig, DEFAULT_CONFIG


def create_voronoi_zones(
    points_gdf: gpd.GeoDataFrame,
    corridor_gdf: gpd.GeoDataFrame,
    config: Optional[SiteConfig] = None,
    hazard_field: str = "hazard_class",
    fs_field: str = "FS_min",
    id_field: str = "ID",
) -> gpd.GeoDataFrame:
    """
    Create Voronoi polygons for hazard zonation, clipped to corridor buffer.

    This function implements a robust Voronoi tessellation that:
    1. Adds "phantom points" at bounding box corners to close boundary cells
    2. Computes Voronoi diagram using scipy.spatial.Voronoi
    3. Extracts only regions for real (non-phantom) points
    4. Clips each region to the corridor buffer
    5. Transfers hazard attributes from points to polygons

    Args:
        points_gdf: GeoDataFrame with hazard points (Point geometry)
        corridor_gdf: GeoDataFrame with corridor geometry (LineString or Polygon)
        config: Site configuration for buffer distance
        hazard_field: Name of hazard class field in points_gdf
        fs_field: Name of Factor of Safety field in points_gdf
        id_field: Name of point ID field in points_gdf

    Returns:
        GeoDataFrame with Voronoi polygons and hazard attributes:
        - geometry: Voronoi polygon clipped to corridor buffer
        - hazard_class: Hazard level (1-5)
        - FS_min: Factor of Safety value (if available)
        - point_id: ID of the source point
    """
    if config is None:
        config = DEFAULT_CONFIG

    # Extract point coordinates
    coords = []
    for geom in points_gdf.geometry:
        if geom.geom_type == "Point":
            coords.append([geom.x, geom.y])
        else:
            centroid = geom.centroid
            coords.append([centroid.x, centroid.y])
    coords = np.asarray(coords)
    n_real_points = len(coords)

    # Create buffered corridor for clipping
    corridor_buffer = corridor_gdf.unary_union.buffer(config.buffer_distance)
    xmin, ymin, xmax, ymax = corridor_buffer.bounds

    # Add phantom points at corners to close boundary Voronoi cells
    # Using 3x buffer distance ensures phantom regions don't interfere
    padding = config.buffer_distance * 3
    phantom_points = np.array([
        [xmin - padding, ymin - padding],
        [xmin - padding, ymax + padding],
        [xmax + padding, ymin - padding],
        [xmax + padding, ymax + padding],
    ])

    # Combine real and phantom points
    all_points = np.vstack([coords, phantom_points])

    # Compute Voronoi diagram
    vor = Voronoi(all_points)

    # Extract polygons for real points only (not phantoms)
    polygons = []
    for point_idx in range(n_real_points):
        region_idx = vor.point_region[point_idx]
        region_vertices = vor.regions[region_idx]

        # Skip if region is empty or unbounded (-1 indicates infinite vertex)
        if not region_vertices or -1 in region_vertices:
            continue

        # Create polygon from vertices
        poly = Polygon([vor.vertices[i] for i in region_vertices])

        # Clip to corridor buffer
        clipped = poly.intersection(corridor_buffer)
        if clipped.is_empty:
            continue

        # Get attributes from source point
        source_point = points_gdf.iloc[point_idx]
        record = {
            "geometry": clipped,
            "hazard_class": int(source_point.get(hazard_field, 0)),
            "FS_min": source_point.get(fs_field, None),
            "point_id": source_point.get(id_field, point_idx),
        }
        polygons.append(record)

    # Create GeoDataFrame with same CRS as input
    voronoi_gdf = gpd.GeoDataFrame(polygons, crs=points_gdf.crs)

    return voronoi_gdf


def validate_voronoi_coverage(
    voronoi_gdf: gpd.GeoDataFrame,
    corridor_gdf: gpd.GeoDataFrame,
    buffer_distance: float,
    min_coverage_pct: float = 90.0,
) -> bool:
    """
    Validate that Voronoi zones cover most of the corridor buffer area.

    Args:
        voronoi_gdf: GeoDataFrame with Voronoi polygons
        corridor_gdf: GeoDataFrame with corridor geometry
        buffer_distance: Buffer distance used for analysis
        min_coverage_pct: Minimum acceptable coverage percentage

    Returns:
        True if coverage is acceptable, False otherwise
    """
    corridor_buffer = corridor_gdf.unary_union.buffer(buffer_distance)
    buffer_area = corridor_buffer.area

    voronoi_union = voronoi_gdf.unary_union
    voronoi_area = voronoi_union.area

    coverage_pct = (voronoi_area / buffer_area) * 100

    return coverage_pct >= min_coverage_pct
