# Apéndice Técnico

## Referencia de API, Configuración y Guía de Extensión

---

## 1. Estructura del Paquete

```
hazard_engine/
├── __init__.py          # Exportaciones de API pública
├── config.py            # Sistema de configuración
├── pipeline.py          # Orquestador principal
├── core/                # Algoritmos de análisis
│   ├── interpolation.py # Implementación IDW
│   ├── tessellation.py  # Voronoi con puntos fantasma
│   └── classification.py# Umbrales INVÍAS
├── io/                  # Entrada/Salida
│   ├── loaders.py       # Lectores de archivos
│   ├── validators.py    # Normalización de datos
│   └── exporters.py     # Escritores de salida
└── viz/                 # Visualización
    ├── maps.py          # Generación de mapas
    └── colors.py        # Esquema de colores SGC
```

---

## 2. API Pública

### 2.1 Funciones de Alto Nivel

```python
from hazard_engine import run_corridor, run_all_corridors

# Procesar corredor único
resultado = run_corridor(
    corridor_name: str,
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    config: Optional[SiteConfig] = None,
    output_dir: str = "outputs",
    date_tag: Optional[str] = None
) -> Dict[str, Any]

# Procesar múltiples corredores
resultados = run_all_corridors(
    points_file: str,
    corridor_files: Dict[str, str],
    config: Optional[SiteConfig] = None,
    output_dir: str = "outputs",
    date_tag: Optional[str] = None
) -> List[Dict[str, Any]]
```

### 2.2 Funciones Core

```python
from hazard_engine.core import (
    idw_interpolate,
    reclassify_fs_to_hazard,
    generate_hazard_raster,
    create_voronoi_zones,
    fs_to_hazard_class
)

# Interpolación IDW
interpolado = idw_interpolate(
    points: np.ndarray,      # Coordenadas (N, 2)
    values: np.ndarray,      # Valores (N,)
    xi: np.ndarray,          # Coordenadas X de grilla
    yi: np.ndarray,          # Coordenadas Y de grilla
    power: float = 2.0,
    k_neighbors: int = 10
) -> np.ndarray

# Generar ráster de amenaza
raster, transform, bounds = generate_hazard_raster(
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    config: Optional[SiteConfig] = None,
    fs_field: str = "FS_min"
) -> Tuple[np.ndarray, Affine, Tuple]

# Crear zonas Voronoi
voronoi_gdf = create_voronoi_zones(
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    config: Optional[SiteConfig] = None,
    hazard_field: str = "hazard_class",
    fs_field: str = "FS_min",
    id_field: str = "ID"
) -> GeoDataFrame

# Clasificar FS a amenaza
clase_amenaza = fs_to_hazard_class(
    fs_value: Union[float, np.ndarray, pd.Series],
    thresholds: Optional[dict] = None
) -> Union[int, np.ndarray]
```

### 2.3 Funciones de E/S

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

# Cargar datos
puntos_gdf = load_hazard_points(filepath: str, config: Optional[SiteConfig] = None)
corredor_gdf = load_corridor(filepath: str, config: Optional[SiteConfig] = None)

# Validar/normalizar
corredor_gdf, puntos_gdf = ensure_projected(corredor_gdf, puntos_gdf, target_epsg=None)
puntos_gdf = ensure_fs_min(gdf, fs_field="FS_min")
puntos_gdf = ensure_hazard_class(gdf, hazard_field="hazard_class", fs_field="FS_min")

# Exportar
export_raster(raster_data, transform, crs, output_path, band_description="Hazard_Class")
export_voronoi(voronoi_gdf, output_path, driver="GPKG")
export_report(puntos_gdf, corridor_name, output_path, config=None, language="es")
```

### 2.4 Funciones de Visualización

```python
from hazard_engine.viz import (
    create_hazard_map,
    create_comparison_map,
    get_hazard_colormap,
    get_legend_patches
)

# Crear mapa de amenaza
fig = create_hazard_map(
    points_gdf: GeoDataFrame,
    corridor_gdf: GeoDataFrame,
    voronoi_gdf: Optional[GeoDataFrame] = None,
    raster_data: Optional[np.ndarray] = None,
    bounds: Optional[Tuple] = None,
    corridor_name: str = "",
    output_path: Optional[str] = None,
    language: str = "es",
    dpi: int = 300
) -> plt.Figure

# Obtener colormap de matplotlib
cmap, norm = get_hazard_colormap()

# Obtener parches para leyenda
parches = get_legend_patches(language="es")
```

---

## 3. Sistema de Configuración

### 3.1 Clase SiteConfig

```python
from hazard_engine.config import SiteConfig, DEFAULT_CONFIG

@dataclass
class SiteConfig:
    # Identificación del sitio
    site_name: str = "Sitio Demo"
    site_description: str = "Análisis de amenaza en corredor vial"
    region: str = "Región"
    country: str = "País"

    # Sistema de Referencia de Coordenadas
    target_epsg: int = 32618

    # Parámetros de interpolación
    buffer_distance: float = 100.0    # metros
    raster_resolution: float = 5.0    # metros/píxel
    idw_power: float = 2.0
    idw_neighbors: int = 10

    # Mapeo de campos
    fs_field: str = "FS_min"
    id_field_candidates: List[str]
    name_field_candidates: List[str]

    # Corredores
    corridors: Dict[str, str]

    # Salida
    output_dir: str = "outputs"
    date_format: str = "%Y-%m-%d"
```

### 3.2 Configuración YAML

```yaml
# config_sitio.yaml
site_name: "Proyecto Vía de Montaña"
site_description: "Análisis de amenaza para Ruta 40"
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
  "Vía Principal": "datos/corredores/principal.gpkg"
  "Secundaria": "datos/corredores/secundaria.gpkg"

output_dir: "salidas"
```

### 3.3 Cargar Configuración

```python
from hazard_engine.config import SiteConfig, get_config

# Desde archivo YAML
config = SiteConfig.from_yaml("config_sitio.yaml")

# O usar función auxiliar (retorna DEFAULT_CONFIG si no encuentra archivo)
config = get_config("config_sitio.yaml")

# Creación programática
config = SiteConfig(
    site_name="Mi Proyecto",
    buffer_distance=150.0,
    raster_resolution=10.0
)

# Guardar configuración
config.to_yaml("mi_config.yaml")
```

---

## 4. Constantes y Umbrales

### 4.1 Umbrales INVÍAS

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

### 4.2 Esquema de Colores SGC

```python
from hazard_engine.config import HAZARD_COLORS

HAZARD_COLORS = {
    1: "#1a9641",  # Verde oscuro - Muy Baja
    2: "#a6d96a",  # Verde claro - Baja
    3: "#ffffbf",  # Amarillo - Media
    4: "#fdae61",  # Naranja - Alta
    5: "#d7191c"   # Rojo - Muy Alta
}
```

---

## 5. Referencia CLI

### 5.1 Comandos

```bash
# Ejecutar con datos demo
hazard-engine run-demo [--output DIRECTORIO]

# Procesar corredor único
hazard-engine run-corridor NOMBRE \
    --points ARCHIVO \
    --corridor ARCHIVO \
    [--config ARCHIVO] \
    [--output DIRECTORIO] \
    [--buffer METROS] \
    [--resolution METROS]

# Generar datos demo
hazard-engine generate-demo [--output DIRECTORIO] [--points N]

# Mostrar versión
hazard-engine version
```

### 5.2 Ejemplos

```bash
# Demo rápido
hazard-engine run-demo

# Análisis personalizado
hazard-engine run-corridor "Ruta 40" \
    -p datos/puntos_amenaza.gpkg \
    -c datos/corredor.gpkg \
    --buffer 150 \
    --resolution 10 \
    -o resultados/

# Con archivo de configuración
hazard-engine run-corridor "Vía Principal" \
    -p puntos.gpkg \
    -c corredor.gpkg \
    --config config_sitio.yaml
```

---

## 6. Especificaciones de Archivos de Salida

### 6.1 Ráster GeoTIFF

| Propiedad | Valor |
|-----------|-------|
| Formato | GeoTIFF |
| Tipo de Dato | UInt8 |
| NoData | 0 |
| Valores | 1-5 (clases de amenaza) |
| Compresión | DEFLATE |
| Descripción de Banda | "Hazard_Class" |

### 6.2 Vector GeoPackage

| Capa | Geometría | Campos |
|------|-----------|--------|
| voronoi | Polygon | hazard_class (int), FS_min (float), point_id (str) |

### 6.3 Mapa PNG

| Propiedad | Valor |
|-----------|-------|
| Resolución | 300 DPI |
| Tamaño | ~20" × 10" (panel dual) |
| Formato | RGB PNG |

### 6.4 Informe Técnico

Formato de texto plano con secciones:
1. Encabezado (nombre corredor, fecha, metodología)
2. Resumen ejecutivo (conteo de puntos)
3. Puntos críticos (FS < 1.0)
4. Referencia de metodología
5. Tabla de umbrales INVÍAS

---

## 7. Códigos de Error y Solución de Problemas

### 7.1 Errores Comunes

| Error | Causa | Solución |
|-------|-------|----------|
| `FileNotFoundError` | Archivo de entrada no existe | Verificar ruta del archivo |
| `ValueError: No hay valores FS válidos` | Todos los FS_min son NaN | Verificar datos de entrada |
| `ValueError: Campo no encontrado` | Falta columna requerida | Agregar columna o usar validadores |
| `CRSError` | CRS inválido | Especificar target_epsg en config |

### 7.2 Depuración

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Ahora el pipeline imprimirá logs detallados
from hazard_engine import run_corridor
resultado = run_corridor(...)
```

---

## 8. Extendiendo el Sistema

### 8.1 Umbrales de Clasificación Personalizados

```python
from hazard_engine.core.interpolation import reclassify_fs_to_hazard

umbrales_personalizados = {
    "bins": [0, 0.8, 1.0, 1.3, 1.8, np.inf],
    "classes": [5, 4, 3, 2, 1]
}

amenaza = reclassify_fs_to_hazard(valores_fs, thresholds=umbrales_personalizados)
```

### 8.2 Método de Interpolación Personalizado

```python
from hazard_engine.core.interpolation import generate_hazard_raster
from scipy.interpolate import griddata

def mi_interpolacion(points, values, xi, yi):
    """Interpolación personalizada usando scipy griddata."""
    return griddata(points, values, (xi, yi), method='cubic')

# Reemplazar IDW en el pipeline modificando interpolation.py
```

### 8.3 Formato de Salida Personalizado

```python
from hazard_engine.io.exporters import export_voronoi

# Exportar a diferente formato
export_voronoi(voronoi_gdf, "salida.geojson", driver="GeoJSON")
export_voronoi(voronoi_gdf, "salida.shp", driver="ESRI Shapefile")
```

### 8.4 Agregar Nuevos Validadores

```python
from hazard_engine.io.validators import ensure_id_column

def ensure_campo_personalizado(gdf, field_name, default_value=0):
    """Asegurar que existe campo personalizado con valor por defecto."""
    if field_name not in gdf.columns:
        gdf = gdf.copy()
        gdf[field_name] = default_value
    return gdf
```

---

## 9. Dependencias

### 9.1 Dependencias Core

| Paquete | Versión | Propósito |
|---------|---------|-----------|
| geopandas | ≥0.12.0 | DataFrames geoespaciales |
| pandas | ≥1.5.0 | Manipulación de datos |
| numpy | ≥1.23.0 | Arrays numéricos |
| scipy | ≥1.9.0 | IDW, Voronoi |
| shapely | ≥2.0.0 | Operaciones de geometría |
| rasterio | ≥1.3.0 | E/S de ráster |
| matplotlib | ≥3.6.0 | Visualización |
| pyyaml | ≥6.0 | Configuración |
| typer | ≥0.9.0 | Framework CLI |
| rich | ≥13.0.0 | Formato de terminal |

### 9.2 Dependencias Opcionales

| Paquete | Propósito |
|---------|-----------|
| streamlit | Dashboard |
| folium | Mapas interactivos |
| pytest | Testing |

---

## 10. Optimización de Rendimiento

### 10.1 Optimización de Memoria

Para rásteres grandes, considerar:

```python
config = SiteConfig(
    raster_resolution=10.0,  # Aumentar tamaño de píxel
    idw_neighbors=5          # Reducir conteo de vecinos
)
```

### 10.2 Procesamiento Paralelo

Para múltiples corredores:

```python
from concurrent.futures import ProcessPoolExecutor

def procesar_corredor(args):
    nombre, puntos, corredor = args
    return run_corridor(nombre, puntos, corredor)

with ProcessPoolExecutor(max_workers=4) as executor:
    resultados = list(executor.map(procesar_corredor, datos_corredores))
```

### 10.3 Procesamiento por Chunks

Para conjuntos de datos de puntos muy grandes:

```python
import numpy as np

# Procesar en chunks
chunk_size = 1000
for i in range(0, len(puntos), chunk_size):
    chunk = puntos.iloc[i:i+chunk_size]
    # Procesar chunk...
```
