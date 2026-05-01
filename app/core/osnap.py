"""
Object Snap (OSNAP)
İmleç çizim nesnelerinin önemli noktalarına yapışır:
endpoint, midpoint, center, intersection, perpendicular, tangent, nearest, quadrant.
"""

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple
from app.models import Entity, Line, Circle, Arc, Polyline, Rect, Ellipse
from app.core import geometry as geo


# Çekme önceliği (yüksek = öncelikli)
SNAP_PRIORITY = {
    "endpoint": 100,
    "intersection": 95,
    "midpoint": 90,
    "center": 85,
    "quadrant": 80,
    "node": 75,
    "perpendicular": 70,
    "tangent": 65,
    "nearest": 50,
}


@dataclass
class SnapHit:
    type: str            # snap tipi
    x: float
    y: float
    entity: Optional[Entity] = None
    distance: float = 0.0     # imleçten uzaklık (ekran piksel)


def find_osnap(cursor: Tuple[float, float],
               entities: List[Entity],
               active_modes: List[str],
               tolerance: float,
               reference_point: Optional[Tuple[float, float]] = None
               ) -> Optional[SnapHit]:
    """
    İmleç civarındaki en uygun snap noktasını bul.
    cursor: dünya koordinatında imleç
    tolerance: dünya birimi cinsinden çekim mesafesi
    reference_point: dik/teğet için referans (tıklanan ilk nokta)
    """
    candidates: List[SnapHit] = []
    modes = set(active_modes)

    for entity in entities:
        if entity.selected:
            continue

        # Standart snap noktaları (her entity'nin kendi tanımladığı)
        for stype, sx, sy in entity.snap_points():
            if stype not in modes:
                continue
            d = geo.distance(cursor, (sx, sy))
            if d <= tolerance:
                candidates.append(SnapHit(stype, sx, sy, entity, d))

        # Nearest (en yakın nokta)
        if "nearest" in modes:
            np = _nearest_point_on_entity(cursor, entity)
            if np is not None:
                d = geo.distance(cursor, np)
                if d <= tolerance:
                    candidates.append(SnapHit("nearest", np[0], np[1], entity, d))

        # Perpendicular (referans noktasından dik)
        if "perpendicular" in modes and reference_point is not None:
            pp = _perpendicular_point(reference_point, entity)
            if pp is not None:
                d = geo.distance(cursor, pp)
                if d <= tolerance * 2:
                    candidates.append(SnapHit("perpendicular", pp[0], pp[1], entity, d))

        # Tangent (referans noktasından teğet)
        if "tangent" in modes and reference_point is not None and isinstance(entity, (Circle, Arc)):
            tp = _tangent_point(reference_point, entity, cursor)
            if tp is not None:
                d = geo.distance(cursor, tp)
                if d <= tolerance * 2:
                    candidates.append(SnapHit("tangent", tp[0], tp[1], entity, d))

    # Intersection (kesişimler)
    if "intersection" in modes:
        for i in range(len(entities)):
            for j in range(i + 1, len(entities)):
                if entities[i].selected or entities[j].selected:
                    continue
                ip = _entity_intersection(entities[i], entities[j])
                if ip:
                    for p in ip:
                        d = geo.distance(cursor, p)
                        if d <= tolerance:
                            candidates.append(SnapHit("intersection", p[0], p[1],
                                                      entities[i], d))

    if not candidates:
        return None

    # Mesafe + öncelik kombinasyonuna göre en iyi
    candidates.sort(key=lambda c: (c.distance - SNAP_PRIORITY.get(c.type, 0) * 0.001))
    return candidates[0]


# ── Yardımcılar ──────────────────────────────────────────────────────────────

def _nearest_point_on_entity(p: Tuple[float, float], e: Entity) -> Optional[Tuple[float, float]]:
    if isinstance(e, Line):
        return geo.closest_point_on_line(p, (e.x1, e.y1), (e.x2, e.y2))

    elif isinstance(e, Circle):
        return geo.closest_point_on_circle(p, (e.cx, e.cy), e.r)

    elif isinstance(e, Arc):
        cp = geo.closest_point_on_circle(p, (e.cx, e.cy), e.r)
        ang = math.degrees(math.atan2(cp[1] - e.cy, cp[0] - e.cx))
        if geo.angle_in_arc(ang, e.start_angle, e.end_angle):
            return cp
        return None

    elif isinstance(e, Polyline):
        best = None
        best_d = float("inf")
        for i in range(len(e.points) - 1):
            cp = geo.closest_point_on_line(p, e.points[i], e.points[i + 1])
            d = geo.distance(p, cp)
            if d < best_d:
                best_d = d
                best = cp
        if e.closed and len(e.points) >= 3:
            cp = geo.closest_point_on_line(p, e.points[-1], e.points[0])
            d = geo.distance(p, cp)
            if d < best_d:
                best = cp
        return best

    return None


def _perpendicular_point(ref: Tuple[float, float], e: Entity) -> Optional[Tuple[float, float]]:
    """Referans noktasından entity'ye dik foot"""
    if isinstance(e, Line):
        # Sonsuz uzantılı doğru üzerinde foot
        dx = e.x2 - e.x1
        dy = e.y2 - e.y1
        L2 = dx * dx + dy * dy
        if L2 < 1e-9:
            return None
        t = ((ref[0] - e.x1) * dx + (ref[1] - e.y1) * dy) / L2
        return (e.x1 + t * dx, e.y1 + t * dy)

    elif isinstance(e, Circle):
        # Daire üzerinde dik = ref'ten merkeze doğru çizgide kesişim
        return geo.closest_point_on_circle(ref, (e.cx, e.cy), e.r)

    return None


def _tangent_point(ref: Tuple[float, float], e: Entity,
                    cursor: Tuple[float, float]) -> Optional[Tuple[float, float]]:
    """Daire/yaya teğet noktası"""
    if isinstance(e, (Circle, Arc)):
        cx, cy, r = e.cx, e.cy, e.r
        d = geo.distance(ref, (cx, cy))
        if d < r:
            return None
        # İki teğet noktası vardır. cursor'a yakın olanı seç.
        a = math.acos(r / d)
        base_angle = math.atan2(cy - ref[1], cx - ref[0])
        t1 = (cx + r * math.cos(base_angle + math.pi/2 - a + math.pi),
              cy + r * math.sin(base_angle + math.pi/2 - a + math.pi))
        t2 = (cx + r * math.cos(base_angle - math.pi/2 + a + math.pi),
              cy + r * math.sin(base_angle - math.pi/2 + a + math.pi))
        return t1 if geo.distance(t1, cursor) < geo.distance(t2, cursor) else t2

    return None


def _entity_intersection(e1: Entity, e2: Entity) -> List[Tuple[float, float]]:
    """İki entity arası kesişim noktaları"""
    if isinstance(e1, Line) and isinstance(e2, Line):
        ip = geo.segment_segment_intersect(
            (e1.x1, e1.y1), (e1.x2, e1.y2),
            (e2.x1, e2.y1), (e2.x2, e2.y2)
        )
        return [ip] if ip else []

    elif isinstance(e1, Line) and isinstance(e2, Circle):
        pts = geo.line_circle_intersect(
            (e1.x1, e1.y1), (e1.x2, e1.y2),
            (e2.cx, e2.cy), e2.r
        )
        # Segment içinde olanları filtrele
        result = []
        for p in pts:
            dx = e1.x2 - e1.x1
            dy = e1.y2 - e1.y1
            if abs(dx) > abs(dy):
                if dx and 0 <= (p[0] - e1.x1) / dx <= 1:
                    result.append(p)
            else:
                if dy and 0 <= (p[1] - e1.y1) / dy <= 1:
                    result.append(p)
        return result

    elif isinstance(e1, Circle) and isinstance(e2, Line):
        return _entity_intersection(e2, e1)

    elif isinstance(e1, Circle) and isinstance(e2, Circle):
        return geo.circle_circle_intersect(
            (e1.cx, e1.cy), e1.r, (e2.cx, e2.cy), e2.r
        )

    return []
