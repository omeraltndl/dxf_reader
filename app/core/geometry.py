"""
Geometrik yardımcılar — vektör matematiği, dönüşümler, kesişimler.
"""

import math
from typing import Tuple, List, Optional


# ── Sabitler ────────────────────────────────────────────────────────────────
PI = math.pi
TAU = 2 * math.pi
EPSILON = 1e-9


# ── Açı ──────────────────────────────────────────────────────────────────────

def deg2rad(deg: float) -> float:
    return deg * PI / 180.0


def rad2deg(rad: float) -> float:
    return rad * 180.0 / PI


def normalize_angle(deg: float) -> float:
    """0-360 aralığına normalize et"""
    d = deg % 360.0
    return d + 360.0 if d < 0 else d


def angle_between(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """p1'den p2'ye derece cinsinden açı (0=doğu, 90=kuzey)"""
    return rad2deg(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))


# ── Vektör ──────────────────────────────────────────────────────────────────

def distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def midpoint(p1: Tuple[float, float], p2: Tuple[float, float]) -> Tuple[float, float]:
    return ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)


def add(p1, p2):
    return (p1[0] + p2[0], p1[1] + p2[1])


def sub(p1, p2):
    return (p1[0] - p2[0], p1[1] - p2[1])


def scale(p, s: float):
    return (p[0] * s, p[1] * s)


def dot(v1, v2):
    return v1[0] * v2[0] + v1[1] * v2[1]


def length(v):
    return math.hypot(v[0], v[1])


def normalize(v):
    L = length(v)
    if L < EPSILON:
        return (0, 0)
    return (v[0] / L, v[1] / L)


def perpendicular(v):
    """90° saat yönünün tersine döndür"""
    return (-v[1], v[0])


def rotate_point(p, center, angle_deg):
    """Bir noktayı merkez etrafında döndür"""
    rad = deg2rad(angle_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    dx = p[0] - center[0]
    dy = p[1] - center[1]
    return (
        center[0] + dx * cos_a - dy * sin_a,
        center[1] + dx * sin_a + dy * cos_a,
    )


def scale_point(p, center, sx, sy=None):
    if sy is None:
        sy = sx
    return (
        center[0] + (p[0] - center[0]) * sx,
        center[1] + (p[1] - center[1]) * sy,
    )


def mirror_point(p, line_p1, line_p2):
    """Bir noktayı bir doğruya göre yansıt"""
    dx = line_p2[0] - line_p1[0]
    dy = line_p2[1] - line_p1[1]
    L2 = dx * dx + dy * dy
    if L2 < EPSILON:
        return p
    t = ((p[0] - line_p1[0]) * dx + (p[1] - line_p1[1]) * dy) / L2
    fx = line_p1[0] + t * dx
    fy = line_p1[1] + t * dy
    return (2 * fx - p[0], 2 * fy - p[1])


# ── Polar koordinat ─────────────────────────────────────────────────────────

def polar_point(base, angle_deg, dist):
    """base'den angle yönünde dist mesafede nokta"""
    rad = deg2rad(angle_deg)
    return (base[0] + dist * math.cos(rad), base[1] + dist * math.sin(rad))


# ── Mesafe hesaplamaları ────────────────────────────────────────────────────

def point_to_line_distance(p, line_p1, line_p2) -> float:
    """Nokta-doğru parça mesafesi"""
    dx = line_p2[0] - line_p1[0]
    dy = line_p2[1] - line_p1[1]
    if dx == 0 and dy == 0:
        return distance(p, line_p1)
    t = max(0, min(1, ((p[0] - line_p1[0]) * dx + (p[1] - line_p1[1]) * dy) / (dx * dx + dy * dy)))
    proj = (line_p1[0] + t * dx, line_p1[1] + t * dy)
    return distance(p, proj)


def closest_point_on_line(p, line_p1, line_p2):
    """Nokta-doğru parça üzerindeki en yakın nokta"""
    dx = line_p2[0] - line_p1[0]
    dy = line_p2[1] - line_p1[1]
    if dx == 0 and dy == 0:
        return line_p1
    t = max(0, min(1, ((p[0] - line_p1[0]) * dx + (p[1] - line_p1[1]) * dy) / (dx * dx + dy * dy)))
    return (line_p1[0] + t * dx, line_p1[1] + t * dy)


def closest_point_on_circle(p, center, radius):
    """Daire üzerindeki en yakın nokta"""
    dx = p[0] - center[0]
    dy = p[1] - center[1]
    L = math.hypot(dx, dy)
    if L < EPSILON:
        return (center[0] + radius, center[1])
    return (center[0] + dx / L * radius, center[1] + dy / L * radius)


# ── Kesişim ─────────────────────────────────────────────────────────────────

def line_line_intersect(p1, p2, p3, p4) -> Optional[Tuple[float, float]]:
    """İki doğrunun kesişimi (sonsuz uzantılı)"""
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4

    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < EPSILON:
        return None

    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))


def segment_segment_intersect(p1, p2, p3, p4) -> Optional[Tuple[float, float]]:
    """İki doğru parçası kesişimi (parça sınırları içinde)"""
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4

    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < EPSILON:
        return None

    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom

    if 0 <= t <= 1 and 0 <= u <= 1:
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    return None


def line_circle_intersect(p1, p2, center, radius) -> List[Tuple[float, float]]:
    """Doğru-daire kesişimleri (0, 1 veya 2 nokta)"""
    cx, cy = center
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]

    A = dx * dx + dy * dy
    B = 2 * (dx * (p1[0] - cx) + dy * (p1[1] - cy))
    C = (p1[0] - cx) ** 2 + (p1[1] - cy) ** 2 - radius * radius

    disc = B * B - 4 * A * C
    if disc < 0 or A < EPSILON:
        return []

    sqrt_d = math.sqrt(disc)
    t1 = (-B + sqrt_d) / (2 * A)
    t2 = (-B - sqrt_d) / (2 * A)

    pts = []
    for t in (t1, t2):
        pts.append((p1[0] + t * dx, p1[1] + t * dy))
    return pts


def circle_circle_intersect(c1, r1, c2, r2) -> List[Tuple[float, float]]:
    """İki daire kesişimi"""
    d = distance(c1, c2)
    if d > r1 + r2 or d < abs(r1 - r2) or d < EPSILON:
        return []

    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h2 = r1 * r1 - a * a
    if h2 < 0:
        return []
    h = math.sqrt(h2)

    px = c1[0] + a * (c2[0] - c1[0]) / d
    py = c1[1] + a * (c2[1] - c1[1]) / d

    if abs(h) < EPSILON:
        return [(px, py)]

    return [
        (px + h * (c2[1] - c1[1]) / d, py - h * (c2[0] - c1[0]) / d),
        (px - h * (c2[1] - c1[1]) / d, py + h * (c2[0] - c1[0]) / d),
    ]


# ── Bounding box ────────────────────────────────────────────────────────────

def bbox_union(boxes: List[Tuple[float, float, float, float]]) -> Tuple[float, float, float, float]:
    """Birden fazla bbox'ın birleşimi"""
    if not boxes:
        return (0, 0, 0, 0)
    x_min = min(b[0] for b in boxes)
    y_min = min(b[1] for b in boxes)
    x_max = max(b[2] for b in boxes)
    y_max = max(b[3] for b in boxes)
    return (x_min, y_min, x_max, y_max)


def point_in_bbox(p, bbox, tol=0.0) -> bool:
    return (bbox[0] - tol <= p[0] <= bbox[2] + tol and
            bbox[1] - tol <= p[1] <= bbox[3] + tol)


# ── Çokgen ──────────────────────────────────────────────────────────────────

def polygon_area(points: List[Tuple[float, float]]) -> float:
    """Shoelace ile çokgen alanı (mutlak değer)"""
    n = len(points)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        j = (i + 1) % n
        s += points[i][0] * points[j][1]
        s -= points[j][0] * points[i][1]
    return abs(s) / 2.0


def polygon_perimeter(points: List[Tuple[float, float]], closed: bool = True) -> float:
    n = len(points)
    if n < 2:
        return 0.0
    total = 0.0
    for i in range(n - 1):
        total += distance(points[i], points[i + 1])
    if closed:
        total += distance(points[-1], points[0])
    return total


def point_in_polygon(p, points: List[Tuple[float, float]]) -> bool:
    """Ray casting"""
    x, y = p
    n = len(points)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = points[i]
        xj, yj = points[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + EPSILON) + xi):
            inside = not inside
        j = i
    return inside


# ── Yay yardımcıları ────────────────────────────────────────────────────────

def arc_endpoints(cx, cy, r, start_angle_deg, end_angle_deg):
    """Yay başlangıç ve bitiş noktaları"""
    s = deg2rad(start_angle_deg)
    e = deg2rad(end_angle_deg)
    return (
        (cx + r * math.cos(s), cy + r * math.sin(s)),
        (cx + r * math.cos(e), cy + r * math.sin(e)),
    )


def arc_midpoint(cx, cy, r, start_angle_deg, end_angle_deg):
    """Yay orta noktası"""
    diff = (end_angle_deg - start_angle_deg) % 360
    mid = start_angle_deg + diff / 2
    rad = deg2rad(mid)
    return (cx + r * math.cos(rad), cy + r * math.sin(rad))


def angle_in_arc(angle_deg, start_deg, end_deg) -> bool:
    """Bir açı yayın aralığında mı?"""
    a = normalize_angle(angle_deg)
    s = normalize_angle(start_deg)
    e = normalize_angle(end_deg)
    if s <= e:
        return s <= a <= e
    return a >= s or a <= e


# ── Snap (yakalama) yardımcıları ────────────────────────────────────────────

def snap_to_grid(p, grid_size: float) -> Tuple[float, float]:
    if grid_size <= 0:
        return p
    return (round(p[0] / grid_size) * grid_size,
            round(p[1] / grid_size) * grid_size)


def snap_to_angle(base, p, angles_deg: List[float]) -> Tuple[float, float]:
    """En yakın açıya snap (ortho/polar)"""
    dx = p[0] - base[0]
    dy = p[1] - base[1]
    dist = math.hypot(dx, dy)
    if dist < EPSILON:
        return p
    cur_angle = rad2deg(math.atan2(dy, dx))

    best_a = angles_deg[0]
    best_diff = 360.0
    for a in angles_deg:
        diff = abs(((cur_angle - a + 180) % 360) - 180)
        if diff < best_diff:
            best_diff = diff
            best_a = a

    rad = deg2rad(best_a)
    return (base[0] + dist * math.cos(rad), base[1] + dist * math.sin(rad))
