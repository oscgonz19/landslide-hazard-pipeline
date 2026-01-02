# Pipeline Explained

## Step-by-Step Processing Workflow

This document explains each stage of the hazard analysis pipeline, from raw input data to final outputs.

---

## Pipeline Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        HAZARD ENGINE PIPELINE                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐      │
│   │  LOAD    │ ──► │ VALIDATE │ ──► │  PROCESS │ ──► │  OUTPUT  │      │
│   └──────────┘     └──────────┘     └──────────┘     └──────────┘      │
│        │                │                 │                │            │
│   ┌────┴────┐     ┌────┴────┐      ┌────┴────┐      ┌────┴────┐       │
│   │ Points  │     │  CRS    │      │ Voronoi │      │ GeoTIFF │       │
│   │ (.gpkg) │     │ Align   │      │ Zones   │      │ Raster  │       │
│   ├─────────┤     ├─────────┤      ├─────────┤      ├─────────┤       │
│   │Corridor │     │ Field   │      │  IDW    │      │  Maps   │       │
│   │ (.gpkg) │     │ Mapping │      │ Interp. │      │ (.png)  │       │
│   └─────────┘     ├─────────┤      ├─────────┤      ├─────────┤       │
│                   │ Derive  │      │ INVÍAS  │      │ Report  │       │
│                   │ FS_min  │      │ Classif.│      │ (.txt)  │       │
│                   └─────────┘      └─────────┘      └─────────┘       │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Stage 1: Data Loading

### Purpose
Read geospatial files and prepare them for processing.

### Supported Formats
- **GeoPackage** (.gpkg) - Recommended
- **Shapefile** (.shp)
- **GeoJSON** (.geojson)

### Input Requirements

#### Hazard Points File
Contains sample locations with geotechnical measurements:

| Field | Type | Description | Required |
|-------|------|-------------|----------|
| geometry | Point | Sample location | Yes |
| FS_min | Float | Minimum Factor of Safety | Yes* |
| FS_dry | Float | FS under dry conditions | No |
| FS_sat | Float | FS under saturated conditions | No |
| FS_seismic | Float | FS under seismic loading | No |
| ID | String/Int | Point identifier | No** |

*If not present, calculated from other FS columns
**If not present, generated automatically

#### Corridor File
Contains the road geometry:

| Field | Type | Description | Required |
|-------|------|-------------|----------|
| geometry | LineString/Polygon | Road alignment or buffered area | Yes |
| Name | String | Corridor identifier | No |

### Code Example

```python
from hazard_engine.io.loaders import load_hazard_points, load_corridor

# Load data
points_gdf = load_hazard_points("data/hazard_points.gpkg")
corridor_gdf = load_corridor("data/corridor.gpkg")

# Check what was loaded
print(f"Loaded {len(points_gdf)} points")
print(f"CRS: {points_gdf.crs}")
print(f"Columns: {list(points_gdf.columns)}")
```

---

## Stage 2: Data Validation

### Purpose
Ensure data quality and normalize field names for consistent processing.

### Validation Steps

#### 2.1 CRS Alignment
- Detects if input is in geographic coordinates (lat/lon)
- Auto-detects appropriate UTM zone from data centroid
- Reprojects all data to common projected CRS

```python
from hazard_engine.io.validators import ensure_projected

# Automatically align CRS
corridor_gdf, points_gdf = ensure_projected(corridor_gdf, points_gdf)
```

#### 2.2 Field Mapping
The system searches for common field names and normalizes them:

| Standard Field | Searched Names |
|---------------|----------------|
| `ID` | ID, point_id, Sondeo, SONDEO, fid, FID, OBJECTID |
| `FS_min` | FS_min, FS_MIN, fs_min |
| `hazard_class` | hazard_class, haz_num, CLASIFICACION |

```python
from hazard_engine.io.validators import ensure_id_column, ensure_fs_min

points_gdf = ensure_id_column(points_gdf)
points_gdf = ensure_fs_min(points_gdf)
```

#### 2.3 Derive Missing Fields

**FS_min Calculation**:
If `FS_min` is not present, it's calculated as the minimum of all `FS_*` columns:

```python
# Automatic derivation
FS_min = min(FS_dry, FS_sat, FS_seismic, ...)
```

**Hazard Class Derivation**:
If `hazard_class` is not present, it's derived from `FS_min` using INVÍAS thresholds.

#### 2.4 Geometry Validation
- Converts non-Point geometries to centroids
- Removes invalid or empty geometries
- Logs warnings for data quality issues

---

## Stage 3: Voronoi Tessellation

### Purpose
Create discrete hazard zones where each zone inherits the hazard class from its nearest sample point.

### How It Works

1. **Extract Point Coordinates**: Get (x, y) from each sample point
2. **Add Phantom Points**: Place points at bounding box corners (3× buffer distance away)
3. **Compute Voronoi Diagram**: Using scipy.spatial.Voronoi
4. **Extract Real Regions**: Keep only polygons for actual sample points
5. **Clip to Corridor**: Intersect with corridor buffer

### Why Phantom Points?

Standard Voronoi tessellation produces infinite (unbounded) cells at boundaries:

```
Without Phantom Points:          With Phantom Points:

    ∞←───────○────────→∞              ┌──────○──────┐
             │                        │      │      │
    ∞←───────○────────→∞              │      ○      │
             │                        │      │      │
    ∞←───────○────────→∞              └──────○──────┘

   (Open cells)                  (Closed cells)
```

Phantom points force all boundary cells to close, enabling proper clipping.

### Code Example

```python
from hazard_engine.core.tessellation import create_voronoi_zones

voronoi_gdf = create_voronoi_zones(
    points_gdf,
    corridor_gdf,
    config,
    hazard_field="hazard_class",
    fs_field="FS_min",
    id_field="ID"
)

# Result: GeoDataFrame with polygons
print(f"Created {len(voronoi_gdf)} zones")
```

### Output Attributes

| Field | Description |
|-------|-------------|
| geometry | Voronoi polygon (clipped) |
| hazard_class | Hazard level (1-5) |
| FS_min | Factor of Safety value |
| point_id | Source point identifier |

---

## Stage 4: IDW Interpolation

### Purpose
Generate a continuous hazard surface by interpolating Factor of Safety values across the corridor.

### Why Interpolate Continuous Values?

Many implementations interpolate discrete hazard classes (1-5), which creates problems:

```
Interpolating Classes:           Interpolating FS (Continuous):

   5 | 4 | 3 | 2 | 1                 0.8 → 1.1 → 1.4 → 1.7 → 2.2
   ─┼───┼───┼───┼───                 ────────────────────────────
   Sharp boundaries               Smooth transitions
   Artifacts at edges             Natural gradient
```

**Our approach**: Interpolate continuous FS values first, then reclassify to hazard classes.

### IDW Algorithm

For each grid cell, estimate the value as a weighted average of nearby sample points:

```
           Σ(w_i × z_i)
Z(x,y) = ───────────────
              Σ(w_i)

where w_i = 1 / d_i^p
```

- `z_i` = Value at sample point i
- `d_i` = Distance from grid cell to sample point i
- `p` = Power parameter (default = 2, inverse square)

### Processing Steps

1. **Create Analysis Grid**:
   - Buffer corridor by configured distance (default: 100m)
   - Generate regular grid at configured resolution (default: 5m)

2. **Build KD-Tree**: Efficient spatial index for neighbor queries

3. **For Each Grid Cell**:
   - Find k nearest sample points (default: 10)
   - Calculate inverse distance weights
   - Compute weighted average of FS values

4. **Apply Spatial Mask**: Set cells outside corridor buffer to NoData

5. **Reclassify**: Convert continuous FS to discrete hazard classes

### Code Example

```python
from hazard_engine.core.interpolation import generate_hazard_raster

raster_data, transform, bounds = generate_hazard_raster(
    points_gdf,
    corridor_gdf,
    config,
    fs_field="FS_min"
)

# Result: 2D numpy array with hazard classes (1-5)
print(f"Raster shape: {raster_data.shape}")
print(f"Bounds: {bounds}")
```

### Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `buffer_distance` | 100 m | Buffer around corridor |
| `raster_resolution` | 5 m | Pixel size |
| `idw_power` | 2.0 | Distance weighting exponent |
| `idw_neighbors` | 10 | Number of neighbors |

---

## Stage 5: Classification

### Purpose
Convert continuous Factor of Safety values to discrete hazard classes using INVÍAS thresholds.

### INVÍAS Thresholds

```python
INVIAS_THRESHOLDS = {
    "bins": [0, 1.0, 1.2, 1.5, 2.0, ∞],
    "classes": [5, 4, 3, 2, 1]
}
```

| FS Range | Class | Level | Color |
|----------|-------|-------|-------|
| FS ≤ 1.0 | 5 | VERY HIGH | Red |
| 1.0 < FS ≤ 1.2 | 4 | HIGH | Orange |
| 1.2 < FS ≤ 1.5 | 3 | MEDIUM | Yellow |
| 1.5 < FS ≤ 2.0 | 2 | LOW | Light Green |
| FS > 2.0 | 1 | VERY LOW | Dark Green |

### Code Example

```python
from hazard_engine.core.classification import fs_to_hazard_class

# Single value
hazard = fs_to_hazard_class(0.85)  # Returns 5 (VERY HIGH)

# Array of values
import numpy as np
fs_values = np.array([0.8, 1.1, 1.4, 1.8, 2.5])
hazard_classes = fs_to_hazard_class(fs_values)
# Returns [5, 4, 3, 2, 1]
```

---

## Stage 6: Output Generation

### Purpose
Create publication-ready outputs for engineering review and GIS integration.

### Output Files

#### 6.1 Hazard Raster (GeoTIFF)

```
hazard_raster_{corridor_name}.tif
```

- Format: GeoTIFF with DEFLATE compression
- Values: 0 (NoData), 1-5 (hazard classes)
- CRS: Same as input data
- Resolution: Configured (default 5m)

#### 6.2 Voronoi Zones (GeoPackage)

```
voronoi_{corridor_name}.gpkg
```

- Format: OGC GeoPackage
- Geometry: Polygons
- Attributes: hazard_class, FS_min, point_id

#### 6.3 Hazard Map (PNG)

```
hazard_map_{corridor_name}.png
```

- Resolution: 300 DPI
- Layout: Side-by-side Voronoi + IDW
- Legend: SGC standard colors
- Labels: Point IDs

#### 6.4 Technical Report (TXT)

```
report_{corridor_name}.txt
```

Contents:
- Executive summary
- Hazard distribution statistics
- Critical points list (FS < 1.0)
- Methodology reference
- INVÍAS thresholds table

### Code Example

```python
from hazard_engine.io.exporters import export_raster, export_voronoi, export_report
from hazard_engine.viz.maps import create_hazard_map

# Export raster
export_raster(raster_data, transform, crs, "outputs/hazard.tif")

# Export Voronoi
export_voronoi(voronoi_gdf, "outputs/voronoi.gpkg")

# Create map
create_hazard_map(
    points_gdf, corridor_gdf, voronoi_gdf,
    raster_data, bounds, "My Corridor",
    output_path="outputs/hazard_map.png"
)

# Generate report
export_report(points_gdf, "My Corridor", "outputs/report.txt")
```

---

## Complete Pipeline Example

```python
from hazard_engine import run_corridor
from hazard_engine.io.loaders import load_hazard_points, load_corridor
from hazard_engine.config import SiteConfig

# 1. Load configuration
config = SiteConfig(
    site_name="Mountain Road Project",
    buffer_distance=100.0,
    raster_resolution=5.0,
    target_epsg=32618
)

# 2. Load data
points = load_hazard_points("data/hazard_points.gpkg")
corridor = load_corridor("data/corridor.gpkg")

# 3. Run complete pipeline
result = run_corridor(
    corridor_name="Main Highway",
    points_gdf=points,
    corridor_gdf=corridor,
    config=config,
    output_dir="outputs"
)

# 4. Access results
print(f"Processed {len(result['points'])} points")
print(f"Created {len(result['voronoi'])} zones")
print(f"Outputs saved to: {result['output_path']}")
```

---

## Error Handling

### Common Issues and Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| "No valid FS values" | All FS_min values are NaN | Check input data for valid numeric values |
| "CRS mismatch" | Different coordinate systems | Let engine auto-align or specify target_epsg |
| "No hazard_class derived" | Missing FS data | Ensure at least one FS column exists |
| "Empty Voronoi result" | Points outside corridor | Check that points are within corridor bounds |

### Logging

The pipeline prints progress messages at each stage:

```
[1/5] Validating data...
  ✓ 20 points validated
[2/5] Creating Voronoi zones...
  ✓ 20 zones created
[3/5] Generating hazard raster (IDW)...
  ✓ Raster: 448x80 px
[4/5] Creating hazard map...
  Saved map: outputs/hazard_map.png
[5/5] Generating technical report...
  Exported report: outputs/report.txt
```

---

## Performance Considerations

| Data Size | Points | Grid Cells | Typical Time |
|-----------|--------|------------|--------------|
| Small | < 50 | < 10,000 | < 5 seconds |
| Medium | 50-200 | 10,000-100,000 | 5-30 seconds |
| Large | 200-1000 | 100,000-1,000,000 | 30s - 3 min |

Bottlenecks:
1. IDW interpolation (scales with grid size × k-neighbors)
2. Map rendering (matplotlib figure creation)

Optimization tips:
- Increase `raster_resolution` for faster processing
- Reduce `idw_neighbors` if acceptable
- Process corridors in parallel for multi-corridor projects
