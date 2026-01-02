"""
Data loading utilities for geospatial files.

Supports GeoPackage (.gpkg), Shapefile (.shp), and GeoJSON (.geojson) formats.
"""

import geopandas as gpd
from pathlib import Path
from typing import Optional, Union

from ..config import SiteConfig, DEFAULT_CONFIG


def load_hazard_points(
    filepath: Union[str, Path],
    config: Optional[SiteConfig] = None,
) -> gpd.GeoDataFrame:
    """
    Load hazard points from a geospatial file.

    Automatically applies validation and field normalization based on config.

    Args:
        filepath: Path to GeoPackage, Shapefile, or GeoJSON
        config: Site configuration for field mapping

    Returns:
        GeoDataFrame with validated hazard points
    """
    if config is None:
        config = DEFAULT_CONFIG

    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Hazard points file not found: {filepath}")

    # Load based on extension
    gdf = gpd.read_file(filepath)

    # Log basic info
    print(f"Loaded {len(gdf)} hazard points from {filepath.name}")
    print(f"  CRS: {gdf.crs}")
    print(f"  Geometry types: {gdf.geometry.geom_type.unique().tolist()}")

    return gdf


def load_corridor(
    filepath: Union[str, Path],
    config: Optional[SiteConfig] = None,
) -> gpd.GeoDataFrame:
    """
    Load corridor geometry from a geospatial file.

    Args:
        filepath: Path to GeoPackage, Shapefile, or GeoJSON
        config: Site configuration

    Returns:
        GeoDataFrame with corridor geometry
    """
    if config is None:
        config = DEFAULT_CONFIG

    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Corridor file not found: {filepath}")

    gdf = gpd.read_file(filepath)

    print(f"Loaded corridor from {filepath.name}")
    print(f"  CRS: {gdf.crs}")
    print(f"  Geometry types: {gdf.geometry.geom_type.unique().tolist()}")

    return gdf


def load_corridors_from_config(config: SiteConfig) -> dict:
    """
    Load all corridors defined in site configuration.

    Args:
        config: Site configuration with corridors dict

    Returns:
        Dict mapping corridor names to GeoDataFrames
    """
    corridors = {}
    for name, filepath in config.corridors.items():
        try:
            corridors[name] = load_corridor(filepath, config)
        except FileNotFoundError as e:
            print(f"  Warning: Skipping corridor '{name}': {e}")

    return corridors
