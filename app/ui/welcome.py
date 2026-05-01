"""
Karşılama (Welcome) Ekranı
Yeni proje, dosya açma, son kullanılanlar, şablonlar.
"""

import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QCursor, QPixmap, QPainter, QColor
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QScrollArea, QSizePolicy, QSpacerItem,
)

from app.ui.theme import Colors
from app.core import RecentFiles


class _Card(QFrame):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(ev)


class _ActionCard(_Card):
    """Sol taraf — büyük aksiyon kartı"""
    def __init__(self, icon: str, title: str, subtitle: str,
                  primary: bool = False, parent=None):
        super().__init__(parent)
        self.setFixedHeight(86)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        if primary:
            self.setStyleSheet(f"""
                #Card {{
                    background-color: {Colors.G_900};
                    border: 1px solid {Colors.G_950};
                    border-radius: 6px;
                }}
                #Card:hover {{ background-color: {Colors.G_800}; }}
            """)
            text_color = Colors.WHITE
            sub_color = Colors.G_400
            icon_color = Colors.WHITE
        else:
            self.setStyleSheet(f"""
                #Card {{
                    background-color: {Colors.WHITE};
                    border: 1px solid {Colors.BORDER};
                    border-radius: 6px;
                }}
                #Card:hover {{ background-color: {Colors.G_50};
                                border-color: {Colors.G_400}; }}
            """)
            text_color = Colors.TEXT_PRIMARY
            sub_color = Colors.TEXT_TERTIARY
            icon_color = Colors.TEXT_PRIMARY

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(16)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            f"font-size: 22px; color: {icon_color}; background: transparent; border: none;"
        )
        layout.addWidget(icon_lbl)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(
            f"color: {text_color}; font-size: 14px; font-weight: 600; "
            f"background: transparent; border: none;"
        )
        text_box.addWidget(title_lbl)
        sub_lbl = QLabel(subtitle)
        sub_lbl.setStyleSheet(
            f"color: {sub_color}; font-size: 11px; background: transparent; border: none;"
        )
        text_box.addWidget(sub_lbl)
        layout.addLayout(text_box, 1)


class _RecentItem(QFrame):
    clicked = pyqtSignal(str)

    def __init__(self, file_path: str, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.setObjectName("RecentItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(54)
        self.setStyleSheet(f"""
            #RecentItem {{
                background-color: transparent;
                border: 1px solid transparent;
                border-bottom: 1px solid {Colors.BORDER_SOFT};
            }}
            #RecentItem:hover {{
                background-color: {Colors.G_50};
                border: 1px solid {Colors.BORDER};
                border-radius: 4px;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        icon = QLabel("📄")
        icon.setFixedSize(28, 28)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            f"font-size: 16px; color: {Colors.TEXT_SECONDARY}; "
            f"background-color: {Colors.G_100}; border-radius: 4px; border: none;"
        )
        layout.addWidget(icon)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)

        name = os.path.splitext(os.path.basename(file_path))[0]
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY}; font-size: 12px; font-weight: 600; "
            f"background: transparent; border: none;"
        )
        text_box.addWidget(name_lbl)

        path_lbl = QLabel(self._compact_path(file_path))
        path_lbl.setStyleSheet(
            f"color: {Colors.TEXT_TERTIARY}; font-size: 10px; "
            f"font-family: 'SF Mono', 'Consolas', monospace; "
            f"background: transparent; border: none;"
        )
        text_box.addWidget(path_lbl)
        layout.addLayout(text_box, 1)

        try:
            mtime = os.path.getmtime(file_path)
            time_str = self._format_time(mtime)
        except Exception:
            time_str = ""
        time_lbl = QLabel(time_str)
        time_lbl.setStyleSheet(
            f"color: {Colors.TEXT_TERTIARY}; font-size: 10px; "
            f"background: transparent; border: none;"
        )
        layout.addWidget(time_lbl)

    @staticmethod
    def _compact_path(p: str) -> str:
        try:
            home = str(Path.home())
            if p.startswith(home):
                return "~" + p[len(home):]
        except Exception:
            pass
        return p

    @staticmethod
    def _format_time(mtime: float) -> str:
        from datetime import timedelta
        now = datetime.now()
        dt = datetime.fromtimestamp(mtime)
        delta = now - dt
        if delta < timedelta(minutes=1):
            return "şimdi"
        if delta < timedelta(hours=1):
            return f"{int(delta.total_seconds() / 60)} dk önce"
        if delta < timedelta(days=1):
            return f"{int(delta.total_seconds() / 3600)} saat önce"
        if delta < timedelta(days=7):
            return f"{delta.days} gün önce"
        return dt.strftime("%d.%m.%Y")

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.file_path)
        super().mousePressEvent(ev)


class _TemplateCard(_Card):
    template_chosen = pyqtSignal(str, float, float)  # name, w, h

    def __init__(self, name: str, size_str: str, w: float, h: float, parent=None):
        super().__init__(parent)
        self.template_name = name
        self.w = w
        self.h = h
        self.setFixedSize(150, 100)
        self.setStyleSheet(f"""
            #Card {{
                background-color: {Colors.WHITE};
                border: 1px solid {Colors.BORDER};
                border-radius: 6px;
            }}
            #Card:hover {{
                background-color: {Colors.G_50};
                border-color: {Colors.G_400};
            }}
        """)
        self.clicked.connect(lambda: self.template_chosen.emit(name, w, h))

        v = QVBoxLayout(self)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(4)

        # Mini önizleme
        preview = QFrame()
        preview.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.G_100};
                border: 1px solid {Colors.BORDER};
                border-radius: 3px;
            }}
        """)
        # Aspect ratio'yu yansıt
        aspect = w / h if h > 0 else 1.0
        if aspect > 1:
            ph = 32
            pw = int(ph * aspect)
            pw = min(pw, 100)
        else:
            pw = 32
            ph = int(pw / aspect)
            ph = min(ph, 50)
        preview.setFixedSize(pw, ph)

        prev_wrap = QHBoxLayout()
        prev_wrap.addStretch()
        prev_wrap.addWidget(preview)
        prev_wrap.addStretch()
        v.addLayout(prev_wrap)

        v.addStretch()

        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY}; font-size: 12px; font-weight: 600; "
            f"background: transparent; border: none;"
        )
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(name_lbl)

        size_lbl = QLabel(size_str)
        size_lbl.setStyleSheet(
            f"color: {Colors.TEXT_TERTIARY}; font-size: 10px; "
            f"background: transparent; border: none;"
        )
        size_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(size_lbl)


class WelcomeScreen(QWidget):
    new_requested = pyqtSignal()
    open_requested = pyqtSignal()
    import_dxf_requested = pyqtSignal()
    recent_chosen = pyqtSignal(str)
    template_chosen = pyqtSignal(str, float, float)  # name, w, h

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {Colors.BG_BASE};")
        self._build()

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── Sol panel: Marka + ana aksiyonlar ──
        left = QFrame()
        left.setFixedWidth(380)
        left.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.G_900};
                border: none;
            }}
        """)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(40, 50, 40, 40)
        ll.setSpacing(16)

        # Logo / Marka
        brand = QLabel("DXF CAD")
        brand.setStyleSheet(
            f"color: {Colors.WHITE}; font-size: 28px; font-weight: 800; "
            f"letter-spacing: -0.5px; background: transparent; border: none;"
        )
        ll.addWidget(brand)

        version = QLabel("Pro v5.0 — Profesyonel CAD")
        version.setStyleSheet(
            f"color: {Colors.G_400}; font-size: 12px; font-weight: 500; "
            f"background: transparent; border: none;"
        )
        ll.addWidget(version)

        ll.addSpacing(40)

        # Aksiyon kartları
        section_title = QLabel("BAŞLA")
        section_title.setStyleSheet(
            f"color: {Colors.G_500}; font-size: 10px; font-weight: 700; "
            f"letter-spacing: 1.2px; background: transparent; border: none;"
        )
        ll.addWidget(section_title)

        new_card = _ActionCard("✦", "Yeni Çizim",
                                 "Boş kanvas ile başla", primary=True)
        new_card.clicked.connect(self.new_requested.emit)
        ll.addWidget(new_card)

        open_card = _ActionCard("⌥", "Proje Aç",
                                  ".dcad dosyasını yükle")
        # Açık tema olmadığı için override et
        open_card.setStyleSheet(f"""
            #Card {{
                background-color: {Colors.G_800};
                border: 1px solid {Colors.G_700};
                border-radius: 6px;
            }}
            #Card:hover {{ background-color: {Colors.G_700};
                            border-color: {Colors.G_500}; }}
        """)
        for child in open_card.findChildren(QLabel):
            text = child.text()
            if text == "⌥":
                child.setStyleSheet(
                    f"font-size: 22px; color: {Colors.WHITE}; "
                    f"background: transparent; border: none;"
                )
            elif text == "Proje Aç":
                child.setStyleSheet(
                    f"color: {Colors.WHITE}; font-size: 14px; font-weight: 600; "
                    f"background: transparent; border: none;"
                )
            else:
                child.setStyleSheet(
                    f"color: {Colors.G_400}; font-size: 11px; "
                    f"background: transparent; border: none;"
                )
        open_card.clicked.connect(self.open_requested.emit)
        ll.addWidget(open_card)

        import_card = _ActionCard("⊕", "DXF İçe Aktar",
                                     "Mevcut DXF dosyasını aç")
        import_card.setStyleSheet(f"""
            #Card {{
                background-color: {Colors.G_800};
                border: 1px solid {Colors.G_700};
                border-radius: 6px;
            }}
            #Card:hover {{ background-color: {Colors.G_700};
                            border-color: {Colors.G_500}; }}
        """)
        for child in import_card.findChildren(QLabel):
            text = child.text()
            if text == "⊕":
                child.setStyleSheet(
                    f"font-size: 22px; color: {Colors.WHITE}; "
                    f"background: transparent; border: none;"
                )
            elif text == "DXF İçe Aktar":
                child.setStyleSheet(
                    f"color: {Colors.WHITE}; font-size: 14px; font-weight: 600; "
                    f"background: transparent; border: none;"
                )
            else:
                child.setStyleSheet(
                    f"color: {Colors.G_400}; font-size: 11px; "
                    f"background: transparent; border: none;"
                )
        import_card.clicked.connect(self.import_dxf_requested.emit)
        ll.addWidget(import_card)

        ll.addStretch()

        # Footer info
        foot = QLabel("Pro Çizim Aracı")
        foot.setStyleSheet(
            f"color: {Colors.G_600}; font-size: 10px; "
            f"background: transparent; border: none;"
        )
        ll.addWidget(foot)

        outer.addWidget(left)

        # ── Sağ panel: Şablonlar + Son kullanılanlar ──
        right = QFrame()
        right.setStyleSheet(f"background-color: {Colors.BG_BASE};")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(40, 50, 40, 40)
        rl.setSpacing(20)

        # Şablonlar
        tmpl_title = QLabel("ŞABLONLAR")
        tmpl_title.setStyleSheet(
            f"color: {Colors.TEXT_TERTIARY}; font-size: 10px; font-weight: 700; "
            f"letter-spacing: 1.2px; background: transparent; border: none;"
        )
        rl.addWidget(tmpl_title)

        tmpl_grid = QHBoxLayout()
        tmpl_grid.setSpacing(12)

        templates = [
            ("A4 Yatay",   "297 × 210 mm",   297, 210),
            ("A4 Dikey",   "210 × 297 mm",   210, 297),
            ("A3 Yatay",   "420 × 297 mm",   420, 297),
            ("A2 Yatay",   "594 × 420 mm",   594, 420),
            ("Boş",        "1000 × 1000 mm", 1000, 1000),
        ]
        for name, size_str, w, h in templates:
            card = _TemplateCard(name, size_str, w, h)
            card.template_chosen.connect(self.template_chosen.emit)
            tmpl_grid.addWidget(card)
        tmpl_grid.addStretch()
        rl.addLayout(tmpl_grid)

        # Son kullanılanlar
        recent_title = QLabel("SON KULLANILANLAR")
        recent_title.setStyleSheet(
            f"color: {Colors.TEXT_TERTIARY}; font-size: 10px; font-weight: 700; "
            f"letter-spacing: 1.2px; background: transparent; border: none; padding-top: 6px;"
        )
        rl.addWidget(recent_title)

        recent_scroll = QScrollArea()
        recent_scroll.setWidgetResizable(True)
        recent_scroll.setFrameShape(QFrame.Shape.NoFrame)
        recent_scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {Colors.WHITE};
                border: 1px solid {Colors.BORDER};
                border-radius: 6px;
            }}
        """)

        recent_widget = QWidget()
        recent_widget.setStyleSheet(f"background-color: {Colors.WHITE};")
        rwl = QVBoxLayout(recent_widget)
        rwl.setContentsMargins(0, 0, 0, 0)
        rwl.setSpacing(0)

        files = RecentFiles.get_all()
        if files:
            for f in files[:8]:
                item = _RecentItem(f)
                item.clicked.connect(self.recent_chosen.emit)
                rwl.addWidget(item)
        else:
            empty = QLabel("Henüz dosya yok\n\nİlk projenizi oluşturun veya açın")
            empty.setStyleSheet(
                f"color: {Colors.TEXT_TERTIARY}; font-size: 12px; padding: 40px; "
                f"background: transparent; border: none;"
            )
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            rwl.addWidget(empty)

        rwl.addStretch()
        recent_scroll.setWidget(recent_widget)
        rl.addWidget(recent_scroll, 1)

        outer.addWidget(right, 1)
