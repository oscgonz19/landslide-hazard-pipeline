"""
Road Corridor Landslide Hazard Engine

End-to-end pipeline for geotechnical hazard assessment following
INVIAS (Colombian Road Institute) and SGC (Colombian Geological Service) standards.

Pipeline: Factor of Safety → IDW Interpolation → Classification → Maps + Reports
"""

__version__ = "1.0.0"
__author__ = "Your Name"

from .core.interpolation import idw_interpolate, reclassify_fs_to_hazard
from .core.tessellation import create_voronoi_zones
from .core.classification import INVIAS_THRESHOLDS, fs_to_hazard_class
from .io.loaders import load_hazard_points, load_corridor
from .io.validators import ensure_projected, ensure_fs_min, ensure_hazard_class
from .pipeline import run_corridor, run_all_corridors

__all__ = [
    "idw_interpolate",
    "reclassify_fs_to_hazard",
    "create_voronoi_zones",
    "INVIAS_THRESHOLDS",
    "fs_to_hazard_class",
    "load_hazard_points",
    "load_corridor",
    "ensure_projected",
    "ensure_fs_min",
    "ensure_hazard_class",
    "run_corridor",
    "run_all_corridors",
]
