# Fórmulas Matemáticas

## Fundamento Teórico para el Análisis de Amenaza por Deslizamientos

Este documento presenta las ecuaciones matemáticas y la base teórica utilizada en el Motor de Amenaza.

---

## 1. Factor de Seguridad (FS)

### 1.1 Definición

El Factor de Seguridad expresa la relación entre las fuerzas resistentes y las fuerzas desestabilizadoras en un talud:

$$
FS = \frac{\text{Fuerzas Resistentes}}{\text{Fuerzas Desestabilizadoras}} = \frac{\tau_f}{\tau_d}
$$

Donde:
- $\tau_f$ = Resistencia al corte (resistente)
- $\tau_d$ = Esfuerzo cortante (desestabilizador)

### 1.2 Interpretación Física

| Valor FS | Interpretación |
|----------|----------------|
| FS < 1.0 | Inestable - Se espera falla |
| FS = 1.0 | Equilibrio crítico |
| FS > 1.0 | Estable - Resistente > Desestabilizador |

### 1.3 Método del Talud Infinito

Para deslizamientos traslacionales someros (comunes en cortes viales), se usa la ecuación del talud infinito:

$$
FS = \frac{c' + (\gamma \cdot z \cdot \cos^2\beta - u) \cdot \tan\phi'}{\gamma \cdot z \cdot \sin\beta \cdot \cos\beta}
$$

Donde:
- $c'$ = Cohesión efectiva (kPa)
- $\gamma$ = Peso unitario del suelo (kN/m³)
- $z$ = Profundidad a la superficie de falla (m)
- $\beta$ = Ángulo del talud (grados)
- $u$ = Presión de poros (kPa)
- $\phi'$ = Ángulo de fricción efectivo (grados)

### 1.4 FS Bajo Diferentes Condiciones

**Condición Seca** (u = 0):

$$
FS_{seco} = \frac{c'}{\gamma \cdot z \cdot \sin\beta \cdot \cos\beta} + \frac{\tan\phi'}{\tan\beta}
$$

**Condición Saturada** (u = γ_w · z · cos²β):

$$
FS_{sat} = \frac{c'}{\gamma \cdot z \cdot \sin\beta \cdot \cos\beta} + \frac{(\gamma - \gamma_w) \cdot \tan\phi'}{\gamma \cdot \tan\beta}
$$

**Condición Sísmica** (pseudo-estático):

$$
FS_{sismico} = \frac{c' + (\gamma \cdot z \cdot \cos^2\beta - u) \cdot \tan\phi'}{\gamma \cdot z \cdot (\sin\beta \cdot \cos\beta + k_h \cdot \cos^2\beta)}
$$

Donde $k_h$ = coeficiente sísmico horizontal (típicamente 0.1-0.3)

### 1.5 Factor de Seguridad Mínimo

El FS de diseño se toma como el mínimo entre todas las condiciones analizadas:

$$
FS_{min} = \min(FS_{seco}, FS_{sat}, FS_{sismico}, ...)
$$

Esto representa la condición más crítica (peor caso).

---

## 2. Ponderación Inversa de la Distancia (IDW)

### 2.1 Fórmula General

IDW estima el valor en una ubicación desconocida como un promedio ponderado de valores conocidos:

$$
\hat{Z}(x_0) = \frac{\sum_{i=1}^{n} w_i \cdot z_i}{\sum_{i=1}^{n} w_i}
$$

Donde:
- $\hat{Z}(x_0)$ = Valor estimado en la ubicación $x_0$
- $z_i$ = Valor conocido en el punto de muestreo $i$
- $w_i$ = Peso asignado al punto de muestreo $i$
- $n$ = Número de puntos de muestreo (o k-vecinos más cercanos)

### 2.2 Función de Peso

Los pesos son inversamente proporcionales a la distancia:

$$
w_i = \frac{1}{d_i^p}
$$

Donde:
- $d_i$ = Distancia euclidiana desde $x_0$ al punto de muestreo $i$
- $p$ = Parámetro de potencia (típicamente 2)

### 2.3 Distancia Euclidiana

Para coordenadas proyectadas 2D:

$$
d_i = \sqrt{(x_0 - x_i)^2 + (y_0 - y_i)^2}
$$

### 2.4 Efecto del Parámetro de Potencia

| Potencia (p) | Comportamiento |
|--------------|----------------|
| p = 1 | Decaimiento lineal - puntos distantes tienen influencia moderada |
| p = 2 | Cuadrado inverso - estándar, buen balance |
| p > 2 | Decaimiento rápido - influencia muy local |

**Elección común**: p = 2 (ley del cuadrado inverso)

### 2.5 Manejo de Distancia Cero

Para evitar división por cero cuando $d_i = 0$:

$$
d_i = \max(d_i, \epsilon) \quad \text{donde } \epsilon = 10^{-10}
$$

O equivalentemente, si una celda de grilla coincide con un punto de muestreo, asignar el valor exacto del muestreo.

### 2.6 Optimización con K-Vecinos Más Cercanos

Para conjuntos de datos grandes, limitar la interpolación a k vecinos más cercanos:

$$
\hat{Z}(x_0) = \frac{\sum_{i=1}^{k} w_i \cdot z_i}{\sum_{i=1}^{k} w_i}
$$

Donde los vecinos se encuentran usando un índice espacial KD-tree.

**Por defecto**: k = 10

---

## 3. Teselación Voronoi

### 3.1 Definición

Un diagrama de Voronoi particiona el espacio en regiones donde cada región $V_i$ contiene todos los puntos más cercanos al punto de muestreo $p_i$ que a cualquier otro punto de muestreo:

$$
V_i = \{x \in \mathbb{R}^2 : d(x, p_i) \leq d(x, p_j) \; \forall j \neq i\}
$$

### 3.2 Propiedades

1. **Completitud**: Las regiones cubren todo el plano
2. **Sin superposición**: Las regiones no se intersectan (excepto en límites)
3. **Convexidad**: Cada región es un polígono convexo
4. **Vecino más cercano**: Cada punto en $V_i$ tiene a $p_i$ como su muestreo más cercano

### 3.3 Dualidad con Triangulación de Delaunay

Los diagramas de Voronoi son duales a las triangulaciones de Delaunay:
- Los bordes de Voronoi son mediatrices de los bordes de Delaunay
- Los vértices de Voronoi son circuncentros de los triángulos de Delaunay

### 3.4 Puntos Fantasma para Cierre de Límites

Para dominios finitos, las celdas Voronoi no acotadas en los límites deben cerrarse.

**Colocación de puntos fantasma**:

$$
\text{Puntos Fantasma} = \{(x_{min} - 3b, y_{min} - 3b), (x_{min} - 3b, y_{max} + 3b), \\
(x_{max} + 3b, y_{min} - 3b), (x_{max} + 3b, y_{max} + 3b)\}
$$

Donde $b$ = distancia de buffer

Estos puntos fantasma:
- Fuerzan el cierre de las celdas de borde
- Están suficientemente lejos para no afectar la teselación interna
- Se filtran de la salida final

---

## 4. Función de Clasificación INVÍAS

### 4.1 Clasificación Basada en Umbrales

La función de clasificación mapea FS continuo a clases de amenaza discretas:

$$
H(FS) = \begin{cases}
5 & \text{si } FS \leq 1.0 \\
4 & \text{si } 1.0 < FS \leq 1.2 \\
3 & \text{si } 1.2 < FS \leq 1.5 \\
2 & \text{si } 1.5 < FS \leq 2.0 \\
1 & \text{si } FS > 2.0
\end{cases}
$$

### 4.2 Implementación con NumPy Digitize

Usando la función digitize de numpy:

$$
\text{bins} = [0, 1.0, 1.2, 1.5, 2.0, \infty]
$$

$$
\text{clases} = [5, 4, 3, 2, 1]
$$

$$
H(FS) = \text{clases}[\text{digitize}(FS, \text{bins}) - 1]
$$

---

## 5. Generación de Grilla Ráster

### 5.1 Dimensiones de la Grilla

Dados los límites del corredor y la resolución:

$$
\text{ancho} = \left\lceil \frac{x_{max} - x_{min}}{r} \right\rceil
$$

$$
\text{alto} = \left\lceil \frac{y_{max} - y_{min}}{r} \right\rceil
$$

Donde $r$ = resolución (metros/píxel)

### 5.2 Arrays de Coordenadas

$$
x = \text{linspace}(x_{min}, x_{max}, \text{ancho})
$$

$$
y = \text{linspace}(y_{min}, y_{max}, \text{alto})
$$

### 5.3 Meshgrid

$$
X, Y = \text{meshgrid}(x, y)
$$

Crea arrays 2D donde:
- $X[i,j]$ = coordenada x de la celda (i,j)
- $Y[i,j]$ = coordenada y de la celda (i,j)

### 5.4 Transformación Afín

La georeferenciación de GeoTIFF usa una transformación afín:

$$
\begin{bmatrix} x_{geo} \\ y_{geo} \end{bmatrix} = \begin{bmatrix} a & b \\ d & e \end{bmatrix} \begin{bmatrix} col \\ fila \end{bmatrix} + \begin{bmatrix} c \\ f \end{bmatrix}
$$

Para rásteres con norte arriba:

$$
T = \begin{bmatrix} r & 0 & x_{min} \\ 0 & -r & y_{max} \end{bmatrix}
$$

---

## 6. Medidas Estadísticas

### 6.1 Distribución de Amenaza

Para un conjunto de n puntos de muestreo con clases de amenaza $H_1, H_2, ..., H_n$:

**Conteo por clase**:
$$
n_c = \sum_{i=1}^{n} \mathbb{1}(H_i = c) \quad \text{para } c \in \{1,2,3,4,5\}
$$

**Porcentaje**:
$$
P_c = \frac{n_c}{n} \times 100\%
$$

### 6.2 Puntos Críticos

Puntos que requieren intervención inmediata:

$$
\text{Críticos} = \{p_i : FS_{min,i} < 1.0\}
$$

$$
n_{criticos} = |\text{Críticos}|
$$

### 6.3 Estadísticas de FS

Para puntos de muestreo:

**Media**:
$$
\bar{FS} = \frac{1}{n} \sum_{i=1}^{n} FS_i
$$

**Desviación Estándar**:
$$
\sigma_{FS} = \sqrt{\frac{1}{n-1} \sum_{i=1}^{n} (FS_i - \bar{FS})^2}
$$

**Rango**:
$$
FS_{rango} = FS_{max} - FS_{min}
$$

---

## 7. Sistemas de Referencia de Coordenadas

### 7.1 Detección de Zona UTM

Desde longitud WGS84:

$$
\text{Zona} = \left\lfloor \frac{\lambda + 180}{6} \right\rfloor + 1
$$

Donde $\lambda$ = longitud en grados

**Código EPSG**:
$$
\text{EPSG} = \begin{cases}
32600 + \text{Zona} & \text{si latitud} \geq 0 \text{ (Norte)} \\
32700 + \text{Zona} & \text{si latitud} < 0 \text{ (Sur)}
\end{cases}
$$

### 7.2 Ejemplo

Para coordenadas cerca de Bogotá, Colombia (lon ≈ -74°, lat ≈ 4°):

$$
\text{Zona} = \left\lfloor \frac{-74 + 180}{6} \right\rfloor + 1 = 18
$$

$$
\text{EPSG} = 32600 + 18 = 32618 \text{ (UTM 18N)}
$$

---

## 8. Operaciones de Buffer

### 8.1 Buffer Euclidiano

Un buffer de distancia $b$ alrededor de la geometría $G$:

$$
\text{Buffer}(G, b) = \{p \in \mathbb{R}^2 : d(p, G) \leq b\}
$$

Donde $d(p, G)$ = distancia mínima desde el punto $p$ a cualquier punto en $G$.

### 8.2 Área de Análisis

$$
\text{Área de Análisis} = \text{Buffer}(\text{Corredor}, b_{analisis})
$$

Por defecto: $b_{analisis} = 100$ metros

---

## Referencias

1. **Método del Talud Infinito**: Taylor, D.W. (1948). Fundamentals of Soil Mechanics
2. **IDW**: Shepard, D. (1968). A two-dimensional interpolation function for irregularly-spaced data
3. **Diagramas de Voronoi**: Aurenhammer, F. (1991). Voronoi diagrams—a survey of a fundamental geometric data structure
4. **Normas INVÍAS**: Instituto Nacional de Vías, Colombia. Manual de Diseño Geométrico de Carreteras
5. **SGC**: Servicio Geológico Colombiano. Guía Metodológica para Estudios de Amenaza
