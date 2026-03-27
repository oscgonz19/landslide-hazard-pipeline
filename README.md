# Road Corridor Landslide Hazard Engine

> **End-to-end geotechnical hazard analysis pipeline for mountain road infrastructure**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<p align="center">
  <img src="assets/hazard_map_example.png" alt="Hazard Map Example" width="800"/>
</p>

## Problem Statement

Mountain roads in landslide-prone regions face recurring slope failures that threaten infrastructure, communities, and economic connectivity. Traditional hazard assessment is manual, non-reproducible, and difficult to scale.

**This engine automates** the geotechnical hazard mapping workflow following Colombian national standards (INVÍAS/SGC), transforming field data into actionable hazard maps and technical reports.

## What This Does

```
📊 Field Data (Factor of Safety)
        ↓
🔬 Spatial Interpolation (IDW)
        ↓
📐 Hazard Classification (INVÍAS thresholds)
        ↓
🗺️ Hazard Maps + Technical Reports
```

**Input**: Geotechnical sample points with Factor of Safety (FS) values + road corridor geometry

**Output**:
- Hazard raster (GeoTIFF) for GIS integration
- Voronoi zonation polygons (GeoPackage)
- Publication-quality maps (PNG, 300 DPI)
- Technical reports for engineering review

## Quick Start

### 1. Install

```bash
git clone https://github.com/yourusername/road-corridor-landslide-hazard-engine.git
cd road-corridor-landslide-hazard-engine
pip install -e .
```

### 2. Run Demo (Synthetic Data)

```bash
# Generate synthetic demo data
python -m data.generate_demo

# Run the full pipeline
hazard-engine run-demo
```

### 3. Run with Your Data

```bash
hazard-engine run-corridor "My Corridor" \
    --points data/my_hazard_points.gpkg \
    --corridor data/my_corridor.gpkg \
    --output outputs/
```

### 4. Launch Dashboard

```bash
streamlit run app/Home.py
```

## Pipeline Architecture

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

## INVÍAS Hazard Classification

The engine implements the official Colombian road institute (INVÍAS) hazard classification:

| Factor of Safety | Hazard Class | Level | Required Action |
|-----------------|--------------|-------|-----------------|
| FS ≤ 1.0 | 5 | 🔴 VERY HIGH | Immediate intervention |
| 1.0 < FS ≤ 1.2 | 4 | 🟠 HIGH | Priority stabilization |
| 1.2 < FS ≤ 1.5 | 3 | 🟡 MEDIUM | Engineering measures |
| 1.5 < FS ≤ 2.0 | 2 | 🟢 LOW | Routine monitoring |
| FS > 2.0 | 1 | 🟢 VERY LOW | Standard maintenance |

**Critical threshold**: FS < 1.0 indicates an unstable slope where driving forces exceed resisting forces.

## Key Features

### Spatial Analysis
- **IDW Interpolation**: Inverse Distance Weighting on continuous FS values (not discrete classes) for smoother, more defensible surfaces
- **Voronoi Tessellation**: With phantom boundary points to ensure closed polygons at corridor edges
- **Automatic CRS Handling**: Auto-detects UTM zone and aligns all inputs

### Data Robustness
- Flexible field mapping (handles `FS_min`, `FS_seco`, `FS_sat`, etc.)
- Derives missing fields from available data
- Converts non-point geometries to centroids
- Validates and logs data quality issues

### Outputs
- **GeoTIFF**: Hazard raster with nodata handling, DEFLATE compression
- **GeoPackage**: Voronoi zones with attributes (FS, hazard class, point ID)
- **PNG Maps**: Side-by-side Voronoi + IDW visualization with SGC colors
- **Technical Reports**: Summary statistics and critical point identification

## Project Structure

```
road-corridor-landslide-hazard-engine/
├── hazard_engine/          # Core Python package
│   ├── core/               # Analysis algorithms
│   │   ├── interpolation.py    # IDW implementation
│   │   ├── tessellation.py     # Voronoi with phantom points
│   │   └── classification.py   # INVÍAS thresholds
│   ├── io/                 # Input/Output
│   │   ├── loaders.py          # GeoPackage/Shapefile readers
│   │   ├── validators.py       # Data normalization
│   │   └── exporters.py        # Raster/vector/report writers
│   ├── viz/                # Visualization
│   │   ├── maps.py             # Hazard map generation
│   │   └── colors.py           # SGC color scheme
│   ├── config.py           # Site configuration system
│   └── pipeline.py         # Main orchestrator
├── cli/                    # Command-line interface (Typer)
├── app/                    # Streamlit dashboard
├── data/
│   ├── demo/               # Synthetic demo data
│   └── generate_demo.py    # Demo data generator
├── notebooks/              # Jupyter tutorials
├── tests/                  # Unit tests
└── docs/                   # Documentation
```

## Configuration

Create a `site_config.yaml` for your project:

```yaml
site_name: "My Road Project"
region: "Andean Region"
country: "Colombia"

# CRS (auto-detects if not specified)
target_epsg: 32618  # UTM Zone 18N

# Analysis parameters
buffer_distance: 100.0  # meters
raster_resolution: 5.0  # meters/pixel
idw_power: 2.0
idw_neighbors: 10

# Field mapping
fs_field: "FS_min"
id_field_candidates: ["ID", "Sondeo", "fid"]

# Corridors
corridors:
  "Main Road": "data/corridor_main.gpkg"
  "Secondary Road": "data/corridor_secondary.gpkg"
```

## Technical Background

### Why IDW on Continuous FS?

Many implementations interpolate discrete hazard classes (1-5), which creates artificial boundaries and stair-step artifacts. This engine:

1. **Interpolates continuous FS values** using IDW
2. **Reclassifies to discrete classes** using INVÍAS thresholds

This produces smoother hazard surfaces that better represent the gradational nature of slope stability.

### Voronoi with Phantom Points

Standard Voronoi tessellation produces infinite (unbounded) cells at boundaries. We add "phantom points" beyond the analysis extent to:

1. Force all boundary cells to close
2. Clip resulting polygons to the corridor buffer
3. Ensure complete spatial coverage

## Author

**Oscar Antonio Gonzalez G.** — Geologist transitioning to Geospatial AI / Risk Engineering

- Background: Geological fieldwork, slope stability analysis, GIS
- Focus: Automating geoscience workflows with Python and cloud computing

## Portfolio Context

This project demonstrates:
- **Geospatial Engineering**: Production-grade Python package with proper structure
- **Domain Expertise**: Real geotechnical methodology (INVÍAS/SGC standards)
- **Data Pipeline Design**: End-to-end from raw data to decision-support outputs
- **Reproducibility**: Synthetic data generation for demonstration

Part of a broader portfolio including:
- [Vegetation Change Intelligence Platform](link) — GEE-based satellite analysis
- [Climate-Terrain Susceptibility Model](link) — ML landslide prediction

## License

MIT License - See [LICENSE](LICENSE) for details.

## References

- INVÍAS (Instituto Nacional de Vías) - Manual de Diseño Geométrico de Carreteras
- SGC (Servicio Geológico Colombiano) - Guía Metodológica para Estudios de Amenaza
- Cruden, D.M. & Varnes, D.J. (1996) - Landslide Types and Processes
