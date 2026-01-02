# Caso de Estudio

## Análisis de Amenaza en Vía Demo de Montaña

Este documento recorre un análisis completo usando los datos demo sintéticos, demostrando todas las capacidades del sistema.

---

## 1. Contexto del Proyecto

### 1.1 Escenario

Un corredor vial de montaña de 2 km requiere evaluación de amenaza geotécnica siguiendo los estándares colombianos INVÍAS. Los equipos de campo han recolectado 20 muestras de suelo a lo largo del alineamiento, realizando ensayos de laboratorio para determinar parámetros de resistencia al corte y calcular el Factor de Seguridad bajo varias condiciones.

### 1.2 Objetivos

1. Generar una superficie continua de amenaza a partir de mediciones puntuales
2. Identificar puntos críticos que requieren intervención inmediata
3. Crear polígonos de zonificación para planificación y asignación de recursos
4. Producir documentación técnica para revisión de ingeniería

---

## 2. Datos de Entrada

### 2.1 Generación de Datos

El demo usa datos sintéticos que imitan condiciones reales de campo:

```bash
# Generar datos demo sintéticos
python -m data.generate_demo
```

Esto crea:
- `data/demo/hazard_points_demo.gpkg` - 20 puntos de muestreo
- `data/demo/corridor_demo.gpkg` - Geometría del corredor vial

### 2.2 Puntos de Muestreo

| ID | X (UTM) | Y (UTM) | FS_seco | FS_sat | FS_sismico | FS_min |
|----|---------|---------|---------|--------|------------|--------|
| PT-001 | 499012 | 500045 | 2.15 | 1.72 | 1.29 | 1.29 |
| PT-002 | 499156 | 499987 | 1.85 | 1.48 | 1.11 | 1.11 |
| PT-003 | 499298 | 500023 | 3.42 | 2.74 | 2.05 | 2.05 |
| ... | ... | ... | ... | ... | ... | ... |
| PT-020 | 500891 | 499978 | 0.86 | 0.69 | 0.52 | 0.52 |

**Nota**: FS_min es el mínimo entre todas las condiciones de carga.

### 2.3 Geometría del Corredor

- Tipo: Polígono (línea central de vía con buffer)
- Longitud: ~2,000 m
- Ancho: ~40 m (buffer de 20m a cada lado)
- CRS: EPSG:32618 (UTM Zona 18N)

---

## 3. Ejecutando el Análisis

### 3.1 Línea de Comandos

```bash
cd /home/ozz/projects/geo/road-corridor-landslide-hazard-engine
hazard-engine run-demo
```

### 3.2 Script Python

```python
import sys
sys.path.insert(0, '.')

from hazard_engine.pipeline import run_corridor
from hazard_engine.io.loaders import load_hazard_points, load_corridor

# Cargar datos
puntos_gdf = load_hazard_points('data/demo/hazard_points_demo.gpkg')
corredor_gdf = load_corridor('data/demo/corridor_demo.gpkg')

# Ejecutar análisis
resultado = run_corridor(
    'Vía Demo de Montaña',
    puntos_gdf,
    corredor_gdf,
    output_dir='salidas'
)
```

### 3.3 Salida de Consola

```
============================================================
PASO 1: GENERANDO DATOS DEMO SINTÉTICOS
============================================================
Creando corredor sintético...
Creando 20 puntos de amenaza sintéticos...
  Guardado: data/demo/corridor_demo.gpkg
  Guardado: data/demo/hazard_points_demo.gpkg

Resumen del Dataset Demo:
  Corredor: 4483m de longitud
  Puntos: 20 muestras de amenaza
  Rango FS: 0.66 - 3.32
  Críticos (FS<1.0): 3 puntos

============================================================
PROCESANDO CORREDOR: VÍA DEMO DE MONTAÑA
============================================================

[1/5] Validando datos...
  Derivada hazard_class de FS_min usando umbrales INVÍAS
  ✓ 20 puntos validados
  Distribución de amenaza:
    MUY BAJA: 5 (25.0%)
    BAJA: 6 (30.0%)
    MEDIA: 2 (10.0%)
    ALTA: 4 (20.0%)
    MUY ALTA: 3 (15.0%)

[2/5] Creando zonas Voronoi...
  ✓ 20 zonas creadas
  Exportadas zonas Voronoi: salidas/.../voronoi_via_demo_montana.gpkg

[3/5] Generando ráster de amenaza (IDW)...
  ✓ Ráster: 448x80 px
  Exportado ráster: salidas/.../raster_amenaza_via_demo_montana.tif

[4/5] Creando mapa de amenaza...
  Mapa guardado: salidas/.../mapa_amenaza_via_demo_montana.png

[5/5] Generando informe técnico...
  Informe exportado: salidas/.../informe_via_demo_montana.txt

✓ Vía Demo de Montaña completado exitosamente
  Salidas: salidas/2026-01-02/via_demo_montana
```

---

## 4. Análisis de Resultados

### 4.1 Distribución de Amenaza

| Nivel de Amenaza | Conteo | Porcentaje | Color |
|------------------|--------|------------|-------|
| MUY BAJA | 5 | 25.0% | Verde Oscuro |
| BAJA | 6 | 30.0% | Verde Claro |
| MEDIA | 2 | 10.0% | Amarillo |
| ALTA | 4 | 20.0% | Naranja |
| MUY ALTA | 3 | 15.0% | Rojo |

**Interpretación**:
- 55% de los puntos están en zonas de baja amenaza (buena estabilidad)
- 35% requieren atención de ingeniería (media a alta)
- 15% son críticos (FS < 1.0)

### 4.2 Puntos Críticos

Tres puntos tienen FS < 1.0 y requieren intervención inmediata:

| Punto | FS_min | Clase de Amenaza | Estado |
|-------|--------|------------------|--------|
| PT-011 | 0.950 | 5 (MUY ALTA) | Casi-crítico |
| PT-019 | 0.859 | 5 (MUY ALTA) | Inestable |
| PT-020 | 0.663 | 5 (MUY ALTA) | Altamente inestable |

**Acciones Recomendadas**:
1. **PT-020** (FS = 0.66): Estabilización inmediata - anclajes o muro de contención
2. **PT-019** (FS = 0.86): Intervención prioritaria - drenaje + reconformación de talud
3. **PT-011** (FS = 0.95): Monitoreo mejorado + medidas preventivas

### 4.3 Patrones Espaciales

El mapa de amenaza revela:
- **Sector occidental**: Mayor concentración de amenaza (puntos PT-011, PT-019, PT-020)
- **Sector central**: Condiciones predominantemente estables
- **Sector oriental**: Estabilidad mixta con zonas aisladas de alta amenaza

Este patrón sugiere que factores geológicos o topográficos en el área occidental ameritan investigación adicional.

---

## 5. Archivos de Salida

### 5.1 Estructura de Directorio

```
salidas/2026-01-02/via_demo_montana/
├── mapa_amenaza_via_demo_montana.png     # 558 KB
├── raster_amenaza_via_demo_montana.tif   # 2.2 KB
├── informe_via_demo_montana.txt          # 1.4 KB
└── voronoi_via_demo_montana.gpkg         # 115 KB
```

### 5.2 Mapa de Amenaza

El mapa muestra visualización dual:

**Panel Izquierdo: Teselación Voronoi**
- Zonas discretas donde cada zona toma la clase de amenaza de su punto más cercano
- Límites claros entre zonas
- Útil para planificación y asignación de recursos

**Panel Derecho: Interpolación IDW**
- Superficie continua mostrando transiciones graduales
- Representación más suave de gradientes de amenaza
- Mejor para entender patrones espaciales

### 5.3 Informe Técnico

```
================================================================================
INFORME TÉCNICO - EVALUACIÓN DE AMENAZA POR DESLIZAMIENTOS
================================================================================
Corredor: Vía Demo de Montaña
Fecha: 2026-01-02
Metodología: Estándares INVÍAS / SGC

1. RESUMEN EJECUTIVO
----------------------------------------
Total de puntos analizados: 20
  - MUY BAJA: 5 puntos (25.0%)
  - BAJA: 6 puntos (30.0%)
  - MEDIA: 2 puntos (10.0%)
  - ALTA: 4 puntos (20.0%)
  - MUY ALTA: 3 puntos (15.0%)

2. PUNTOS CRÍTICOS (FS < 1.0)
----------------------------------------
  ADVERTENCIA: 3 puntos requieren intervención inmediata
  - Punto PT-011: FS = 0.950
  - Punto PT-019: FS = 0.859
  - Punto PT-020: FS = 0.663

3. METODOLOGÍA
----------------------------------------
  - Análisis de estabilidad de taludes (método del talud infinito)
  - Cálculo de Factor de Seguridad para múltiples escenarios
  - Clasificación de amenaza según umbrales INVÍAS
  - Interpolación espacial IDW de valores continuos de FS
  - Teselación Voronoi para zonificación de amenaza
```

### 5.4 Ráster GeoTIFF

Se puede cargar en cualquier software SIG:
- QGIS: Capa → Añadir Capa Ráster
- ArcGIS: Agregar Datos
- Python: `rasterio.open("raster_amenaza.tif")`

Propiedades:
- Resolución: píxeles de 5m × 5m
- Valores: 0 (NoData), 1-5 (clases de amenaza)
- CRS: EPSG:32618

### 5.5 GeoPackage Voronoi

Se puede cargar como capa vectorial:
- Contiene 20 entidades poligonales
- Atributos: hazard_class, FS_min, point_id

---

## 6. Integración con SIG

### 6.1 Carga en QGIS

1. Abrir QGIS
2. Capa → Añadir Capa Vectorial → Seleccionar `voronoi_via_demo_montana.gpkg`
3. Capa → Añadir Capa Ráster → Seleccionar `raster_amenaza_via_demo_montana.tif`
4. Aplicar esquema de colores SGC:
   - Clic derecho en capa → Propiedades → Simbología
   - Clasificado por `hazard_class`
   - Aplicar colores: 1=#1a9641, 2=#a6d96a, 3=#ffffbf, 4=#fdae61, 5=#d7191c

### 6.2 Integración WebGIS

Las salidas se pueden publicar en servicios de mapas web:
- GeoServer: Subir GeoTIFF y GeoPackage
- Mapbox: Convertir a teselas vectoriales
- Leaflet/Folium: Cargar como capas WMS/WMTS

---

## 7. Recomendaciones de Ingeniería

Basado en el análisis:

### 7.1 Acciones Inmediatas (Puntos Críticos)

| Punto | Intervención Recomendada | Prioridad |
|-------|--------------------------|-----------|
| PT-020 | Anclajes de suelo + drenaje | URGENTE |
| PT-019 | Estructura de contención | ALTA |
| PT-011 | Mejora de drenaje | ALTA |

### 7.2 Acciones a Mediano Plazo

- Instalar inclinómetros en puntos críticos
- Implementar mejoras de drenaje superficial
- Revegetación de taludes expuestos

### 7.3 Monitoreo a Largo Plazo

- Inspecciones trimestrales durante época de lluvias
- Revisión geotécnica anual
- Actualizar mapas de amenaza con nuevos datos

---

## 8. Reproducibilidad

### 8.1 Reproducción Exacta

Para reproducir este análisis:

```bash
# Clonar repositorio
git clone https://github.com/usuario/road-corridor-landslide-hazard-engine.git
cd road-corridor-landslide-hazard-engine

# Instalar dependencias
pip install -e .

# Generar mismos datos demo (semilla aleatoria fija)
python -m data.generate_demo

# Ejecutar análisis
hazard-engine run-demo
```

### 8.2 Con Sus Propios Datos

Reemplace archivos demo con sus datos:

```bash
hazard-engine run-corridor "Mi Vía" \
    --points mis_puntos_amenaza.gpkg \
    --corridor mi_corredor.gpkg
```

---

## 9. Lecciones Aprendidas

### 9.1 Perspectivas Técnicas

1. **La interpolación continua es superior**: Interpolar valores de FS (no clases) produce superficies más suaves y defendibles
2. **Los puntos fantasma son esenciales**: Sin ellos, las celdas Voronoi de borde no están acotadas
3. **La flexibilidad de campos es crucial**: Los datos reales tienen convenciones de nomenclatura variadas

### 9.2 Mejores Prácticas

1. Siempre validar la calidad de los datos de entrada antes del procesamiento
2. Usar el FS mínimo entre todas las condiciones (peor caso)
3. Documentar metodología y umbrales en los informes
4. Archivar salidas con etiquetas de fecha para trazabilidad

---

## 10. Próximos Pasos

### 10.1 Extender el Análisis

- Agregar más puntos de muestreo en áreas críticas
- Incluir ángulo de pendiente derivado del MDE como factor secundario
- Integrar datos de precipitación para evaluación dinámica de amenaza

### 10.2 Escalar

- Procesar múltiples corredores en paralelo
- Construir base de datos regional de amenaza
- Desarrollar modelos predictivos a partir de datos históricos

---

## 11. Glosario

| Término | Definición |
|---------|------------|
| **FS (Factor de Seguridad)** | Relación entre fuerzas resistentes y desestabilizadoras |
| **IDW** | Ponderación Inversa de la Distancia - método de interpolación |
| **Voronoi** | Teselación del espacio en regiones de influencia |
| **INVÍAS** | Instituto Nacional de Vías de Colombia |
| **SGC** | Servicio Geológico Colombiano |
| **CRS** | Sistema de Referencia de Coordenadas |
| **GeoTIFF** | Formato ráster georreferenciado |
| **GeoPackage** | Formato vectorial OGC estándar |
