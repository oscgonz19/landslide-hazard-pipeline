"""
Landslide Hazard Engine Dashboard
Home page - Project overview and quick start
"""

import streamlit as st
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Landslide Hazard Engine",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title
st.title("🏔️ Road Corridor Landslide Hazard Engine")
st.markdown("**Geotechnical hazard analysis following INVÍAS/SGC standards**")

st.divider()

# Main content
col1, col2 = st.columns([2, 1])

with col1:
    st.header("About This Project")
    st.markdown("""
    End-to-end pipeline for landslide hazard assessment on mountain road corridors.

    **Pipeline**:
    1. **Load** geotechnical sample points with Factor of Safety (FS) values
    2. **Interpolate** continuous FS surface using IDW
    3. **Classify** hazard levels per INVÍAS thresholds
    4. **Generate** maps, rasters, and technical reports

    **Key Features**:
    - Interpolates **continuous FS values** (not discrete classes) for smoother surfaces
    - **Voronoi tessellation** with phantom points for closed boundary zones
    - Automatic CRS detection and alignment
    - Robust field mapping for varied input formats
    """)

with col2:
    st.header("INVÍAS Classification")
    st.markdown("""
    | FS Range | Level |
    |----------|-------|
    | FS ≤ 1.0 | 🔴 VERY HIGH |
    | 1.0 - 1.2 | 🟠 HIGH |
    | 1.2 - 1.5 | 🟡 MEDIUM |
    | 1.5 - 2.0 | 🟢 LOW |
    | FS > 2.0 | 🟢 VERY LOW |

    **Critical**: FS < 1.0 (unstable)
    """)

st.divider()

# Quick Start
st.header("🚀 Quick Start")

tab1, tab2, tab3 = st.tabs(["Run Demo", "Upload Data", "View Results"])

with tab1:
    st.markdown("""
    Run the engine with synthetic demo data:

    ```bash
    # Terminal
    make run-demo

    # Or using CLI directly
    hazard-engine run-demo
    ```

    This generates synthetic hazard points and runs the full pipeline.
    """)

    if st.button("Generate Demo Data"):
        with st.spinner("Generating synthetic data..."):
            try:
                import sys
                sys.path.insert(0, str(Path(__file__).parent.parent))
                from data.generate_demo import create_demo_dataset

                output_path = Path(__file__).parent.parent / "data" / "demo"
                create_demo_dataset(output_path)
                st.success(f"Demo data created in: {output_path}")
            except Exception as e:
                st.error(f"Error: {e}")

with tab2:
    st.markdown("**Upload your own data:**")

    col_points, col_corridor = st.columns(2)

    with col_points:
        points_file = st.file_uploader(
            "Hazard Points (GeoPackage)",
            type=["gpkg", "geojson", "shp"],
            key="points"
        )

    with col_corridor:
        corridor_file = st.file_uploader(
            "Corridor Geometry (GeoPackage)",
            type=["gpkg", "geojson", "shp"],
            key="corridor"
        )

    if points_file and corridor_file:
        st.info("Files uploaded! Navigate to the Analysis page to run the pipeline.")

with tab3:
    st.markdown("**Recent outputs:**")

    outputs_dir = Path(__file__).parent.parent / "outputs"
    if outputs_dir.exists():
        output_dates = sorted(outputs_dir.iterdir(), reverse=True)
        if output_dates:
            for date_dir in output_dates[:5]:
                if date_dir.is_dir():
                    st.markdown(f"📁 **{date_dir.name}**")
                    for corridor_dir in date_dir.iterdir():
                        if corridor_dir.is_dir():
                            st.markdown(f"  └─ {corridor_dir.name}/")
        else:
            st.info("No outputs yet. Run the pipeline first!")
    else:
        st.info("No outputs directory. Run `make run-demo` to get started.")

st.divider()

# Technical info
with st.expander("📚 Technical Background"):
    st.markdown("""
    ### Factor of Safety (FS)

    The Factor of Safety expresses slope stability as:

    ```
    FS = Resisting Forces / Driving Forces
    ```

    - **FS < 1.0**: Unstable (failure likely without intervention)
    - **FS = 1.0**: Critical equilibrium
    - **FS > 1.0**: Stable (resisting forces exceed driving)

    ### IDW Interpolation

    Inverse Distance Weighting estimates values at unsampled locations using:

    ```
    Z(x) = Σ[w_i × z_i] / Σ[w_i]

    where w_i = 1 / d_i^p
    ```

    The power parameter `p=2` (inverse square) is standard for geotechnical applications.

    ### Why Continuous Interpolation?

    We interpolate **continuous FS values** first, then reclassify to hazard classes.
    This avoids artificial boundaries that arise from interpolating discrete categories.
    """)

# Sidebar
st.sidebar.header("Navigation")
st.sidebar.markdown("""
- **Home**: Overview (this page)
- **Analysis**: Run pipeline
- **Map Viewer**: Interactive maps
- **Methodology**: Technical details
""")

st.sidebar.divider()

st.sidebar.markdown("### About")
st.sidebar.caption("""
Road Corridor Landslide Hazard Engine v1.0.0

Methodology: INVÍAS / SGC (Colombian Standards)

[GitHub Repository](#) | [Documentation](#)
""")
