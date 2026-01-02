"""
Export utilities for hazard analysis outputs.
"""

import numpy as np
import rasterio
from pathlib import Path
from typing import Optional
from datetime import datetime
import geopandas as gpd

from ..config import INVIAS_THRESHOLDS, HAZARD_COLORS, SiteConfig


def export_raster(
    raster_data: np.ndarray,
    transform,
    crs,
    output_path: str,
    band_description: str = "Hazard_Class",
    nodata: int = 0,
) -> None:
    """
    Export hazard raster to GeoTIFF format.

    Args:
        raster_data: 2D array with hazard class values
        transform: Rasterio affine transform
        crs: Coordinate reference system
        output_path: Output file path
        band_description: Description for the raster band
        nodata: NoData value (default=0)
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(
        output_path,
        "w",
        driver="GTiff",
        height=raster_data.shape[0],
        width=raster_data.shape[1],
        count=1,
        dtype=raster_data.dtype,
        crs=crs,
        transform=transform,
        compress="deflate",
        nodata=nodata,
    ) as dst:
        dst.write(raster_data, 1)
        dst.set_band_description(1, band_description)

    print(f"  Exported raster: {output_path}")


def export_voronoi(
    voronoi_gdf: gpd.GeoDataFrame,
    output_path: str,
    driver: str = "GPKG",
) -> None:
    """
    Export Voronoi zones to GeoPackage or other vector format.

    Args:
        voronoi_gdf: GeoDataFrame with Voronoi polygons
        output_path: Output file path
        driver: OGR driver (default "GPKG" for GeoPackage)
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    voronoi_gdf.to_file(output_path, driver=driver)
    print(f"  Exported Voronoi zones: {output_path}")


def export_report(
    points_gdf: gpd.GeoDataFrame,
    corridor_name: str,
    output_path: str,
    config: Optional[SiteConfig] = None,
    language: str = "en",
) -> str:
    """
    Generate and export technical report.

    Args:
        points_gdf: GeoDataFrame with hazard points
        corridor_name: Name of the corridor
        output_path: Output file path
        config: Site configuration
        language: "en" or "es"

    Returns:
        Report text content
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    labels = INVIAS_THRESHOLDS["labels_es" if language == "es" else "labels"]

    lines = []
    lines.append("=" * 80)
    lines.append("TECHNICAL REPORT - LANDSLIDE HAZARD ASSESSMENT")
    lines.append("=" * 80)
    lines.append(f"Corridor: {corridor_name}")
    lines.append(f"Date: {datetime.now().strftime('%Y-%m-%d')}")
    lines.append(f"Methodology: INVIAS / SGC Standards")
    lines.append("")

    # Summary
    lines.append("1. EXECUTIVE SUMMARY")
    lines.append("-" * 40)
    lines.append(f"Total points analyzed: {len(points_gdf)}")

    if "hazard_class" in points_gdf.columns:
        distribution = points_gdf["hazard_class"].value_counts().sort_index()
        for level, count in distribution.items():
            pct = (count / len(points_gdf)) * 100
            lines.append(f"  - {labels.get(level, 'N/A')}: {count} points ({pct:.1f}%)")

    # Critical points
    if "FS_min" in points_gdf.columns:
        critical = points_gdf[points_gdf["FS_min"] < 1.0]
        if len(critical) > 0:
            lines.append("")
            lines.append("2. CRITICAL POINTS (FS < 1.0)")
            lines.append("-" * 40)
            lines.append(f"  WARNING: {len(critical)} points require immediate intervention")
            for idx, row in critical.iterrows():
                point_id = row.get("ID", idx)
                fs = row["FS_min"]
                lines.append(f"  - Point {point_id}: FS = {fs:.3f}")

    # Methodology
    lines.append("")
    lines.append("3. METHODOLOGY")
    lines.append("-" * 40)
    lines.append("  - Slope stability analysis (infinite slope method)")
    lines.append("  - Factor of Safety calculation for multiple scenarios")
    lines.append("  - Hazard classification per INVIAS thresholds")
    lines.append("  - IDW spatial interpolation of continuous FS values")
    lines.append("  - Voronoi tessellation for hazard zonation")

    # Thresholds
    lines.append("")
    lines.append("4. INVIAS CLASSIFICATION THRESHOLDS")
    lines.append("-" * 40)
    lines.append("  | FS Range     | Class | Level      |")
    lines.append("  |--------------|-------|------------|")
    lines.append("  | FS <= 1.0    |   5   | VERY HIGH  |")
    lines.append("  | 1.0-1.2      |   4   | HIGH       |")
    lines.append("  | 1.2-1.5      |   3   | MEDIUM     |")
    lines.append("  | 1.5-2.0      |   2   | LOW        |")
    lines.append("  | FS > 2.0     |   1   | VERY LOW   |")

    report_text = "\n".join(lines)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(f"  Exported report: {output_path}")

    return report_text
