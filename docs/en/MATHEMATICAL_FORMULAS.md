# Mathematical Formulas

## Theoretical Foundation for Landslide Hazard Analysis

This document presents the mathematical equations and theoretical basis used in the Hazard Engine.

---

## 1. Factor of Safety (FS)

### 1.1 Definition

The Factor of Safety expresses the ratio of resisting forces to driving forces on a slope:

$$
FS = \frac{\text{Resisting Forces}}{\text{Driving Forces}} = \frac{\tau_f}{\tau_d}
$$

Where:
- $\tau_f$ = Shear strength (resisting)
- $\tau_d$ = Shear stress (driving)

### 1.2 Physical Interpretation

| FS Value | Interpretation |
|----------|----------------|
| FS < 1.0 | Unstable - Failure expected |
| FS = 1.0 | Critical equilibrium |
| FS > 1.0 | Stable - Resisting > Driving |

### 1.3 Infinite Slope Method

For shallow translational slides (common on road cuts), the infinite slope equation is used:

$$
FS = \frac{c' + (\gamma \cdot z \cdot \cos^2\beta - u) \cdot \tan\phi'}{\gamma \cdot z \cdot \sin\beta \cdot \cos\beta}
$$

Where:
- $c'$ = Effective cohesion (kPa)
- $\gamma$ = Unit weight of soil (kN/m³)
- $z$ = Depth to failure surface (m)
- $\beta$ = Slope angle (degrees)
- $u$ = Pore water pressure (kPa)
- $\phi'$ = Effective friction angle (degrees)

### 1.4 FS Under Different Conditions

**Dry Condition** (u = 0):

$$
FS_{dry} = \frac{c'}{\gamma \cdot z \cdot \sin\beta \cdot \cos\beta} + \frac{\tan\phi'}{\tan\beta}
$$

**Saturated Condition** (u = γ_w · z · cos²β):

$$
FS_{sat} = \frac{c'}{\gamma \cdot z \cdot \sin\beta \cdot \cos\beta} + \frac{(\gamma - \gamma_w) \cdot \tan\phi'}{\gamma \cdot \tan\beta}
$$

**Seismic Condition** (pseudo-static):

$$
FS_{seismic} = \frac{c' + (\gamma \cdot z \cdot \cos^2\beta - u) \cdot \tan\phi'}{\gamma \cdot z \cdot (\sin\beta \cdot \cos\beta + k_h \cdot \cos^2\beta)}
$$

Where $k_h$ = horizontal seismic coefficient (typically 0.1-0.3)

### 1.5 Minimum Factor of Safety

The design FS is taken as the minimum across all analyzed conditions:

$$
FS_{min} = \min(FS_{dry}, FS_{sat}, FS_{seismic}, ...)
$$

This represents the most critical (worst-case) condition.

---

## 2. Inverse Distance Weighting (IDW)

### 2.1 General Formula

IDW estimates the value at an unknown location as a weighted average of known values:

$$
\hat{Z}(x_0) = \frac{\sum_{i=1}^{n} w_i \cdot z_i}{\sum_{i=1}^{n} w_i}
$$

Where:
- $\hat{Z}(x_0)$ = Estimated value at location $x_0$
- $z_i$ = Known value at sample point $i$
- $w_i$ = Weight assigned to sample point $i$
- $n$ = Number of sample points (or k-nearest neighbors)

### 2.2 Weight Function

Weights are inversely proportional to distance:

$$
w_i = \frac{1}{d_i^p}
$$

Where:
- $d_i$ = Euclidean distance from $x_0$ to sample point $i$
- $p$ = Power parameter (typically 2)

### 2.3 Euclidean Distance

For 2D projected coordinates:

$$
d_i = \sqrt{(x_0 - x_i)^2 + (y_0 - y_i)^2}
$$

### 2.4 Power Parameter Effect

| Power (p) | Behavior |
|-----------|----------|
| p = 1 | Linear decay - distant points have moderate influence |
| p = 2 | Inverse square - standard, good balance |
| p > 2 | Rapid decay - very local influence |

**Common choice**: p = 2 (inverse square law)

### 2.5 Handling Zero Distance

To avoid division by zero when $d_i = 0$:

$$
d_i = \max(d_i, \epsilon) \quad \text{where } \epsilon = 10^{-10}
$$

Or equivalently, if a grid cell coincides with a sample point, assign the exact sample value.

### 2.6 K-Nearest Neighbors Optimization

For large datasets, limit interpolation to k nearest neighbors:

$$
\hat{Z}(x_0) = \frac{\sum_{i=1}^{k} w_i \cdot z_i}{\sum_{i=1}^{k} w_i}
$$

Where neighbors are found using a KD-tree spatial index.

**Default**: k = 10

---

## 3. Voronoi Tessellation

### 3.1 Definition

A Voronoi diagram partitions space into regions where each region $V_i$ contains all points closer to sample point $p_i$ than to any other sample point:

$$
V_i = \{x \in \mathbb{R}^2 : d(x, p_i) \leq d(x, p_j) \; \forall j \neq i\}
$$

### 3.2 Properties

1. **Completeness**: Regions cover entire plane
2. **Non-overlapping**: Regions don't intersect (except at boundaries)
3. **Convexity**: Each region is a convex polygon
4. **Nearest neighbor**: Every point in $V_i$ has $p_i$ as its nearest sample

### 3.3 Delaunay Triangulation Duality

Voronoi diagrams are dual to Delaunay triangulations:
- Voronoi edges are perpendicular bisectors of Delaunay edges
- Voronoi vertices are circumcenters of Delaunay triangles

### 3.4 Phantom Points for Boundary Closure

For finite domains, unbounded Voronoi cells at boundaries must be closed.

**Phantom point placement**:

$$
\text{Phantom Points} = \{(x_{min} - 3b, y_{min} - 3b), (x_{min} - 3b, y_{max} + 3b), \\
(x_{max} + 3b, y_{min} - 3b), (x_{max} + 3b, y_{max} + 3b)\}
$$

Where $b$ = buffer distance

These phantom points:
- Force boundary cells to close
- Are far enough to not affect internal tessellation
- Are filtered from final output

---

## 4. INVÍAS Classification Function

### 4.1 Threshold-Based Classification

The classification function maps continuous FS to discrete hazard classes:

$$
H(FS) = \begin{cases}
5 & \text{if } FS \leq 1.0 \\
4 & \text{if } 1.0 < FS \leq 1.2 \\
3 & \text{if } 1.2 < FS \leq 1.5 \\
2 & \text{if } 1.5 < FS \leq 2.0 \\
1 & \text{if } FS > 2.0
\end{cases}
$$

### 4.2 NumPy Digitize Implementation

Using numpy's digitize function:

$$
\text{bins} = [0, 1.0, 1.2, 1.5, 2.0, \infty]
$$

$$
\text{classes} = [5, 4, 3, 2, 1]
$$

$$
H(FS) = \text{classes}[\text{digitize}(FS, \text{bins}) - 1]
$$

---

## 5. Raster Grid Generation

### 5.1 Grid Dimensions

Given corridor bounds and resolution:

$$
\text{width} = \left\lceil \frac{x_{max} - x_{min}}{r} \right\rceil
$$

$$
\text{height} = \left\lceil \frac{y_{max} - y_{min}}{r} \right\rceil
$$

Where $r$ = resolution (meters/pixel)

### 5.2 Coordinate Arrays

$$
x = \text{linspace}(x_{min}, x_{max}, \text{width})
$$

$$
y = \text{linspace}(y_{min}, y_{max}, \text{height})
$$

### 5.3 Meshgrid

$$
X, Y = \text{meshgrid}(x, y)
$$

Creates 2D arrays where:
- $X[i,j]$ = x-coordinate of cell (i,j)
- $Y[i,j]$ = y-coordinate of cell (i,j)

### 5.4 Affine Transform

GeoTIFF georeferencing uses an affine transform:

$$
\begin{bmatrix} x_{geo} \\ y_{geo} \end{bmatrix} = \begin{bmatrix} a & b \\ d & e \end{bmatrix} \begin{bmatrix} col \\ row \end{bmatrix} + \begin{bmatrix} c \\ f \end{bmatrix}
$$

For north-up rasters:

$$
T = \begin{bmatrix} r & 0 & x_{min} \\ 0 & -r & y_{max} \end{bmatrix}
$$

---

## 6. Statistical Measures

### 6.1 Hazard Distribution

For a set of n sample points with hazard classes $H_1, H_2, ..., H_n$:

**Count per class**:
$$
n_c = \sum_{i=1}^{n} \mathbb{1}(H_i = c) \quad \text{for } c \in \{1,2,3,4,5\}
$$

**Percentage**:
$$
P_c = \frac{n_c}{n} \times 100\%
$$

### 6.2 Critical Points

Points requiring immediate intervention:

$$
\text{Critical} = \{p_i : FS_{min,i} < 1.0\}
$$

$$
n_{critical} = |\text{Critical}|
$$

### 6.3 FS Statistics

For sample points:

**Mean**:
$$
\bar{FS} = \frac{1}{n} \sum_{i=1}^{n} FS_i
$$

**Standard Deviation**:
$$
\sigma_{FS} = \sqrt{\frac{1}{n-1} \sum_{i=1}^{n} (FS_i - \bar{FS})^2}
$$

**Range**:
$$
FS_{range} = FS_{max} - FS_{min}
$$

---

## 7. Coordinate Reference Systems

### 7.1 UTM Zone Detection

From WGS84 longitude:

$$
\text{Zone} = \left\lfloor \frac{\lambda + 180}{6} \right\rfloor + 1
$$

Where $\lambda$ = longitude in degrees

**EPSG Code**:
$$
\text{EPSG} = \begin{cases}
32600 + \text{Zone} & \text{if latitude} \geq 0 \text{ (Northern)} \\
32700 + \text{Zone} & \text{if latitude} < 0 \text{ (Southern)}
\end{cases}
$$

### 7.2 Example

For coordinates near Bogotá, Colombia (lon ≈ -74°, lat ≈ 4°):

$$
\text{Zone} = \left\lfloor \frac{-74 + 180}{6} \right\rfloor + 1 = 18
$$

$$
\text{EPSG} = 32600 + 18 = 32618 \text{ (UTM 18N)}
$$

---

## 8. Buffer Operations

### 8.1 Euclidean Buffer

A buffer of distance $b$ around geometry $G$:

$$
\text{Buffer}(G, b) = \{p \in \mathbb{R}^2 : d(p, G) \leq b\}
$$

Where $d(p, G)$ = minimum distance from point $p$ to any point on $G$.

### 8.2 Analysis Area

$$
\text{Analysis Area} = \text{Buffer}(\text{Corridor}, b_{analysis})
$$

Default: $b_{analysis} = 100$ meters

---

## References

1. **Infinite Slope Method**: Taylor, D.W. (1948). Fundamentals of Soil Mechanics
2. **IDW**: Shepard, D. (1968). A two-dimensional interpolation function for irregularly-spaced data
3. **Voronoi Diagrams**: Aurenhammer, F. (1991). Voronoi diagrams—a survey of a fundamental geometric data structure
4. **INVÍAS Standards**: Instituto Nacional de Vías, Colombia. Manual de Diseño Geométrico de Carreteras
