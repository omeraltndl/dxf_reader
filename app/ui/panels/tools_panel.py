"""
Sol Araç Paneli
Koyu sidebar — tüm çizim/modify araçları kategori bazlı.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QSizePolicy, QScrollArea, QPushButton,
)
from PyQt6.QtCore import Qt, pyqtSignal

from app.models import DrawTool
from app.ui.theme import Colors
from app.ui.icons import tool_icon
from app.ui.shortcuts import Shortcuts


class ToolButton(QFrame):
    clicked = pyqtSignal()

    def __init__(self, icon: str, label: str, tool: DrawTool,
                 shortcut: str = "", parent=None):
        super().__init__(parent)
        self.tool = tool
        self._checked = False
        self.setObjectName("ToolButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(8)

        self._icon = QLabel(icon)
        self._icon.setFixedWidth(16)
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._icon)

        self._label = QLabel(label)
        layout.addWidget(self._label)
        layout.addStretch()

        if shortcut:
            self._sc = QLabel(shortcut)
            self._sc.setStyleSheet(f"""
                color: {Colors.G_500};
                font-size: 10px;
                font-family: 'SF Mono', 'Consolas', monospace;
                background: transparent; border: none;
            """)
            layout.addWidget(self._sc)

        self._apply_style()

    def _apply_style(self):
        if self._checked:
            self.setStyleSheet(f"""
                #ToolButton {{
                    background-color: {Colors.SIDEBAR_ACTIVE};
                    border: 1px solid {Colors.G_700};
                    border-radius: 3px;
                }}
            """)
            self._icon.setStyleSheet(
                f"font-size: 13px; background: transparent; border: none; color: {Colors.WHITE};"
            )
            self._label.setStyleSheet(
                f"font-size: 11px; font-weight: 600; background: transparent; "
                f"border: none; color: {Colors.WHITE};"
            )
        else:
            self.setStyleSheet(f"""
                #ToolButton {{
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 3px;
                }}
                #ToolButton:hover {{ background-color: {Colors.SIDEBAR_HOVER}; }}
            """)
            self._icon.setStyleSheet(
                f"font-size: 13px; background: transparent; border: none; color: {Colors.G_400};"
            )
            self._label.setStyleSheet(
                f"font-size: 11px; font-weight: 500; background: transparent; "
                f"border: none; color: {Colors.SIDEBAR_TEXT};"
            )

    def setChecked(self, checked: bool):
        if self._checked != checked:
            self._checked = checked
            self._apply_style()

    def isChecked(self):
        return self._checked

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(ev)


class ToolsPanel(QWidget):
    tool_selected = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(220)
        self.setStyleSheet(f"""
            #sidebar {{
                background-color: {Colors.BG_SIDEBAR};
                border-right: 1px solid {Colors.SIDEBAR_BORDER};
            }}
        """)
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setStyleSheet(f"background: {Colors.BG_SIDEBAR};")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(2)

        self._buttons = {}

        # Section 1: Seç & Pan
        layout.addWidget(self._section_header("İŞARETÇİ"))
        self._add_tool(layout, tool_icon(DrawTool.SELECT), "Seç", DrawTool.SELECT, "S")

        # Section 2: Çizim
        layout.addSpacing(10)
        layout.addWidget(self._section_header("ÇİZİM"))
        self._add_tool(layout, tool_icon(DrawTool.LINE),     "Çizgi",       DrawTool.LINE, "L")
        self._add_tool(layout, tool_icon(DrawTool.RECT),     "Dikdörtgen",  DrawTool.RECT, "R")
        self._add_tool(layout, tool_icon(DrawTool.POLYGON),  "Çokgen",      DrawTool.POLYGON, "G")
        self._add_tool(layout, tool_icon(DrawTool.CIRCLE_CR),"Daire",       DrawTool.CIRCLE_CR, "C")
        self._add_tool(layout, tool_icon(DrawTool.CIRCLE_3P),"Daire (3P)",  DrawTool.CIRCLE_3P)
        self._add_tool(layout, tool_icon(DrawTool.ELLIPSE),  "Elips",       DrawTool.ELLIPSE, "E")
        self._add_tool(layout, tool_icon(DrawTool.ARC_3P),   "Yay (3P)",    DrawTool.ARC_3P, "A")
        self._add_tool(layout, tool_icon(DrawTool.ARC_CSE),  "Yay (M-B-S)", DrawTool.ARC_CSE)
        self._add_tool(layout, tool_icon(DrawTool.POLYLINE), "Polyline",    DrawTool.POLYLINE, "P")
        self._add_tool(layout, tool_icon(DrawTool.SPLINE),   "Spline",      DrawTool.SPLINE, "K")

        # Section 3: Yardımcı çizim
        layout.addSpacing(10)
        layout.addWidget(self._section_header("YARDIMCI"))
        self._add_tool(layout, tool_icon(DrawTool.POINT), "Nokta",      DrawTool.POINT)
        self._add_tool(layout, tool_icon(DrawTool.XLINE), "Sonsuz Çiz.", DrawTool.XLINE, "X")
        self._add_tool(layout, tool_icon(DrawTool.RAY),   "Işın",       DrawTool.RAY)
        self._add_tool(layout, tool_icon(DrawTool.HATCH), "Tarama",     DrawTool.HATCH, "H")

        # Section 4: Metin
        layout.addSpacing(10)
        layout.addWidget(self._section_header("METİN"))
        self._add_tool(layout, tool_icon(DrawTool.TEXT),  "Metin",        DrawTool.TEXT, "T")
        self._add_tool(layout, tool_icon(DrawTool.MTEXT), "Çoklu Metin",  DrawTool.MTEXT)

        # Section 5: Modify
        layout.addSpacing(10)
        layout.addWidget(self._section_header("DÜZENLE"))
        self._add_tool(layout, tool_icon(DrawTool.MOVE),    "Taşı",     DrawTool.MOVE, "M")
        self._add_tool(layout, tool_icon(DrawTool.COPY),    "Kopyala",  DrawTool.COPY)
        self._add_tool(layout, tool_icon(DrawTool.ROTATE),  "Döndür",   DrawTool.ROTATE)
        self._add_tool(layout, tool_icon(DrawTool.SCALE),   "Ölçekle",  DrawTool.SCALE)
        self._add_tool(layout, tool_icon(DrawTool.MIRROR),  "Aynala",   DrawTool.MIRROR)
        self._add_tool(layout, tool_icon(DrawTool.OFFSET),  "Offset",   DrawTool.OFFSET, "O")
        self._add_tool(layout, tool_icon(DrawTool.TRIM),    "Kırp",     DrawTool.TRIM)
        self._add_tool(layout, tool_icon(DrawTool.EXTEND),  "Uzat",     DrawTool.EXTEND)
        self._add_tool(layout, tool_icon(DrawTool.FILLET),  "Yuvarla",  DrawTool.FILLET, "F")
        self._add_tool(layout, tool_icon(DrawTool.CHAMFER), "Eğ",       DrawTool.CHAMFER)

        # Section 6: Boyutlandırma
        layout.addSpacing(10)
        layout.addWidget(self._section_header("BOYUT"))
        self._add_tool(layout, tool_icon(DrawTool.DIM_LINEAR),  "Doğrusal",  DrawTool.DIM_LINEAR, "D")
        self._add_tool(layout, tool_icon(DrawTool.DIM_ALIGNED), "Eğik",      DrawTool.DIM_ALIGNED)
        self._add_tool(layout, tool_icon(DrawTool.DIM_ANGULAR), "Açı",       DrawTool.DIM_ANGULAR)
        self._add_tool(layout, tool_icon(DrawTool.DIM_RADIAL),  "Yarıçap",   DrawTool.DIM_RADIAL)
        self._add_tool(layout, tool_icon(DrawTool.DIM_DIAMETER),"Çap",       DrawTool.DIM_DIAMETER)

        layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        self._buttons[DrawTool.SELECT].setChecked(True)

    def _section_header(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"""
            color: {Colors.G_500};
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1px;
            background: transparent;
            border: none;
            padding: 4px 10px 4px 10px;
        """)
        return lbl

    def _add_tool(self, layout, icon: str, label: str, tool: DrawTool, key: str = ""):
        btn = ToolButton(icon, label, tool, key)
        btn.clicked.connect(lambda b=btn: self._on_clicked(b))
        self._buttons[tool] = btn
        layout.addWidget(btn)

    def _on_clicked(self, btn: ToolButton):
        for b in self._buttons.values():
            b.setChecked(b is btn)
        self.tool_selected.emit(btn.tool)

    def set_active_tool(self, tool: DrawTool):
        for t, btn in self._buttons.items():
            btn.setChecked(t == tool)
