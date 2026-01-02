# Case Study

## Demo Mountain Road Hazard Analysis

This document walks through a complete analysis using the synthetic demo data, demonstrating all system capabilities.

---

## 1. Project Context

### 1.1 Scenario

A 2-km mountain road corridor requires geotechnical hazard assessment following Colombian INVÍAS standards. Field teams have collected 20 soil samples along the alignment, performing laboratory tests to determine shear strength parameters and calculate Factor of Safety under various conditions.

### 1.2 Objectives

1. Generate a continuous hazard surface from point measurements
2. Identify critical points requiring immediate intervention
3. Create zonation polygons for planning and resource allocation
4. Produce technical documentation for engineering review

---

## 2. Input Data

### 2.1 Data Generation

The demo uses synthetic data that mimics realistic field conditions:

```bash
# Generate synthetic demo data
python -m data.generate_demo
```

This creates:
- `data/demo/hazard_points_demo.gpkg` - 20 sample points
- `data/demo/corridor_demo.gpkg` - Road corridor geometry

### 2.2 Sample Points

| ID | X (UTM) | Y (UTM) | FS_dry | FS_sat | FS_seismic | FS_min |
|----|---------|---------|--------|--------|------------|--------|
| PT-001 | 499012 | 500045 | 2.15 | 1.72 | 1.29 | 1.29 |
| PT-002 | 499156 | 499987 | 1.85 | 1.48 | 1.11 | 1.11 |
| PT-003 | 499298 | 500023 | 3.42 | 2.74 | 2.05 | 2.05 |
| ... | ... | ... | ... | ... | ... | ... |
| PT-020 | 500891 | 499978 | 0.86 | 0.69 | 0.52 | 0.52 |

**Note**: FS_min is the minimum across all loading conditions.

### 2.3 Corridor Geometry

- Type: Polygon (buffered road centerline)
- Length: ~2,000 m
- Width: ~40 m (20m buffer on each side)
- CRS: EPSG:32618 (UTM Zone 18N)

---

## 3. Running the Analysis

### 3.1 Command Line

```bash
cd /home/ozz/projects/geo/road-corridor-landslide-hazard-engine
hazard-engine run-demo
```

### 3.2 Python Script

```python
import sys
sys.path.insert(0, '.')

from hazard_engine.pipeline import run_corridor
from hazard_engine.io.loaders import load_hazard_points, load_corridor

# Load data
points_gdf = load_hazard_points('data/demo/hazard_points_demo.gpkg')
corridor_gdf = load_corridor('data/demo/corridor_demo.gpkg')

# Run analysis
result = run_corridor(
    'Demo Mountain Road',
    points_gdf,
    corridor_gdf,
    output_dir='outputs'
)
```

### 3.3 Console Output

```
============================================================
STEP 1: GENERATING SYNTHETIC DEMO DATA
============================================================
Creating synthetic corridor...
Creating 20 synthetic hazard points...
  Saved: data/demo/corridor_demo.gpkg
  Saved: data/demo/hazard_points_demo.gpkg

Demo Dataset Summary:
  Corridor: 4483m length
  Points: 20 hazard samples
  FS range: 0.66 - 3.32
  Critical (FS<1.0): 3 points

============================================================
PROCESSING CORRIDOR: DEMO MOUNTAIN ROAD
============================================================

[1/5] Validating data...
  Derived hazard_class from FS_min using INVIAS thresholds
  ✓ 20 points validated
  Hazard distribution:
    VERY LOW: 5 (25.0%)
    LOW: 6 (30.0%)
    MEDIUM: 2 (10.0%)
    HIGH: 4 (20.0%)
    VERY HIGH: 3 (15.0%)

[2/5] Creating Voronoi zones...
  ✓ 20 zones created
  Exported Voronoi zones: outputs/.../voronoi_demo_mountain_road.gpkg

[3/5] Generating hazard raster (IDW)...
  ✓ Raster: 448x80 px
  Exported raster: outputs/.../hazard_raster_demo_mountain_road.tif

[4/5] Creating hazard map...
  Saved map: outputs/.../hazard_map_demo_mountain_road.png

[5/5] Generating technical report...
  Exported report: outputs/.../report_demo_mountain_road.txt

✓ Demo Mountain Road completed successfully
  Outputs: outputs/2026-01-02/demo_mountain_road
```

---

## 4. Results Analysis

### 4.1 Hazard Distribution

| Hazard Level | Count | Percentage | Color |
|--------------|-------|------------|-------|
| VERY LOW | 5 | 25.0% | Dark Green |
| LOW | 6 | 30.0% | Light Green |
| MEDIUM | 2 | 10.0% | Yellow |
| HIGH | 4 | 20.0% | Orange |
| VERY HIGH | 3 | 15.0% | Red |

**Interpretation**:
- 55% of points are in low hazard zones (good stability)
- 35% require engineering attention (medium to high)
- 15% are critical (FS < 1.0)

### 4.2 Critical Points

Three points have FS < 1.0 and require immediate intervention:

| Point | FS_min | Hazard Class | Status |
|-------|--------|--------------|--------|
| PT-011 | 0.950 | 5 (VERY HIGH) | Near-critical |
| PT-019 | 0.859 | 5 (VERY HIGH) | Unstable |
| PT-020 | 0.663 | 5 (VERY HIGH) | Highly unstable |

**Recommended Actions**:
1. **PT-020** (FS = 0.66): Immediate stabilization - soil nailing or retaining wall
2. **PT-019** (FS = 0.86): Priority intervention - drainage + slope recontouring
3. **PT-011** (FS = 0.95): Enhanced monitoring + preventive measures

### 4.3 Spatial Patterns

The hazard map reveals:
- **Western sector**: Higher hazard concentration (points PT-011, PT-019, PT-020)
- **Central sector**: Predominantly stable conditions
- **Eastern sector**: Mixed stability with isolated high-hazard zones

This pattern suggests geological or topographical factors in the western area warrant further investigation.

---

## 5. Output Files

### 5.1 Directory Structure

```
outputs/2026-01-02/demo_mountain_road/
├── hazard_map_demo_mountain_road.png     # 558 KB
├── hazard_raster_demo_mountain_road.tif  # 2.2 KB
├── report_demo_mountain_road.txt         # 1.4 KB
└── voronoi_demo_mountain_road.gpkg       # 115 KB
```

### 5.2 Hazard Map

The map shows dual visualization:

**Left Panel: Voronoi Tessellation**
- Discrete zones where each zone takes the hazard class of its nearest point
- Clear boundaries between zones
- Useful for planning and resource allocation

**Right Panel: IDW Interpolation**
- Continuous surface showing gradual transitions
- Smoother representation of hazard gradients
- Better for understanding spatial patterns

### 5.3 Technical Report

```
================================================================================
TECHNICAL REPORT - LANDSLIDE HAZARD ASSESSMENT
================================================================================
Corridor: Demo Mountain Road
Date: 2026-01-02
Methodology: INVIAS / SGC Standards

1. EXECUTIVE SUMMARY
----------------------------------------
Total points analyzed: 20
  - VERY LOW: 5 points (25.0%)
  - LOW: 6 points (30.0%)
  - MEDIUM: 2 points (10.0%)
  - HIGH: 4 points (20.0%)
  - VERY HIGH: 3 points (15.0%)

2. CRITICAL POINTS (FS < 1.0)
----------------------------------------
  WARNING: 3 points require immediate intervention
  - Point PT-011: FS = 0.950
  - Point PT-019: FS = 0.859
  - Point PT-020: FS = 0.663

3. METHODOLOGY
----------------------------------------
  - Slope stability analysis (infinite slope method)
  - Factor of Safety calculation for multiple scenarios
  - Hazard classification per INVIAS thresholds
  - IDW spatial interpolation of continuous FS values
  - Voronoi tessellation for hazard zonation
```

### 5.4 GeoTIFF Raster

Can be loaded in any GIS software:
- QGIS: Layer → Add Raster Layer
- ArcGIS: Add Data
- Python: `rasterio.open("hazard_raster.tif")`

Properties:
- Resolution: 5m × 5m pixels
- Values: 0 (NoData), 1-5 (hazard classes)
- CRS: EPSG:32618

### 5.5 Voronoi GeoPackage

Can be loaded as vector layer:
- Contains 20 polygon features
- Attributes: hazard_class, FS_min, point_id

---

## 6. Integration with GIS

### 6.1 Loading in QGIS

1. Open QGIS
2. Layer → Add Vector Layer → Select `voronoi_demo_mountain_road.gpkg`
3. Layer → Add Raster Layer → Select `hazard_raster_demo_mountain_road.tif`
4. Apply SGC color scheme:
   - Right-click layer → Properties → Symbology
   - Classified by `hazard_class`
   - Apply colors: 1=#1a9641, 2=#a6d96a, 3=#ffffbf, 4=#fdae61, 5=#d7191c

### 6.2 WebGIS Integration

The outputs can be published to web mapping services:
- GeoServer: Upload GeoTIFF and GeoPackage
- Mapbox: Convert to vector tiles
- Leaflet/Folium: Load as WMS/WMTS layers

---

## 7. Engineering Recommendations

Based on the analysis:

### 7.1 Immediate Actions (Critical Points)

| Point | Recommended Intervention | Priority |
|-------|-------------------------|----------|
| PT-020 | Soil nailing + drainage | URGENT |
| PT-019 | Retaining structure | HIGH |
| PT-011 | Enhanced drainage | HIGH |

### 7.2 Medium-Term Actions

- Install inclinometers at critical points
- Implement surface drainage improvements
- Revegetation of exposed slopes

### 7.3 Long-Term Monitoring

- Quarterly inspections during rainy season
- Annual geotechnical review
- Update hazard maps with new data

---

## 8. Reproducibility

### 8.1 Exact Reproduction

To reproduce this analysis:

```bash
# Clone repository
git clone https://github.com/yourusername/road-corridor-landslide-hazard-engine.git
cd road-corridor-landslide-hazard-engine

# Install dependencies
pip install -e .

# Generate same demo data (fixed random seed)
python -m data.generate_demo

# Run analysis
hazard-engine run-demo
```

### 8.2 With Your Data

Replace demo files with your data:

```bash
hazard-engine run-corridor "My Road" \
    --points my_hazard_points.gpkg \
    --corridor my_corridor.gpkg
```

---

## 9. Lessons Learned

### 9.1 Technical Insights

1. **Continuous interpolation is superior**: Interpolating FS values (not classes) produces smoother, more defensible surfaces
2. **Phantom points are essential**: Without them, boundary Voronoi cells are unbounded
3. **Field flexibility is crucial**: Real-world data has varied naming conventions

### 9.2 Best Practices

1. Always validate input data quality before processing
2. Use the minimum FS across all conditions (worst case)
3. Document methodology and thresholds in reports
4. Archive outputs with date tags for traceability

---

## 10. Next Steps

### 10.1 Extend Analysis

- Add more sample points in critical areas
- Include DEM-derived slope angle as secondary factor
- Integrate rainfall data for dynamic hazard assessment

### 10.2 Scale Up

- Process multiple corridors in parallel
- Build regional hazard database
- Develop predictive models from historical data
