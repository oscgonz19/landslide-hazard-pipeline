# Resumen Ejecutivo

## Motor de Amenaza por Deslizamientos en Corredores Viales

### Qué Hace Este Sistema

El Motor de Amenaza por Deslizamientos en Corredores Viales es una plataforma automatizada de análisis geotécnico que transforma datos de estabilidad de taludes recolectados en campo en mapas de amenaza accionables e informes técnicos. Reemplaza los procesos manuales y demorados de mapeo de amenazas con un pipeline reproducible y conforme a estándares.

### El Problema

Las carreteras de montaña en regiones propensas a deslizamientos enfrentan fallas recurrentes de taludes que:
- Amenazan vidas humanas e infraestructura
- Interrumpen la conectividad económica de comunidades rurales
- Requieren reparaciones de emergencia costosas
- Demandan monitoreo y evaluación continua

La evaluación tradicional de amenazas es:
- **Manual**: Cada mapa requiere horas de trabajo en SIG
- **No reproducible**: Diferentes analistas producen diferentes resultados
- **Difícil de escalar**: No puede procesar eficientemente múltiples corredores
- **Mal documentada**: Los métodos varían entre proyectos

### La Solución

Este motor automatiza todo el flujo de trabajo:

```
Datos de Campo → Validación → Interpolación → Clasificación → Mapas + Informes
```

**Entrada**: Puntos de muestreo geotécnico con valores de Factor de Seguridad (FS) + geometría del corredor vial

**Salida**:
- Mapas ráster de amenaza (GeoTIFF)
- Polígonos de zonificación Voronoi (GeoPackage)
- Visualizaciones de calidad para publicación (PNG)
- Informes técnicos para revisión de ingeniería (TXT)

### Capacidades Clave

| Capacidad | Descripción |
|-----------|-------------|
| **Procesamiento Automatizado** | Pipeline completo con un solo comando |
| **Cumplimiento de Normas** | Sigue estándares nacionales colombianos INVÍAS/SGC |
| **Soporte Multi-Corredor** | Procesa redes viales enteras eficientemente |
| **Resultados Reproducibles** | Mismas entradas siempre producen mismas salidas |
| **Manejo Flexible de Entradas** | Funciona con variadas convenciones de nombres de campo |
| **Salida Lista para Publicación** | Mapas aptos para informes técnicos |

### Clasificación de Amenaza

El sistema usa la clasificación oficial del INVÍAS (Instituto Nacional de Vías):

| Factor de Seguridad | Nivel de Amenaza | Acción Requerida |
|--------------------|------------------|------------------|
| FS ≤ 1.0 | **MUY ALTA** | Intervención inmediata |
| 1.0 < FS ≤ 1.2 | **ALTA** | Estabilización prioritaria |
| 1.2 < FS ≤ 1.5 | **MEDIA** | Medidas de ingeniería |
| 1.5 < FS ≤ 2.0 | **BAJA** | Monitoreo rutinario |
| FS > 2.0 | **MUY BAJA** | Mantenimiento estándar |

**Umbral Crítico**: FS < 1.0 indica un talud inestable donde las fuerzas desestabilizadoras superan las fuerzas resistentes. Estos puntos requieren intervención de ingeniería inmediata.

### Ejemplos de Salida

#### Mapa de Amenaza
El sistema genera mapas de comparación lado a lado:
- **Teselación Voronoi**: Zonas discretas mostrando el área de influencia de cada punto de muestreo
- **Interpolación IDW**: Superficie continua suave mostrando transiciones graduales de amenaza

#### Informe Técnico
Los informes automatizados incluyen:
- Resumen ejecutivo con conteo de puntos por nivel de amenaza
- Lista de puntos críticos (FS < 1.0) con valores exactos
- Documentación de metodología
- Referencia de umbrales de clasificación

### Valor para el Negocio

| Métrica | Enfoque Tradicional | Con Este Motor |
|---------|---------------------|----------------|
| Tiempo por corredor | 4-8 horas | 2-5 minutos |
| Reproducibilidad | Variable | 100% |
| Documentación | Manual | Automática |
| Escalamiento multi-corredor | Esfuerzo lineal | Procesamiento paralelo |
| Cumplimiento de normas | Verificación manual | Incorporado |

### Fundamento Técnico

El motor está construido sobre tecnologías geoespaciales probadas:
- **Interpolación IDW**: Ponderación Inversa de la Distancia para generación de superficies continuas
- **Teselación Voronoi**: Polígonos de Thiessen para zonificación discreta
- **Manejo Robusto de Datos**: Detección automática de CRS, mapeo de campos, validación de geometrías

### Quién Debe Usar Esto

- **Agencias de Infraestructura Vial**: Para evaluación sistemática de amenazas
- **Consultores de Ingeniería**: Para entrega eficiente de proyectos
- **Gobiernos Municipales**: Para planificación de mantenimiento de vías rurales
- **Instituciones de Investigación**: Para análisis geotécnico reproducible

### Comenzando

```bash
# Instalar
pip install -e .

# Ejecutar demo con datos sintéticos
hazard-engine run-demo

# Procesar sus propios datos
hazard-engine run-corridor "Mi Carretera" -p puntos.gpkg -c corredor.gpkg
```

### Visión General de Arquitectura

```
┌─────────────────────────────────────────────────────────────┐
│                    MOTOR DE AMENAZA                          │
├─────────────────────────────────────────────────────────────┤
│  ENTRADA        PROCESO           SALIDA                     │
│  ──────         ───────           ──────                     │
│  Puntos.gpkg → Validación    →   Ráster GeoTIFF             │
│  Corredor.gpkg → Interp. IDW  →   Zonas Voronoi             │
│  Config.yaml   → Clasificación →  Mapas PNG                  │
│                → Gen. Informe →   Informes Técnicos          │
└─────────────────────────────────────────────────────────────┘
```

### Contacto y Soporte

Para preguntas técnicas, solicitudes de funciones o reportes de errores:
- GitHub Issues: [Enlace al Repositorio]
- Documentación: Ver otros archivos en esta carpeta `/docs`

---

*Este sistema fue desarrollado siguiendo los estándares colombianos INVÍAS y SGC para evaluación de amenaza geotécnica.*
