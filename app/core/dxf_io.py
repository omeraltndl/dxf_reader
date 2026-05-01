"""
DXF Import / Export
ezdxf ile tam etkileşim — entity tipleri eşlemesi.
"""

import os
import logging
import math
from typing import List

import ezdxf
from ezdxf import bbox

from app.models import (
    Document, Layer,
    Line, Circle, Arc, Ellipse, Rect, Polyline, Spline,
    Text, MText, Point, Hatch,
    DimLinear, DimAligned, DimAngular, DimRadial, DimDiameter,
    Entity,
)
from app.core import geometry as geo

logger = logging.getLogger(__name__)


class DXFError(Exception):
    pass


# ── DXF → Document ───────────────────────────────────────────────────────────

def import_dxf(file_path: str) -> Document:
    """DXF'i Document'a dönüştür"""
    try:
        dxf_doc = ezdxf.readfile(file_path)
    except Exception as e:
        raise DXFError(f"DXF okunamadı: {e}") from e

    name = os.path.splitext(os.path.basename(file_path))[0]
    doc = Document(name=name)

    # Katmanları transfer et
    for dxf_layer in dxf_doc.layers:
        if dxf_layer.dxf.name == "0":
            continue
        try:
            color = _aci_to_hex(dxf_layer.dxf.color)
        except Exception:
            color = "#1A1A1A"
        layer = Layer(name=dxf_layer.dxf.name, color=color)
        doc.add_layer(layer)

    # Entity'leri transfer et
    msp = dxf_doc.modelspace()
    converted = 0
    skipped = 0
    for ent in msp:
        try:
            new_e = _dxf_to_entity(ent)
            if new_e:
                doc.entities.append(new_e)
                converted += 1
            else:
                skipped += 1
        except Exception as e:
            logger.warning(f"Entity dönüştürülemedi ({ent.dxftype()}): {e}")
            skipped += 1

    # Çalışma alanını içeriğe göre ayarla
    try:
        bb = bbox.extents(list(msp))
        w = bb.extmax.x - bb.extmin.x
        h = bb.extmax.y - bb.extmin.y
        if w > 0 and h > 0:
            # Kağıt boyutu içeriğin biraz dışında olsun
            margin_x = w * 0.1
            margin_y = h * 0.1
            doc.width = max(100, w + 2 * margin_x)
            doc.height = max(100, h + 2 * margin_y)
            # Eğer içerik origin'den uzaktaysa, herşeyi origin'e taşı
            if abs(bb.extmin.x) > w or abs(bb.extmin.y) > h:
                dx = -bb.extmin.x + margin_x
                dy = -bb.extmin.y + margin_y
                for e in doc.entities:
                    e.translate(dx, dy)
    except Exception:
        pass

    doc.mark_saved()
    logger.info(f"DXF okundu: {converted} entity, {skipped} atlandı")
    return doc


def _aci_to_hex(aci: int) -> str:
    """AutoCAD Color Index → hex"""
    aci_table = {
        1: "#FF0000", 2: "#FFFF00", 3: "#00FF00", 4: "#00FFFF",
        5: "#0000FF", 6: "#FF00FF", 7: "#000000", 8: "#808080",
        9: "#C0C0C0",
    }
    return aci_table.get(aci, "#1A1A1A")


def _dxf_to_entity(ent) -> Entity | None:
    et = ent.dxftype()
    layer = ent.dxf.layer if hasattr(ent.dxf, "layer") else "0"

    if et == "LINE":
        s, e = ent.dxf.start, ent.dxf.end
        return Line(x1=s.x, y1=s.y, x2=e.x, y2=e.y, layer=layer)

    if et == "CIRCLE":
        c = ent.dxf.center
        return Circle(cx=c.x, cy=c.y, r=ent.dxf.radius, layer=layer)

    if et == "ARC":
        c = ent.dxf.center
        return Arc(cx=c.x, cy=c.y, r=ent.dxf.radius,
                   start_angle=ent.dxf.start_angle,
                   end_angle=ent.dxf.end_angle, layer=layer)

    if et == "ELLIPSE":
        c = ent.dxf.center
        major = ent.dxf.major_axis
        ratio = ent.dxf.ratio
        rx = math.hypot(major.x, major.y)
        ry = rx * ratio
        rotation = math.degrees(math.atan2(major.y, major.x))
        return Ellipse(cx=c.x, cy=c.y, rx=rx, ry=ry, rotation=rotation, layer=layer)

    if et == "LWPOLYLINE":
        pts = [(p[0], p[1]) for p in ent.get_points()]
        return Polyline(points=pts, closed=ent.closed, layer=layer)

    if et == "POLYLINE":
        pts = [(v.dxf.location.x, v.dxf.location.y) for v in ent.vertices]
        return Polyline(points=pts, closed=ent.is_closed, layer=layer)

    if et == "SPLINE":
        cps = [(p[0], p[1]) for p in ent.control_points]
        closed = bool(ent.closed) if hasattr(ent, "closed") else False
        return Spline(control_points=cps, closed=closed, layer=layer)

    if et == "TEXT":
        p = ent.dxf.insert
        return Text(x=p.x, y=p.y, content=ent.dxf.text,
                    height=ent.dxf.height,
                    rotation=getattr(ent.dxf, "rotation", 0),
                    layer=layer)

    if et == "MTEXT":
        p = ent.dxf.insert
        return MText(x=p.x, y=p.y, content=ent.text or "",
                     height=ent.dxf.char_height,
                     width=getattr(ent.dxf, "width", 100),
                     rotation=getattr(ent.dxf, "rotation", 0),
                     layer=layer)

    if et == "POINT":
        p = ent.dxf.location
        return Point(x=p.x, y=p.y, layer=layer)

    return None


# ── Document → DXF ───────────────────────────────────────────────────────────

def export_dxf(doc: Document, file_path: str):
    try:
        dxf_doc = ezdxf.new(dxfversion="R2010")
        dxf_doc.header["$INSUNITS"] = 4   # mm
        msp = dxf_doc.modelspace()

        # Katmanları oluştur
        for layer in doc.layers.values():
            if layer.name == "0":
                continue
            try:
                dxf_doc.layers.add(layer.name)
            except Exception:
                pass

        for e in doc.entities:
            try:
                _entity_to_dxf(msp, e)
            except Exception as exc:
                logger.warning(f"Yazılamadı ({e.kind}): {exc}")

        dxf_doc.saveas(file_path)
    except Exception as e:
        raise DXFError(f"DXF yazılamadı: {e}") from e


def _entity_to_dxf(msp, e: Entity):
    attribs = {"layer": e.layer}

    if isinstance(e, Line):
        msp.add_line((e.x1, e.y1), (e.x2, e.y2), dxfattribs=attribs)

    elif isinstance(e, Circle):
        msp.add_circle((e.cx, e.cy), e.r, dxfattribs=attribs)

    elif isinstance(e, Arc):
        msp.add_arc(
            center=(e.cx, e.cy), radius=e.r,
            start_angle=e.start_angle, end_angle=e.end_angle,
            dxfattribs=attribs,
        )

    elif isinstance(e, Ellipse):
        rad = math.radians(e.rotation)
        major = (e.rx * math.cos(rad), e.rx * math.sin(rad), 0)
        ratio = e.ry / max(e.rx, 1e-9)
        msp.add_ellipse(center=(e.cx, e.cy), major_axis=major,
                         ratio=ratio, dxfattribs=attribs)

    elif isinstance(e, Rect):
        pts = e._corners()
        pts_closed = list(pts) + [pts[0]]
        msp.add_lwpolyline(pts_closed, close=True, dxfattribs=attribs)

    elif isinstance(e, Polyline):
        if len(e.points) >= 2:
            msp.add_lwpolyline(e.points, close=e.closed, dxfattribs=attribs)

    elif isinstance(e, Spline):
        if len(e.control_points) >= 2:
            try:
                msp.add_spline(control_points=e.control_points, dxfattribs=attribs)
            except Exception:
                # Fallback: polyline
                sampled = e.sample(8)
                if sampled:
                    msp.add_lwpolyline(sampled, close=e.closed, dxfattribs=attribs)

    elif isinstance(e, Text):
        t = msp.add_text(e.content, dxfattribs={
            **attribs, "height": e.height,
            "rotation": e.rotation,
        })
        t.set_placement((e.x, e.y))

    elif isinstance(e, MText):
        m = msp.add_mtext(e.content, dxfattribs={
            **attribs, "char_height": e.height,
            "width": e.width, "rotation": e.rotation,
        })
        m.set_location((e.x, e.y))

    elif isinstance(e, Point):
        msp.add_point((e.x, e.y), dxfattribs=attribs)

    elif isinstance(e, Hatch):
        try:
            h = msp.add_hatch(dxfattribs=attribs)
            h.paths.add_polyline_path(e.boundary, is_closed=True)
            h.set_solid_fill() if e.pattern == "SOLID" else h.set_pattern_fill(
                e.pattern, scale=e.scale, angle=e.angle
            )
        except Exception:
            pass

    elif isinstance(e, DimLinear):
        try:
            msp.add_linear_dim(
                base=(e.p1[0], e.p1[1] + e.offset) if e.direction == "horizontal"
                else (e.p1[0] + e.offset, e.p1[1]),
                p1=e.p1, p2=e.p2,
                angle=0 if e.direction == "horizontal" else 90,
                dxfattribs=attribs,
            )
        except Exception:
            pass

    elif isinstance(e, DimAligned):
        try:
            msp.add_aligned_dim(p1=e.p1, p2=e.p2, distance=e.offset, dxfattribs=attribs)
        except Exception:
            pass
