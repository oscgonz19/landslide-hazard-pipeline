"""
Configuration module for the Landslide Hazard Engine.

All site-specific parameters are centralized here for easy customization.
To adapt for a new site, copy config_template.yaml and modify values.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from pathlib import Path
import yaml
import numpy as np


# =============================================================================
# INVIAS/SGC CLASSIFICATION THRESHOLDS (International Standard - Do Not Modify)
# =============================================================================

INVIAS_THRESHOLDS = {
    "bins": [0, 1.0, 1.2, 1.5, 2.0, np.inf],
    "classes": [5, 4, 3, 2, 1],  # 5=Very High, 4=High, 3=Medium, 2=Low, 1=Very Low
    "labels": {
        1: "VERY LOW",
        2: "LOW",
        3: "MEDIUM",
        4: "HIGH",
        5: "VERY HIGH",
    },
    "labels_es": {
        1: "MUY BAJA",
        2: "BAJA",
        3: "MEDIA",
        4: "ALTA",
        5: "MUY ALTA",
    },
}

# SGC Color Scheme (Colombian Geological Survey standard)
HAZARD_COLORS = {
    1: "#1a9641",  # Dark green - Very Low
    2: "#a6d96a",  # Light green - Low
    3: "#ffffbf",  # Yellow - Medium
    4: "#fdae61",  # Orange - High
    5: "#d7191c",  # Red - Very High
}


# =============================================================================
# SITE CONFIGURATION (Customizable per project)
# =============================================================================

@dataclass
class SiteConfig:
    """Configuration for a specific analysis site."""

    # Site identification
    site_name: str = "Demo Site"
    site_description: str = "Road corridor hazard analysis"
    region: str = "Region"
    country: str = "Country"

    # Coordinate Reference System
    target_epsg: int = 32618  # UTM Zone 18N (default, override per site)

    # Interpolation parameters
    buffer_distance: float = 100.0  # meters around corridor
    raster_resolution: float = 5.0  # meters per pixel
    idw_power: float = 2.0  # IDW exponent (2 = inverse square)
    idw_neighbors: int = 10  # Number of neighbors for IDW

    # Input field names (flexible mapping)
    fs_field: str = "FS_min"  # Factor of Safety field
    id_field_candidates: List[str] = field(
        default_factory=lambda: ["ID", "point_id", "Sondeo", "SONDEO", "fid", "FID"]
    )
    name_field_candidates: List[str] = field(
        default_factory=lambda: ["Name", "name", "NAME", "Name_2", "SONDEO"]
    )

    # Corridor definitions (name -> file path)
    corridors: Dict[str, str] = field(default_factory=dict)

    # Output settings
    output_dir: str = "outputs"
    date_format: str = "%Y-%m-%d"

    @classmethod
    def from_yaml(cls, yaml_path: str) -> "SiteConfig":
        """Load configuration from YAML file."""
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f)
        return cls(**data)

    def to_yaml(self, yaml_path: str) -> None:
        """Save configuration to YAML file."""
        data = {
            "site_name": self.site_name,
            "site_description": self.site_description,
            "region": self.region,
            "country": self.country,
            "target_epsg": self.target_epsg,
            "buffer_distance": self.buffer_distance,
            "raster_resolution": self.raster_resolution,
            "idw_power": self.idw_power,
            "idw_neighbors": self.idw_neighbors,
            "fs_field": self.fs_field,
            "id_field_candidates": self.id_field_candidates,
            "name_field_candidates": self.name_field_candidates,
            "corridors": self.corridors,
            "output_dir": self.output_dir,
        }
        with open(yaml_path, "w") as f:
            yaml.dump(data, f, default_flow_style=False)


# =============================================================================
# DEFAULT CONFIGURATION (Demo/Testing)
# =============================================================================

DEFAULT_CONFIG = SiteConfig(
    site_name="Demo Mountain Road",
    site_description="Synthetic demonstration of landslide hazard analysis",
    region="Andean Region",
    country="Colombia",
    target_epsg=32618,
    buffer_distance=100.0,
    raster_resolution=5.0,
    corridors={
        "Main Road": "data/demo/corridor_main.gpkg",
        "Secondary Road": "data/demo/corridor_secondary.gpkg",
    },
)


def get_config(config_path: Optional[str] = None) -> SiteConfig:
    """
    Get configuration, either from file or default.

    Args:
        config_path: Path to YAML config file (optional)

    Returns:
        SiteConfig instance
    """
    if config_path and Path(config_path).exists():
        return SiteConfig.from_yaml(config_path)
    return DEFAULT_CONFIG
