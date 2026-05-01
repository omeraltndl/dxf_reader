"""
Özellikler Paneli — AutoCAD Properties Palette tarzı.
Çoklu seçim destekli; ortak özellikler düzenlenebilir, farklı olanlar "*Çeşitli*".
"""

import math
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame,
    QDoubleSpinBox, QLineEdit, QComboBox, QScrollArea, QPushButton,
    QColorDialog, QCheckBox,
)

from app.models import (
    Document, Entity, Line, Rect, Circle, Arc, Polyline, Text, Ellipse,
    Spline, Point, MText, STANDARD_LINETYPES,
)
from app.ui.theme import Colors
from app.ui.icons import entity_icon, entity_name


VARIES = "*Çeşitli*"


class PropertiesPanel(QWidget):
    property_changed = pyqtSignal(list, str, object)  # entity_ids, attr, value

    def __init__(self, parent=None):
        super().__init__(parent)
        self.document = None
        self._current_entities = []
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Üst banner — seçim özeti
        self._banner = QFrame()
        self._banner.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_PANEL};
                border-bottom: 1px solid {Colors.BORDER};
            }}
        """)
        self._banner.setFixedHeight(50)
        bl = QHBoxLayout(self._banner)
        bl.setContentsMargins(14, 8, 14, 8)
        bl.setSpacing(10)

        self._type_icon = QLabel("—")
        self._type_icon.setFixedSize(28, 28)
        self._type_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._type_icon.setStyleSheet(f"""
            background-color: {Colors.G_100};
            border: 1px solid {Colors.BORDER};
            border-radius: 4px;
            color: {Colors.TEXT_PRIMARY};
            font-size: 14px;
            font-weight: 600;
        """)
        bl.addWidget(self._type_icon)

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        self._type_name = QLabel("Seçim yok")
        self._type_name.setStyleSheet(f"""
            color: {Colors.TEXT_PRIMARY};
            font-size: 13px;
            font-weight: 600;
            background: transparent;
        """)
        title_box.addWidget(self._type_name)

        self._type_id = QLabel("")
        self._type_id.setStyleSheet(f"""
            color: {Colors.TEXT_TERTIARY};
            font-size: 10px;
            font-family: 'SF Mono', 'Consolas', monospace;
            background: transparent;
        """)
        title_box.addWidget(self._type_id)

        bl.addLayout(title_box, 1)
        layout.addWidget(self._banner)

        # Scroll içerik
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"background-color: {Colors.BG_PANEL};")

        self._content = QWidget()
        self._content.setStyleSheet(f"background-color: {Colors.BG_PANEL};")
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(10, 10, 10, 10)
        self._content_layout.setSpacing(10)

        scroll.setWidget(self._content)
        layout.addWidget(scroll, 1)

        self._show_empty()

    def _clear(self):
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

    def _show_empty(self):
        self._clear()
        self._type_icon.setText("—")
        self._type_name.setText("Seçim yok")
        self._type_id.setText("")

        msg = QLabel(
            "Bir nesne seç → özelliklerini düzenle.\n\n"
            "Birden fazla seçili nesnede ortak özellikler düzenlenebilir."
        )
        msg.setStyleSheet(f"""
            color: {Colors.TEXT_TERTIARY};
            font-size: 12px;
            padding: 30px 12px;
            background: transparent;
            border: none;
        """)
        msg.setWordWrap(True)
        msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._content_layout.addWidget(msg)
        self._content_layout.addStretch()

    def set_document(self, doc):
        self.document = doc
        self.refresh_selection()

    def refresh_selection(self):
        if not self.document:
            self._show_empty()
            return
        sel = self.document.selected_entities()
        if not sel:
            self._current_entities = []
            self._show_empty()
        else:
            self._current_entities = sel
            self._show_entities(sel)

    def _show_entities(self, entities):
        self._clear()

        if len(entities) == 1:
            e = entities[0]
            self._type_icon.setText(entity_icon(e.kind.value))
            self._type_name.setText(entity_name(e.kind.value))
            self._type_id.setText(f"#{e.id}")
        else:
            kinds = set(e.kind.value for e in entities)
            if len(kinds) == 1:
                k = next(iter(kinds))
                self._type_icon.setText(entity_icon(k))
                self._type_name.setText(f"{entity_name(k)} ({len(entities)})")
            else:
                self._type_icon.setText("⊞")
                self._type_name.setText(f"{len(entities)} nesne")
            self._type_id.setText("Çoklu seçim")

        # ── Ortak: Genel ──
        sec = self._make_section("Genel")
        grid = self._make_grid()

        grid.addWidget(self._field_label("Renk"), 0, 0)
        grid.addWidget(self._make_color_field(entities), 0, 1)

        grid.addWidget(self._field_label("Katman"), 1, 0)
        grid.addWidget(self._make_layer_combo(entities), 1, 1)

        grid.addWidget(self._field_label("Çizgi Tipi"), 2, 0)
        grid.addWidget(self._make_linetype_combo(entities), 2, 1)

        grid.addWidget(self._field_label("Kalınlık"), 3, 0)
        grid.addWidget(self._make_lineweight_field(entities), 3, 1)

        sec.layout().addLayout(grid)
        self._content_layout.addWidget(sec)

        # ── Geometri ──
        if len(entities) == 1:
            self._add_geometry_section(entities[0])

        # ── Ölçüler ──
        if len(entities) == 1:
            self._add_measurements_section(entities[0])

        self._content_layout.addStretch()

    # ── Bölüm yapıcılar ──────────────────────────────────────────────────────

    def _make_section(self, title: str) -> QFrame:
        sec = QFrame()
        sec.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.WHITE};
                border: 1px solid {Colors.BORDER};
                border-radius: 4px;
            }}
        """)
        v = QVBoxLayout(sec)
        v.setContentsMargins(10, 8, 10, 10)
        v.setSpacing(4)

        title_lbl = QLabel(title.upper())
        title_lbl.setStyleSheet(f"""
            color: {Colors.TEXT_TERTIARY};
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 0.8px;
            background: transparent;
            border: none;
            padding-bottom: 2px;
        """)
        v.addWidget(title_lbl)
        return sec

    def _make_grid(self) -> QGridLayout:
        g = QGridLayout()
        g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(4)
        g.setColumnStretch(1, 1)
        return g

    def _field_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"""
            color: {Colors.TEXT_SECONDARY};
            font-size: 11px;
            background: transparent;
            border: none;
        """)
        return lbl

    # ── Özel alanlar ─────────────────────────────────────────────────────────

    def _make_color_field(self, entities) -> QPushButton:
        colors = set(e.color for e in entities)
        btn = QPushButton()
        btn.setFixedHeight(24)
        if len(colors) == 1:
            c = next(iter(colors))
            self._update_color_btn(btn, c)
            btn.clicked.connect(lambda: self._pick_color(entities, btn))
        else:
            btn.setText(VARIES)
            btn.setStyleSheet(f"""
                QPushButton {{ background-color: {Colors.WHITE};
                                 border: 1px solid {Colors.BORDER_DARK};
                                 border-radius: 3px; color: {Colors.TEXT_TERTIARY};
                                 font-style: italic; font-size: 11px; }}
            """)
            btn.clicked.connect(lambda: self._pick_color(entities, btn))
        return btn

    def _update_color_btn(self, btn, color):
        if color == "ByLayer":
            btn.setText("Katmandan")
            btn.setStyleSheet(f"""
                QPushButton {{ background-color: {Colors.WHITE};
                                 border: 1px solid {Colors.BORDER_DARK};
                                 border-radius: 3px; color: {Colors.TEXT_PRIMARY};
                                 font-size: 11px; }}
            """)
        else:
            c = QColor(color)
            r, g, b = c.red(), c.green(), c.blue()
            text_c = "#FFFFFF" if (0.299*r + 0.587*g + 0.114*b) < 130 else Colors.TEXT_PRIMARY
            btn.setText(color.upper())
            btn.setStyleSheet(f"""
                QPushButton {{ background-color: {color}; color: {text_c};
                                 border: 1px solid {Colors.BORDER_DARK};
                                 border-radius: 3px; font-family: 'SF Mono', monospace;
                                 font-size: 10px; font-weight: 600; }}
            """)

    def _pick_color(self, entities, btn):
        first_color = entities[0].color
        if first_color == "ByLayer":
            first_color = "#000000"
        c = QColorDialog.getColor(QColor(first_color), self, "Renk")
        if c.isValid():
            ids = [e.id for e in entities]
            self.property_changed.emit(ids, "color", c.name())
            self._update_color_btn(btn, c.name())

    def _make_layer_combo(self, entities):
        c = QComboBox()
        if self.document:
            for n in self.document.layers.keys():
                c.addItem(n)
        layers = set(e.layer for e in entities)
        if len(layers) == 1:
            c.setCurrentText(next(iter(layers)))
        else:
            c.setEditable(True)
            c.lineEdit().setText(VARIES)
            c.setEditable(False)
        c.currentTextChanged.connect(
            lambda txt: self.property_changed.emit([e.id for e in entities], "layer", txt)
        )
        return c

    def _make_linetype_combo(self, entities):
        c = QComboBox()
        c.addItem("ByLayer")
        for n in STANDARD_LINETYPES.keys():
            c.addItem(n)
        types = set(e.linetype for e in entities)
        if len(types) == 1:
            c.setCurrentText(next(iter(types)))
        c.currentTextChanged.connect(
            lambda txt: self.property_changed.emit([e.id for e in entities], "linetype", txt)
        )
        return c

    def _make_lineweight_field(self, entities):
        s = QDoubleSpinBox()
        s.setRange(-1.0, 5.0)
        s.setSingleStep(0.05)
        s.setDecimals(2)
        s.setSpecialValueText("Katmandan")
        weights = set(e.lineweight for e in entities)
        if len(weights) == 1:
            s.setValue(next(iter(weights)))
        s.editingFinished.connect(
            lambda: self.property_changed.emit([e.id for e in entities], "lineweight", s.value())
        )
        return s

    def _add_geometry_section(self, e):
        sec = self._make_section("Geometri")
        g = self._make_grid()

        if isinstance(e, Line):
            g.addWidget(self._field_label("Başlangıç X"), 0, 0)
            g.addWidget(self._make_spin(e, "x1", -1e7, 1e7, 1.0), 0, 1)
            g.addWidget(self._field_label("Başlangıç Y"), 1, 0)
            g.addWidget(self._make_spin(e, "y1", -1e7, 1e7, 1.0), 1, 1)
            g.addWidget(self._field_label("Bitiş X"), 2, 0)
            g.addWidget(self._make_spin(e, "x2", -1e7, 1e7, 1.0), 2, 1)
            g.addWidget(self._field_label("Bitiş Y"), 3, 0)
            g.addWidget(self._make_spin(e, "y2", -1e7, 1e7, 1.0), 3, 1)

        elif isinstance(e, Rect):
            g.addWidget(self._field_label("X"), 0, 0)
            g.addWidget(self._make_spin(e, "x", -1e7, 1e7, 1.0), 0, 1)
            g.addWidget(self._field_label("Y"), 1, 0)
            g.addWidget(self._make_spin(e, "y", -1e7, 1e7, 1.0), 1, 1)
            g.addWidget(self._field_label("Genişlik"), 2, 0)
            g.addWidget(self._make_spin(e, "w", 0.001, 1e7, 1.0), 2, 1)
            g.addWidget(self._field_label("Yükseklik"), 3, 0)
            g.addWidget(self._make_spin(e, "h", 0.001, 1e7, 1.0), 3, 1)
            g.addWidget(self._field_label("Açı"), 4, 0)
            g.addWidget(self._make_spin(e, "rotation", -360, 360, 1.0, "°"), 4, 1)

        elif isinstance(e, Circle):
            g.addWidget(self._field_label("Merkez X"), 0, 0)
            g.addWidget(self._make_spin(e, "cx", -1e7, 1e7, 1.0), 0, 1)
            g.addWidget(self._field_label("Merkez Y"), 1, 0)
            g.addWidget(self._make_spin(e, "cy", -1e7, 1e7, 1.0), 1, 1)
            g.addWidget(self._field_label("Yarıçap"), 2, 0)
            g.addWidget(self._make_spin(e, "r", 0.001, 1e7, 1.0), 2, 1)

        elif isinstance(e, Arc):
            g.addWidget(self._field_label("Merkez X"), 0, 0)
            g.addWidget(self._make_spin(e, "cx", -1e7, 1e7, 1.0), 0, 1)
            g.addWidget(self._field_label("Merkez Y"), 1, 0)
            g.addWidget(self._make_spin(e, "cy", -1e7, 1e7, 1.0), 1, 1)
            g.addWidget(self._field_label("Yarıçap"), 2, 0)
            g.addWidget(self._make_spin(e, "r", 0.001, 1e7, 1.0), 2, 1)
            g.addWidget(self._field_label("Başlangıç"), 3, 0)
            g.addWidget(self._make_spin(e, "start_angle", 0, 360, 5.0, "°"), 3, 1)
            g.addWidget(self._field_label("Bitiş"), 4, 0)
            g.addWidget(self._make_spin(e, "end_angle", 0, 360, 5.0, "°"), 4, 1)

        elif isinstance(e, Ellipse):
            g.addWidget(self._field_label("Merkez X"), 0, 0)
            g.addWidget(self._make_spin(e, "cx", -1e7, 1e7, 1.0), 0, 1)
            g.addWidget(self._field_label("Merkez Y"), 1, 0)
            g.addWidget(self._make_spin(e, "cy", -1e7, 1e7, 1.0), 1, 1)
            g.addWidget(self._field_label("Ana eksen"), 2, 0)
            g.addWidget(self._make_spin(e, "rx", 0.001, 1e7, 1.0), 2, 1)
            g.addWidget(self._field_label("Tali eksen"), 3, 0)
            g.addWidget(self._make_spin(e, "ry", 0.001, 1e7, 1.0), 3, 1)
            g.addWidget(self._field_label("Açı"), 4, 0)
            g.addWidget(self._make_spin(e, "rotation", -360, 360, 1.0, "°"), 4, 1)

        elif isinstance(e, Polyline):
            info = QLabel(f"<b>{len(e.points)}</b> nokta")
            info.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; padding: 2px 0;")
            g.addWidget(info, 0, 0, 1, 2)

            cb = QCheckBox("Kapalı")
            cb.setChecked(e.closed)
            cb.toggled.connect(
                lambda v: self.property_changed.emit([e.id], "closed", v))
            g.addWidget(cb, 1, 0, 1, 2)

        elif isinstance(e, Text) or isinstance(e, MText):
            g.addWidget(self._field_label("İçerik"), 0, 0)
            edit = QLineEdit(e.content)
            edit.editingFinished.connect(
                lambda: self.property_changed.emit([e.id], "content", edit.text()))
            g.addWidget(edit, 0, 1)

            g.addWidget(self._field_label("X"), 1, 0)
            g.addWidget(self._make_spin(e, "x", -1e7, 1e7, 1.0), 1, 1)
            g.addWidget(self._field_label("Y"), 2, 0)
            g.addWidget(self._make_spin(e, "y", -1e7, 1e7, 1.0), 2, 1)
            g.addWidget(self._field_label("Boyut"), 3, 0)
            g.addWidget(self._make_spin(e, "height", 0.1, 500, 1.0), 3, 1)
            g.addWidget(self._field_label("Açı"), 4, 0)
            g.addWidget(self._make_spin(e, "rotation", -360, 360, 1.0, "°"), 4, 1)

        elif isinstance(e, Point):
            g.addWidget(self._field_label("X"), 0, 0)
            g.addWidget(self._make_spin(e, "x", -1e7, 1e7, 1.0), 0, 1)
            g.addWidget(self._field_label("Y"), 1, 0)
            g.addWidget(self._make_spin(e, "y", -1e7, 1e7, 1.0), 1, 1)

        else:
            info = QLabel(f"<i>{e.kind.value}</i>")
            g.addWidget(info, 0, 0, 1, 2)

        sec.layout().addLayout(g)
        self._content_layout.addWidget(sec)

    def _make_spin(self, e, attr, lo, hi, step, suffix=" mm", decimals=2):
        s = QDoubleSpinBox()
        s.setRange(lo, hi)
        s.setSingleStep(step)
        s.setDecimals(decimals)
        s.setSuffix(suffix)
        s.setValue(getattr(e, attr))
        s.setKeyboardTracking(False)
        s.editingFinished.connect(
            lambda: self.property_changed.emit([e.id], attr, s.value()))
        return s

    def _add_measurements_section(self, e):
        sec = self._make_section("Ölçüler")
        bb = e.bbox()
        rows = [
            ("Genişlik", f"{bb[2] - bb[0]:.2f} mm"),
            ("Yükseklik", f"{bb[3] - bb[1]:.2f} mm"),
        ]
        if isinstance(e, Line):
            rows.append(("Uzunluk", f"{e.length():.2f} mm"))
            rows.append(("Açı", f"{e.angle():.1f}°"))
        elif isinstance(e, Circle):
            rows.append(("Çevre", f"{2*math.pi*e.r:.2f} mm"))
            rows.append(("Alan", f"{math.pi*e.r*e.r:.2f} mm²"))
        elif isinstance(e, Arc):
            arc_len = e.r * math.radians((e.end_angle - e.start_angle) % 360)
            rows.append(("Yay uzunluğu", f"{arc_len:.2f} mm"))
        elif isinstance(e, Rect):
            rows.append(("Çevre", f"{e.perimeter:.2f} mm"))
            rows.append(("Alan", f"{e.area:.2f} mm²"))
        elif isinstance(e, Polyline) and e.closed:
            rows.append(("Çevre", f"{e.length:.2f} mm"))
            rows.append(("Alan", f"{e.area:.2f} mm²"))

        for label, value in rows:
            row = QHBoxLayout()
            l = QLabel(label)
            l.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 11px; "
                             f"background: transparent; border: none;")
            v = QLabel(value)
            v.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 11px; "
                             f"font-family: 'SF Mono', 'Consolas', monospace; "
                             f"font-weight: 600; background: transparent; border: none;")
            row.addWidget(l)
            row.addStretch()
            row.addWidget(v)
            wrap = QWidget()
            wrap.setLayout(row)
            wrap.setStyleSheet("background: transparent;")
            sec.layout().addWidget(wrap)

        self._content_layout.addWidget(sec)
