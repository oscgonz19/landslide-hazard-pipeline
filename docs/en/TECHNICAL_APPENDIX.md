# Technical Appendix

## API Reference, Configuration, and Extension Guide

---

## 1. Package Structure

```
hazard_engine/
├── __init__.py          # Public API exports
├── config.py            # Configuration system
├── pipeline.py          # Main orchestrator
├── core/                # Analysis algorithms
│   ├── interpolation.py # IDW implementation
│   ├── tessellation.py  # Voronoi with phantom points
│   └── classification.py# INVÍAS thresholds
├── io/                  # Input/Output
│   ├── loaders.py       # File readers
│   ├── validators.py    # Data normalization
│   └── exporters.py     # Output writers
└── viz/                 # Visualization
    ├── maps.py          # Map generation
    └── colors.py        # SGC color scheme
```

---

## 2. Public API

### 2.1 High-Level Functions

```python
from hazard_engine import run_corridor, run_all_corridors

# Process single corridor
result = run_corridor(
    corridor_name: str,
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    config: Optional[SiteConfig] = None,
    output_dir: str = "outputs",
    date_tag: Optional[str] = None
) -> Dict[str, Any]

# Process multiple corridors
results = run_all_corridors(
    points_file: str,
    corridor_files: Dict[str, str],
    config: Optional[SiteConfig] = None,
    output_dir: str = "outputs",
    date_tag: Optional[str] = None
) -> List[Dict[str, Any]]
```

### 2.2 Core Functions

```python
from hazard_engine.core import (
    idw_interpolate,
    reclassify_fs_to_hazard,
    generate_hazard_raster,
    create_voronoi_zones,
    fs_to_hazard_class
)

# IDW interpolation
interpolated = idw_interpolate(
    points: np.ndarray,      # (N, 2) coordinates
    values: np.ndarray,      # (N,) values
    xi: np.ndarray,          # Grid X coordinates
    yi: np.ndarray,          # Grid Y coordinates
    power: float = 2.0,
    k_neighbors: int = 10
) -> np.ndarray

# Generate hazard raster
raster, transform, bounds = generate_hazard_raster(
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    config: Optional[SiteConfig] = None,
    fs_field: str = "FS_min"
) -> Tuple[np.ndarray, Affine, Tuple]

# Create Voronoi zones
voronoi_gdf = create_voronoi_zones(
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    config: Optional[SiteConfig] = None,
    hazard_field: str = "hazard_class",
    fs_field: str = "FS_min",
    id_field: str = "ID"
) -> GeoDataFrame

# Classify FS to hazard
hazard_class = fs_to_hazard_class(
    fs_value: Union[float, np.ndarray, pd.Series],
    thresholds: Optional[dict] = None
) -> Union[int, np.ndarray]
```

### 2.3 I/O Functions

```python
from hazard_engine.io import (
    load_hazard_points,
    load_corridor,
    ensure_projected,
    ensure_fs_min,
    ensure_hazard_class,
    export_raster,
    export_voronoi,
    export_report
)

# Load data
points_gdf = load_hazard_points(filepath: str, config: Optional[SiteConfig] = None)
corridor_gdf = load_corridor(filepath: str, config: Optional[SiteConfig] = None)

# Validate/normalize
corridor_gdf, points_gdf = ensure_projected(corridor_gdf, points_gdf, target_epsg=None)
points_gdf = ensure_fs_min(gdf, fs_field="FS_min")
points_gdf = ensure_hazard_class(gdf, hazard_field="hazard_class", fs_field="FS_min")

# Export
export_raster(raster_data, transform, crs, output_path, band_description="Hazard_Class")
export_voronoi(voronoi_gdf, output_path, driver="GPKG")
export_report(points_gdf, corridor_name, output_path, config=None, language="en")
```

### 2.4 Visualization Functions

```python
from hazard_engine.viz import (
    create_hazard_map,
    create_comparison_map,
    get_hazard_colormap,
    get_legend_patches
)

# Create hazard map
fig = create_hazard_map(
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    voronoi_gdf: Optional[GeoDataFrame] = None,
    raster_data: Optional[np.ndarray] = None,
    bounds: Optional[Tuple] = None,
    corridor_name: str = "",
    output_path: Optional[str] = None,
    language: str = "en",
    dpi: int = 300
) -> plt.Figure

# Get matplotlib colormap
cmap, norm = get_hazard_colormap()

# Get legend patches
patches = get_legend_patches(language="en")
```

---

## 3. Configuration System

### 3.1 SiteConfig Class

```python
from hazard_engine.config import SiteConfig, DEFAULT_CONFIG

@dataclass
class SiteConfig:
    # Site identification
    site_name: str = "Demo Site"
    site_description: str = "Road corridor hazard analysis"
    region: str = "Region"
    country: str = "Country"

    # Coordinate Reference System
    target_epsg: int = 32618

    # Interpolation parameters
    buffer_distance: float = 100.0    # meters
    raster_resolution: float = 5.0    # meters/pixel
    idw_power: float = 2.0
    idw_neighbors: int = 10

    # Field mapping
    fs_field: str = "FS_min"
    id_field_candidates: List[str]
    name_field_candidates: List[str]

    # Corridors
    corridors: Dict[str, str]

    # Output
    output_dir: str = "outputs"
    date_format: str = "%Y-%m-%d"
```

### 3.2 YAML Configuration

```yaml
# site_config.yaml
site_name: "Mountain Road Project"
site_description: "Landslide hazard analysis for Route 40"
region: "Quindío"
country: "Colombia"

target_epsg: 32618

buffer_distance: 100.0
raster_resolution: 5.0
idw_power: 2.0
idw_neighbors: 10

fs_field: "FS_min"
id_field_candidates:
  - "ID"
  - "Sondeo"
  - "point_id"
  - "fid"

corridors:
  "Main Road": "data/corridors/main.gpkg"
  "Secondary": "data/corridors/secondary.gpkg"

output_dir: "outputs"
```

### 3.3 Loading Configuration

```python
from hazard_engine.config import SiteConfig, get_config

# From YAML file
config = SiteConfig.from_yaml("site_config.yaml")

# Or use helper function (returns DEFAULT_CONFIG if file not found)
config = get_config("site_config.yaml")

# Programmatic creation
config = SiteConfig(
    site_name="My Project",
    buffer_distance=150.0,
    raster_resolution=10.0
)

# Save configuration
config.to_yaml("my_config.yaml")
```

---

## 4. Constants and Thresholds

### 4.1 INVÍAS Thresholds

```python
from hazard_engine.config import INVIAS_THRESHOLDS

INVIAS_THRESHOLDS = {
    "bins": [0, 1.0, 1.2, 1.5, 2.0, np.inf],
    "classes": [5, 4, 3, 2, 1],
    "labels": {
        1: "VERY LOW",
        2: "LOW",
        3: "MEDIUM",
        4: "HIGH",
        5: "VERY HIGH"
    },
    "labels_es": {
        1: "MUY BAJA",
        2: "BAJA",
        3: "MEDIA",
        4: "ALTA",
        5: "MUY ALTA"
    }
}
```

### 4.2 SGC Color Scheme

```python
from hazard_engine.config import HAZARD_COLORS

HAZARD_COLORS = {
    1: "#1a9641",  # Dark green - Very Low
    2: "#a6d96a",  # Light green - Low
    3: "#ffffbf",  # Yellow - Medium
    4: "#fdae61",  # Orange - High
    5: "#d7191c"   # Red - Very High
}
```

---

## 5. CLI Reference

### 5.1 Commands

```bash
# Run with demo data
hazard-engine run-demo [--output DIR]

# Process single corridor
hazard-engine run-corridor NAME \
    --points FILE \
    --corridor FILE \
    [--config FILE] \
    [--output DIR] \
    [--buffer METERS] \
    [--resolution METERS]

# Generate demo data
hazard-engine generate-demo [--output DIR] [--points N]

# Show version
hazard-engine version
```

### 5.2 Examples

```bash
# Quick demo
hazard-engine run-demo

# Custom analysis
hazard-engine run-corridor "Highway 40" \
    -p data/hazard_points.gpkg \
    -c data/corridor.gpkg \
    --buffer 150 \
    --resolution 10 \
    -o results/

# With config file
hazard-engine run-corridor "Main Road" \
    -p points.gpkg \
    -c corridor.gpkg \
    --config site_config.yaml
```

---

## 6. Output File Specifications

### 6.1 GeoTIFF Raster

| Property | Value |
|----------|-------|
| Format | GeoTIFF |
| Data Type | UInt8 |
| NoData | 0 |
| Values | 1-5 (hazard classes) |
| Compression | DEFLATE |
| Band Description | "Hazard_Class" |

### 6.2 GeoPackage Vector

| Layer | Geometry | Fields |
|-------|----------|--------|
| voronoi | Polygon | hazard_class (int), FS_min (float), point_id (str) |

### 6.3 PNG Map

| Property | Value |
|----------|-------|
| Resolution | 300 DPI |
| Size | ~20" × 10" (dual panel) |
| Format | RGB PNG |

### 6.4 Technical Report

Plain text format with sections:
1. Header (corridor name, date, methodology)
2. Executive summary (point counts)
3. Critical points (FS < 1.0)
4. Methodology reference
5. INVÍAS thresholds table

---

## 7. Error Codes and Troubleshooting

### 7.1 Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `FileNotFoundError` | Input file doesn't exist | Check file path |
| `ValueError: No valid FS values` | All FS_min are NaN | Check input data |
| `ValueError: Field not found` | Missing required column | Add column or use validators |
| `CRSError` | Invalid CRS | Specify target_epsg in config |

### 7.2 Debugging

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Now pipeline will print detailed logs
from hazard_engine import run_corridor
result = run_corridor(...)
```

---

## 8. Extending the System

### 8.1 Custom Classification Thresholds

```python
from hazard_engine.core.interpolation import reclassify_fs_to_hazard

custom_thresholds = {
    "bins": [0, 0.8, 1.0, 1.3, 1.8, np.inf],
    "classes": [5, 4, 3, 2, 1]
}

hazard = reclassify_fs_to_hazard(fs_values, thresholds=custom_thresholds)
```

### 8.2 Custom Interpolation Method

```python
from hazard_engine.core.interpolation import generate_hazard_raster
from scipy.interpolate import griddata

def my_interpolation(points, values, xi, yi):
    """Custom interpolation using scipy griddata."""
    return griddata(points, values, (xi, yi), method='cubic')

# Replace IDW in pipeline by modifying interpolation.py
```

### 8.3 Custom Output Format

```python
from hazard_engine.io.exporters import export_voronoi

# Export to different format
export_voronoi(voronoi_gdf, "output.geojson", driver="GeoJSON")
export_voronoi(voronoi_gdf, "output.shp", driver="ESRI Shapefile")
```

### 8.4 Adding New Validators

```python
from hazard_engine.io.validators import ensure_id_column

def ensure_custom_field(gdf, field_name, default_value=0):
    """Ensure custom field exists with default value."""
    if field_name not in gdf.columns:
        gdf = gdf.copy()
        gdf[field_name] = default_value
    return gdf
```

---

## 9. Dependencies

### 9.1 Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| geopandas | ≥0.12.0 | Geospatial DataFrames |
| pandas | ≥1.5.0 | Data manipulation |
| numpy | ≥1.23.0 | Numerical arrays |
| scipy | ≥1.9.0 | IDW, Voronoi |
| shapely | ≥2.0.0 | Geometry operations |
| rasterio | ≥1.3.0 | Raster I/O |
| matplotlib | ≥3.6.0 | Visualization |
| pyyaml | ≥6.0 | Configuration |
| typer | ≥0.9.0 | CLI framework |
| rich | ≥13.0.0 | Terminal formatting |

### 9.2 Optional Dependencies

| Package | Purpose |
|---------|---------|
| streamlit | Dashboard |
| folium | Interactive maps |
| pytest | Testing |

---

## 10. Performance Tuning

### 10.1 Memory Optimization

For large rasters, consider:

```python
config = SiteConfig(
    raster_resolution=10.0,  # Increase pixel size
    idw_neighbors=5          # Reduce neighbor count
)
```

### 10.2 Parallel Processing

For multiple corridors:

```python
from concurrent.futures import ProcessPoolExecutor

def process_corridor(args):
    name, points, corridor = args
    return run_corridor(name, points, corridor)

with ProcessPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process_corridor, corridor_data))
```

### 10.3 Chunked Processing

For very large point datasets:

```python
import numpy as np

# Process in chunks
chunk_size = 1000
for i in range(0, len(points), chunk_size):
    chunk = points.iloc[i:i+chunk_size]
    # Process chunk...
```
