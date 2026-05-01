"""
Canvas — Çizim yüzeyi
AutoCAD seviyesinde:
  • Pan/zoom (mouse middle, wheel, space-drag)
  • Tool dispatch (her tool için ayrı state machine)
  • OSNAP (object snap) — yeşil işaretçilerle gösterilir
  • Live preview (çizim sırasında)
  • Selection (window/cross rubber band, ctrl-multi)
  • Coordinate input (klavyeden @x,y veya @d<a)
  • Ortho/Polar/Snap modları
  • Right-click context menu
"""

import math
from typing import Optional, List, Tuple

from PyQt6.QtCore import Qt, QPoint, QPointF, QRect, QRectF, pyqtSignal, QTimer
from PyQt6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QFontMetrics, QPolygonF,
    QPainterPath, QTransform, QCursor,
)
from PyQt6.QtWidgets import QWidget, QMenu, QInputDialog, QLineEdit

from app.models import (
    Document, Entity, DrawTool,
    Line, Circle, Arc, Ellipse, Rect, Polyline, Spline,
    Text, MText, Point, Hatch,
    DimLinear, DimAligned, DimAngular, DimRadial, DimDiameter,
    XLine, Ray,
)
from app.core import geometry as geo
from app.core import modify
from app.core.commands import (
    CommandHistory, AddEntityCommand, AddEntitiesCommand,
    RemoveEntitiesCommand, TranslateCommand, RotateCommand, ScaleCommand,
    ReplaceEntitiesCommand,
)
from app.core.osnap import find_osnap, SnapHit
from app.core.coordinate import parse_coordinate, CoordParseError

from app.ui.theme import Colors


# ── Tool durumları ──────────────────────────────────────────────────────────

class _ToolState:
    """Bir aracın çizim akışındaki durumu"""
    def __init__(self):
        self.points: List[Tuple[float, float]] = []
        self.entities: List[Entity] = []        # geçici - modify için
        self.step: int = 0
        self.extra: dict = {}


# ── Canvas ──────────────────────────────────────────────────────────────────

class Canvas(QWidget):
    cursor_moved = pyqtSignal(float, float)
    zoom_changed = pyqtSignal(float)
    tool_changed = pyqtSignal(object)
    selection_changed = pyqtSignal()
    status_message = pyqtSignal(str)
    command_prompt = pyqtSignal(str)

    # ── Init ─────────────────────────────────────────────────────────────────

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(400, 400)
        self.setStyleSheet(f"background-color: {Colors.BG_CANVAS};")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        # Belge
        self.document: Optional[Document] = None
        self.history = CommandHistory()
        self._active_layer: str = "0"

        # View transform
        self._zoom = 1.0
        self._pan_x = 50.0
        self._pan_y = 50.0
        self._min_zoom = 0.001
        self._max_zoom = 1000.0

        # Pan
        self._panning = False
        self._space_pan = False
        self._pan_start = QPoint()

        # Tool
        self._tool = DrawTool.SELECT
        self._tool_state = _ToolState()

        # Cursor
        self._cursor_world = (0.0, 0.0)
        self._snap_hit: Optional[SnapHit] = None

        # Selection rubber band
        self._selection_rect: Optional[Tuple[float, float, float, float]] = None
        self._is_window_select = True

        # Drag move
        self._drag_start_world: Optional[Tuple[float, float]] = None
        self._dragging_selection = False

        # Görünüm
        self._show_grid = True
        self._show_axes = True

        # OSNAP modes
        self._osnap_modes = ["endpoint", "midpoint", "center",
                              "intersection", "perpendicular", "quadrant"]
        self._osnap_enabled = True
        self._ortho = False
        self._polar = False
        self._polar_angle = 45.0

        self._command_input_buffer = ""

    # ── Belge Yönetimi ───────────────────────────────────────────────────────

    def set_document(self, doc: Optional[Document]):
        self.document = doc
        self.history.clear()
        self._reset_tool_state()
        if doc:
            self._active_layer = next(iter(doc.layers.keys()), "0")
            self.fit_view()
        self.update()

    def set_active_layer(self, name: str):
        self._active_layer = name

    def get_active_layer(self) -> str:
        return self._active_layer

    # ── Tool Yönetimi ────────────────────────────────────────────────────────

    def set_tool(self, tool: DrawTool):
        if self._tool == tool:
            return
        self._reset_tool_state()
        self._tool = tool
        self.tool_changed.emit(tool)
        self._update_prompt()
        self.update()

    def _reset_tool_state(self):
        self._tool_state = _ToolState()
        self._selection_rect = None
        self._dragging_selection = False
        self._drag_start_world = None

    def _update_prompt(self):
        prompts = {
            DrawTool.SELECT:    "Nesne seç (sürükle = pencere)",
            DrawTool.LINE:      "Çizginin başlangıç noktası:",
            DrawTool.RECT:      "Dikdörtgenin ilk köşesi:",
            DrawTool.CIRCLE_CR: "Daire merkezi:",
            DrawTool.CIRCLE_2P: "Çapın ilk noktası:",
            DrawTool.CIRCLE_3P: "Birinci nokta:",
            DrawTool.ARC_3P:    "Yayın başlangıç noktası:",
            DrawTool.ARC_CSE:   "Yay merkezi:",
            DrawTool.POLYLINE:  "Polyline'ın ilk noktası:",
            DrawTool.RECT:      "İlk köşe:",
            DrawTool.ELLIPSE:   "Elips merkezi:",
            DrawTool.POLYGON:   "Çokgen merkezi:",
            DrawTool.SPLINE:    "Spline'ın ilk noktası:",
            DrawTool.TEXT:      "Metin konumu:",
            DrawTool.POINT:     "Nokta konumu:",
            DrawTool.HATCH:     "Tarama bölgesi:",
            DrawTool.XLINE:     "Sonsuz çizgi başlangıcı:",
            DrawTool.RAY:       "Işın başlangıcı:",

            DrawTool.MOVE:      "Taşımak için nesne seç:",
            DrawTool.COPY:      "Kopyalamak için nesne seç:",
            DrawTool.ROTATE:    "Döndürmek için nesne seç:",
            DrawTool.SCALE:     "Ölçeklemek için nesne seç:",
            DrawTool.MIRROR:    "Aynalamak için nesne seç:",
            DrawTool.OFFSET:    "Offset mesafesi (sayı gir):",
            DrawTool.TRIM:      "Kesme kenarı seç:",
            DrawTool.EXTEND:    "Hedef kenar seç:",
            DrawTool.FILLET:    "İlk doğru:",
            DrawTool.CHAMFER:   "İlk doğru:",

            DrawTool.DIM_LINEAR:  "İlk uzantı noktası:",
            DrawTool.DIM_ALIGNED: "İlk uzantı noktası:",
            DrawTool.DIM_RADIAL:  "Daire/yay seç:",
            DrawTool.DIM_DIAMETER:"Daire seç:",
            DrawTool.DIM_ANGULAR: "İlk doğru veya köşe noktası:",
        }
        self.command_prompt.emit(prompts.get(self._tool, ""))

    # ── Mod ayarları ─────────────────────────────────────────────────────────

    def set_show_grid(self, v: bool):
        self._show_grid = v
        self.update()

    def set_osnap_enabled(self, v: bool):
        self._osnap_enabled = v
        self.update()

    def set_osnap_modes(self, modes: List[str]):
        self._osnap_modes = list(modes)

    def set_ortho(self, v: bool):
        self._ortho = v
        self.update()

    def set_polar(self, v: bool):
        self._polar = v
        self.update()

    # ── Koordinat dönüşümleri ────────────────────────────────────────────────

    def world_to_screen(self, x: float, y: float) -> QPointF:
        sx = x * self._zoom + self._pan_x
        sy = self.height() - (y * self._zoom + self._pan_y)   # Y ekseni ters
        return QPointF(sx, sy)

    def screen_to_world(self, sx: float, sy: float) -> Tuple[float, float]:
        x = (sx - self._pan_x) / self._zoom
        y = (self.height() - sy - self._pan_y) / self._zoom
        return (x, y)

    def _apply_snap(self, world: Tuple[float, float],
                     reference: Optional[Tuple[float, float]] = None
                     ) -> Tuple[float, float]:
        """OSNAP + ortho/polar uygula"""
        # Referans varsa (önceki nokta) ortho/polar'ı uygula
        if reference is not None:
            if self._ortho:
                world = self._apply_ortho(reference, world)
            elif self._polar:
                world = self._apply_polar(reference, world)

        # OSNAP — ekran piksel toleransı
        if self._osnap_enabled and self.document:
            tol_world = 12.0 / self._zoom
            hit = find_osnap(
                world, self.document.visible_entities(),
                self._osnap_modes, tol_world, reference,
            )
            if hit:
                self._snap_hit = hit
                return (hit.x, hit.y)

        self._snap_hit = None

        # Grid snap
        if self.document and self.document.settings.snap_enabled:
            gs = self.document.settings.snap_size
            if gs > 0:
                world = (round(world[0] / gs) * gs, round(world[1] / gs) * gs)

        return world

    def _apply_ortho(self, ref, p):
        dx = p[0] - ref[0]
        dy = p[1] - ref[1]
        if abs(dx) >= abs(dy):
            return (p[0], ref[1])
        return (ref[0], p[1])

    def _apply_polar(self, ref, p):
        return geo.snap_to_angle(ref, p,
            [i * self._polar_angle for i in range(int(360 / self._polar_angle))])

    # ── Zoom & Pan ───────────────────────────────────────────────────────────

    def zoom_in(self):
        self._zoom_at(QPoint(self.width() // 2, self.height() // 2), 1.25)

    def zoom_out(self):
        self._zoom_at(QPoint(self.width() // 2, self.height() // 2), 0.8)

    def zoom_reset(self):
        self._zoom = 1.0
        self._pan_x = 50.0
        self._pan_y = 50.0
        self.zoom_changed.emit(self._zoom * 100)
        self.update()

    def fit_view(self):
        """Belgeyi ekrana sığdır — entity bbox + belge sınırlarını birleştir"""
        if not self.document:
            return
        # Hem entity'ler hem belge sınırları
        boxes = [(0, 0, self.document.width, self.document.height)]
        if self.document.entities:
            for e in self.document.entities:
                boxes.append(e.bbox())
        x_min, y_min, x_max, y_max = geo.bbox_union(boxes)

        margin = 60
        cw = max(1, self.width() - 2 * margin)
        ch = max(1, self.height() - 2 * margin)
        ew = max(1, x_max - x_min)
        eh = max(1, y_max - y_min)

        zx = cw / ew
        zy = ch / eh
        self._zoom = min(zx, zy)
        self._zoom = max(self._min_zoom, min(self._max_zoom, self._zoom))

        # Merkezle
        self._pan_x = (self.width() - ew * self._zoom) / 2 - x_min * self._zoom
        self._pan_y = (self.height() - eh * self._zoom) / 2 - y_min * self._zoom

        self.zoom_changed.emit(self._zoom * 100)
        self.update()

    def _zoom_at(self, pos: QPoint, factor: float):
        wx, wy = self.screen_to_world(pos.x(), pos.y())
        new_zoom = self._zoom * factor
        new_zoom = max(self._min_zoom, min(self._max_zoom, new_zoom))
        if new_zoom == self._zoom:
            return

        # Pan'ı yeniden hesapla
        self._pan_x = pos.x() - wx * new_zoom
        self._pan_y = self.height() - pos.y() - wy * new_zoom
        self._zoom = new_zoom

        self.zoom_changed.emit(self._zoom * 100)
        self.update()

    # ── Mouse olayları ───────────────────────────────────────────────────────

    def wheelEvent(self, ev):
        delta = ev.angleDelta().y()
        factor = 1.15 if delta > 0 else 0.87
        self._zoom_at(ev.position().toPoint(), factor)

    def mousePressEvent(self, ev):
        if not self.document:
            return
        pos = ev.position()
        button = ev.button()
        modifiers = ev.modifiers()
        world = self.screen_to_world(pos.x(), pos.y())

        # Pan: orta tık veya space basılı + sol tık
        if button == Qt.MouseButton.MiddleButton or \
           (self._space_pan and button == Qt.MouseButton.LeftButton):
            self._panning = True
            self._pan_start = pos.toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return

        if button == Qt.MouseButton.RightButton:
            # Aktif çizimi iptal
            if self._tool != DrawTool.SELECT and (
                self._tool_state.points or self._tool_state.entities
            ):
                self._reset_tool_state()
                self._update_prompt()
                self.update()
                return
            # Diğer durumlarda menü context menu
            return

        if button == Qt.MouseButton.LeftButton:
            world = self._apply_snap(world,
                self._tool_state.points[-1] if self._tool_state.points else None)
            self._handle_left_press(world, modifiers)
        self.update()

    def mouseMoveEvent(self, ev):
        pos = ev.position()
        world = self.screen_to_world(pos.x(), pos.y())

        if self._panning:
            dx = pos.x() - self._pan_start.x()
            dy = pos.y() - self._pan_start.y()
            self._pan_x += dx
            self._pan_y -= dy
            self._pan_start = pos.toPoint()
            self.update()
            return

        # Snap uygula
        ref = self._tool_state.points[-1] if self._tool_state.points else None
        world = self._apply_snap(world, ref)

        # Drag selection
        if self._dragging_selection and self._drag_start_world:
            self.update()
        elif self._tool == DrawTool.SELECT and self._selection_rect is not None:
            x1 = self._selection_rect[0]
            y1 = self._selection_rect[1]
            self._selection_rect = (x1, y1, world[0], world[1])
            self._is_window_select = world[0] >= x1
            self.update()
        elif self._tool_state.points:
            # Aktif çizim — preview için update
            self.update()
        elif self._osnap_enabled or self._snap_hit:
            self.update()

        self._cursor_world = world
        self.cursor_moved.emit(world[0], world[1])

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.MiddleButton or \
           (self._space_pan and ev.button() == Qt.MouseButton.LeftButton):
            self._panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return

        if ev.button() == Qt.MouseButton.LeftButton:
            world = self.screen_to_world(ev.position().x(), ev.position().y())

            # Drag selection bitir
            if self._dragging_selection:
                self._finish_drag_selection(world)
                self._dragging_selection = False
                self._drag_start_world = None
                self.update()
                return

            # Window selection bitir
            if self._tool == DrawTool.SELECT and self._selection_rect is not None:
                self._finish_window_selection(ev.modifiers())
                self._selection_rect = None
                self.update()

    def mouseDoubleClickEvent(self, ev):
        if self._tool == DrawTool.POLYLINE and len(self._tool_state.points) >= 2:
            self._finish_polyline()
        elif self._tool == DrawTool.SPLINE and len(self._tool_state.points) >= 2:
            self._finish_spline()
        elif self._tool == DrawTool.SELECT:
            # Çift tık ile özellik düzenleme tetikleyicisi
            world = self.screen_to_world(ev.position().x(), ev.position().y())
            tol = 8.0 / self._zoom
            hit = self._find_entity_at(world, tol)
            if hit and isinstance(hit, Text):
                new, ok = QInputDialog.getText(
                    self, "Metin Düzenle",
                    "Yeni metin:", QLineEdit.EchoMode.Normal, hit.content
                )
                if ok and new != hit.content:
                    from app.core.commands import ChangePropertyCommand
                    cmd = ChangePropertyCommand(hit.id, "content", hit.content, new)
                    self.history.execute(self.document, cmd)
                    self.selection_changed.emit()
                    self.update()

    # ── Sol tık dağıtım ──────────────────────────────────────────────────────

    def _handle_left_press(self, world: Tuple[float, float], modifiers):
        t = self._tool

        if t == DrawTool.SELECT:
            self._handle_select_press(world, modifiers)
            return

        # Tek tıklı tools
        if t == DrawTool.POINT:
            p = Point(x=world[0], y=world[1])
            p.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(p))
            return

        if t == DrawTool.TEXT:
            text, ok = QInputDialog.getText(self, "Metin", "Metin:")
            if ok and text:
                e = Text(x=world[0], y=world[1], content=text, height=10.0)
                e.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(e))
            return

        # Çoklu adımlı tools
        self._tool_state.points.append(world)

        if t == DrawTool.LINE:
            if len(self._tool_state.points) >= 2:
                p1 = self._tool_state.points[0]
                p2 = self._tool_state.points[1]
                e = Line(x1=p1[0], y1=p1[1], x2=p2[0], y2=p2[1])
                e.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(e))
                # Devam — bir sonraki çizgi son noktadan başlar
                self._tool_state.points = [p2]
                self.command_prompt.emit("Sonraki nokta veya [Esc=bitir]:")

        elif t == DrawTool.RECT:
            if len(self._tool_state.points) >= 2:
                p1 = self._tool_state.points[0]
                p2 = self._tool_state.points[1]
                x = min(p1[0], p2[0])
                y = min(p1[1], p2[1])
                w = abs(p2[0] - p1[0])
                h = abs(p2[1] - p1[1])
                if w > 0 and h > 0:
                    e = Rect(x=x, y=y, w=w, h=h)
                    e.layer = self._active_layer
                    self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()

        elif t == DrawTool.CIRCLE_CR:
            if len(self._tool_state.points) >= 2:
                c, p = self._tool_state.points
                r = geo.distance(c, p)
                if r > 0:
                    e = Circle(cx=c[0], cy=c[1], r=r)
                    e.layer = self._active_layer
                    self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()

        elif t == DrawTool.CIRCLE_2P:
            if len(self._tool_state.points) >= 2:
                p1, p2 = self._tool_state.points
                cx = (p1[0] + p2[0]) / 2
                cy = (p1[1] + p2[1]) / 2
                r = geo.distance(p1, p2) / 2
                if r > 0:
                    e = Circle(cx=cx, cy=cy, r=r)
                    e.layer = self._active_layer
                    self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()

        elif t == DrawTool.CIRCLE_3P:
            if len(self._tool_state.points) >= 3:
                e = self._circle_through_3p(*self._tool_state.points)
                if e:
                    e.layer = self._active_layer
                    self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()
            else:
                steps = ["", "İkinci nokta:", "Üçüncü nokta:"]
                self.command_prompt.emit(steps[len(self._tool_state.points)])

        elif t == DrawTool.ARC_3P:
            if len(self._tool_state.points) >= 3:
                e = self._arc_through_3p(*self._tool_state.points)
                if e:
                    e.layer = self._active_layer
                    self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()
            else:
                steps = ["", "Yayın orta noktası:", "Yayın bitiş noktası:"]
                self.command_prompt.emit(steps[len(self._tool_state.points)])

        elif t == DrawTool.ARC_CSE:
            if len(self._tool_state.points) >= 3:
                c, s, e_pt = self._tool_state.points
                r = geo.distance(c, s)
                a1 = math.degrees(math.atan2(s[1] - c[1], s[0] - c[0]))
                a2 = math.degrees(math.atan2(e_pt[1] - c[1], e_pt[0] - c[0]))
                arc = Arc(cx=c[0], cy=c[1], r=r, start_angle=a1, end_angle=a2)
                arc.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(arc))
                self._reset_tool_state()
                self._update_prompt()
            else:
                steps = ["", "Başlangıç noktası:", "Bitiş noktası:"]
                self.command_prompt.emit(steps[len(self._tool_state.points)])

        elif t == DrawTool.ELLIPSE:
            if len(self._tool_state.points) >= 3:
                c = self._tool_state.points[0]
                a = self._tool_state.points[1]
                b = self._tool_state.points[2]
                rx = geo.distance(c, a)
                ry = geo.point_to_line_distance(b, c, a)
                rotation = geo.angle_between(c, a)
                e = Ellipse(cx=c[0], cy=c[1], rx=rx, ry=ry, rotation=rotation)
                e.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()
            else:
                steps = ["", "Ana eksen ucu:", "Tali eksen mesafesi:"]
                self.command_prompt.emit(steps[len(self._tool_state.points)])

        elif t == DrawTool.POLYLINE:
            self.command_prompt.emit("Sonraki nokta veya [Enter=bitir]:")

        elif t == DrawTool.SPLINE:
            self.command_prompt.emit("Sonraki nokta veya [Enter=bitir]:")

        elif t == DrawTool.POLYGON:
            if len(self._tool_state.points) == 1:
                self.command_prompt.emit("Polygon yarıçap noktası:")
            elif len(self._tool_state.points) >= 2:
                # Varsayılan 6 kenar — kullanıcı modify için sayı girmeli
                sides = self._tool_state.extra.get("sides", 6)
                c = self._tool_state.points[0]
                p = self._tool_state.points[1]
                r = geo.distance(c, p)
                start_angle = geo.angle_between(c, p)
                pts = [
                    geo.polar_point(c, start_angle + i * 360.0 / sides, r)
                    for i in range(sides)
                ]
                e = Polyline(points=pts, closed=True)
                e.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()

        elif t == DrawTool.XLINE:
            if len(self._tool_state.points) >= 2:
                p1, p2 = self._tool_state.points
                a = geo.angle_between(p1, p2)
                e = XLine(base=p1, angle=a)
                e.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()
            else:
                self.command_prompt.emit("Yön noktası:")

        elif t == DrawTool.RAY:
            if len(self._tool_state.points) >= 2:
                p1, p2 = self._tool_state.points
                a = geo.angle_between(p1, p2)
                e = Ray(base=p1, angle=a)
                e.layer = self._active_layer
                self.history.execute(self.document, AddEntityCommand(e))
                self._reset_tool_state()
                self._update_prompt()
            else:
                self.command_prompt.emit("Yön noktası:")

        elif t == DrawTool.DIM_LINEAR:
            self._handle_dim_linear()
        elif t == DrawTool.DIM_ALIGNED:
            self._handle_dim_aligned()
        elif t == DrawTool.DIM_RADIAL:
            self._handle_dim_radial()
        elif t == DrawTool.DIM_DIAMETER:
            self._handle_dim_diameter()
        elif t == DrawTool.DIM_ANGULAR:
            self._handle_dim_angular()

        # ── Modify tools ──
        elif t == DrawTool.MOVE:
            self._handle_move()
        elif t == DrawTool.COPY:
            self._handle_copy()
        elif t == DrawTool.ROTATE:
            self._handle_rotate()
        elif t == DrawTool.SCALE:
            self._handle_scale()
        elif t == DrawTool.MIRROR:
            self._handle_mirror()
        elif t == DrawTool.OFFSET:
            self._handle_offset()
        elif t == DrawTool.TRIM:
            self._handle_trim()
        elif t == DrawTool.EXTEND:
            self._handle_extend()
        elif t == DrawTool.FILLET:
            self._handle_fillet()
        elif t == DrawTool.CHAMFER:
            self._handle_chamfer()

    # ── Geometrik yardımcılar ────────────────────────────────────────────────

    def _circle_through_3p(self, p1, p2, p3) -> Optional[Circle]:
        ax, ay = p1
        bx, by = p2
        cx, cy = p3
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-9:
            return None
        ux = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) +
              (cx**2 + cy**2) * (ay - by)) / d
        uy = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) +
              (cx**2 + cy**2) * (bx - ax)) / d
        r = math.hypot(ux - ax, uy - ay)
        return Circle(cx=ux, cy=uy, r=r)

    def _arc_through_3p(self, p1, p2, p3) -> Optional[Arc]:
        c = self._circle_through_3p(p1, p2, p3)
        if not c:
            return None
        a1 = math.degrees(math.atan2(p1[1] - c.cy, p1[0] - c.cx))
        a2 = math.degrees(math.atan2(p2[1] - c.cy, p2[0] - c.cx))
        a3 = math.degrees(math.atan2(p3[1] - c.cy, p3[0] - c.cx))
        # CCW yön: p1 -> p2 -> p3 ortayı içermeli
        # Basitçe: a1 -> a3 yönünde, p2 ortayı içermeli
        return Arc(cx=c.cx, cy=c.cy, r=c.r, start_angle=a1, end_angle=a3)

    # ── Selection ────────────────────────────────────────────────────────────

    def _handle_select_press(self, world, modifiers):
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        if hit:
            # Seçili ise + tıkladıysak: drag move başlat
            if hit.selected and not (ctrl or shift):
                self._dragging_selection = True
                self._drag_start_world = world
                return

            if not (ctrl or shift):
                self.document.deselect_all()
            hit.selected = not hit.selected if (ctrl or shift) else True
            self.selection_changed.emit()
        else:
            if not (ctrl or shift):
                self.document.deselect_all()
                self.selection_changed.emit()
            # Window selection başlat
            self._selection_rect = (world[0], world[1], world[0], world[1])

    def _finish_window_selection(self, modifiers):
        if not self._selection_rect or not self.document:
            return
        x1, y1, x2, y2 = self._selection_rect
        bbox = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        is_window = self._is_window_select
        ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)

        if not ctrl:
            self.document.deselect_all()

        for e in self.document.selectable_entities():
            ebbox = e.bbox()
            if is_window:
                # Window: tamamen içerideyse seç
                if (ebbox[0] >= bbox[0] and ebbox[1] >= bbox[1] and
                    ebbox[2] <= bbox[2] and ebbox[3] <= bbox[3]):
                    e.selected = True
            else:
                # Crossing: kesişen herhangi biri
                if not (ebbox[2] < bbox[0] or ebbox[0] > bbox[2] or
                        ebbox[3] < bbox[1] or ebbox[1] > bbox[3]):
                    e.selected = True

        self.selection_changed.emit()

    def _finish_drag_selection(self, world):
        if not self._drag_start_world:
            return
        dx = world[0] - self._drag_start_world[0]
        dy = world[1] - self._drag_start_world[1]
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return
        sel = self.document.selected_entities()
        if sel:
            self.history.execute(self.document, TranslateCommand(sel, dx, dy))
            self.selection_changed.emit()

    def _find_entity_at(self, world, tol) -> Optional[Entity]:
        if not self.document:
            return None
        # Reverse iterate (üstteki önce)
        for e in reversed(self.document.selectable_entities()):
            if e.hit_test(world[0], world[1], tol):
                return e
        return None

    # ── Modify Handlers ──────────────────────────────────────────────────────

    def _selected_or_pick(self) -> List[Entity]:
        """Seçili nesneler varsa onları, yoksa boş liste"""
        return self.document.selected_entities() if self.document else []

    def _handle_move(self):
        st = self._tool_state
        sel = self._selected_or_pick()
        if not sel:
            self.command_prompt.emit("Önce nesne seç (Esc, S, sonra MOVE)")
            self._reset_tool_state()
            return
        if len(st.points) == 1:
            self.command_prompt.emit("Hedef nokta:")
        elif len(st.points) >= 2:
            base = st.points[0]
            target = st.points[1]
            dx = target[0] - base[0]
            dy = target[1] - base[1]
            self.history.execute(self.document, TranslateCommand(sel, dx, dy))
            self.selection_changed.emit()
            self._reset_tool_state()
            self._update_prompt()

    def _handle_copy(self):
        st = self._tool_state
        sel = self._selected_or_pick()
        if not sel:
            self.command_prompt.emit("Önce nesne seç")
            self._reset_tool_state()
            return
        if len(st.points) == 1:
            self.command_prompt.emit("Hedef nokta (Esc=bitir):")
        elif len(st.points) >= 2:
            base = st.points[0]
            target = st.points[-1]
            dx = target[0] - base[0]
            dy = target[1] - base[1]
            copies = modify.copy_entities(sel, dx, dy)
            for c in copies:
                c.selected = False
            self.history.execute(self.document, AddEntitiesCommand(copies, "Kopyala"))
            # Sonraki kopya için
            self.command_prompt.emit("Sonraki hedef (Esc=bitir):")
            self._tool_state.points = [base]    # base point'i tut

    def _handle_rotate(self):
        st = self._tool_state
        sel = self._selected_or_pick()
        if not sel:
            self.command_prompt.emit("Önce nesne seç")
            self._reset_tool_state()
            return
        if len(st.points) == 1:
            self.command_prompt.emit("Açı belirleme noktası:")
        elif len(st.points) >= 2:
            center = st.points[0]
            ref = st.points[1]
            angle = geo.angle_between(center, ref)
            self.history.execute(self.document, RotateCommand(sel, center, angle))
            self.selection_changed.emit()
            self._reset_tool_state()
            self._update_prompt()

    def _handle_scale(self):
        st = self._tool_state
        sel = self._selected_or_pick()
        if not sel:
            self._reset_tool_state()
            return
        if len(st.points) == 1:
            self.command_prompt.emit("Ölçek noktası (1.0 = referans):")
        elif len(st.points) >= 2:
            center = st.points[0]
            ref = st.points[1]
            d = geo.distance(center, ref)
            if d <= 0:
                return
            # Referans = 100mm = 1.0
            factor = d / 100.0
            self.history.execute(self.document, ScaleCommand(sel, center, factor))
            self.selection_changed.emit()
            self._reset_tool_state()
            self._update_prompt()

    def _handle_mirror(self):
        st = self._tool_state
        sel = self._selected_or_pick()
        if not sel:
            self._reset_tool_state()
            return
        if len(st.points) == 1:
            self.command_prompt.emit("Aynalama doğrusunun ikinci noktası:")
        elif len(st.points) >= 2:
            p1, p2 = st.points[0], st.points[1]
            mirrored = modify.mirror_entities(sel, p1, p2)
            self.history.execute(self.document, AddEntitiesCommand(mirrored, "Aynala"))
            self.selection_changed.emit()
            self._reset_tool_state()
            self._update_prompt()

    def _handle_offset(self):
        st = self._tool_state
        if "distance" not in st.extra:
            d, ok = QInputDialog.getDouble(self, "Offset", "Offset mesafesi:",
                                            10.0, 0.001, 1e6, 3)
            if not ok:
                self._reset_tool_state()
                return
            st.extra["distance"] = d
            self.command_prompt.emit("Offset edilecek nesne:")
            return

        # Hedef nesne seç
        if "target" not in st.extra:
            tol = 8.0 / self._zoom
            world = st.points[-1] if st.points else self._cursor_world
            hit = self._find_entity_at(world, tol)
            if hit:
                st.extra["target"] = hit
                self.command_prompt.emit("Tarafı belirten nokta:")
            return

        # Yön
        if st.points:
            target = st.extra["target"]
            distance = st.extra["distance"]
            side = st.points[-1]
            new_e = modify.offset_entity(target, distance, side)
            if new_e:
                new_e.layer = target.layer
                self.history.execute(self.document, AddEntityCommand(new_e))
            # Devam — başka offset
            del st.extra["target"]
            st.points = []
            self.command_prompt.emit("Sonraki offset edilecek nesne (Esc=bitir):")

    def _handle_trim(self):
        # Basit: kullanıcı bir cutter seç, sonra trimlenecek doğrular tıkla
        st = self._tool_state
        world = st.points[-1] if st.points else self._cursor_world
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        if not hit:
            return

        if "cutter" not in st.extra:
            st.extra["cutter"] = hit
            self.command_prompt.emit("Kırpılacak parçayı tıkla (Esc=bitir):")
            return

        # Hedef = hit, click_point = world
        if isinstance(hit, Line):
            new = modify.trim_line(hit, st.extra["cutter"], world)
            if new:
                self.history.execute(self.document,
                    ReplaceEntitiesCommand([hit], [new], "Kırp"))

    def _handle_extend(self):
        st = self._tool_state
        world = st.points[-1] if st.points else self._cursor_world
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        if not hit:
            return
        if "target" not in st.extra:
            st.extra["target"] = hit
            self.command_prompt.emit("Uzatılacak doğruyu tıkla (Esc=bitir):")
            return
        if isinstance(hit, Line):
            new = modify.extend_line(hit, st.extra["target"], world)
            if new:
                self.history.execute(self.document,
                    ReplaceEntitiesCommand([hit], [new], "Uzat"))

    def _handle_fillet(self):
        st = self._tool_state
        world = st.points[-1] if st.points else self._cursor_world
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        if not isinstance(hit, Line):
            return

        if "first" not in st.extra:
            r, ok = QInputDialog.getDouble(self, "Fillet", "Yarıçap:",
                                            5.0, 0.001, 1e6, 3)
            if not ok:
                self._reset_tool_state()
                return
            st.extra["radius"] = r
            st.extra["first"] = hit
            self.command_prompt.emit("İkinci doğru:")
            return

        result = modify.fillet_two_lines(st.extra["first"], hit, st.extra["radius"])
        if result:
            l1, l2, arc = result
            arc.layer = hit.layer
            self.history.execute(self.document, ReplaceEntitiesCommand(
                [st.extra["first"], hit], [l1, l2, arc], "Fillet"
            ))
        self._reset_tool_state()
        self._update_prompt()

    def _handle_chamfer(self):
        st = self._tool_state
        world = st.points[-1] if st.points else self._cursor_world
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        if not isinstance(hit, Line):
            return

        if "first" not in st.extra:
            d, ok = QInputDialog.getDouble(self, "Chamfer", "Mesafe:",
                                            5.0, 0.001, 1e6, 3)
            if not ok:
                self._reset_tool_state()
                return
            st.extra["dist"] = d
            st.extra["first"] = hit
            self.command_prompt.emit("İkinci doğru:")
            return

        result = modify.chamfer_two_lines(st.extra["first"], hit, st.extra["dist"])
        if result:
            l1, l2, c = result
            c.layer = hit.layer
            self.history.execute(self.document, ReplaceEntitiesCommand(
                [st.extra["first"], hit], [l1, l2, c], "Chamfer"
            ))
        self._reset_tool_state()
        self._update_prompt()

    # ── Dimension handlers ───────────────────────────────────────────────────

    def _handle_dim_linear(self):
        st = self._tool_state
        if len(st.points) >= 3:
            p1, p2, p3 = st.points[0], st.points[1], st.points[2]
            # Yön: yatay/dikey otomatik (offset vektörüne göre)
            offset = abs(p3[1] - p1[1]) if abs(p3[1] - p1[1]) > abs(p3[0] - p1[0]) else abs(p3[0] - p1[0])
            direction = "horizontal" if abs(p3[1] - p1[1]) > abs(p3[0] - p1[0]) else "vertical"
            d = DimLinear(p1=p1, p2=p2, offset=offset,
                          direction=direction)
            d.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(d))
            self._reset_tool_state()
            self._update_prompt()
        else:
            steps = ["", "İkinci uzantı noktası:", "Boyut çizgisi konumu:"]
            self.command_prompt.emit(steps[len(st.points)])

    def _handle_dim_aligned(self):
        st = self._tool_state
        if len(st.points) >= 3:
            p1, p2, p3 = st.points[0], st.points[1], st.points[2]
            offset = geo.point_to_line_distance(p3, p1, p2)
            d = DimAligned(p1=p1, p2=p2, offset=offset)
            d.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(d))
            self._reset_tool_state()
            self._update_prompt()
        else:
            steps = ["", "İkinci uzantı noktası:", "Boyut çizgisi konumu:"]
            self.command_prompt.emit(steps[len(st.points)])

    def _handle_dim_radial(self):
        # Önce daire seç
        st = self._tool_state
        world = st.points[-1] if st.points else self._cursor_world
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        if isinstance(hit, (Circle, Arc)):
            point_on = geo.closest_point_on_circle(world, (hit.cx, hit.cy), hit.r)
            d = DimRadial(center=(hit.cx, hit.cy), point=point_on)
            d.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(d))
        self._reset_tool_state()
        self._update_prompt()

    def _handle_dim_diameter(self):
        st = self._tool_state
        world = st.points[-1] if st.points else self._cursor_world
        tol = 8.0 / self._zoom
        hit = self._find_entity_at(world, tol)
        if isinstance(hit, (Circle, Arc)):
            point_on = geo.closest_point_on_circle(world, (hit.cx, hit.cy), hit.r)
            d = DimDiameter(center=(hit.cx, hit.cy), point=point_on)
            d.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(d))
        self._reset_tool_state()
        self._update_prompt()

    def _handle_dim_angular(self):
        st = self._tool_state
        if len(st.points) >= 3:
            v, p1, p2 = st.points[0], st.points[1], st.points[2]
            r = max(geo.distance(v, p1), geo.distance(v, p2)) * 1.2
            d = DimAngular(vertex=v, p1=p1, p2=p2, radius=r)
            d.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(d))
            self._reset_tool_state()
            self._update_prompt()
        else:
            steps = ["", "İlk kenar noktası:", "İkinci kenar noktası:"]
            self.command_prompt.emit(steps[len(st.points)])

    # ── Polyline / Spline finish ─────────────────────────────────────────────

    def _finish_polyline(self):
        if len(self._tool_state.points) >= 2 and self.document:
            poly = Polyline(points=list(self._tool_state.points))
            poly.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(poly))
        self._reset_tool_state()
        self._update_prompt()
        self.update()

    def _finish_spline(self):
        if len(self._tool_state.points) >= 2 and self.document:
            sp = Spline(control_points=list(self._tool_state.points))
            sp.layer = self._active_layer
            self.history.execute(self.document, AddEntityCommand(sp))
        self._reset_tool_state()
        self._update_prompt()
        self.update()

    # ── Klavye ────────────────────────────────────────────────────────────────

    def keyPressEvent(self, ev):
        key = ev.key()
        text = ev.text()

        if key == Qt.Key.Key_Escape:
            if self._tool_state.points or self._tool_state.entities or self._tool_state.extra:
                self._reset_tool_state()
                self._update_prompt()
            elif self.document:
                self.document.deselect_all()
                self.selection_changed.emit()
            self.update()
            return

        if key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter:
            if self._tool == DrawTool.POLYLINE:
                self._finish_polyline()
                return
            if self._tool == DrawTool.SPLINE:
                self._finish_spline()
                return

        if key == Qt.Key.Key_Space:
            self._space_pan = True
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            return

        if key == Qt.Key.Key_Delete:
            if self.document:
                sel = self.document.selected_entities()
                if sel:
                    self.history.execute(self.document, RemoveEntitiesCommand(sel))
                    self.selection_changed.emit()
                    self.update()
            return

        super().keyPressEvent(ev)

    def keyReleaseEvent(self, ev):
        if ev.key() == Qt.Key.Key_Space:
            self._space_pan = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return
        super().keyReleaseEvent(ev)

    # ── Coordinate input from command line ───────────────────────────────────

    def execute_command(self, text: str):
        """Komut satırından gelen metin (koordinat veya komut)"""
        text = text.strip()
        if not text:
            return

        # Eğer bir tool içindeyse, koordinat olarak parse et
        if self._tool_state.points or self._tool != DrawTool.SELECT:
            ref = self._tool_state.points[-1] if self._tool_state.points else None
            try:
                pt = parse_coordinate(text, ref)
                self._handle_left_press(pt, Qt.KeyboardModifier.NoModifier)
                self.update()
            except CoordParseError as e:
                self.status_message.emit(f"Hata: {e}")
            return

        # Tool seçimi
        cmd_map = {
            "line": DrawTool.LINE, "l": DrawTool.LINE,
            "circle": DrawTool.CIRCLE_CR, "c": DrawTool.CIRCLE_CR,
            "rect": DrawTool.RECT, "r": DrawTool.RECT, "rectangle": DrawTool.RECT,
            "arc": DrawTool.ARC_3P, "a": DrawTool.ARC_3P,
            "polyline": DrawTool.POLYLINE, "pl": DrawTool.POLYLINE, "p": DrawTool.POLYLINE,
            "ellipse": DrawTool.ELLIPSE, "el": DrawTool.ELLIPSE,
            "spline": DrawTool.SPLINE, "spl": DrawTool.SPLINE,
            "text": DrawTool.TEXT, "t": DrawTool.TEXT,
            "point": DrawTool.POINT, "po": DrawTool.POINT,
            "polygon": DrawTool.POLYGON, "pol": DrawTool.POLYGON,
            "xline": DrawTool.XLINE, "xl": DrawTool.XLINE,
            "ray": DrawTool.RAY,
            "move": DrawTool.MOVE, "m": DrawTool.MOVE,
            "copy": DrawTool.COPY, "co": DrawTool.COPY, "cp": DrawTool.COPY,
            "rotate": DrawTool.ROTATE, "ro": DrawTool.ROTATE,
            "scale": DrawTool.SCALE, "sc": DrawTool.SCALE,
            "mirror": DrawTool.MIRROR, "mi": DrawTool.MIRROR,
            "offset": DrawTool.OFFSET, "o": DrawTool.OFFSET,
            "trim": DrawTool.TRIM, "tr": DrawTool.TRIM,
            "extend": DrawTool.EXTEND, "ex": DrawTool.EXTEND,
            "fillet": DrawTool.FILLET, "f": DrawTool.FILLET,
            "chamfer": DrawTool.CHAMFER, "ch": DrawTool.CHAMFER,
            "dimlin": DrawTool.DIM_LINEAR, "dimlinear": DrawTool.DIM_LINEAR,
            "dimaln": DrawTool.DIM_ALIGNED, "dimaligned": DrawTool.DIM_ALIGNED,
            "dimrad": DrawTool.DIM_RADIAL, "dimradius": DrawTool.DIM_RADIAL,
            "dimdia": DrawTool.DIM_DIAMETER, "dimdiameter": DrawTool.DIM_DIAMETER,
            "dimang": DrawTool.DIM_ANGULAR, "dimangular": DrawTool.DIM_ANGULAR,
            "select": DrawTool.SELECT, "s": DrawTool.SELECT,
        }
        cmd = text.lower().strip()
        if cmd in cmd_map:
            self.set_tool(cmd_map[cmd])
            return

        # Genel komutlar
        if cmd in ("undo", "u"):
            self.undo()
        elif cmd in ("redo",):
            self.redo()
        elif cmd in ("zoom_fit", "fit", "z"):
            self.fit_view()
        elif cmd in ("delete", "del", "erase", "e"):
            if self.document:
                sel = self.document.selected_entities()
                if sel:
                    self.history.execute(self.document, RemoveEntitiesCommand(sel))
                    self.selection_changed.emit()
                    self.update()
        else:
            self.status_message.emit(f"Bilinmeyen komut: {text}")

    # ── Public actions ──────────────────────────────────────────────────────

    def select_all(self):
        if self.document:
            self.document.select_all()
            self.selection_changed.emit()
            self.update()

    def delete_selected(self):
        if self.document:
            sel = self.document.selected_entities()
            if sel:
                self.history.execute(self.document, RemoveEntitiesCommand(sel))
                self.selection_changed.emit()
                self.update()

    def undo(self):
        if self.document:
            self.history.undo(self.document)
            self.selection_changed.emit()
            self.update()

    def redo(self):
        if self.document:
            self.history.redo(self.document)
            self.selection_changed.emit()
            self.update()

    # ── Context menu ─────────────────────────────────────────────────────────

    def _on_context_menu(self, pos: QPoint):
        if not self.document:
            return
        menu = QMenu(self)

        sel = self.document.selected_entities()
        if sel:
            menu.addAction(f"Sil ({len(sel)})", self.delete_selected)
            menu.addAction("Kopyala", lambda: self.set_tool(DrawTool.COPY))
            menu.addAction("Taşı", lambda: self.set_tool(DrawTool.MOVE))
            menu.addAction("Döndür", lambda: self.set_tool(DrawTool.ROTATE))
            menu.addAction("Aynala", lambda: self.set_tool(DrawTool.MIRROR))
            menu.addAction("Ölçekle", lambda: self.set_tool(DrawTool.SCALE))
            menu.addSeparator()

        menu.addAction("Tümünü Seç", self.select_all)
        menu.addAction("Seçimi Kaldır",
                       lambda: (self.document.deselect_all(),
                                self.selection_changed.emit(), self.update()))
        menu.addSeparator()
        menu.addAction("Tümünü Göster", self.fit_view)
        menu.addAction("Yakınlaştır", self.zoom_in)
        menu.addAction("Uzaklaştır", self.zoom_out)

        menu.exec(self.mapToGlobal(pos))

    # ── Çizim (paintEvent) ───────────────────────────────────────────────────

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Zemin
        p.fillRect(self.rect(), QColor(Colors.BG_CANVAS))

        if not self.document:
            self._paint_no_doc_state(p)
            return

        # Grid
        if self._show_grid:
            self._paint_grid(p)

        # Belge sınırı (kağıt)
        self._paint_doc_border(p)

        # Eksenler
        if self._show_axes:
            self._paint_axes(p)

        # Entity'ler
        for e in self.document.entities:
            layer = self.document.layers.get(e.layer)
            if not layer or not layer.visible or layer.frozen:
                continue
            self._paint_entity(p, e, layer)

        # Aktif çizim önizleme
        self._paint_preview(p)

        # Selection rect
        if self._selection_rect:
            self._paint_selection_rect(p)

        # OSNAP işaretçisi
        if self._snap_hit:
            self._paint_snap_marker(p, self._snap_hit)

        # Cursor cross
        self._paint_cursor_cross(p)

        # Drag move preview
        if self._dragging_selection and self._drag_start_world:
            self._paint_drag_preview(p)

    def _paint_no_doc_state(self, p):
        p.setPen(QPen(QColor(Colors.TEXT_MUTED)))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                   "Belge yok\n\nDosya > Yeni veya Dosya > Aç")

    def _paint_grid(self, p):
        if self._zoom < 0.05:
            return

        gs = self.document.settings.grid_size if self.document else 10.0
        major = gs * 10.0

        # Adaptive: çok yakınlaşırsa daha küçük grid
        while gs * self._zoom < 4:
            gs *= 5
            major *= 5
            if gs > 1e6:
                return

        x_min, y_max = self.screen_to_world(0, 0)
        x_max, y_min = self.screen_to_world(self.width(), self.height())

        gx_start = math.floor(x_min / gs) * gs
        gy_start = math.floor(y_min / gs) * gs

        # Minor lines
        if gs * self._zoom >= 6:
            pen = QPen(QColor(Colors.GRID_MINOR))
            pen.setWidth(0)
            p.setPen(pen)
            x = gx_start
            while x <= x_max:
                sx = self.world_to_screen(x, 0).x()
                p.drawLine(int(sx), 0, int(sx), self.height())
                x += gs
            y = gy_start
            while y <= y_max:
                sy = self.world_to_screen(0, y).y()
                p.drawLine(0, int(sy), self.width(), int(sy))
                y += gs

        # Major lines
        pen = QPen(QColor(Colors.GRID_MAJOR))
        pen.setWidth(0)
        p.setPen(pen)
        gx = math.floor(x_min / major) * major
        x = gx
        while x <= x_max:
            sx = self.world_to_screen(x, 0).x()
            p.drawLine(int(sx), 0, int(sx), self.height())
            x += major
        gy = math.floor(y_min / major) * major
        y = gy
        while y <= y_max:
            sy = self.world_to_screen(0, y).y()
            p.drawLine(0, int(sy), self.width(), int(sy))
            y += major

    def _paint_doc_border(self, p):
        if not self.document:
            return
        p1 = self.world_to_screen(0, 0)
        p2 = self.world_to_screen(self.document.width, self.document.height)

        rect = QRectF(p1.x(), p2.y(), p2.x() - p1.x(), p1.y() - p2.y())

        # Hafif gölge
        shadow = QRectF(rect.x() + 4, rect.y() + 4, rect.width(), rect.height())
        p.fillRect(shadow, QColor(0, 0, 0, 25))

        # Kağıt
        p.fillRect(rect, QColor(Colors.WHITE))
        pen = QPen(QColor(Colors.BORDER_DARK))
        pen.setWidth(1)
        p.setPen(pen)
        p.drawRect(rect)

    def _paint_axes(self, p):
        # X axis (kırmızı)
        sy = self.world_to_screen(0, 0).y()
        if 0 <= sy <= self.height():
            pen = QPen(QColor(Colors.AXIS_X))
            pen.setWidth(1)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.drawLine(0, int(sy), self.width(), int(sy))

        # Y axis (yeşil)
        sx = self.world_to_screen(0, 0).x()
        if 0 <= sx <= self.width():
            pen = QPen(QColor(Colors.AXIS_Y))
            pen.setWidth(1)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.drawLine(int(sx), 0, int(sx), self.height())

    # ── Entity çizimi ────────────────────────────────────────────────────────

    def _resolve_color(self, e: Entity, layer) -> QColor:
        if e.color == "ByLayer" or e.color == "ByBlock":
            return QColor(layer.color if layer else Colors.ENTITY_DEFAULT)
        return QColor(e.color)

    def _resolve_lineweight(self, e: Entity, layer) -> float:
        """Pixel cinsinden çizgi kalınlığı"""
        if e.lineweight < 0:    # ByLayer
            lw_mm = layer.lineweight if layer else 0.25
        else:
            lw_mm = e.lineweight
        # mm -> pixel (1mm yaklaşık 3.78px standartta)
        return max(1.0, lw_mm * 3.78)

    def _make_pen(self, e: Entity, layer) -> QPen:
        color = self._resolve_color(e, layer)
        if e.selected:
            color = QColor(Colors.SELECTION)
        pen = QPen(color)
        pen.setWidthF(self._resolve_lineweight(e, layer))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        # Linetype
        lt_name = e.linetype if e.linetype != "ByLayer" else (layer.linetype if layer else "Continuous")
        if lt_name == "Dashed":
            pen.setStyle(Qt.PenStyle.DashLine)
        elif lt_name == "Dotted":
            pen.setStyle(Qt.PenStyle.DotLine)
        elif lt_name == "DashDot":
            pen.setStyle(Qt.PenStyle.DashDotLine)
        elif lt_name == "Center":
            pen.setStyle(Qt.PenStyle.DashDotLine)
        elif lt_name == "Hidden":
            pen.setStyle(Qt.PenStyle.DashLine)

        return pen

    def _paint_entity(self, p: QPainter, e: Entity, layer):
        pen = self._make_pen(e, layer)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        if isinstance(e, Line):
            p1 = self.world_to_screen(e.x1, e.y1)
            p2 = self.world_to_screen(e.x2, e.y2)
            p.drawLine(p1, p2)

        elif isinstance(e, Circle):
            c = self.world_to_screen(e.cx, e.cy)
            r = e.r * self._zoom
            p.drawEllipse(c, r, r)

        elif isinstance(e, Arc):
            c = self.world_to_screen(e.cx, e.cy)
            r = e.r * self._zoom
            rect = QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r)
            # Qt: -16ths of a degree, CCW
            start = e.start_angle * 16
            span = ((e.end_angle - e.start_angle) % 360) * 16
            p.drawArc(rect, int(start), int(span))

        elif isinstance(e, Ellipse):
            c = self.world_to_screen(e.cx, e.cy)
            p.save()
            p.translate(c)
            p.rotate(-e.rotation)
            p.drawEllipse(QPointF(0, 0), e.rx * self._zoom, e.ry * self._zoom)
            p.restore()

        elif isinstance(e, Rect):
            corners = e._corners()
            poly = QPolygonF([self.world_to_screen(*pt) for pt in corners])
            p.drawPolygon(poly)

        elif isinstance(e, Polyline):
            if len(e.points) >= 2:
                pts = [self.world_to_screen(*pt) for pt in e.points]
                if e.closed:
                    p.drawPolygon(QPolygonF(pts))
                else:
                    p.drawPolyline(QPolygonF(pts))

        elif isinstance(e, Spline):
            sampled = e.sample(8)
            if sampled:
                pts = [self.world_to_screen(*pt) for pt in sampled]
                if e.closed:
                    p.drawPolygon(QPolygonF(pts))
                else:
                    p.drawPolyline(QPolygonF(pts))

        elif isinstance(e, Text):
            self._paint_text(p, e, pen)

        elif isinstance(e, Point):
            sp = self.world_to_screen(e.x, e.y)
            p.setBrush(QBrush(pen.color()))
            p.drawEllipse(sp, 2, 2)

        elif isinstance(e, Hatch):
            if e.boundary:
                pts = [self.world_to_screen(*pt) for pt in e.boundary]
                color = self._resolve_color(e, layer)
                color.setAlpha(80)
                p.setBrush(QBrush(color))
                p.drawPolygon(QPolygonF(pts))

        elif isinstance(e, DimLinear):
            self._paint_dim_linear(p, e, pen)

        elif isinstance(e, DimAligned):
            self._paint_dim_aligned(p, e, pen)

        elif isinstance(e, DimAngular):
            self._paint_dim_angular(p, e, pen)

        elif isinstance(e, (DimRadial, DimDiameter)):
            self._paint_dim_radial(p, e, pen)

        elif isinstance(e, XLine):
            # Sonsuz uzunlukta — ekran sınırlarında kes
            self._paint_xline(p, e, pen)

        elif isinstance(e, Ray):
            self._paint_ray(p, e, pen)

        # Selection markers
        if e.selected and not isinstance(e, (DimLinear, DimAligned, DimAngular,
                                              DimRadial, DimDiameter, XLine, Ray)):
            self._paint_grips(p, e)

    def _paint_text(self, p: QPainter, e: Text, pen: QPen):
        # Metin boyutu world birim (mm)
        font = QFont(e.font, max(6, int(e.height * self._zoom * 0.85)))
        if "bold" in e.style:
            font.setBold(True)
        if "italic" in e.style:
            font.setItalic(True)
        p.setFont(font)
        p.setPen(QPen(pen.color()))
        sp = self.world_to_screen(e.x, e.y)
        p.save()
        p.translate(sp)
        p.rotate(-e.rotation)
        p.drawText(QPointF(0, 0), e.content)
        p.restore()

    def _paint_dim_linear(self, p: QPainter, d: DimLinear, pen):
        p.setPen(pen)
        p1 = d.p1
        p2 = d.p2
        if d.direction == "horizontal":
            y = max(p1[1], p2[1]) + d.offset
            d_p1 = (p1[0], y)
            d_p2 = (p2[0], y)
        else:
            x = max(p1[0], p2[0]) + d.offset
            d_p1 = (x, p1[1])
            d_p2 = (x, p2[1])

        s1 = self.world_to_screen(*p1)
        s2 = self.world_to_screen(*p2)
        sd1 = self.world_to_screen(*d_p1)
        sd2 = self.world_to_screen(*d_p2)

        # Uzantı çizgileri
        p.drawLine(s1, sd1)
        p.drawLine(s2, sd2)
        # Boyut çizgisi
        p.drawLine(sd1, sd2)
        # Oklar
        self._draw_arrow(p, sd1, sd2, d.arrow_size * self._zoom)
        self._draw_arrow(p, sd2, sd1, d.arrow_size * self._zoom)
        # Metin
        text = d._measure_text(d.measured_value())
        mid = QPointF((sd1.x() + sd2.x()) / 2, (sd1.y() + sd2.y()) / 2)
        font = QFont("Arial", max(8, int(d.text_height * self._zoom * 0.85)))
        p.setFont(font)
        p.drawText(mid + QPointF(-len(text)*3, -3), text)

    def _paint_dim_aligned(self, p: QPainter, d: DimAligned, pen):
        p.setPen(pen)
        p1, p2 = d.p1, d.p2
        # Dik vektör
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        L = math.hypot(dx, dy)
        if L < 1e-9:
            return
        nx = -dy / L
        ny = dx / L
        d_p1 = (p1[0] + nx * d.offset, p1[1] + ny * d.offset)
        d_p2 = (p2[0] + nx * d.offset, p2[1] + ny * d.offset)

        s1 = self.world_to_screen(*p1)
        s2 = self.world_to_screen(*p2)
        sd1 = self.world_to_screen(*d_p1)
        sd2 = self.world_to_screen(*d_p2)

        p.drawLine(s1, sd1)
        p.drawLine(s2, sd2)
        p.drawLine(sd1, sd2)
        self._draw_arrow(p, sd1, sd2, d.arrow_size * self._zoom)
        self._draw_arrow(p, sd2, sd1, d.arrow_size * self._zoom)

        text = d._measure_text(d.measured_value())
        mid = QPointF((sd1.x() + sd2.x()) / 2, (sd1.y() + sd2.y()) / 2)
        font = QFont("Arial", max(8, int(d.text_height * self._zoom * 0.85)))
        p.setFont(font)
        p.drawText(mid + QPointF(-len(text)*3, -3), text)

    def _paint_dim_angular(self, p: QPainter, d: DimAngular, pen):
        p.setPen(pen)
        v = self.world_to_screen(*d.vertex)
        r = d.radius * self._zoom
        a1 = math.degrees(math.atan2(d.p1[1] - d.vertex[1], d.p1[0] - d.vertex[0]))
        a2 = math.degrees(math.atan2(d.p2[1] - d.vertex[1], d.p2[0] - d.vertex[0]))

        rect = QRectF(v.x() - r, v.y() - r, 2 * r, 2 * r)
        p.drawArc(rect, int(a1 * 16), int((a2 - a1) * 16))
        # Uzantı çizgileri
        p.drawLine(v, self.world_to_screen(*d.p1))
        p.drawLine(v, self.world_to_screen(*d.p2))

        text = d._measure_text(d.measured_value())
        mid_a = (a1 + a2) / 2
        mr = math.radians(mid_a)
        tx = v.x() + r * math.cos(mr)
        ty = v.y() - r * math.sin(mr)
        font = QFont("Arial", max(8, int(d.text_height * self._zoom * 0.85)))
        p.setFont(font)
        p.drawText(QPointF(tx, ty), text)

    def _paint_dim_radial(self, p: QPainter, d, pen):
        p.setPen(pen)
        c = self.world_to_screen(*d.center)
        e_pt = self.world_to_screen(*d.point)
        p.drawLine(c, e_pt)
        self._draw_arrow(p, c, e_pt, d.arrow_size * self._zoom)
        text = d._measure_text(d.measured_value())
        mid = QPointF((c.x() + e_pt.x()) / 2, (c.y() + e_pt.y()) / 2)
        font = QFont("Arial", max(8, int(d.text_height * self._zoom * 0.85)))
        p.setFont(font)
        p.drawText(mid + QPointF(5, -3), text)

    def _paint_xline(self, p: QPainter, e: XLine, pen):
        p.setPen(pen)
        rad = math.radians(e.angle)
        # Ekran sınırlarına kadar uzat
        far = max(self.width(), self.height()) / self._zoom * 2
        x1 = e.base[0] - far * math.cos(rad)
        y1 = e.base[1] - far * math.sin(rad)
        x2 = e.base[0] + far * math.cos(rad)
        y2 = e.base[1] + far * math.sin(rad)
        p.drawLine(self.world_to_screen(x1, y1),
                    self.world_to_screen(x2, y2))

    def _paint_ray(self, p: QPainter, e: Ray, pen):
        p.setPen(pen)
        rad = math.radians(e.angle)
        far = max(self.width(), self.height()) / self._zoom * 2
        x2 = e.base[0] + far * math.cos(rad)
        y2 = e.base[1] + far * math.sin(rad)
        p.drawLine(self.world_to_screen(*e.base),
                    self.world_to_screen(x2, y2))

    def _draw_arrow(self, p: QPainter, tail: QPointF, tip: QPointF, size: float):
        size = max(6.0, min(20.0, size))
        dx = tip.x() - tail.x()
        dy = tip.y() - tail.y()
        L = math.hypot(dx, dy)
        if L < 1e-9:
            return
        ux, uy = dx / L, dy / L
        # Dik
        px, py = -uy, ux
        b = QPointF(tip.x() - ux * size, tip.y() - uy * size)
        l = QPointF(b.x() + px * size * 0.4, b.y() + py * size * 0.4)
        r = QPointF(b.x() - px * size * 0.4, b.y() - py * size * 0.4)
        path = QPainterPath()
        path.moveTo(tip)
        path.lineTo(l)
        path.lineTo(r)
        path.closeSubpath()
        p.fillPath(path, QBrush(p.pen().color()))

    def _paint_grips(self, p: QPainter, e: Entity):
        """Seçilmiş entity için grip noktaları"""
        p.setPen(QPen(QColor(Colors.SELECTION)))
        p.setBrush(QBrush(QColor(Colors.SELECTION_FILL)))
        for stype, x, y in e.snap_points():
            sp = self.world_to_screen(x, y)
            p.drawRect(QRectF(sp.x() - 3, sp.y() - 3, 6, 6))

    # ── Önizleme ──────────────────────────────────────────────────────────────

    def _paint_preview(self, p: QPainter):
        if not self._tool_state.points:
            return

        pen = QPen(QColor(Colors.PREVIEW_COLOR))
        pen.setWidth(1)
        pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        last_pt = self._tool_state.points[-1]
        cursor = self._cursor_world

        t = self._tool

        if t == DrawTool.LINE:
            s1 = self.world_to_screen(*last_pt)
            s2 = self.world_to_screen(*cursor)
            p.drawLine(s1, s2)

        elif t == DrawTool.RECT and len(self._tool_state.points) == 1:
            x = min(last_pt[0], cursor[0])
            y = min(last_pt[1], cursor[1])
            w = abs(cursor[0] - last_pt[0])
            h = abs(cursor[1] - last_pt[1])
            p1 = self.world_to_screen(x, y + h)
            p2 = self.world_to_screen(x + w, y)
            p.drawRect(QRectF(p1.x(), p1.y(), p2.x() - p1.x(), p2.y() - p1.y()))

        elif t == DrawTool.CIRCLE_CR and len(self._tool_state.points) == 1:
            r = geo.distance(last_pt, cursor)
            c = self.world_to_screen(*last_pt)
            p.drawEllipse(c, r * self._zoom, r * self._zoom)
            # radius çizgisi
            p.drawLine(c, self.world_to_screen(*cursor))

        elif t == DrawTool.CIRCLE_2P and len(self._tool_state.points) == 1:
            cx = (last_pt[0] + cursor[0]) / 2
            cy = (last_pt[1] + cursor[1]) / 2
            r = geo.distance(last_pt, cursor) / 2
            c = self.world_to_screen(cx, cy)
            p.drawEllipse(c, r * self._zoom, r * self._zoom)

        elif t == DrawTool.POLYLINE:
            pts = [self.world_to_screen(*pt) for pt in self._tool_state.points]
            pts.append(self.world_to_screen(*cursor))
            p.drawPolyline(QPolygonF(pts))

        elif t == DrawTool.SPLINE:
            sp = Spline(control_points=self._tool_state.points + [cursor])
            sampled = sp.sample(8)
            if sampled:
                pts = [self.world_to_screen(*pt) for pt in sampled]
                p.drawPolyline(QPolygonF(pts))

        elif t == DrawTool.ARC_3P:
            if len(self._tool_state.points) == 1:
                p.drawLine(self.world_to_screen(*last_pt),
                           self.world_to_screen(*cursor))
            elif len(self._tool_state.points) == 2:
                arc = self._arc_through_3p(self._tool_state.points[0],
                                            self._tool_state.points[1], cursor)
                if arc:
                    c = self.world_to_screen(arc.cx, arc.cy)
                    r = arc.r * self._zoom
                    rect = QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r)
                    span = ((arc.end_angle - arc.start_angle) % 360) * 16
                    p.drawArc(rect, int(arc.start_angle * 16), int(span))

        elif t == DrawTool.MOVE and len(self._tool_state.points) == 1:
            sel = self.document.selected_entities()
            if sel:
                base = self._tool_state.points[0]
                dx = cursor[0] - base[0]
                dy = cursor[1] - base[1]
                p.save()
                # Translate transform
                self._paint_drag_preview_with_offset(p, sel, dx, dy)
                p.restore()

    def _paint_drag_preview(self, p: QPainter):
        if not self.document or not self._drag_start_world:
            return
        sel = self.document.selected_entities()
        if not sel:
            return
        dx = self._cursor_world[0] - self._drag_start_world[0]
        dy = self._cursor_world[1] - self._drag_start_world[1]
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return
        self._paint_drag_preview_with_offset(p, sel, dx, dy)

    def _paint_drag_preview_with_offset(self, p, entities, dx, dy):
        pen = QPen(QColor(Colors.PREVIEW_COLOR))
        pen.setWidth(1)
        pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        for e in entities:
            bb = e.bbox()
            x1, y1, x2, y2 = bb
            p1 = self.world_to_screen(x1 + dx, y2 + dy)
            p2 = self.world_to_screen(x2 + dx, y1 + dy)
            p.drawRect(QRectF(p1.x(), p1.y(), p2.x() - p1.x(), p2.y() - p1.y()))

    def _paint_selection_rect(self, p: QPainter):
        x1, y1, x2, y2 = self._selection_rect
        s1 = self.world_to_screen(x1, y1)
        s2 = self.world_to_screen(x2, y2)
        rect = QRectF(s1.x(), s2.y() if s2.y() < s1.y() else s1.y(),
                      abs(s2.x() - s1.x()), abs(s2.y() - s1.y()))

        if self._is_window_select:
            color = QColor(Colors.SELECTION)
            fill = QColor(37, 99, 235, 30)
        else:
            color = QColor(Colors.SUCCESS)
            fill = QColor(22, 163, 74, 30)

        pen = QPen(color)
        pen.setWidth(1)
        if not self._is_window_select:
            pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.setBrush(QBrush(fill))
        p.drawRect(rect)

    def _paint_snap_marker(self, p: QPainter, hit: SnapHit):
        sp = self.world_to_screen(hit.x, hit.y)
        size = 10
        color = QColor(Colors.OSNAP_COLOR)
        pen = QPen(color)
        pen.setWidth(2)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        if hit.type == "endpoint":
            p.drawRect(QRectF(sp.x() - size/2, sp.y() - size/2, size, size))
        elif hit.type == "midpoint":
            path = QPainterPath()
            path.moveTo(sp.x(), sp.y() - size/2)
            path.lineTo(sp.x() + size/2, sp.y() + size/2)
            path.lineTo(sp.x() - size/2, sp.y() + size/2)
            path.closeSubpath()
            p.drawPath(path)
        elif hit.type == "center":
            p.drawEllipse(sp, size/2, size/2)
        elif hit.type == "intersection":
            p.drawLine(QPointF(sp.x() - size/2, sp.y() - size/2),
                       QPointF(sp.x() + size/2, sp.y() + size/2))
            p.drawLine(QPointF(sp.x() - size/2, sp.y() + size/2),
                       QPointF(sp.x() + size/2, sp.y() - size/2))
        elif hit.type == "perpendicular":
            p.drawLine(QPointF(sp.x() - size/2, sp.y() - size/2),
                       QPointF(sp.x() + size/2, sp.y() - size/2))
            p.drawLine(QPointF(sp.x() - size/2, sp.y() - size/2),
                       QPointF(sp.x() - size/2, sp.y() + size/2))
        elif hit.type == "tangent":
            p.drawEllipse(sp, size/2, size/2)
            p.drawLine(QPointF(sp.x() - size, sp.y()),
                       QPointF(sp.x() + size, sp.y()))
        elif hit.type == "quadrant":
            path = QPainterPath()
            path.moveTo(sp.x(), sp.y() - size/2)
            path.lineTo(sp.x() + size/2, sp.y())
            path.lineTo(sp.x(), sp.y() + size/2)
            path.lineTo(sp.x() - size/2, sp.y())
            path.closeSubpath()
            p.drawPath(path)
        else:
            p.drawEllipse(sp, 4, 4)

    def _paint_cursor_cross(self, p: QPainter):
        if not self.hasFocus():
            return
        pos = self.mapFromGlobal(self.cursor().pos())
        if pos.x() < 0 or pos.x() > self.width() or pos.y() < 0 or pos.y() > self.height():
            return
        pen = QPen(QColor(Colors.G_500))
        pen.setWidth(0)
        p.setPen(pen)
        size = 12
        p.drawLine(pos.x() - size, pos.y(), pos.x() + size, pos.y())
        p.drawLine(pos.x(), pos.y() - size, pos.x(), pos.y() + size)
