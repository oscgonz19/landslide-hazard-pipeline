#!/usr/bin/env python3
"""
CLI for Road Corridor Landslide Hazard Engine.

Usage:
    hazard-engine run-demo              # Run with synthetic demo data
    hazard-engine run-corridor ...      # Process single corridor
    hazard-engine run-all ...           # Process all corridors
    hazard-engine generate-demo         # Generate synthetic demo data
"""

import typer
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="hazard-engine",
    help="Road Corridor Landslide Hazard Engine - INVIAS/SGC Methodology"
)
console = Console()


@app.command()
def run_demo(
    output_dir: str = typer.Option("outputs", "--output", "-o", help="Output directory"),
):
    """
    Run the pipeline with synthetic demo data.

    This is the quickest way to see the engine in action. Uses pre-generated
    synthetic data that demonstrates all features.
    """
    from hazard_engine import run_corridor
    from hazard_engine.config import DEFAULT_CONFIG
    from hazard_engine.io.loaders import load_hazard_points, load_corridor

    console.print("\n[bold cyan]Road Corridor Landslide Hazard Engine[/bold cyan]")
    console.print("[dim]Demo Mode - Synthetic Data[/dim]\n")

    # Load demo data
    demo_dir = Path(__file__).parent.parent / "data" / "demo"
    points_file = demo_dir / "hazard_points_demo.gpkg"
    corridor_file = demo_dir / "corridor_demo.gpkg"

    if not points_file.exists() or not corridor_file.exists():
        console.print("[yellow]Demo data not found. Generating...[/yellow]")
        from .main import generate_demo
        generate_demo()

    points_gdf = load_hazard_points(str(points_file))
    corridor_gdf = load_corridor(str(corridor_file))

    result = run_corridor(
        "Demo Corridor",
        points_gdf,
        corridor_gdf,
        output_dir=output_dir,
    )

    if result:
        _print_result_table([result])
        console.print("\n[bold green]✓ Demo completed successfully[/bold green]")
        console.print(f"[dim]Outputs in: {result['output_path']}[/dim]")
    else:
        console.print("[bold red]✗ Demo failed[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def run_corridor(
    corridor_name: str = typer.Argument(..., help="Corridor name"),
    points_file: str = typer.Option(..., "--points", "-p", help="Hazard points GeoPackage"),
    corridor_file: str = typer.Option(..., "--corridor", "-c", help="Corridor geometry GeoPackage"),
    config_file: Optional[str] = typer.Option(None, "--config", help="YAML config file"),
    output_dir: str = typer.Option("outputs", "--output", "-o", help="Output directory"),
    buffer: float = typer.Option(100.0, "--buffer", "-b", help="Buffer distance (meters)"),
    resolution: float = typer.Option(5.0, "--resolution", "-r", help="Raster resolution (m/pixel)"),
):
    """
    Process a single corridor.

    Example:
        hazard-engine run-corridor "Main Road" -p points.gpkg -c corridor.gpkg
    """
    from hazard_engine import run_corridor as _run_corridor
    from hazard_engine.config import SiteConfig
    from hazard_engine.io.loaders import load_hazard_points, load_corridor

    console.print(f"\n[bold cyan]Processing: {corridor_name}[/bold cyan]\n")

    # Load config or use defaults
    if config_file:
        config = SiteConfig.from_yaml(config_file)
    else:
        config = SiteConfig(
            buffer_distance=buffer,
            raster_resolution=resolution,
        )

    points_gdf = load_hazard_points(points_file, config)
    corridor_gdf = load_corridor(corridor_file, config)

    result = _run_corridor(
        corridor_name,
        points_gdf,
        corridor_gdf,
        config=config,
        output_dir=output_dir,
    )

    if result:
        _print_result_table([result])
        console.print(f"\n[bold green]✓ {corridor_name} completed[/bold green]")
    else:
        console.print(f"[bold red]✗ {corridor_name} failed[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def generate_demo(
    output_dir: str = typer.Option("data/demo", "--output", "-o", help="Output directory"),
    n_points: int = typer.Option(25, "--points", "-n", help="Number of demo points"),
):
    """
    Generate synthetic demo data for testing.

    Creates:
    - hazard_points_demo.gpkg: Synthetic hazard points with FS values
    - corridor_demo.gpkg: Synthetic corridor geometry
    """
    from data.generate_demo import create_demo_dataset

    console.print("\n[bold cyan]Generating Demo Data[/bold cyan]\n")

    output_path = Path(output_dir)
    create_demo_dataset(output_path, n_points=n_points)

    console.print(f"\n[bold green]✓ Demo data created in: {output_path}[/bold green]")


@app.command()
def version():
    """Show version information."""
    from hazard_engine import __version__
    console.print(f"Road Corridor Landslide Hazard Engine v{__version__}")
    console.print("Methodology: INVIAS / SGC (Colombian Standards)")


def _print_result_table(results: list):
    """Print summary table of results."""
    table = Table(title="Analysis Results")
    table.add_column("Corridor", style="cyan")
    table.add_column("Points", justify="right")
    table.add_column("Critical (FS<1.0)", justify="right", style="red")
    table.add_column("High Hazard", justify="right", style="yellow")
    table.add_column("Output Path", style="dim")

    for res in results:
        points = res["points"]
        critical = len(points[points["FS_min"] < 1.0]) if "FS_min" in points.columns else 0
        high_hazard = len(points[points["hazard_class"] >= 4]) if "hazard_class" in points.columns else 0

        table.add_row(
            res["name"],
            str(len(points)),
            str(critical),
            str(high_hazard),
            str(res["output_path"]),
        )

    console.print(table)


if __name__ == "__main__":
    app()
