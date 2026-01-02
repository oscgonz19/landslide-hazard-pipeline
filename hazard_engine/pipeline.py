"""
Main pipeline orchestrator for hazard analysis.

This module coordinates the full analysis workflow:
    Data Loading → Validation → Interpolation → Classification → Outputs
"""

from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
import geopandas as gpd

from .config import SiteConfig, DEFAULT_CONFIG
from .io.loaders import load_hazard_points, load_corridor
from .io.validators import (
    ensure_projected,
    ensure_id_column,
    ensure_fs_min,
    ensure_hazard_class,
    validate_geometry_type,
)
from .io.exporters import export_raster, export_voronoi, export_report
from .core.interpolation import generate_hazard_raster
from .core.tessellation import create_voronoi_zones
from .core.classification import summarize_hazard_distribution
from .viz.maps import create_hazard_map


def run_corridor(
    corridor_name: str,
    points_gdf: gpd.GeoDataFrame,
    corridor_gdf: gpd.GeoDataFrame,
    config: Optional[SiteConfig] = None,
    output_dir: str = "outputs",
    date_tag: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run complete hazard analysis for a single corridor.

    This is the main entry point for processing a corridor. It:
    1. Validates and normalizes input data
    2. Generates Voronoi tessellation
    3. Creates interpolated hazard raster
    4. Produces maps and reports

    Args:
        corridor_name: Human-readable corridor name
        points_gdf: GeoDataFrame with hazard points
        corridor_gdf: GeoDataFrame with corridor geometry
        config: Site configuration (uses DEFAULT_CONFIG if None)
        output_dir: Base output directory
        date_tag: Date string for versioning (auto-generates if None)

    Returns:
        Dict with results:
        - name: Corridor name
        - points: Processed GeoDataFrame
        - voronoi: Voronoi zones GeoDataFrame
        - raster: Hazard raster array
        - statistics: Hazard distribution summary
        - output_path: Path to outputs
    """
    if config is None:
        config = DEFAULT_CONFIG

    print(f"\n{'=' * 60}")
    print(f"PROCESSING CORRIDOR: {corridor_name.upper()}")
    print(f"{'=' * 60}")

    try:
        # Setup output directory
        if date_tag is None:
            date_tag = datetime.now().strftime(config.date_format)

        corridor_slug = corridor_name.replace(" ", "_").lower()
        output_path = Path(output_dir) / date_tag / corridor_slug
        output_path.mkdir(parents=True, exist_ok=True)

        # === DATA VALIDATION ===
        print("\n[1/5] Validating data...")

        # Ensure projected CRS
        corridor_gdf, points_gdf = ensure_projected(
            corridor_gdf, points_gdf, config.target_epsg
        )

        # Validate geometry types
        points_gdf = validate_geometry_type(
            points_gdf, "Point", convert=True, name=corridor_name
        )

        # Ensure required fields
        points_gdf = ensure_id_column(points_gdf, config.id_field_candidates)
        points_gdf = ensure_fs_min(points_gdf, config.fs_field)
        points_gdf = ensure_hazard_class(points_gdf, "hazard_class", config.fs_field)

        print(f"  ✓ {len(points_gdf)} points validated")

        # Verify we have valid data
        if "hazard_class" not in points_gdf.columns or points_gdf["hazard_class"].isna().all():
            print(f"  ✗ Cannot derive hazard classes for {corridor_name}")
            return None

        if config.fs_field not in points_gdf.columns:
            print(f"  ✗ Field '{config.fs_field}' not found")
            return None

        # Calculate statistics
        statistics = summarize_hazard_distribution(points_gdf, "hazard_class")
        print(f"  Hazard distribution:")
        for _, row in statistics.iterrows():
            print(f"    {row['label']}: {row['count']} ({row['percentage']:.1f}%)")

        # === VORONOI TESSELLATION ===
        print("\n[2/5] Creating Voronoi zones...")
        voronoi_gdf = create_voronoi_zones(
            points_gdf, corridor_gdf, config,
            hazard_field="hazard_class",
            fs_field=config.fs_field,
            id_field="ID"
        )
        print(f"  ✓ {len(voronoi_gdf)} zones created")

        # Export Voronoi
        voronoi_path = output_path / f"voronoi_{corridor_slug}.gpkg"
        export_voronoi(voronoi_gdf, str(voronoi_path))

        # === IDW INTERPOLATION ===
        print("\n[3/5] Generating hazard raster (IDW)...")
        raster_data, transform, bounds = generate_hazard_raster(
            points_gdf, corridor_gdf, config, config.fs_field
        )

        if raster_data is None:
            print(f"  ✗ Raster generation failed for {corridor_name}")
            return None

        print(f"  ✓ Raster: {raster_data.shape[1]}x{raster_data.shape[0]} px")

        # Export raster
        raster_path = output_path / f"hazard_raster_{corridor_slug}.tif"
        export_raster(
            raster_data, transform, corridor_gdf.crs, str(raster_path)
        )

        # === VISUALIZATION ===
        print("\n[4/5] Creating hazard map...")
        map_path = output_path / f"hazard_map_{corridor_slug}.png"
        create_hazard_map(
            points_gdf, corridor_gdf, voronoi_gdf,
            raster_data, bounds, corridor_name,
            output_path=str(map_path)
        )

        # === REPORT ===
        print("\n[5/5] Generating technical report...")
        report_path = output_path / f"report_{corridor_slug}.txt"
        export_report(points_gdf, corridor_name, str(report_path), config)

        print(f"\n✓ {corridor_name} completed successfully")
        print(f"  Outputs: {output_path}")

        return {
            "name": corridor_name,
            "points": points_gdf,
            "voronoi": voronoi_gdf,
            "corridor": corridor_gdf,
            "raster": raster_data,
            "bounds": bounds,
            "transform": transform,
            "statistics": statistics,
            "output_path": output_path,
        }

    except Exception as e:
        print(f"\n✗ ERROR processing {corridor_name}: {e}")
        import traceback
        traceback.print_exc()
        return None


def run_all_corridors(
    points_file: str,
    corridor_files: Dict[str, str],
    config: Optional[SiteConfig] = None,
    output_dir: str = "outputs",
    date_tag: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Run hazard analysis for multiple corridors.

    Args:
        points_file: Path to consolidated hazard points file
        corridor_files: Dict mapping corridor names to file paths
        config: Site configuration
        output_dir: Base output directory
        date_tag: Date string for versioning

    Returns:
        List of result dicts from run_corridor
    """
    if config is None:
        config = DEFAULT_CONFIG

    print("=" * 80)
    print(f"LANDSLIDE HAZARD ANALYSIS - {config.site_name}")
    print(f"Methodology: INVIAS / SGC Standards")
    print("=" * 80)

    if date_tag is None:
        date_tag = datetime.now().strftime(config.date_format)

    # Load points
    print(f"\nLoading hazard points: {points_file}")
    points_gdf = load_hazard_points(points_file, config)
    print(f"  ✓ {len(points_gdf)} total points loaded")

    results = []

    for corridor_name, corridor_file in corridor_files.items():
        print(f"\n--- Processing: {corridor_name} ---")

        try:
            corridor_gdf = load_corridor(corridor_file, config)
        except FileNotFoundError as e:
            print(f"  ✗ Corridor file not found: {e}")
            continue

        # For now, use all points (filtering logic would go here)
        corridor_points = points_gdf.copy()

        result = run_corridor(
            corridor_name,
            corridor_points,
            corridor_gdf,
            config=config,
            output_dir=output_dir,
            date_tag=date_tag,
        )

        if result:
            results.append(result)

    # Summary
    print(f"\n{'=' * 80}")
    print("PROCESSING COMPLETE")
    print(f"{'=' * 80}")
    print(f"Corridors processed: {len(results)}/{len(corridor_files)}")

    for result in results:
        critical = result["points"][result["points"][config.fs_field] < 1.0]
        print(f"  ✓ {result['name']}: {len(result['points'])} points, "
              f"{len(critical)} critical")

    return results
