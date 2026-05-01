"""
Geometrik nesneler (entities) — AutoCAD seviyesinde.

Tipler: Line, Circle, Arc, Ellipse, Rectangle, Polyline, Spline,
        Text, MText, Point, Hatch, Dimension, Block reference,
        Construction Line (XLine), Ray.
"""

import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple, Dict, Any, Optional

from app.core import geometry as geo  # noqa: doğrudan modül, circular değil


class EntityType(str, Enum):
    LINE = "line"
    CIRCLE = "circle"
    ARC = "arc"
    ELLIPSE = "ellipse"
    RECT = "rect"
    POLYLINE = "polyline"
    SPLINE = "spline"
    TEXT = "text"
    MTEXT = "mtext"
    POINT = "point"
    HATCH = "hatch"
    DIM_LINEAR = "dim_linear"
    DIM_ALIGNED = "dim_aligned"
    DIM_ANGULAR = "dim_angular"
    DIM_RADIAL = "dim_radial"
    DIM_DIAMETER = "dim_diameter"
    XLINE = "xline"
    RAY = "ray"
    BLOCK_REF = "block_ref"


# ── Çizim aracı türleri (canvas için) ────────────────────────────────────────

class DrawTool(str, Enum):
    SELECT = "select"
    PAN = "pan"
    LINE = "line"
    CIRCLE_CR = "circle_cr"          # center, radius
    CIRCLE_2P = "circle_2p"          # iki nokta
    CIRCLE_3P = "circle_3p"          # üç nokta
    ARC_3P = "arc_3p"                # 3 nokta
    ARC_CSE = "arc_cse"              # merkez, başlangıç, bitiş
    ELLIPSE = "ellipse"
    RECT = "rect"
    POLYGON = "polygon"              # çokgen (n kenarlı)
    POLYLINE = "polyline"
    SPLINE = "spline"
    TEXT = "text"
    MTEXT = "mtext"
    POINT = "point"
    HATCH = "hatch"
    DIM_LINEAR = "dim_linear"
    DIM_ALIGNED = "dim_aligned"
    DIM_ANGULAR = "dim_angular"
    DIM_RADIAL = "dim_radial"
    DIM_DIAMETER = "dim_diameter"
    XLINE = "xline"
    RAY = "ray"

    # Modify komutları (tool olarak)
    MOVE = "move"
    COPY = "copy"
    ROTATE = "rotate"
    SCALE = "scale"
    MIRROR = "mirror"
    OFFSET = "offset"
    TRIM = "trim"
    EXTEND = "extend"
    FILLET = "fillet"
    CHAMFER = "chamfer"
    ARRAY = "array"


# ── Temel ────────────────────────────────────────────────────────────────────

@dataclass
class Entity:
    """Tüm nesnelerin temel sınıfı"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    layer: str = "0"
    color: str = "ByLayer"            # "ByLayer", "ByBlock", veya hex
    linetype: str = "ByLayer"
    lineweight: float = -1.0          # -1 = ByLayer, -2 = ByBlock
    selected: bool = False

    @property
    def kind(self) -> EntityType:
        raise NotImplementedError

    def bbox(self) -> Tuple[float, float, float, float]:
        raise NotImplementedError

    def translate(self, dx: float, dy: float):
        raise NotImplementedError

    def rotate(self, center: Tuple[float, float], angle_deg: float):
        raise NotImplementedError

    def scale_by(self, center: Tuple[float, float], factor: float):
        raise NotImplementedError

    def mirror(self, p1: Tuple[float, float], p2: Tuple[float, float]):
        raise NotImplementedError

    def hit_test(self, x: float, y: float, tol: float) -> bool:
        raise NotImplementedError

    def snap_points(self) -> List[Tuple[str, float, float]]:
        """OSNAP için anchor noktaları döndür: [(type, x, y), ...]
        type: 'endpoint', 'midpoint', 'center', 'quadrant', 'node'"""
        return []

    def clone(self) -> "Entity":
        """Derin kopya"""
        from copy import deepcopy
        new = deepcopy(self)
        new.id = str(uuid.uuid4())[:8]
        new.selected = False
        return new

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind.value,
            "id": self.id,
            "layer": self.layer,
            "color": self.color,
            "linetype": self.linetype,
            "lineweight": self.lineweight,
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Entity":
        kind = d["kind"]
        cls_map = {
            EntityType.LINE.value: Line,
            EntityType.CIRCLE.value: Circle,
            EntityType.ARC.value: Arc,
            EntityType.ELLIPSE.value: Ellipse,
            EntityType.RECT.value: Rect,
            EntityType.POLYLINE.value: Polyline,
            EntityType.SPLINE.value: Spline,
            EntityType.TEXT.value: Text,
            EntityType.MTEXT.value: MText,
            EntityType.POINT.value: Point,
            EntityType.HATCH.value: Hatch,
            EntityType.DIM_LINEAR.value: DimLinear,
            EntityType.DIM_ALIGNED.value: DimAligned,
            EntityType.DIM_ANGULAR.value: DimAngular,
            EntityType.DIM_RADIAL.value: DimRadial,
            EntityType.DIM_DIAMETER.value: DimDiameter,
            EntityType.XLINE.value: XLine,
            EntityType.RAY.value: Ray,
            EntityType.BLOCK_REF.value: BlockRef,
        }
        cls = cls_map.get(kind)
        if not cls:
            raise ValueError(f"Bilinmeyen entity tipi: {kind}")
        return cls.from_dict(d)


# ── LINE ─────────────────────────────────────────────────────────────────────

@dataclass
class Line(Entity):
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 0.0
    y2: float = 0.0

    @property
    def kind(self):
        return EntityType.LINE

    def bbox(self):
        return (min(self.x1, self.x2), min(self.y1, self.y2),
                max(self.x1, self.x2), max(self.y1, self.y2))

    def translate(self, dx, dy):
        self.x1 += dx; self.y1 += dy
        self.x2 += dx; self.y2 += dy

    def rotate(self, center, angle):
        self.x1, self.y1 = geo.rotate_point((self.x1, self.y1), center, angle)
        self.x2, self.y2 = geo.rotate_point((self.x2, self.y2), center, angle)

    def scale_by(self, center, f):
        self.x1, self.y1 = geo.scale_point((self.x1, self.y1), center, f)
        self.x2, self.y2 = geo.scale_point((self.x2, self.y2), center, f)

    def mirror(self, p1, p2):
        self.x1, self.y1 = geo.mirror_point((self.x1, self.y1), p1, p2)
        self.x2, self.y2 = geo.mirror_point((self.x2, self.y2), p1, p2)

    def length(self):
        return geo.distance((self.x1, self.y1), (self.x2, self.y2))

    def angle(self):
        return geo.angle_between((self.x1, self.y1), (self.x2, self.y2))

    def hit_test(self, x, y, tol):
        return geo.point_to_line_distance((x, y), (self.x1, self.y1), (self.x2, self.y2)) <= tol

    def snap_points(self):
        mp = geo.midpoint((self.x1, self.y1), (self.x2, self.y2))
        return [
            ("endpoint", self.x1, self.y1),
            ("endpoint", self.x2, self.y2),
            ("midpoint", mp[0], mp[1]),
        ]

    def to_dict(self):
        d = super().to_dict()
        d.update({"x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            x1=d["x1"], y1=d["y1"], x2=d["x2"], y2=d["y2"],
        )


# ── CIRCLE ───────────────────────────────────────────────────────────────────

@dataclass
class Circle(Entity):
    cx: float = 0.0
    cy: float = 0.0
    r: float = 1.0

    @property
    def kind(self):
        return EntityType.CIRCLE

    def bbox(self):
        return (self.cx - self.r, self.cy - self.r,
                self.cx + self.r, self.cy + self.r)

    def translate(self, dx, dy):
        self.cx += dx; self.cy += dy

    def rotate(self, center, angle):
        self.cx, self.cy = geo.rotate_point((self.cx, self.cy), center, angle)

    def scale_by(self, center, f):
        self.cx, self.cy = geo.scale_point((self.cx, self.cy), center, f)
        self.r *= abs(f)

    def mirror(self, p1, p2):
        self.cx, self.cy = geo.mirror_point((self.cx, self.cy), p1, p2)

    @property
    def area(self):
        return math.pi * self.r * self.r

    @property
    def circumference(self):
        return 2 * math.pi * self.r

    def hit_test(self, x, y, tol):
        return abs(geo.distance((x, y), (self.cx, self.cy)) - self.r) <= tol

    def snap_points(self):
        return [
            ("center", self.cx, self.cy),
            ("quadrant", self.cx + self.r, self.cy),
            ("quadrant", self.cx, self.cy + self.r),
            ("quadrant", self.cx - self.r, self.cy),
            ("quadrant", self.cx, self.cy - self.r),
        ]

    def to_dict(self):
        d = super().to_dict()
        d.update({"cx": self.cx, "cy": self.cy, "r": self.r})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            cx=d["cx"], cy=d["cy"], r=d["r"],
        )


# ── ARC ──────────────────────────────────────────────────────────────────────

@dataclass
class Arc(Entity):
    cx: float = 0.0
    cy: float = 0.0
    r: float = 1.0
    start_angle: float = 0.0
    end_angle: float = 90.0

    @property
    def kind(self):
        return EntityType.ARC

    def bbox(self):
        return (self.cx - self.r, self.cy - self.r,
                self.cx + self.r, self.cy + self.r)

    def translate(self, dx, dy):
        self.cx += dx; self.cy += dy

    def rotate(self, center, angle):
        self.cx, self.cy = geo.rotate_point((self.cx, self.cy), center, angle)
        self.start_angle = (self.start_angle + angle) % 360
        self.end_angle = (self.end_angle + angle) % 360

    def scale_by(self, center, f):
        self.cx, self.cy = geo.scale_point((self.cx, self.cy), center, f)
        self.r *= abs(f)

    def mirror(self, p1, p2):
        self.cx, self.cy = geo.mirror_point((self.cx, self.cy), p1, p2)
        # Mirror swaps start and end
        s, e = self.start_angle, self.end_angle
        ang = geo.angle_between(p1, p2) * 2
        self.start_angle = (ang - e) % 360
        self.end_angle = (ang - s) % 360

    def hit_test(self, x, y, tol):
        d = geo.distance((x, y), (self.cx, self.cy))
        if abs(d - self.r) > tol:
            return False
        ang = geo.rad2deg(math.atan2(y - self.cy, x - self.cx))
        return geo.angle_in_arc(ang, self.start_angle, self.end_angle)

    def snap_points(self):
        sp, ep = geo.arc_endpoints(self.cx, self.cy, self.r, self.start_angle, self.end_angle)
        mp = geo.arc_midpoint(self.cx, self.cy, self.r, self.start_angle, self.end_angle)
        return [
            ("center", self.cx, self.cy),
            ("endpoint", sp[0], sp[1]),
            ("endpoint", ep[0], ep[1]),
            ("midpoint", mp[0], mp[1]),
        ]

    def to_dict(self):
        d = super().to_dict()
        d.update({"cx": self.cx, "cy": self.cy, "r": self.r,
                  "start_angle": self.start_angle, "end_angle": self.end_angle})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            cx=d["cx"], cy=d["cy"], r=d["r"],
            start_angle=d["start_angle"], end_angle=d["end_angle"],
        )


# ── ELLIPSE ──────────────────────────────────────────────────────────────────

@dataclass
class Ellipse(Entity):
    cx: float = 0.0
    cy: float = 0.0
    rx: float = 1.0
    ry: float = 0.5
    rotation: float = 0.0    # ana eksen açısı (derece)

    @property
    def kind(self):
        return EntityType.ELLIPSE

    def bbox(self):
        # Yaklaşık (rotated)
        a, b = self.rx, self.ry
        rot = geo.deg2rad(self.rotation)
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        ux, uy = a * cos_r, a * sin_r
        vx, vy = -b * sin_r, b * cos_r
        hx = math.sqrt(ux * ux + vx * vx)
        hy = math.sqrt(uy * uy + vy * vy)
        return (self.cx - hx, self.cy - hy, self.cx + hx, self.cy + hy)

    def translate(self, dx, dy):
        self.cx += dx; self.cy += dy

    def rotate(self, center, angle):
        self.cx, self.cy = geo.rotate_point((self.cx, self.cy), center, angle)
        self.rotation = (self.rotation + angle) % 360

    def scale_by(self, center, f):
        self.cx, self.cy = geo.scale_point((self.cx, self.cy), center, f)
        self.rx *= abs(f)
        self.ry *= abs(f)

    def mirror(self, p1, p2):
        self.cx, self.cy = geo.mirror_point((self.cx, self.cy), p1, p2)
        # Rotation flipped
        line_angle = geo.angle_between(p1, p2)
        self.rotation = (2 * line_angle - self.rotation) % 360

    def hit_test(self, x, y, tol):
        # Local coordinates
        rad = -geo.deg2rad(self.rotation)
        dx, dy = x - self.cx, y - self.cy
        lx = dx * math.cos(rad) - dy * math.sin(rad)
        ly = dx * math.sin(rad) + dy * math.cos(rad)
        if self.rx <= 0 or self.ry <= 0:
            return False
        # Yaklaşık çevre kontrol
        e = (lx / self.rx) ** 2 + (ly / self.ry) ** 2
        return abs(e - 1.0) < tol / max(self.rx, self.ry) * 2

    def snap_points(self):
        c = (self.cx, self.cy)
        rad = geo.deg2rad(self.rotation)
        cos_r, sin_r = math.cos(rad), math.sin(rad)
        return [
            ("center", c[0], c[1]),
            ("quadrant", c[0] + self.rx * cos_r, c[1] + self.rx * sin_r),
            ("quadrant", c[0] - self.rx * cos_r, c[1] - self.rx * sin_r),
            ("quadrant", c[0] - self.ry * sin_r, c[1] + self.ry * cos_r),
            ("quadrant", c[0] + self.ry * sin_r, c[1] - self.ry * cos_r),
        ]

    def to_dict(self):
        d = super().to_dict()
        d.update({"cx": self.cx, "cy": self.cy, "rx": self.rx, "ry": self.ry,
                  "rotation": self.rotation})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            cx=d["cx"], cy=d["cy"], rx=d["rx"], ry=d["ry"],
            rotation=d.get("rotation", 0.0),
        )


# ── RECT ─────────────────────────────────────────────────────────────────────

@dataclass
class Rect(Entity):
    x: float = 0.0
    y: float = 0.0
    w: float = 1.0
    h: float = 1.0
    rotation: float = 0.0

    @property
    def kind(self):
        return EntityType.RECT

    def _corners(self):
        cx = self.x + self.w / 2
        cy = self.y + self.h / 2
        pts = [
            (self.x, self.y),
            (self.x + self.w, self.y),
            (self.x + self.w, self.y + self.h),
            (self.x, self.y + self.h),
        ]
        if self.rotation:
            pts = [geo.rotate_point(p, (cx, cy), self.rotation) for p in pts]
        return pts

    def bbox(self):
        if not self.rotation:
            return (self.x, self.y, self.x + self.w, self.y + self.h)
        pts = self._corners()
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs), min(ys), max(xs), max(ys))

    def translate(self, dx, dy):
        self.x += dx; self.y += dy

    def rotate(self, center, angle):
        cx = self.x + self.w / 2
        cy = self.y + self.h / 2
        new_c = geo.rotate_point((cx, cy), center, angle)
        self.x = new_c[0] - self.w / 2
        self.y = new_c[1] - self.h / 2
        self.rotation = (self.rotation + angle) % 360

    def scale_by(self, center, f):
        cx = self.x + self.w / 2
        cy = self.y + self.h / 2
        new_c = geo.scale_point((cx, cy), center, f)
        self.w *= abs(f)
        self.h *= abs(f)
        self.x = new_c[0] - self.w / 2
        self.y = new_c[1] - self.h / 2

    def mirror(self, p1, p2):
        cx = self.x + self.w / 2
        cy = self.y + self.h / 2
        new_c = geo.mirror_point((cx, cy), p1, p2)
        self.x = new_c[0] - self.w / 2
        self.y = new_c[1] - self.h / 2
        line_angle = geo.angle_between(p1, p2)
        self.rotation = (2 * line_angle - self.rotation) % 360

    @property
    def area(self):
        return self.w * self.h

    @property
    def perimeter(self):
        return 2 * (self.w + self.h)

    def hit_test(self, x, y, tol):
        # Köşe noktaları arası 4 line testi
        pts = self._corners()
        for i in range(4):
            p1 = pts[i]
            p2 = pts[(i + 1) % 4]
            if geo.point_to_line_distance((x, y), p1, p2) <= tol:
                return True
        return False

    def snap_points(self):
        pts = self._corners()
        result = [("endpoint", p[0], p[1]) for p in pts]
        for i in range(4):
            mp = geo.midpoint(pts[i], pts[(i + 1) % 4])
            result.append(("midpoint", mp[0], mp[1]))
        cx = (pts[0][0] + pts[2][0]) / 2
        cy = (pts[0][1] + pts[2][1]) / 2
        result.append(("center", cx, cy))
        return result

    def to_dict(self):
        d = super().to_dict()
        d.update({"x": self.x, "y": self.y, "w": self.w, "h": self.h,
                  "rotation": self.rotation})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            x=d["x"], y=d["y"], w=d["w"], h=d["h"],
            rotation=d.get("rotation", 0.0),
        )


# ── POLYLINE ─────────────────────────────────────────────────────────────────

@dataclass
class Polyline(Entity):
    points: List[Tuple[float, float]] = field(default_factory=list)
    closed: bool = False
    bulges: List[float] = field(default_factory=list)  # arc bulge per segment

    @property
    def kind(self):
        return EntityType.POLYLINE

    def bbox(self):
        if not self.points:
            return (0, 0, 0, 0)
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))

    def translate(self, dx, dy):
        self.points = [(x + dx, y + dy) for x, y in self.points]

    def rotate(self, center, angle):
        self.points = [geo.rotate_point(p, center, angle) for p in self.points]

    def scale_by(self, center, f):
        self.points = [geo.scale_point(p, center, f) for p in self.points]

    def mirror(self, p1, p2):
        self.points = [geo.mirror_point(p, p1, p2) for p in self.points]

    @property
    def length(self):
        return geo.polygon_perimeter(self.points, self.closed)

    @property
    def area(self):
        if self.closed and len(self.points) >= 3:
            return geo.polygon_area(self.points)
        return 0.0

    def hit_test(self, x, y, tol):
        for i in range(len(self.points) - 1):
            if geo.point_to_line_distance((x, y), self.points[i], self.points[i + 1]) <= tol:
                return True
        if self.closed and len(self.points) >= 3:
            if geo.point_to_line_distance((x, y), self.points[-1], self.points[0]) <= tol:
                return True
        return False

    def snap_points(self):
        result = [("endpoint", p[0], p[1]) for p in self.points]
        for i in range(len(self.points) - 1):
            mp = geo.midpoint(self.points[i], self.points[i + 1])
            result.append(("midpoint", mp[0], mp[1]))
        if self.closed and len(self.points) >= 3:
            mp = geo.midpoint(self.points[-1], self.points[0])
            result.append(("midpoint", mp[0], mp[1]))
        return result

    def to_dict(self):
        d = super().to_dict()
        d.update({
            "points": [list(p) for p in self.points],
            "closed": self.closed,
            "bulges": list(self.bulges),
        })
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            points=[tuple(p) for p in d["points"]],
            closed=d.get("closed", False),
            bulges=list(d.get("bulges", [])),
        )


# ── SPLINE (basit B-spline) ──────────────────────────────────────────────────

@dataclass
class Spline(Entity):
    """Basit Catmull-Rom spline kontrol noktalarına geçişli"""
    control_points: List[Tuple[float, float]] = field(default_factory=list)
    closed: bool = False

    @property
    def kind(self):
        return EntityType.SPLINE

    def bbox(self):
        if not self.control_points:
            return (0, 0, 0, 0)
        xs = [p[0] for p in self.control_points]
        ys = [p[1] for p in self.control_points]
        return (min(xs), min(ys), max(xs), max(ys))

    def translate(self, dx, dy):
        self.control_points = [(x + dx, y + dy) for x, y in self.control_points]

    def rotate(self, center, angle):
        self.control_points = [geo.rotate_point(p, center, angle) for p in self.control_points]

    def scale_by(self, center, f):
        self.control_points = [geo.scale_point(p, center, f) for p in self.control_points]

    def mirror(self, p1, p2):
        self.control_points = [geo.mirror_point(p, p1, p2) for p in self.control_points]

    def sample(self, segments_per_seg: int = 16) -> List[Tuple[float, float]]:
        """Spline'ı düz çizgi parçalarına örnekle"""
        pts = self.control_points
        n = len(pts)
        if n < 2:
            return list(pts)
        if n == 2:
            return list(pts)

        result = []
        if self.closed:
            extended = [pts[-1]] + list(pts) + [pts[0], pts[1]]
        else:
            extended = [pts[0]] + list(pts) + [pts[-1]]

        for i in range(1, len(extended) - 2):
            p0, p1, p2, p3 = extended[i - 1], extended[i], extended[i + 1], extended[i + 2]
            for t in range(segments_per_seg):
                tt = t / segments_per_seg
                # Catmull-Rom
                t2 = tt * tt
                t3 = t2 * tt
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * tt +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * tt +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                result.append((x, y))
        if not self.closed:
            result.append(pts[-1])
        else:
            result.append(result[0])
        return result

    def hit_test(self, x, y, tol):
        sampled = self.sample(8)
        for i in range(len(sampled) - 1):
            if geo.point_to_line_distance((x, y), sampled[i], sampled[i + 1]) <= tol:
                return True
        return False

    def snap_points(self):
        return [("endpoint", p[0], p[1]) for p in self.control_points]

    def to_dict(self):
        d = super().to_dict()
        d.update({"control_points": [list(p) for p in self.control_points],
                  "closed": self.closed})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            control_points=[tuple(p) for p in d["control_points"]],
            closed=d.get("closed", False),
        )


# ── TEXT ─────────────────────────────────────────────────────────────────────

@dataclass
class Text(Entity):
    x: float = 0.0
    y: float = 0.0
    content: str = ""
    height: float = 5.0
    rotation: float = 0.0
    font: str = "Arial"
    style: str = "regular"          # regular, bold, italic, bold_italic
    align: str = "left"              # left, center, right

    @property
    def kind(self):
        return EntityType.TEXT

    def bbox(self):
        w = max(1, len(self.content) * self.height * 0.6)
        h = self.height
        return (self.x, self.y, self.x + w, self.y + h)

    def translate(self, dx, dy):
        self.x += dx; self.y += dy

    def rotate(self, center, angle):
        self.x, self.y = geo.rotate_point((self.x, self.y), center, angle)
        self.rotation = (self.rotation + angle) % 360

    def scale_by(self, center, f):
        self.x, self.y = geo.scale_point((self.x, self.y), center, f)
        self.height *= abs(f)

    def mirror(self, p1, p2):
        self.x, self.y = geo.mirror_point((self.x, self.y), p1, p2)
        line_angle = geo.angle_between(p1, p2)
        self.rotation = (2 * line_angle - self.rotation) % 360

    def hit_test(self, x, y, tol):
        bb = self.bbox()
        return geo.point_in_bbox((x, y), bb, tol)

    def snap_points(self):
        return [("node", self.x, self.y)]

    def to_dict(self):
        d = super().to_dict()
        d.update({"x": self.x, "y": self.y, "content": self.content,
                  "height": self.height, "rotation": self.rotation,
                  "font": self.font, "style": self.style, "align": self.align})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            x=d["x"], y=d["y"], content=d["content"],
            height=d.get("height", 5.0),
            rotation=d.get("rotation", 0.0),
            font=d.get("font", "Arial"),
            style=d.get("style", "regular"),
            align=d.get("align", "left"),
        )


# ── MTEXT (multiline) ────────────────────────────────────────────────────────

@dataclass
class MText(Text):
    width: float = 100.0
    line_spacing: float = 1.2

    @property
    def kind(self):
        return EntityType.MTEXT

    def bbox(self):
        lines = self.content.split("\n")
        h = len(lines) * self.height * self.line_spacing
        return (self.x, self.y, self.x + self.width, self.y + h)

    def to_dict(self):
        d = super().to_dict()
        d.update({"width": self.width, "line_spacing": self.line_spacing})
        return d

    @classmethod
    def from_dict(cls, d):
        obj = super().from_dict(d)
        obj.width = d.get("width", 100.0)
        obj.line_spacing = d.get("line_spacing", 1.2)
        return obj


# ── POINT ────────────────────────────────────────────────────────────────────

@dataclass
class Point(Entity):
    x: float = 0.0
    y: float = 0.0

    @property
    def kind(self):
        return EntityType.POINT

    def bbox(self):
        return (self.x, self.y, self.x, self.y)

    def translate(self, dx, dy):
        self.x += dx; self.y += dy

    def rotate(self, center, angle):
        self.x, self.y = geo.rotate_point((self.x, self.y), center, angle)

    def scale_by(self, center, f):
        self.x, self.y = geo.scale_point((self.x, self.y), center, f)

    def mirror(self, p1, p2):
        self.x, self.y = geo.mirror_point((self.x, self.y), p1, p2)

    def hit_test(self, x, y, tol):
        return geo.distance((x, y), (self.x, self.y)) <= tol

    def snap_points(self):
        return [("node", self.x, self.y)]

    def to_dict(self):
        d = super().to_dict()
        d.update({"x": self.x, "y": self.y})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            x=d["x"], y=d["y"],
        )


# ── HATCH ────────────────────────────────────────────────────────────────────

@dataclass
class Hatch(Entity):
    """Çokgen tarama (basit)"""
    boundary: List[Tuple[float, float]] = field(default_factory=list)
    pattern: str = "SOLID"           # SOLID, ANSI31, ANSI32, ...
    angle: float = 0.0
    scale: float = 1.0

    @property
    def kind(self):
        return EntityType.HATCH

    def bbox(self):
        if not self.boundary:
            return (0, 0, 0, 0)
        xs = [p[0] for p in self.boundary]
        ys = [p[1] for p in self.boundary]
        return (min(xs), min(ys), max(xs), max(ys))

    def translate(self, dx, dy):
        self.boundary = [(x + dx, y + dy) for x, y in self.boundary]

    def rotate(self, center, angle):
        self.boundary = [geo.rotate_point(p, center, angle) for p in self.boundary]
        self.angle = (self.angle + angle) % 360

    def scale_by(self, center, f):
        self.boundary = [geo.scale_point(p, center, f) for p in self.boundary]

    def mirror(self, p1, p2):
        self.boundary = [geo.mirror_point(p, p1, p2) for p in self.boundary]

    @property
    def area(self):
        return geo.polygon_area(self.boundary)

    def hit_test(self, x, y, tol):
        return geo.point_in_polygon((x, y), self.boundary)

    def snap_points(self):
        return [("endpoint", p[0], p[1]) for p in self.boundary]

    def to_dict(self):
        d = super().to_dict()
        d.update({"boundary": [list(p) for p in self.boundary],
                  "pattern": self.pattern, "angle": self.angle, "scale": self.scale})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            boundary=[tuple(p) for p in d["boundary"]],
            pattern=d.get("pattern", "SOLID"),
            angle=d.get("angle", 0.0),
            scale=d.get("scale", 1.0),
        )


# ── DIMENSION'lar ────────────────────────────────────────────────────────────

@dataclass
class _DimBase(Entity):
    """Boyutlandırma temel sınıfı"""
    text_height: float = 3.5
    arrow_size: float = 2.5
    extension_offset: float = 1.0
    extension_extend: float = 1.5
    text_override: str = ""           # boş = otomatik

    def _measure_text(self, value: float) -> str:
        if self.text_override:
            return self.text_override
        return f"{value:.2f}"


@dataclass
class DimLinear(_DimBase):
    """Yatay/dikey boyutlandırma"""
    p1: Tuple[float, float] = (0, 0)
    p2: Tuple[float, float] = (0, 0)
    offset: float = 10.0           # boyutlandırma çizgisi offset'i
    direction: str = "horizontal"  # horizontal, vertical

    @property
    def kind(self):
        return EntityType.DIM_LINEAR

    def bbox(self):
        pts = [self.p1, self.p2]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if self.direction == "horizontal":
            ys.append(min(ys) - abs(self.offset) - 5)
            ys.append(max(ys) + abs(self.offset) + 5)
        else:
            xs.append(min(xs) - abs(self.offset) - 5)
            xs.append(max(xs) + abs(self.offset) + 5)
        return (min(xs), min(ys), max(xs), max(ys))

    def translate(self, dx, dy):
        self.p1 = (self.p1[0] + dx, self.p1[1] + dy)
        self.p2 = (self.p2[0] + dx, self.p2[1] + dy)

    def rotate(self, center, angle):
        self.p1 = geo.rotate_point(self.p1, center, angle)
        self.p2 = geo.rotate_point(self.p2, center, angle)

    def scale_by(self, center, f):
        self.p1 = geo.scale_point(self.p1, center, f)
        self.p2 = geo.scale_point(self.p2, center, f)
        self.offset *= abs(f)

    def mirror(self, p1, p2):
        self.p1 = geo.mirror_point(self.p1, p1, p2)
        self.p2 = geo.mirror_point(self.p2, p1, p2)

    def measured_value(self) -> float:
        if self.direction == "horizontal":
            return abs(self.p2[0] - self.p1[0])
        return abs(self.p2[1] - self.p1[1])

    def hit_test(self, x, y, tol):
        return geo.point_in_bbox((x, y), self.bbox(), tol)

    def snap_points(self):
        return [("endpoint", self.p1[0], self.p1[1]),
                ("endpoint", self.p2[0], self.p2[1])]

    def to_dict(self):
        d = super().to_dict()
        d.update({"p1": list(self.p1), "p2": list(self.p2),
                  "offset": self.offset, "direction": self.direction,
                  "text_height": self.text_height, "arrow_size": self.arrow_size,
                  "text_override": self.text_override})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            linetype=d.get("linetype", "ByLayer"),
            lineweight=d.get("lineweight", -1.0),
            p1=tuple(d["p1"]), p2=tuple(d["p2"]),
            offset=d.get("offset", 10.0),
            direction=d.get("direction", "horizontal"),
            text_height=d.get("text_height", 3.5),
            arrow_size=d.get("arrow_size", 2.5),
            text_override=d.get("text_override", ""),
        )


@dataclass
class DimAligned(_DimBase):
    """İki nokta arası mesafe (eğik)"""
    p1: Tuple[float, float] = (0, 0)
    p2: Tuple[float, float] = (0, 0)
    offset: float = 10.0

    @property
    def kind(self):
        return EntityType.DIM_ALIGNED

    def bbox(self):
        # Yaklaşık
        xs = [self.p1[0], self.p2[0]]
        ys = [self.p1[1], self.p2[1]]
        m = abs(self.offset) + 5
        return (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)

    def translate(self, dx, dy):
        self.p1 = (self.p1[0] + dx, self.p1[1] + dy)
        self.p2 = (self.p2[0] + dx, self.p2[1] + dy)

    def rotate(self, center, angle):
        self.p1 = geo.rotate_point(self.p1, center, angle)
        self.p2 = geo.rotate_point(self.p2, center, angle)

    def scale_by(self, center, f):
        self.p1 = geo.scale_point(self.p1, center, f)
        self.p2 = geo.scale_point(self.p2, center, f)
        self.offset *= abs(f)

    def mirror(self, p1, p2):
        self.p1 = geo.mirror_point(self.p1, p1, p2)
        self.p2 = geo.mirror_point(self.p2, p1, p2)

    def measured_value(self) -> float:
        return geo.distance(self.p1, self.p2)

    def hit_test(self, x, y, tol):
        return geo.point_in_bbox((x, y), self.bbox(), tol)

    def snap_points(self):
        return [("endpoint", self.p1[0], self.p1[1]),
                ("endpoint", self.p2[0], self.p2[1])]

    def to_dict(self):
        d = super().to_dict()
        d.update({"p1": list(self.p1), "p2": list(self.p2),
                  "offset": self.offset, "text_height": self.text_height,
                  "arrow_size": self.arrow_size, "text_override": self.text_override})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            p1=tuple(d["p1"]), p2=tuple(d["p2"]),
            offset=d.get("offset", 10.0),
            text_height=d.get("text_height", 3.5),
            arrow_size=d.get("arrow_size", 2.5),
            text_override=d.get("text_override", ""),
        )


@dataclass
class DimAngular(_DimBase):
    """3 nokta arası açı"""
    vertex: Tuple[float, float] = (0, 0)
    p1: Tuple[float, float] = (0, 0)
    p2: Tuple[float, float] = (0, 0)
    radius: float = 20.0

    @property
    def kind(self):
        return EntityType.DIM_ANGULAR

    def bbox(self):
        m = self.radius + 10
        return (self.vertex[0] - m, self.vertex[1] - m,
                self.vertex[0] + m, self.vertex[1] + m)

    def translate(self, dx, dy):
        self.vertex = (self.vertex[0] + dx, self.vertex[1] + dy)
        self.p1 = (self.p1[0] + dx, self.p1[1] + dy)
        self.p2 = (self.p2[0] + dx, self.p2[1] + dy)

    def rotate(self, center, angle):
        self.vertex = geo.rotate_point(self.vertex, center, angle)
        self.p1 = geo.rotate_point(self.p1, center, angle)
        self.p2 = geo.rotate_point(self.p2, center, angle)

    def scale_by(self, center, f):
        self.vertex = geo.scale_point(self.vertex, center, f)
        self.p1 = geo.scale_point(self.p1, center, f)
        self.p2 = geo.scale_point(self.p2, center, f)
        self.radius *= abs(f)

    def mirror(self, p1, p2):
        self.vertex = geo.mirror_point(self.vertex, p1, p2)
        self.p1 = geo.mirror_point(self.p1, p1, p2)
        self.p2 = geo.mirror_point(self.p2, p1, p2)

    def measured_value(self) -> float:
        a1 = geo.angle_between(self.vertex, self.p1)
        a2 = geo.angle_between(self.vertex, self.p2)
        diff = abs(a2 - a1) % 360
        if diff > 180:
            diff = 360 - diff
        return diff

    def _measure_text(self, value: float) -> str:
        if self.text_override:
            return self.text_override
        return f"{value:.1f}°"

    def hit_test(self, x, y, tol):
        return geo.point_in_bbox((x, y), self.bbox(), tol)

    def snap_points(self):
        return [("endpoint", self.vertex[0], self.vertex[1])]

    def to_dict(self):
        d = super().to_dict()
        d.update({"vertex": list(self.vertex), "p1": list(self.p1),
                  "p2": list(self.p2), "radius": self.radius,
                  "text_height": self.text_height, "arrow_size": self.arrow_size,
                  "text_override": self.text_override})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            vertex=tuple(d["vertex"]), p1=tuple(d["p1"]), p2=tuple(d["p2"]),
            radius=d.get("radius", 20.0),
            text_height=d.get("text_height", 3.5),
            arrow_size=d.get("arrow_size", 2.5),
            text_override=d.get("text_override", ""),
        )


@dataclass
class DimRadial(_DimBase):
    """Daire/yay yarıçap boyutu"""
    center: Tuple[float, float] = (0, 0)
    point: Tuple[float, float] = (0, 0)   # daire üzerinde nokta

    @property
    def kind(self):
        return EntityType.DIM_RADIAL

    def bbox(self):
        return (min(self.center[0], self.point[0]),
                min(self.center[1], self.point[1]),
                max(self.center[0], self.point[0]),
                max(self.center[1], self.point[1]))

    def translate(self, dx, dy):
        self.center = (self.center[0] + dx, self.center[1] + dy)
        self.point = (self.point[0] + dx, self.point[1] + dy)

    def rotate(self, center, angle):
        self.center = geo.rotate_point(self.center, center, angle)
        self.point = geo.rotate_point(self.point, center, angle)

    def scale_by(self, center, f):
        self.center = geo.scale_point(self.center, center, f)
        self.point = geo.scale_point(self.point, center, f)

    def mirror(self, p1, p2):
        self.center = geo.mirror_point(self.center, p1, p2)
        self.point = geo.mirror_point(self.point, p1, p2)

    def measured_value(self) -> float:
        return geo.distance(self.center, self.point)

    def _measure_text(self, value: float) -> str:
        if self.text_override:
            return self.text_override
        return f"R{value:.2f}"

    def hit_test(self, x, y, tol):
        return geo.point_in_bbox((x, y), self.bbox(), tol)

    def snap_points(self):
        return [("center", self.center[0], self.center[1])]

    def to_dict(self):
        d = super().to_dict()
        d.update({"center": list(self.center), "point": list(self.point),
                  "text_height": self.text_height, "arrow_size": self.arrow_size,
                  "text_override": self.text_override})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            center=tuple(d["center"]), point=tuple(d["point"]),
            text_height=d.get("text_height", 3.5),
            arrow_size=d.get("arrow_size", 2.5),
            text_override=d.get("text_override", ""),
        )


@dataclass
class DimDiameter(DimRadial):
    """Çap boyutu (radial gibi ama 'Ø' ile)"""

    @property
    def kind(self):
        return EntityType.DIM_DIAMETER

    def measured_value(self) -> float:
        return 2 * geo.distance(self.center, self.point)

    def _measure_text(self, value: float) -> str:
        if self.text_override:
            return self.text_override
        return f"Ø{value:.2f}"


# ── XLINE & RAY (sonsuz construction lines) ──────────────────────────────────

@dataclass
class XLine(Entity):
    """Sonsuz uzunlukta çizgi (her iki yöne)"""
    base: Tuple[float, float] = (0, 0)
    angle: float = 0.0           # derece

    @property
    def kind(self):
        return EntityType.XLINE

    def bbox(self):
        return (self.base[0] - 1e6, self.base[1] - 1e6,
                self.base[0] + 1e6, self.base[1] + 1e6)

    def translate(self, dx, dy):
        self.base = (self.base[0] + dx, self.base[1] + dy)

    def rotate(self, center, angle):
        self.base = geo.rotate_point(self.base, center, angle)
        self.angle = (self.angle + angle) % 360

    def scale_by(self, center, f):
        self.base = geo.scale_point(self.base, center, f)

    def mirror(self, p1, p2):
        self.base = geo.mirror_point(self.base, p1, p2)
        line_angle = geo.angle_between(p1, p2)
        self.angle = (2 * line_angle - self.angle) % 360

    def hit_test(self, x, y, tol):
        rad = geo.deg2rad(self.angle)
        p2 = (self.base[0] + math.cos(rad), self.base[1] + math.sin(rad))
        return geo.point_to_line_distance((x, y), self.base, p2) <= tol

    def snap_points(self):
        return [("node", self.base[0], self.base[1])]

    def to_dict(self):
        d = super().to_dict()
        d.update({"base": list(self.base), "angle": self.angle})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            base=tuple(d["base"]), angle=d.get("angle", 0.0),
        )


@dataclass
class Ray(XLine):
    """Tek yönde sonsuz uzunlukta"""

    @property
    def kind(self):
        return EntityType.RAY


# ── BLOCK REFERENCE ──────────────────────────────────────────────────────────

@dataclass
class BlockRef(Entity):
    """Tanımlı bir bloğun yerleştirilmiş kopyası"""
    block_name: str = ""
    insert_x: float = 0.0
    insert_y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation: float = 0.0

    @property
    def kind(self):
        return EntityType.BLOCK_REF

    def bbox(self):
        # Block tanımı dışarıdan geldiği için sabit
        return (self.insert_x - 50, self.insert_y - 50,
                self.insert_x + 50, self.insert_y + 50)

    def translate(self, dx, dy):
        self.insert_x += dx; self.insert_y += dy

    def rotate(self, center, angle):
        self.insert_x, self.insert_y = geo.rotate_point(
            (self.insert_x, self.insert_y), center, angle)
        self.rotation = (self.rotation + angle) % 360

    def scale_by(self, center, f):
        self.insert_x, self.insert_y = geo.scale_point(
            (self.insert_x, self.insert_y), center, f)
        self.scale_x *= abs(f); self.scale_y *= abs(f)

    def mirror(self, p1, p2):
        self.insert_x, self.insert_y = geo.mirror_point(
            (self.insert_x, self.insert_y), p1, p2)

    def hit_test(self, x, y, tol):
        return geo.distance((x, y), (self.insert_x, self.insert_y)) <= max(50, tol)

    def snap_points(self):
        return [("node", self.insert_x, self.insert_y)]

    def to_dict(self):
        d = super().to_dict()
        d.update({"block_name": self.block_name,
                  "insert_x": self.insert_x, "insert_y": self.insert_y,
                  "scale_x": self.scale_x, "scale_y": self.scale_y,
                  "rotation": self.rotation})
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=d.get("id", str(uuid.uuid4())[:8]),
            layer=d.get("layer", "0"),
            color=d.get("color", "ByLayer"),
            block_name=d["block_name"],
            insert_x=d["insert_x"], insert_y=d["insert_y"],
            scale_x=d.get("scale_x", 1.0), scale_y=d.get("scale_y", 1.0),
            rotation=d.get("rotation", 0.0),
        )
