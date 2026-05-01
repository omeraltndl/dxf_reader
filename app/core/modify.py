"""
Modify (Düzenleme) İşlemleri
AutoCAD'in ana düzenleme komutları:
  Move, Copy, Rotate, Scale, Mirror, Offset, Trim, Extend,
  Fillet, Chamfer, Array (Rect/Polar), Stretch, Explode, Join.
"""

import math
from copy import deepcopy
from typing import List, Tuple, Optional

from app.models import (
    Entity, Line, Circle, Arc, Rect, Polyline,
    Text, Point, Ellipse, Spline,
)
from app.core import geometry as geo


# ── Move / Copy ──────────────────────────────────────────────────────────────

def move_entities(entities: List[Entity], dx: float, dy: float):
    for e in entities:
        e.translate(dx, dy)


def copy_entities(entities: List[Entity], dx: float, dy: float) -> List[Entity]:
    copies = []
    for e in entities:
        c = e.clone()
        c.translate(dx, dy)
        copies.append(c)
    return copies


# ── Rotate ───────────────────────────────────────────────────────────────────

def rotate_entities(entities: List[Entity], center: Tuple[float, float], angle_deg: float):
    for e in entities:
        e.rotate(center, angle_deg)


# ── Scale ────────────────────────────────────────────────────────────────────

def scale_entities(entities: List[Entity], center: Tuple[float, float], factor: float):
    if factor <= 0:
        return
    for e in entities:
        e.scale_by(center, factor)


# ── Mirror ───────────────────────────────────────────────────────────────────

def mirror_entities(entities: List[Entity],
                     line_p1: Tuple[float, float],
                     line_p2: Tuple[float, float]) -> List[Entity]:
    """Mirror the entities across a line. Returns the mirrored copies."""
    mirrored = []
    for e in entities:
        c = e.clone()
        c.mirror(line_p1, line_p2)
        mirrored.append(c)
    return mirrored


# ── Offset ───────────────────────────────────────────────────────────────────

def offset_entity(entity: Entity, distance: float, side_point: Tuple[float, float]) -> Optional[Entity]:
    """
    Bir entity'yi belirli bir mesafede offset'le.
    side_point hangi tarafa offset olacağını belirtir.
    """
    if isinstance(entity, Line):
        # Doğru için: dik vektör boyunca öteleme
        dx = entity.x2 - entity.x1
        dy = entity.y2 - entity.y1
        length = math.hypot(dx, dy)
        if length < 1e-9:
            return None
        # Normal (90° saat yönünün tersine)
        nx = -dy / length
        ny = dx / length
        # Side belirleme
        midx = (entity.x1 + entity.x2) / 2
        midy = (entity.y1 + entity.y2) / 2
        side_dot = (side_point[0] - midx) * nx + (side_point[1] - midy) * ny
        sign = 1 if side_dot >= 0 else -1
        offset_x = nx * distance * sign
        offset_y = ny * distance * sign

        new = entity.clone()
        new.x1 += offset_x; new.y1 += offset_y
        new.x2 += offset_x; new.y2 += offset_y
        return new

    elif isinstance(entity, Circle):
        # Daire için: yarıçap arttır/azalt
        side_dist = geo.distance(side_point, (entity.cx, entity.cy))
        sign = 1 if side_dist > entity.r else -1
        new_r = entity.r + distance * sign
        if new_r <= 0:
            return None
        new = entity.clone()
        new.r = new_r
        return new

    elif isinstance(entity, Arc):
        side_dist = geo.distance(side_point, (entity.cx, entity.cy))
        sign = 1 if side_dist > entity.r else -1
        new_r = entity.r + distance * sign
        if new_r <= 0:
            return None
        new = entity.clone()
        new.r = new_r
        return new

    elif isinstance(entity, Rect):
        # Dikdörtgen merkezini sabit tut, boyutları değiştir
        cx = entity.x + entity.w / 2
        cy = entity.y + entity.h / 2
        is_outside = (side_point[0] < entity.x or side_point[0] > entity.x + entity.w or
                      side_point[1] < entity.y or side_point[1] > entity.y + entity.h)
        sign = 1 if is_outside else -1
        new = entity.clone()
        new.w = entity.w + 2 * distance * sign
        new.h = entity.h + 2 * distance * sign
        if new.w <= 0 or new.h <= 0:
            return None
        new.x = cx - new.w / 2
        new.y = cy - new.h / 2
        return new

    elif isinstance(entity, Polyline):
        # Polyline için: her segmenti offset'le, yeni noktaları hesapla
        return _offset_polyline(entity, distance, side_point)

    return None


def _offset_polyline(poly: Polyline, distance: float,
                      side_point: Tuple[float, float]) -> Optional[Polyline]:
    """Polyline offset (basit — köşeleri kesişimle çöz)"""
    pts = poly.points
    n = len(pts)
    if n < 2:
        return None

    # Hangi tarafa offset?
    bb = poly.bbox()
    cx = (bb[0] + bb[2]) / 2
    cy = (bb[1] + bb[3]) / 2
    is_outside = side_point[0] < bb[0] or side_point[0] > bb[2] or \
                 side_point[1] < bb[1] or side_point[1] > bb[3]
    sign = 1 if is_outside else -1
    d = distance * sign

    # Her segmentin offset doğrularını hesapla
    offset_lines = []
    for i in range(n - 1):
        p1, p2 = pts[i], pts[i + 1]
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy)
        if L < 1e-9:
            continue
        nx, ny = -dy / L, dx / L
        offset_lines.append((
            (p1[0] + nx * d, p1[1] + ny * d),
            (p2[0] + nx * d, p2[1] + ny * d),
        ))

    if poly.closed and n >= 3:
        # Son segmenti ekle
        p1, p2 = pts[-1], pts[0]
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy)
        if L >= 1e-9:
            nx, ny = -dy / L, dx / L
            offset_lines.append((
                (p1[0] + nx * d, p1[1] + ny * d),
                (p2[0] + nx * d, p2[1] + ny * d),
            ))

    # Köşeleri kesişimle birleştir
    new_pts = []
    m = len(offset_lines)
    if m == 0:
        return None

    if not poly.closed:
        new_pts.append(offset_lines[0][0])
        for i in range(m - 1):
            ip = geo.line_line_intersect(*offset_lines[i], *offset_lines[i + 1])
            new_pts.append(ip if ip else offset_lines[i][1])
        new_pts.append(offset_lines[-1][1])
    else:
        for i in range(m):
            j = (i - 1) % m
            ip = geo.line_line_intersect(*offset_lines[j], *offset_lines[i])
            new_pts.append(ip if ip else offset_lines[i][0])

    new = poly.clone()
    new.points = new_pts
    return new


# ── Trim & Extend ────────────────────────────────────────────────────────────

def trim_line(line: Line, cutter: Entity, click_point: Tuple[float, float]) -> Optional[Line]:
    """Bir doğruyu cutter'la trim et. click_point hangi parçanın silineceğini belirler."""
    pts = _intersect_with(line, cutter)
    if not pts:
        return None
    # En yakın kesişimi bul
    best = min(pts, key=lambda p: geo.distance(p, click_point))

    # Click point hangi tarafta?
    d_to_p1 = geo.distance(click_point, (line.x1, line.y1))
    d_to_p2 = geo.distance(click_point, (line.x2, line.y2))

    new = line.clone()
    if d_to_p1 < d_to_p2:
        new.x1, new.y1 = best
    else:
        new.x2, new.y2 = best
    return new


def extend_line(line: Line, target: Entity, click_point: Tuple[float, float]) -> Optional[Line]:
    """Bir doğruyu hedefe kadar uzat."""
    # Doğrunun yönünde (sonsuz uzatılmış) hedefle kesişim ara
    if isinstance(target, Line):
        ip = geo.line_line_intersect(
            (line.x1, line.y1), (line.x2, line.y2),
            (target.x1, target.y1), (target.x2, target.y2)
        )
        if not ip:
            return None
        # Hangi uç uzayacak?
        d1 = geo.distance(ip, (line.x1, line.y1))
        d2 = geo.distance(ip, (line.x2, line.y2))
        new = line.clone()
        if d1 < d2:
            new.x1, new.y1 = ip
        else:
            new.x2, new.y2 = ip
        return new

    elif isinstance(target, Circle):
        pts = geo.line_circle_intersect(
            (line.x1, line.y1), (line.x2, line.y2),
            (target.cx, target.cy), target.r
        )
        if not pts:
            return None
        # En yakın olanı seç
        best = min(pts, key=lambda p: geo.distance(p, click_point))
        d1 = geo.distance(best, (line.x1, line.y1))
        d2 = geo.distance(best, (line.x2, line.y2))
        new = line.clone()
        if d1 < d2:
            new.x1, new.y1 = best
        else:
            new.x2, new.y2 = best
        return new

    return None


def _intersect_with(line: Line, other: Entity) -> List[Tuple[float, float]]:
    """Line'ı diğer bir entity ile kesiştir"""
    if isinstance(other, Line):
        ip = geo.segment_segment_intersect(
            (line.x1, line.y1), (line.x2, line.y2),
            (other.x1, other.y1), (other.x2, other.y2)
        )
        return [ip] if ip else []

    elif isinstance(other, Circle):
        pts = geo.line_circle_intersect(
            (line.x1, line.y1), (line.x2, line.y2),
            (other.cx, other.cy), other.r
        )
        # Sadece line segment içinde olanları filtrele
        result = []
        for p in pts:
            # parametrize check
            dx = line.x2 - line.x1
            dy = line.y2 - line.y1
            if abs(dx) > abs(dy):
                t = (p[0] - line.x1) / dx if dx else 0
            else:
                t = (p[1] - line.y1) / dy if dy else 0
            if 0 <= t <= 1:
                result.append(p)
        return result

    return []


# ── Fillet (yarıçaplı köşe) ──────────────────────────────────────────────────

def fillet_two_lines(l1: Line, l2: Line, radius: float) -> Optional[Tuple[Line, Line, Arc]]:
    """İki doğruyu fillet (yarıçaplı köşe). 3 entity döndürür: trimmed l1, trimmed l2, arc."""
    # Kesişim noktası
    ip = geo.line_line_intersect(
        (l1.x1, l1.y1), (l1.x2, l1.y2),
        (l2.x1, l2.y1), (l2.x2, l2.y2)
    )
    if not ip:
        return None

    # Her doğruda IP'den en uzak ucu bul → yön vektörleri
    v1_far = (l1.x1, l1.y1) if geo.distance(ip, (l1.x1, l1.y1)) > geo.distance(ip, (l1.x2, l1.y2)) else (l1.x2, l1.y2)
    v2_far = (l2.x1, l2.y1) if geo.distance(ip, (l2.x1, l2.y1)) > geo.distance(ip, (l2.x2, l2.y2)) else (l2.x2, l2.y2)

    u1 = geo.normalize(geo.sub(v1_far, ip))
    u2 = geo.normalize(geo.sub(v2_far, ip))

    # Açı bisector
    cos_a = u1[0] * u2[0] + u1[1] * u2[1]
    cos_a = max(-1, min(1, cos_a))
    angle = math.acos(cos_a)

    if abs(angle) < 1e-6 or abs(math.pi - angle) < 1e-6:
        return None    # paralel veya çakışık

    # Trim mesafesi
    trim = radius / math.tan(angle / 2)
    if trim <= 0:
        return None

    # Trim noktaları
    t1 = (ip[0] + u1[0] * trim, ip[1] + u1[1] * trim)
    t2 = (ip[0] + u2[0] * trim, ip[1] + u2[1] * trim)

    # Yay merkezi (bisector boyunca)
    bisector = geo.normalize(geo.add(u1, u2))
    arc_dist = radius / math.sin(angle / 2)
    center = (ip[0] + bisector[0] * arc_dist, ip[1] + bisector[1] * arc_dist)

    # Yay açıları
    a1 = math.degrees(math.atan2(t1[1] - center[1], t1[0] - center[0]))
    a2 = math.degrees(math.atan2(t2[1] - center[1], t2[0] - center[0]))

    # Trim'lenmiş doğrular
    new_l1 = l1.clone()
    if geo.distance((l1.x1, l1.y1), v1_far) < geo.distance((l1.x2, l1.y2), v1_far):
        new_l1.x2, new_l1.y2 = t1
    else:
        new_l1.x1, new_l1.y1 = t1

    new_l2 = l2.clone()
    if geo.distance((l2.x1, l2.y1), v2_far) < geo.distance((l2.x2, l2.y2), v2_far):
        new_l2.x2, new_l2.y2 = t2
    else:
        new_l2.x1, new_l2.y1 = t2

    arc = Arc(cx=center[0], cy=center[1], r=radius, start_angle=a1, end_angle=a2)
    return (new_l1, new_l2, arc)


# ── Chamfer (eğik köşe) ──────────────────────────────────────────────────────

def chamfer_two_lines(l1: Line, l2: Line, dist1: float, dist2: float = None) -> Optional[Tuple[Line, Line, Line]]:
    """İki doğruyu chamfer'la. 3 entity döndürür: trimmed l1, trimmed l2, chamfer line."""
    if dist2 is None:
        dist2 = dist1

    ip = geo.line_line_intersect(
        (l1.x1, l1.y1), (l1.x2, l1.y2),
        (l2.x1, l2.y1), (l2.x2, l2.y2)
    )
    if not ip:
        return None

    # IP'den her doğru üzerinde dist mesafesi
    v1_far = (l1.x1, l1.y1) if geo.distance(ip, (l1.x1, l1.y1)) > geo.distance(ip, (l1.x2, l1.y2)) else (l1.x2, l1.y2)
    v2_far = (l2.x1, l2.y1) if geo.distance(ip, (l2.x1, l2.y1)) > geo.distance(ip, (l2.x2, l2.y2)) else (l2.x2, l2.y2)

    u1 = geo.normalize(geo.sub(v1_far, ip))
    u2 = geo.normalize(geo.sub(v2_far, ip))

    p1 = (ip[0] + u1[0] * dist1, ip[1] + u1[1] * dist1)
    p2 = (ip[0] + u2[0] * dist2, ip[1] + u2[1] * dist2)

    # Trim'lenmiş doğrular
    new_l1 = l1.clone()
    if geo.distance((l1.x1, l1.y1), v1_far) < geo.distance((l1.x2, l1.y2), v1_far):
        new_l1.x2, new_l1.y2 = p1
    else:
        new_l1.x1, new_l1.y1 = p1

    new_l2 = l2.clone()
    if geo.distance((l2.x1, l2.y1), v2_far) < geo.distance((l2.x2, l2.y2), v2_far):
        new_l2.x2, new_l2.y2 = p2
    else:
        new_l2.x1, new_l2.y1 = p2

    chamfer = Line(x1=p1[0], y1=p1[1], x2=p2[0], y2=p2[1])
    return (new_l1, new_l2, chamfer)


# ── Array (rectangular & polar) ──────────────────────────────────────────────

def array_rectangular(entities: List[Entity], rows: int, cols: int,
                       row_spacing: float, col_spacing: float) -> List[Entity]:
    """Dikdörtgensel array — rows × cols kopya"""
    result = []
    for r in range(rows):
        for c in range(cols):
            if r == 0 and c == 0:
                continue
            for e in entities:
                clone = e.clone()
                clone.translate(c * col_spacing, r * row_spacing)
                result.append(clone)
    return result


def array_polar(entities: List[Entity], center: Tuple[float, float],
                 count: int, total_angle: float = 360.0) -> List[Entity]:
    """Polar array — center etrafında count kopya, total_angle yayında"""
    result = []
    if count <= 1:
        return result
    angle_step = total_angle / (count if abs(total_angle) >= 360 else count - 1)
    for i in range(1, count):
        angle = angle_step * i
        for e in entities:
            clone = e.clone()
            clone.rotate(center, angle)
            result.append(clone)
    return result


# ── Explode (block/polyline → primitives) ────────────────────────────────────

def explode_polyline(poly: Polyline) -> List[Line]:
    """Polyline'ı doğrularına ayır"""
    lines = []
    for i in range(len(poly.points) - 1):
        p1 = poly.points[i]
        p2 = poly.points[i + 1]
        l = Line(x1=p1[0], y1=p1[1], x2=p2[0], y2=p2[1])
        l.layer = poly.layer
        l.color = poly.color
        l.linetype = poly.linetype
        l.lineweight = poly.lineweight
        lines.append(l)
    if poly.closed and len(poly.points) >= 3:
        p1 = poly.points[-1]
        p2 = poly.points[0]
        l = Line(x1=p1[0], y1=p1[1], x2=p2[0], y2=p2[1])
        l.layer = poly.layer
        l.color = poly.color
        l.linetype = poly.linetype
        l.lineweight = poly.lineweight
        lines.append(l)
    return lines


def explode_rect(r: Rect) -> List[Line]:
    """Dikdörtgeni 4 doğruya ayır"""
    pts = r._corners()
    lines = []
    for i in range(4):
        p1 = pts[i]
        p2 = pts[(i + 1) % 4]
        l = Line(x1=p1[0], y1=p1[1], x2=p2[0], y2=p2[1])
        l.layer = r.layer
        l.color = r.color
        l.linetype = r.linetype
        l.lineweight = r.lineweight
        lines.append(l)
    return lines


# ── Join (doğruları polyline'a birleştir) ────────────────────────────────────

def join_lines(lines: List[Line], tolerance: float = 1e-6) -> Optional[Polyline]:
    """Uç uca değen doğruları polyline'a dönüştür"""
    if len(lines) < 2:
        return None

    # Basit: her doğrunun bir ucunu bul ve sırala
    pts = [(lines[0].x1, lines[0].y1), (lines[0].x2, lines[0].y2)]
    used = {0}

    while len(used) < len(lines):
        found = False
        for i, l in enumerate(lines):
            if i in used:
                continue
            ends = [(l.x1, l.y1), (l.x2, l.y2)]
            for end in (0, 1):
                if geo.distance(pts[-1], ends[end]) < tolerance:
                    pts.append(ends[1 - end])
                    used.add(i)
                    found = True
                    break
            if found:
                break
        if not found:
            break

    if len(pts) < 3:
        return None

    closed = geo.distance(pts[0], pts[-1]) < tolerance
    if closed:
        pts = pts[:-1]

    poly = Polyline(points=pts, closed=closed)
    poly.layer = lines[0].layer
    poly.color = lines[0].color
    poly.linetype = lines[0].linetype
    poly.lineweight = lines[0].lineweight
    return poly
