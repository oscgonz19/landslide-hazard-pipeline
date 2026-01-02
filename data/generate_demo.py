#!/usr/bin/env python3
"""
Generate synthetic demo data for the Landslide Hazard Engine.

This script creates realistic but synthetic geospatial data that demonstrates
all features of the hazard analysis pipeline without requiring real project data.

The synthetic data mimics:
- A mountain road corridor with varying terrain
- Geotechnical sample points along the corridor
- Factor of Safety values following realistic distributions
- Mix of stable and unstable slope conditions

Usage:
    python -m data.generate_demo
    # or
    hazard-engine generate-demo
"""

import numpy as np
import geopandas as gpd
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from pathlib import Path
import pandas as pd


def create_demo_corridor(
    center_x: float = 500000,
    center_y: float = 500000,
    length: float = 2000,
    width: float = 20,
    sinuosity: float = 0.3,
    epsg: int = 32618,
) -> gpd.GeoDataFrame:
    """
    Create a synthetic mountain road corridor.

    Generates a sinuous road centerline with buffer to represent
    the road corridor analysis area.

    Args:
        center_x: X coordinate of corridor center (in projected CRS)
        center_y: Y coordinate of corridor center
        length: Corridor length in meters
        width: Road width in meters
        sinuosity: How curvy the road is (0-1)
        epsg: EPSG code for projected CRS

    Returns:
        GeoDataFrame with corridor polygon
    """
    # Generate sinuous centerline
    n_points = 50
    x_coords = np.linspace(center_x - length/2, center_x + length/2, n_points)

    # Add sinuosity using sine waves
    y_base = center_y
    y_amplitude = length * sinuosity * 0.1
    y_coords = y_base + y_amplitude * np.sin(np.linspace(0, 4*np.pi, n_points))

    # Add some random perturbation for realism
    np.random.seed(42)
    y_coords += np.random.normal(0, y_amplitude * 0.2, n_points)

    # Create centerline and buffer
    centerline = LineString(zip(x_coords, y_coords))
    corridor_polygon = centerline.buffer(width)

    gdf = gpd.GeoDataFrame(
        {"Name": ["Demo Corridor"], "geometry": [corridor_polygon]},
        crs=f"EPSG:{epsg}"
    )

    return gdf


def create_demo_hazard_points(
    corridor_gdf: gpd.GeoDataFrame,
    n_points: int = 25,
    seed: int = 42,
) -> gpd.GeoDataFrame:
    """
    Create synthetic hazard sample points along a corridor.

    Generates points with realistic Factor of Safety distributions:
    - Most points are stable (FS > 1.5)
    - Some marginal stability (FS 1.0-1.5)
    - A few critical points (FS < 1.0)

    Args:
        corridor_gdf: GeoDataFrame with corridor geometry
        n_points: Number of sample points to generate
        seed: Random seed for reproducibility

    Returns:
        GeoDataFrame with hazard points and FS values
    """
    np.random.seed(seed)

    # Get corridor bounds
    corridor = corridor_gdf.unary_union
    bounds = corridor.bounds  # xmin, ymin, xmax, ymax

    # Generate points within corridor
    points = []
    attempts = 0
    max_attempts = n_points * 10

    while len(points) < n_points and attempts < max_attempts:
        x = np.random.uniform(bounds[0], bounds[2])
        y = np.random.uniform(bounds[1], bounds[3])
        pt = Point(x, y)

        if corridor.contains(pt):
            points.append(pt)

        attempts += 1

    # Generate Factor of Safety values with realistic distribution
    # Mix of: mostly stable, some marginal, few critical
    fs_values = []
    for i in range(len(points)):
        roll = np.random.random()
        if roll < 0.15:  # 15% critical (FS < 1.0)
            fs = np.random.uniform(0.6, 0.99)
        elif roll < 0.35:  # 20% high hazard (FS 1.0-1.2)
            fs = np.random.uniform(1.0, 1.2)
        elif roll < 0.55:  # 20% medium (FS 1.2-1.5)
            fs = np.random.uniform(1.2, 1.5)
        elif roll < 0.80:  # 25% low (FS 1.5-2.0)
            fs = np.random.uniform(1.5, 2.0)
        else:  # 20% very low (FS > 2.0)
            fs = np.random.uniform(2.0, 3.5)

        fs_values.append(round(fs, 3))

    # Create additional FS scenario columns (simulating different loading conditions)
    fs_dry = [round(fs * np.random.uniform(1.1, 1.3), 3) for fs in fs_values]
    fs_sat = [round(fs * np.random.uniform(0.7, 0.9), 3) for fs in fs_values]
    fs_seismic = [round(fs * np.random.uniform(0.6, 0.8), 3) for fs in fs_values]

    # Create GeoDataFrame
    gdf = gpd.GeoDataFrame({
        "ID": [f"PT-{i+1:03d}" for i in range(len(points))],
        "Name": [f"Sample Point {i+1}" for i in range(len(points))],
        "FS_dry": fs_dry,
        "FS_sat": fs_sat,
        "FS_seismic": fs_seismic,
        "FS_min": fs_values,  # Pre-calculated minimum
        "geometry": points,
    }, crs=corridor_gdf.crs)

    return gdf


def create_demo_dataset(
    output_dir: Path,
    n_points: int = 25,
    epsg: int = 32618,
) -> tuple:
    """
    Create complete demo dataset.

    Args:
        output_dir: Directory to save demo files
        n_points: Number of hazard points
        epsg: EPSG code for projected CRS

    Returns:
        Tuple of (corridor_gdf, points_gdf)
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Creating synthetic corridor...")
    corridor_gdf = create_demo_corridor(epsg=epsg)

    print(f"Creating {n_points} synthetic hazard points...")
    points_gdf = create_demo_hazard_points(corridor_gdf, n_points=n_points)

    # Save to GeoPackage
    corridor_path = output_dir / "corridor_demo.gpkg"
    points_path = output_dir / "hazard_points_demo.gpkg"

    corridor_gdf.to_file(corridor_path, driver="GPKG")
    print(f"  Saved: {corridor_path}")

    points_gdf.to_file(points_path, driver="GPKG")
    print(f"  Saved: {points_path}")

    # Print summary
    print(f"\nDemo Dataset Summary:")
    print(f"  Corridor: {corridor_gdf.unary_union.length:.0f}m length")
    print(f"  Points: {len(points_gdf)} hazard samples")
    print(f"  FS range: {points_gdf['FS_min'].min():.2f} - {points_gdf['FS_min'].max():.2f}")
    print(f"  Critical (FS<1.0): {len(points_gdf[points_gdf['FS_min'] < 1.0])} points")

    return corridor_gdf, points_gdf


if __name__ == "__main__":
    output_path = Path(__file__).parent / "demo"
    create_demo_dataset(output_path)
