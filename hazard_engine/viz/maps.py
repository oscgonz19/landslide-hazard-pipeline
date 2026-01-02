"""
Map generation utilities for hazard visualization.
"""

import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Optional, Tuple
import geopandas as gpd

from .colors import get_hazard_colormap, get_legend_patches


def create_hazard_map(
    points_gdf: gpd.GeoDataFrame,
    corridor_gdf: gpd.GeoDataFrame,
    voronoi_gdf: Optional[gpd.GeoDataFrame] = None,
    raster_data: Optional[np.ndarray] = None,
    bounds: Optional[Tuple[float, float, float, float]] = None,
    corridor_name: str = "",
    output_path: Optional[str] = None,
    language: str = "en",
    dpi: int = 300,
) -> plt.Figure:
    """
    Create publication-quality hazard map visualization.

    Generates a side-by-side comparison of:
    - Left: Voronoi tessellation (discrete zones)
    - Right: IDW interpolation (continuous surface)

    Args:
        points_gdf: GeoDataFrame with hazard points
        corridor_gdf: GeoDataFrame with corridor geometry
        voronoi_gdf: GeoDataFrame with Voronoi polygons (optional)
        raster_data: 2D array with hazard raster (optional)
        bounds: Raster bounds (xmin, ymin, xmax, ymax)
        corridor_name: Name for title
        output_path: Path to save figure (optional)
        language: "en" or "es" for labels
        dpi: Output resolution

    Returns:
        matplotlib Figure object
    """
    cmap, norm = get_hazard_colormap()
    legend_patches = get_legend_patches(language)

    # Prepare points for plotting (ensure Point geometry)
    points_plot = points_gdf.copy()
    if len(points_plot) > 0 and points_plot.geometry.iloc[0].geom_type != "Point":
        points_plot["geometry"] = points_gdf.geometry.centroid

    # Create figure
    n_cols = 1 + (voronoi_gdf is not None) + (raster_data is not None)
    n_cols = max(2, min(n_cols, 2))  # Always show 2 panels
    fig, axes = plt.subplots(1, n_cols, figsize=(10 * n_cols, 10))

    if n_cols == 1:
        axes = [axes]

    # Panel 1: Voronoi tessellation
    ax1 = axes[0]
    if voronoi_gdf is not None and len(voronoi_gdf) > 0:
        voronoi_gdf.plot(
            column="hazard_class", ax=ax1, cmap=cmap, norm=norm,
            edgecolor="gray", linewidth=0.5, alpha=0.8
        )

    corridor_gdf.plot(ax=ax1, color="none", edgecolor="black", linewidth=2)
    points_plot.plot(ax=ax1, color="black", markersize=30, zorder=5)

    # Add point labels
    if "ID" in points_gdf.columns:
        for idx, row in points_gdf.iterrows():
            if row.geometry.geom_type == "Point":
                x, y = row.geometry.x, row.geometry.y
            else:
                x, y = row.geometry.centroid.x, row.geometry.centroid.y
            ax1.annotate(
                str(row.get("ID", idx)),
                xy=(x, y), xytext=(3, 3), textcoords="offset points",
                fontsize=8, fontweight="bold"
            )

    title_suffix = f"\n{corridor_name}" if corridor_name else ""
    voronoi_title = "VORONOI TESSELLATION" if language == "en" else "TESELACIÓN VORONOI"
    ax1.set_title(f"HAZARD MAP - {voronoi_title}{title_suffix}", fontsize=14, fontweight="bold")
    ax1.set_xlabel("Easting (m)")
    ax1.set_ylabel("Northing (m)")
    ax1.grid(True, alpha=0.3)

    # Panel 2: IDW interpolation
    if n_cols > 1:
        ax2 = axes[1]
        if raster_data is not None and bounds is not None:
            extent = [bounds[0], bounds[2], bounds[1], bounds[3]]
            ax2.imshow(
                raster_data, extent=extent, cmap=cmap, norm=norm,
                alpha=0.8, origin="lower"
            )

        corridor_gdf.plot(ax=ax2, color="none", edgecolor="black", linewidth=2)
        points_plot.plot(ax=ax2, color="black", markersize=30, zorder=5)

        # Add point labels
        if "ID" in points_gdf.columns:
            for idx, row in points_gdf.iterrows():
                if row.geometry.geom_type == "Point":
                    x, y = row.geometry.x, row.geometry.y
                else:
                    x, y = row.geometry.centroid.x, row.geometry.centroid.y
                ax2.annotate(
                    str(row.get("ID", idx)),
                    xy=(x, y), xytext=(3, 3), textcoords="offset points",
                    fontsize=8, fontweight="bold"
                )

        idw_title = "IDW INTERPOLATION" if language == "en" else "INTERPOLACIÓN IDW"
        ax2.set_title(f"HAZARD MAP - {idw_title}{title_suffix}", fontsize=14, fontweight="bold")
        ax2.set_xlabel("Easting (m)")
        ax2.set_ylabel("Northing (m)")
        ax2.grid(True, alpha=0.3)

    # Common legend
    legend_title = "LANDSLIDE HAZARD LEVEL" if language == "en" else "NIVEL DE AMENAZA"
    fig.legend(
        handles=legend_patches, loc="lower center", ncol=5,
        title=legend_title, bbox_to_anchor=(0.5, -0.02), fontsize=11
    )

    main_title = "GEOTECHNICAL HAZARD ANALYSIS" if language == "en" else "ANÁLISIS DE AMENAZA GEOTÉCNICA"
    subtitle = "INVIAS/SGC Methodology" if language == "en" else "Metodología INVÍAS/SGC"
    plt.suptitle(f"{main_title}\n{subtitle}", fontsize=16, fontweight="bold", y=1.02)

    plt.tight_layout()

    # Save if path provided
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=dpi, bbox_inches="tight")
        print(f"  Saved map: {output_path}")

    return fig


def create_comparison_map(
    corridors_data: dict,
    output_path: Optional[str] = None,
    language: str = "en",
) -> plt.Figure:
    """
    Create multi-corridor comparison map.

    Args:
        corridors_data: Dict mapping corridor names to their data dicts
        output_path: Path to save figure
        language: "en" or "es"

    Returns:
        matplotlib Figure
    """
    n_corridors = len(corridors_data)
    cols = min(3, n_corridors)
    rows = (n_corridors + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(6 * cols, 6 * rows))
    if n_corridors == 1:
        axes = [[axes]]
    elif rows == 1:
        axes = [axes]

    cmap, norm = get_hazard_colormap()

    for idx, (name, data) in enumerate(corridors_data.items()):
        row = idx // cols
        col = idx % cols
        ax = axes[row][col] if rows > 1 else axes[col]

        if "voronoi" in data and data["voronoi"] is not None:
            data["voronoi"].plot(
                column="hazard_class", ax=ax, cmap=cmap, norm=norm,
                edgecolor="gray", linewidth=0.5, alpha=0.8
            )

        if "corridor" in data:
            data["corridor"].plot(ax=ax, color="none", edgecolor="black", linewidth=2)

        if "points" in data:
            points_plot = data["points"].copy()
            if points_plot.geometry.iloc[0].geom_type != "Point":
                points_plot["geometry"] = data["points"].geometry.centroid
            points_plot.plot(ax=ax, color="black", markersize=15, zorder=5)

        ax.set_title(name, fontsize=12, fontweight="bold")
        ax.set_xlabel("Easting (m)")
        ax.set_ylabel("Northing (m)")

    # Hide empty subplots
    for idx in range(n_corridors, rows * cols):
        row = idx // cols
        col = idx % cols
        axes[row][col].set_visible(False)

    legend_patches = get_legend_patches(language)
    fig.legend(
        handles=legend_patches, loc="lower center", ncol=5,
        bbox_to_anchor=(0.5, -0.05), fontsize=10
    )

    plt.suptitle("Multi-Corridor Hazard Comparison", fontsize=14, fontweight="bold")
    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig
