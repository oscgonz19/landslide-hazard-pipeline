# Pipeline Explicado

## Flujo de Trabajo de Procesamiento Paso a Paso

Este documento explica cada etapa del pipeline de análisis de amenaza, desde los datos de entrada hasta las salidas finales.

---

## Visión General del Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     PIPELINE DEL MOTOR DE AMENAZA                        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐      │
│   │  CARGAR  │ ──► │ VALIDAR  │ ──► │ PROCESAR │ ──► │  SALIDA  │      │
│   └──────────┘     └──────────┘     └──────────┘     └──────────┘      │
│        │                │                 │                │            │
│   ┌────┴────┐     ┌────┴────┐      ┌────┴────┐      ┌────┴────┐       │
│   │ Puntos  │     │  CRS    │      │ Voronoi │      │ GeoTIFF │       │
│   │ (.gpkg) │     │ Alinear │      │ Zonas   │      │ Ráster  │       │
│   ├─────────┤     ├─────────┤      ├─────────┤      ├─────────┤       │
│   │Corredor │     │ Mapeo   │      │  IDW    │      │  Mapas  │       │
│   │ (.gpkg) │     │ Campos  │      │ Interp. │      │ (.png)  │       │
│   └─────────┘     ├─────────┤      ├─────────┤      ├─────────┤       │
│                   │ Derivar │      │ INVÍAS  │      │ Informe │       │
│                   │ FS_min  │      │ Clasif. │      │ (.txt)  │       │
│                   └─────────┘      └─────────┘      └─────────┘       │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Etapa 1: Carga de Datos

### Propósito
Leer archivos geoespaciales y prepararlos para el procesamiento.

### Formatos Soportados
- **GeoPackage** (.gpkg) - Recomendado
- **Shapefile** (.shp)
- **GeoJSON** (.geojson)

### Requisitos de Entrada

#### Archivo de Puntos de Amenaza
Contiene ubicaciones de muestreo con mediciones geotécnicas:

| Campo | Tipo | Descripción | Requerido |
|-------|------|-------------|-----------|
| geometry | Point | Ubicación de muestreo | Sí |
| FS_min | Float | Factor de Seguridad mínimo | Sí* |
| FS_seco | Float | FS en condiciones secas | No |
| FS_sat | Float | FS en condiciones saturadas | No |
| FS_sismico | Float | FS bajo carga sísmica | No |
| ID | String/Int | Identificador del punto | No** |

*Si no está presente, se calcula de otras columnas FS
**Si no está presente, se genera automáticamente

#### Archivo de Corredor
Contiene la geometría de la vía:

| Campo | Tipo | Descripción | Requerido |
|-------|------|-------------|-----------|
| geometry | LineString/Polygon | Alineamiento vial o área con buffer | Sí |
| Nombre | String | Identificador del corredor | No |

### Ejemplo de Código

```python
from hazard_engine.io.loaders import load_hazard_points, load_corridor

# Cargar datos
puntos_gdf = load_hazard_points("datos/puntos_amenaza.gpkg")
corredor_gdf = load_corridor("datos/corredor.gpkg")

# Verificar qué se cargó
print(f"Cargados {len(puntos_gdf)} puntos")
print(f"CRS: {puntos_gdf.crs}")
print(f"Columnas: {list(puntos_gdf.columns)}")
```

---

## Etapa 2: Validación de Datos

### Propósito
Asegurar la calidad de los datos y normalizar nombres de campos para procesamiento consistente.

### Pasos de Validación

#### 2.1 Alineación de CRS
- Detecta si la entrada está en coordenadas geográficas (lat/lon)
- Auto-detecta la zona UTM apropiada desde el centroide de los datos
- Reproyecta todos los datos a un CRS proyectado común

```python
from hazard_engine.io.validators import ensure_projected

# Alinear CRS automáticamente
corredor_gdf, puntos_gdf = ensure_projected(corredor_gdf, puntos_gdf)
```

#### 2.2 Mapeo de Campos
El sistema busca nombres de campos comunes y los normaliza:

| Campo Estándar | Nombres Buscados |
|----------------|------------------|
| `ID` | ID, point_id, Sondeo, SONDEO, fid, FID, OBJECTID |
| `FS_min` | FS_min, FS_MIN, fs_min |
| `hazard_class` | hazard_class, haz_num, CLASIFICACION |

```python
from hazard_engine.io.validators import ensure_id_column, ensure_fs_min

puntos_gdf = ensure_id_column(puntos_gdf)
puntos_gdf = ensure_fs_min(puntos_gdf)
```

#### 2.3 Derivar Campos Faltantes

**Cálculo de FS_min**:
Si `FS_min` no está presente, se calcula como el mínimo de todas las columnas `FS_*`:

```python
# Derivación automática
FS_min = min(FS_seco, FS_sat, FS_sismico, ...)
```

**Derivación de Clase de Amenaza**:
Si `hazard_class` no está presente, se deriva de `FS_min` usando umbrales INVÍAS.

#### 2.4 Validación de Geometría
- Convierte geometrías que no son Point a centroides
- Elimina geometrías inválidas o vacías
- Registra advertencias de problemas de calidad de datos

---

## Etapa 3: Teselación Voronoi

### Propósito
Crear zonas discretas de amenaza donde cada zona hereda la clase de amenaza de su punto de muestreo más cercano.

### Cómo Funciona

1. **Extraer Coordenadas de Puntos**: Obtener (x, y) de cada punto de muestreo
2. **Agregar Puntos Fantasma**: Colocar puntos en las esquinas del bounding box (3× distancia de buffer)
3. **Calcular Diagrama Voronoi**: Usando scipy.spatial.Voronoi
4. **Extraer Regiones Reales**: Mantener solo polígonos de puntos de muestreo reales
5. **Recortar al Corredor**: Intersectar con el buffer del corredor

### Por Qué Puntos Fantasma?

La teselación Voronoi estándar produce celdas infinitas (no acotadas) en los bordes:

```
Sin Puntos Fantasma:           Con Puntos Fantasma:

    ∞←───────○────────→∞              ┌──────○──────┐
             │                        │      │      │
    ∞←───────○────────→∞              │      ○      │
             │                        │      │      │
    ∞←───────○────────→∞              └──────○──────┘

   (Celdas abiertas)             (Celdas cerradas)
```

Los puntos fantasma fuerzan el cierre de todas las celdas de borde, permitiendo el recorte correcto.

### Ejemplo de Código

```python
from hazard_engine.core.tessellation import create_voronoi_zones

voronoi_gdf = create_voronoi_zones(
    puntos_gdf,
    corredor_gdf,
    config,
    hazard_field="hazard_class",
    fs_field="FS_min",
    id_field="ID"
)

# Resultado: GeoDataFrame con polígonos
print(f"Creadas {len(voronoi_gdf)} zonas")
```

### Atributos de Salida

| Campo | Descripción |
|-------|-------------|
| geometry | Polígono Voronoi (recortado) |
| hazard_class | Nivel de amenaza (1-5) |
| FS_min | Valor del Factor de Seguridad |
| point_id | Identificador del punto fuente |

---

## Etapa 4: Interpolación IDW

### Propósito
Generar una superficie continua de amenaza interpolando valores de Factor de Seguridad a lo largo del corredor.

### Por Qué Interpolar Valores Continuos?

Muchas implementaciones interpolan clases de amenaza discretas (1-5), lo que crea problemas:

```
Interpolando Clases:             Interpolando FS (Continuo):

   5 | 4 | 3 | 2 | 1                 0.8 → 1.1 → 1.4 → 1.7 → 2.2
   ─┼───┼───┼───┼───                 ────────────────────────────
   Límites abruptos              Transiciones suaves
   Artefactos en bordes          Gradiente natural
```

**Nuestro enfoque**: Interpolar valores continuos de FS primero, luego reclasificar a clases de amenaza.

### Algoritmo IDW

Para cada celda de la grilla, estimar el valor como un promedio ponderado de puntos de muestreo cercanos:

```
           Σ(w_i × z_i)
Z(x,y) = ───────────────
              Σ(w_i)

donde w_i = 1 / d_i^p
```

- `z_i` = Valor en el punto de muestreo i
- `d_i` = Distancia desde la celda de grilla al punto de muestreo i
- `p` = Parámetro de potencia (por defecto = 2, cuadrado inverso)

### Pasos de Procesamiento

1. **Crear Grilla de Análisis**:
   - Aplicar buffer al corredor por la distancia configurada (por defecto: 100m)
   - Generar grilla regular a la resolución configurada (por defecto: 5m)

2. **Construir KD-Tree**: Índice espacial eficiente para consultas de vecinos

3. **Para Cada Celda de Grilla**:
   - Encontrar k puntos de muestreo más cercanos (por defecto: 10)
   - Calcular pesos de distancia inversa
   - Computar promedio ponderado de valores FS

4. **Aplicar Máscara Espacial**: Establecer celdas fuera del buffer del corredor como NoData

5. **Reclasificar**: Convertir FS continuo a clases de amenaza discretas

### Ejemplo de Código

```python
from hazard_engine.core.interpolation import generate_hazard_raster

raster_data, transform, bounds = generate_hazard_raster(
    puntos_gdf,
    corredor_gdf,
    config,
    fs_field="FS_min"
)

# Resultado: array numpy 2D con clases de amenaza (1-5)
print(f"Forma del ráster: {raster_data.shape}")
print(f"Límites: {bounds}")
```

### Parámetros de Configuración

| Parámetro | Por Defecto | Descripción |
|-----------|-------------|-------------|
| `buffer_distance` | 100 m | Buffer alrededor del corredor |
| `raster_resolution` | 5 m | Tamaño de píxel |
| `idw_power` | 2.0 | Exponente de ponderación de distancia |
| `idw_neighbors` | 10 | Número de vecinos |

---

## Etapa 5: Clasificación

### Propósito
Convertir valores continuos de Factor de Seguridad a clases de amenaza discretas usando umbrales INVÍAS.

### Umbrales INVÍAS

```python
UMBRALES_INVIAS = {
    "bins": [0, 1.0, 1.2, 1.5, 2.0, ∞],
    "clases": [5, 4, 3, 2, 1]
}
```

| Rango FS | Clase | Nivel | Color |
|----------|-------|-------|-------|
| FS ≤ 1.0 | 5 | MUY ALTA | Rojo |
| 1.0 < FS ≤ 1.2 | 4 | ALTA | Naranja |
| 1.2 < FS ≤ 1.5 | 3 | MEDIA | Amarillo |
| 1.5 < FS ≤ 2.0 | 2 | BAJA | Verde Claro |
| FS > 2.0 | 1 | MUY BAJA | Verde Oscuro |

### Ejemplo de Código

```python
from hazard_engine.core.classification import fs_to_hazard_class

# Valor único
amenaza = fs_to_hazard_class(0.85)  # Retorna 5 (MUY ALTA)

# Array de valores
import numpy as np
valores_fs = np.array([0.8, 1.1, 1.4, 1.8, 2.5])
clases_amenaza = fs_to_hazard_class(valores_fs)
# Retorna [5, 4, 3, 2, 1]
```

---

## Etapa 6: Generación de Salidas

### Propósito
Crear salidas listas para publicación para revisión de ingeniería e integración con SIG.

### Archivos de Salida

#### 6.1 Ráster de Amenaza (GeoTIFF)

```
raster_amenaza_{nombre_corredor}.tif
```

- Formato: GeoTIFF con compresión DEFLATE
- Valores: 0 (NoData), 1-5 (clases de amenaza)
- CRS: Mismo que los datos de entrada
- Resolución: Configurada (por defecto 5m)

#### 6.2 Zonas Voronoi (GeoPackage)

```
voronoi_{nombre_corredor}.gpkg
```

- Formato: OGC GeoPackage
- Geometría: Polígonos
- Atributos: hazard_class, FS_min, point_id

#### 6.3 Mapa de Amenaza (PNG)

```
mapa_amenaza_{nombre_corredor}.png
```

- Resolución: 300 DPI
- Diseño: Voronoi + IDW lado a lado
- Leyenda: Colores estándar SGC
- Etiquetas: IDs de puntos

#### 6.4 Informe Técnico (TXT)

```
informe_{nombre_corredor}.txt
```

Contenido:
- Resumen ejecutivo
- Estadísticas de distribución de amenaza
- Lista de puntos críticos (FS < 1.0)
- Referencia de metodología
- Tabla de umbrales INVÍAS

---

## Ejemplo Completo del Pipeline

```python
from hazard_engine import run_corridor
from hazard_engine.io.loaders import load_hazard_points, load_corridor
from hazard_engine.config import SiteConfig

# 1. Cargar configuración
config = SiteConfig(
    site_name="Proyecto Vía de Montaña",
    buffer_distance=100.0,
    raster_resolution=5.0,
    target_epsg=32618
)

# 2. Cargar datos
puntos = load_hazard_points("datos/puntos_amenaza.gpkg")
corredor = load_corridor("datos/corredor.gpkg")

# 3. Ejecutar pipeline completo
resultado = run_corridor(
    corridor_name="Carretera Principal",
    points_gdf=puntos,
    corridor_gdf=corredor,
    config=config,
    output_dir="salidas"
)

# 4. Acceder a resultados
print(f"Procesados {len(resultado['points'])} puntos")
print(f"Creadas {len(resultado['voronoi'])} zonas")
print(f"Salidas guardadas en: {resultado['output_path']}")
```

---

## Manejo de Errores

### Problemas Comunes y Soluciones

| Problema | Causa | Solución |
|----------|-------|----------|
| "No hay valores FS válidos" | Todos los FS_min son NaN | Verificar datos de entrada |
| "Desajuste de CRS" | Diferentes sistemas de coordenadas | Dejar que el motor auto-alinee o especificar target_epsg |
| "No se derivó hazard_class" | Faltan datos de FS | Asegurar que existe al menos una columna FS |
| "Resultado Voronoi vacío" | Puntos fuera del corredor | Verificar que los puntos están dentro de los límites del corredor |

---

## Consideraciones de Rendimiento

| Tamaño de Datos | Puntos | Celdas de Grilla | Tiempo Típico |
|-----------------|--------|------------------|---------------|
| Pequeño | < 50 | < 10,000 | < 5 segundos |
| Mediano | 50-200 | 10,000-100,000 | 5-30 segundos |
| Grande | 200-1000 | 100,000-1,000,000 | 30s - 3 min |

Consejos de optimización:
- Aumentar `raster_resolution` para procesamiento más rápido
- Reducir `idw_neighbors` si es aceptable
- Procesar corredores en paralelo para proyectos multi-corredor
