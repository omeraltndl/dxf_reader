"""
Hakkında Diyaloğu
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QTabWidget, QGridLayout, QScrollArea, QWidget,
)

from app.ui.theme import Colors
from app.ui.shortcuts import Shortcuts


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Hakkında — DXF CAD Pro")
        self.setMinimumSize(540, 480)
        self.setStyleSheet(f"QDialog {{ background-color: {Colors.BG_PANEL}; }}")
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.G_900};
                border-bottom: 1px solid {Colors.G_950};
            }}
        """)
        header.setFixedHeight(110)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 28, 0)
        hl.setSpacing(20)

        logo = QLabel("✦")
        logo.setFixedSize(60, 60)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            f"color: {Colors.WHITE}; font-size: 36px; "
            f"background-color: {Colors.G_800}; border: 1px solid {Colors.G_700}; "
            f"border-radius: 30px;"
        )
        hl.addWidget(logo)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        title = QLabel("DXF CAD Pro")
        title.setStyleSheet(
            f"color: {Colors.WHITE}; font-size: 24px; font-weight: 700; "
            f"background: transparent; border: none;"
        )
        text_box.addWidget(title)
        ver = QLabel("Versiyon 5.0 — Profesyonel CAD Aracı")
        ver.setStyleSheet(
            f"color: {Colors.G_400}; font-size: 12px; background: transparent; border: none;"
        )
        text_box.addWidget(ver)
        hl.addLayout(text_box, 1)

        layout.addWidget(header)

        # İçerik — sekmeli
        tabs = QTabWidget()
        tabs.setStyleSheet(f"background-color: {Colors.BG_PANEL};")

        # ── Genel ──
        general = QWidget()
        gv = QVBoxLayout(general)
        gv.setContentsMargins(28, 24, 28, 24)
        gv.setSpacing(12)

        about_text = QLabel(
            "AutoCAD seviyesinde özelliklere sahip masaüstü 2D CAD uygulaması.\n\n"
            "• Tüm temel ve gelişmiş çizim nesneleri\n"
            "• Object Snap (OSNAP) — 8 farklı yakalama tipi\n"
            "• Eksiksiz düzenleme: Trim, Extend, Fillet, Chamfer, Offset, Mirror\n"
            "• Boyutlandırma: doğrusal, eğik, açı, yarıçap, çap\n"
            "• Tam katman yönetimi: linetype, lineweight, freeze, lock\n"
            "• AutoCAD tarzı komut satırı (klavyeden koordinat girişi)\n"
            "• DXF içe/dışa aktarım"
        )
        about_text.setWordWrap(True)
        about_text.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY}; font-size: 12px; line-height: 1.6; "
            f"background: transparent;"
        )
        gv.addWidget(about_text)
        gv.addStretch()
        tabs.addTab(general, "Genel")

        # ── Kısayollar ──
        shortcuts_widget = QWidget()
        sv = QVBoxLayout(shortcuts_widget)
        sv.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"background: {Colors.BG_PANEL};")

        sc_content = QWidget()
        sc_content.setStyleSheet(f"background: {Colors.BG_PANEL};")
        scl = QVBoxLayout(sc_content)
        scl.setContentsMargins(28, 24, 28, 24)
        scl.setSpacing(20)

        sections = [
            ("Dosya", [
                Shortcuts.NEW, Shortcuts.OPEN, Shortcuts.SAVE,
                Shortcuts.SAVE_AS, Shortcuts.IMPORT_DXF, Shortcuts.EXPORT_DXF,
            ]),
            ("Düzenleme", [
                Shortcuts.UNDO, Shortcuts.REDO, Shortcuts.CUT, Shortcuts.COPY,
                Shortcuts.PASTE, Shortcuts.DELETE, Shortcuts.SELECT_ALL,
            ]),
            ("Çizim Araçları", [
                Shortcuts.TOOL_LINE, Shortcuts.TOOL_RECT, Shortcuts.TOOL_CIRCLE,
                Shortcuts.TOOL_ARC, Shortcuts.TOOL_POLY, Shortcuts.TOOL_ELLIPSE,
                Shortcuts.TOOL_SPLINE, Shortcuts.TOOL_TEXT, Shortcuts.TOOL_HATCH,
            ]),
            ("Düzenleme Komutları", [
                Shortcuts.MOVE, Shortcuts.OFFSET, Shortcuts.FILLET,
            ]),
            ("Görünüm", [
                Shortcuts.ZOOM_IN, Shortcuts.ZOOM_OUT, Shortcuts.ZOOM_FIT,
                Shortcuts.PAN,
            ]),
            ("Modlar", [
                Shortcuts.TOGGLE_GRID, Shortcuts.TOGGLE_SNAP, Shortcuts.TOGGLE_ORTHO,
                Shortcuts.TOGGLE_OSNAP,
            ]),
        ]

        for title, items in sections:
            group_lbl = QLabel(title.upper())
            group_lbl.setStyleSheet(
                f"color: {Colors.TEXT_TERTIARY}; font-size: 9px; font-weight: 700; "
                f"letter-spacing: 1px; background: transparent;"
            )
            scl.addWidget(group_lbl)

            grid = QGridLayout()
            grid.setHorizontalSpacing(20)
            grid.setVerticalSpacing(4)
            grid.setColumnStretch(0, 1)

            for idx, sc in enumerate(items):
                row = idx // 2
                col = idx % 2 * 2

                desc = QLabel(sc.description)
                desc.setStyleSheet(
                    f"color: {Colors.TEXT_PRIMARY}; font-size: 12px; background: transparent;"
                )
                grid.addWidget(desc, row, col)

                key = QLabel(sc.keys)
                key.setStyleSheet(
                    f"color: {Colors.TEXT_SECONDARY}; font-size: 11px; "
                    f"font-family: 'SF Mono', 'Consolas', monospace; "
                    f"background-color: {Colors.G_100}; "
                    f"border: 1px solid {Colors.BORDER}; border-radius: 3px; "
                    f"padding: 2px 8px;"
                )
                key.setAlignment(Qt.AlignmentFlag.AlignCenter)
                grid.addWidget(key, row, col + 1)

            scl.addLayout(grid)

        scl.addStretch()
        scroll.setWidget(sc_content)
        sv.addWidget(scroll)
        tabs.addTab(shortcuts_widget, "Kısayollar")

        # ── Lisans ──
        license_widget = QWidget()
        lv = QVBoxLayout(license_widget)
        lv.setContentsMargins(28, 24, 28, 24)
        lv.setSpacing(8)

        lic_text = QLabel(
            "Bu yazılım açık kaynak bileşenlerden yararlanarak Python ile geliştirilmiştir.\n\n"
            "Kullanılan kütüphaneler:\n\n"
            "• PyQt6 — Riverbank Computing (GPL/Commercial)\n"
            "• ezdxf — Manfred Moitzi (MIT)\n"
            "• shapely — Sean Gillies & contributors (BSD)\n"
            "• numpy — NumPy developers (BSD)"
        )
        lic_text.setWordWrap(True)
        lic_text.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY}; font-size: 12px; line-height: 1.6; "
            f"background: transparent;"
        )
        lv.addWidget(lic_text)
        lv.addStretch()
        tabs.addTab(license_widget, "Lisans")

        layout.addWidget(tabs, 1)

        # Footer
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.WHITE};
                border-top: 1px solid {Colors.BORDER};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 12, 20, 12)
        fl.addStretch()
        ok_btn = QPushButton("Tamam")
        ok_btn.setProperty("primary", True)
        ok_btn.setMinimumWidth(90)
        ok_btn.clicked.connect(self.accept)
        fl.addWidget(ok_btn)
        layout.addWidget(footer)
