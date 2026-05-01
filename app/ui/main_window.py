"""
Ana Pencere
Tüm bileşenleri entegre eder: menü, toolbar, status bar,
welcome ↔ editor stacked, dock paneller, command line.
"""

import os
import logging
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QAction, QKeySequence, QFont, QCloseEvent
from PyQt6.QtWidgets import (
    QMainWindow, QStackedWidget, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QDockWidget, QFileDialog, QMessageBox, QLabel,
    QStatusBar, QToolBar, QPushButton, QFrame, QSizePolicy,
    QTabWidget, QInputDialog,
)

from app.models import Document, DrawTool
from app.core import (
    save_document, load_document, DocumentIOError,
    import_dxf, export_dxf, DXFError,
    BatchPropertyCommand, ChangePropertyCommand,
    AddLayerCommand, AddEntityCommand,
)
from app.ui.theme import Colors, get_stylesheet
from app.ui.shortcuts import Shortcuts
from app.ui.welcome import WelcomeScreen
from app.ui.canvas import Canvas
from app.ui.command_line import CommandLine
from app.ui.panels.tools_panel import ToolsPanel
from app.ui.panels.layers_panel import LayersPanel
from app.ui.panels.properties_panel import PropertiesPanel
from app.ui.dialogs import NewDrawingDialog, AboutDialog

logger = logging.getLogger(__name__)


class _StatusToggle(QPushButton):
    """Status bar'da on/off mod toggle butonu (GRID/SNAP/ORTHO/POLAR/OSNAP)"""
    def __init__(self, label: str, tooltip: str, parent=None):
        super().__init__(label, parent)
        self.setCheckable(True)
        self.setToolTip(tooltip)
        self.setFixedHeight(20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {Colors.G_500};
                border: 1px solid transparent;
                border-radius: 3px;
                padding: 1px 9px;
                font-size: 10px;
                font-weight: 600;
                letter-spacing: 0.5px;
            }}
            QPushButton:hover {{
                color: {Colors.G_300};
                background-color: {Colors.G_800};
            }}
            QPushButton:checked {{
                color: {Colors.WHITE};
                background-color: {Colors.G_700};
                border: 1px solid {Colors.G_600};
            }}
        """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.document: Optional[Document] = None
        self.setWindowTitle("DXF CAD Pro")
        self.resize(1500, 940)
        self.setMinimumSize(1100, 720)

        self._actions = {}
        self._build()
        self._show_welcome()

    # ── İnşa ─────────────────────────────────────────────────────────────────

    def _build(self):
        # Stacked: Welcome ↔ Editor
        self._stacked = QStackedWidget()
        self.setCentralWidget(self._stacked)

        self._welcome = WelcomeScreen()
        self._welcome.new_requested.connect(self._on_new)
        self._welcome.open_requested.connect(self._on_open)
        self._welcome.import_dxf_requested.connect(self._on_import_dxf)
        self._welcome.recent_chosen.connect(self._open_path)
        self._welcome.template_chosen.connect(self._on_template)
        self._stacked.addWidget(self._welcome)

        # Editor parent widget
        self._editor = self._build_editor()
        self._stacked.addWidget(self._editor)

        # Menü, toolbar, status
        self._build_menu()
        self._build_toolbar()
        self._build_statusbar()

        # Wire up canvas events (canvas oluşturulduktan sonra)
        self._wire_canvas()
        self._wire_panels()

        # History dinleyicisi
        self.canvas.history.add_listener(self._on_history_changed)

        # Action'ları başlat
        self._update_actions()

    def _build_editor(self) -> QWidget:
        """Editor görünümü: tools panel, canvas, dock'lar, command line"""
        outer = QWidget()
        h = QHBoxLayout(outer)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        # Sol araç paneli
        self.tools_panel = ToolsPanel()
        h.addWidget(self.tools_panel)

        # Orta = canvas + command line dikey
        center = QWidget()
        cv = QVBoxLayout(center)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)

        self.canvas = Canvas()
        cv.addWidget(self.canvas, 1)

        self.command_line = CommandLine()
        cv.addWidget(self.command_line)

        h.addWidget(center, 1)

        return outer

    def _build_menu(self):
        mb = self.menuBar()

        # ── Dosya ──
        m_file = mb.addMenu("&Dosya")
        self._add_action(m_file, "Yeni",          Shortcuts.NEW.keys,        self._on_new)
        self._add_action(m_file, "Aç...",         Shortcuts.OPEN.keys,       self._on_open)
        self._add_action(m_file, "Kaydet",        Shortcuts.SAVE.keys,       self._on_save, key="save")
        self._add_action(m_file, "Farklı Kaydet", Shortcuts.SAVE_AS.keys,    self._on_save_as)
        m_file.addSeparator()
        self._add_action(m_file, "DXF İçe Aktar",  Shortcuts.IMPORT_DXF.keys, self._on_import_dxf)
        self._add_action(m_file, "DXF Dışa Aktar", Shortcuts.EXPORT_DXF.keys, self._on_export_dxf, key="export")
        m_file.addSeparator()
        self._add_action(m_file, "Projeyi Kapat", Shortcuts.CLOSE.keys, self._on_close_project, key="close")
        self._add_action(m_file, "Çık",           Shortcuts.QUIT.keys,  self.close)

        # ── Düzenle ──
        m_edit = mb.addMenu("&Düzenle")
        self._add_action(m_edit, "Geri Al", Shortcuts.UNDO.keys, self._on_undo, key="undo")
        self._add_action(m_edit, "İleri Al", Shortcuts.REDO.keys, self._on_redo, key="redo")
        m_edit.addSeparator()
        self._add_action(m_edit, "Sil",         Shortcuts.DELETE.keys,     self._on_delete, key="delete")
        self._add_action(m_edit, "Tümünü Seç",  Shortcuts.SELECT_ALL.keys, self._on_select_all, key="select_all")

        # ── Çizim ──
        m_draw = mb.addMenu("&Çizim")
        for label, tool, key in [
            ("Çizgi",      DrawTool.LINE,      Shortcuts.TOOL_LINE.keys),
            ("Dikdörtgen", DrawTool.RECT,      Shortcuts.TOOL_RECT.keys),
            ("Çokgen",     DrawTool.POLYGON,   Shortcuts.TOOL_POLYGON.keys),
            ("Daire",      DrawTool.CIRCLE_CR, Shortcuts.TOOL_CIRCLE.keys),
            ("Yay",        DrawTool.ARC_3P,    Shortcuts.TOOL_ARC.keys),
            ("Polyline",   DrawTool.POLYLINE,  Shortcuts.TOOL_POLY.keys),
            ("Spline",     DrawTool.SPLINE,    Shortcuts.TOOL_SPLINE.keys),
            ("Elips",      DrawTool.ELLIPSE,   Shortcuts.TOOL_ELLIPSE.keys),
            ("Metin",      DrawTool.TEXT,      Shortcuts.TOOL_TEXT.keys),
            ("Nokta",      DrawTool.POINT,     ""),
            ("Tarama",     DrawTool.HATCH,     Shortcuts.TOOL_HATCH.keys),
        ]:
            t = tool
            self._add_action(m_draw, label, key, lambda checked=False, tool=t: self._select_tool(tool))

        # ── Düzenleme ──
        m_modify = mb.addMenu("D&üzenle")
        for label, tool, key in [
            ("Taşı",   DrawTool.MOVE,    Shortcuts.MOVE.keys),
            ("Kopyala",DrawTool.COPY,    ""),
            ("Döndür", DrawTool.ROTATE,  ""),
            ("Ölçekle",DrawTool.SCALE,   ""),
            ("Aynala", DrawTool.MIRROR,  ""),
            ("Offset", DrawTool.OFFSET,  Shortcuts.OFFSET.keys),
            ("Kırp",   DrawTool.TRIM,    ""),
            ("Uzat",   DrawTool.EXTEND,  ""),
            ("Yuvarla",DrawTool.FILLET,  Shortcuts.FILLET.keys),
            ("Eğ",     DrawTool.CHAMFER, ""),
        ]:
            t = tool
            self._add_action(m_modify, label, key, lambda checked=False, tool=t: self._select_tool(tool))

        # ── Boyut ──
        m_dim = mb.addMenu("&Boyut")
        for label, tool, key in [
            ("Doğrusal", DrawTool.DIM_LINEAR,   Shortcuts.DIM_LINEAR.keys),
            ("Eğik",     DrawTool.DIM_ALIGNED,  ""),
            ("Açı",      DrawTool.DIM_ANGULAR,  ""),
            ("Yarıçap",  DrawTool.DIM_RADIAL,   ""),
            ("Çap",      DrawTool.DIM_DIAMETER, ""),
        ]:
            t = tool
            self._add_action(m_dim, label, key, lambda checked=False, tool=t: self._select_tool(tool))

        # ── Görünüm ──
        m_view = mb.addMenu("&Görünüm")
        self._add_action(m_view, "Tümünü Göster", Shortcuts.ZOOM_FIT.keys,
                          self._on_zoom_fit, key="zoom_fit")
        self._add_action(m_view, "Yakınlaştır", Shortcuts.ZOOM_IN.keys,
                          self._on_zoom_in, key="zoom_in")
        self._add_action(m_view, "Uzaklaştır", Shortcuts.ZOOM_OUT.keys,
                          self._on_zoom_out, key="zoom_out")
        m_view.addSeparator()
        a_grid = self._add_action(m_view, "Izgara", Shortcuts.TOGGLE_GRID.keys,
                                    self._on_toggle_grid, checkable=True, key="grid")
        a_grid.setChecked(True)
        a_snap = self._add_action(m_view, "Snap", Shortcuts.TOGGLE_SNAP.keys,
                                    self._on_toggle_snap, checkable=True, key="snap")
        a_snap.setChecked(True)
        a_ortho = self._add_action(m_view, "Ortho", Shortcuts.TOGGLE_ORTHO.keys,
                                     self._on_toggle_ortho, checkable=True, key="ortho")
        a_polar = self._add_action(m_view, "Polar", Shortcuts.TOGGLE_POLAR.keys,
                                     self._on_toggle_polar, checkable=True, key="polar")
        a_osnap = self._add_action(m_view, "Object Snap", Shortcuts.TOGGLE_OSNAP.keys,
                                     self._on_toggle_osnap, checkable=True, key="osnap")
        a_osnap.setChecked(True)

        # ── Yardım ──
        m_help = mb.addMenu("&Yardım")
        self._add_action(m_help, "Hakkında", "", self._on_about)

    def _add_action(self, menu, text, keys, slot, checkable=False, key=None):
        a = QAction(text, self)
        if keys:
            a.setShortcut(QKeySequence(keys))
        if checkable:
            a.setCheckable(True)
        a.triggered.connect(slot)
        menu.addAction(a)
        if key:
            self._actions[key] = a
        return a

    def _build_toolbar(self):
        tb = QToolBar()
        tb.setMovable(False)
        tb.setFloatable(False)
        tb.setIconSize(QSize(18, 18))
        self.addToolBar(tb)

        def btn(label, tooltip, slot, key=None):
            b = QPushButton(label)
            b.setToolTip(tooltip)
            b.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {Colors.TEXT_SECONDARY};
                    border: 1px solid transparent; border-radius: 4px;
                    padding: 4px 11px; font-weight: 500; font-size: 12px;
                }}
                QPushButton:hover {{
                    background-color: {Colors.G_150};
                    color: {Colors.TEXT_PRIMARY};
                }}
                QPushButton:disabled {{ color: {Colors.TEXT_MUTED}; }}
            """)
            b.clicked.connect(slot)
            tb.addWidget(b)
            if key:
                self._actions[key + "_btn"] = b
            return b

        btn("✦ Yeni",     "Yeni proje (Ctrl+N)",     self._on_new)
        btn("⌥ Aç",       "Aç (Ctrl+O)",             self._on_open)
        btn("⎘ Kaydet",   "Kaydet (Ctrl+S)",         self._on_save, "save")
        tb.addSeparator()
        btn("↶ Geri",     "Geri al (Ctrl+Z)",        self._on_undo, "undo")
        btn("↷ İleri",    "İleri al (Ctrl+Y)",       self._on_redo, "redo")
        tb.addSeparator()
        btn("⎙ DXF Aktar","DXF dışa aktar (Ctrl+E)", self._on_export_dxf, "export")
        tb.addSeparator()
        btn("⊞ Tümü",     "Tümünü göster (F2)",      self._on_zoom_fit)
        btn("+",          "Yakınlaştır",             self._on_zoom_in)
        btn("−",          "Uzaklaştır",              self._on_zoom_out)

        # Sağ taraf — boşluk
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        tb.addWidget(spacer)

        # Doküman adı
        self._doc_title_lbl = QLabel("")
        self._doc_title_lbl.setStyleSheet(f"""
            color: {Colors.TEXT_SECONDARY};
            font-size: 12px;
            font-weight: 600;
            padding: 0 12px;
            background: transparent;
            border: none;
        """)
        tb.addWidget(self._doc_title_lbl)

    def _build_statusbar(self):
        sb = QStatusBar()
        sb.setSizeGripEnabled(False)
        self.setStatusBar(sb)

        # Sol: koordinat
        self._coord_lbl = QLabel("X: 0.00   Y: 0.00")
        self._coord_lbl.setStyleSheet(f"""
            color: {Colors.G_300};
            font-family: 'SF Mono', 'Consolas', monospace;
            font-size: 11px;
            padding: 0 12px;
            min-width: 180px;
            background: transparent;
            border: none;
        """)
        sb.addWidget(self._coord_lbl)

        # Zoom
        self._zoom_lbl = QLabel("100%")
        self._zoom_lbl.setStyleSheet(f"""
            color: {Colors.G_400};
            font-size: 11px;
            font-family: 'SF Mono', 'Consolas', monospace;
            padding: 0 10px;
            background: transparent;
            border: none;
        """)
        sb.addWidget(self._zoom_lbl)

        # Aktif tool
        self._tool_lbl = QLabel("Seç")
        self._tool_lbl.setStyleSheet(f"""
            color: {Colors.WHITE};
            font-size: 11px;
            font-weight: 600;
            padding: 0 10px;
            background: transparent;
            border: none;
        """)
        sb.addWidget(self._tool_lbl)

        # Aktif katman
        self._layer_lbl = QLabel("Katman: 0")
        self._layer_lbl.setStyleSheet(f"""
            color: {Colors.G_400};
            font-size: 11px;
            padding: 0 10px;
            background: transparent;
            border: none;
        """)
        sb.addWidget(self._layer_lbl)

        # Nesne sayısı
        self._count_lbl = QLabel("0 nesne")
        self._count_lbl.setStyleSheet(f"""
            color: {Colors.G_400};
            font-size: 11px;
            padding: 0 10px;
            background: transparent;
            border: none;
        """)
        sb.addPermanentWidget(self._count_lbl)

        # Mod toggle'ları (sağ)
        self._tg_grid = _StatusToggle("GRID", "Izgara (F7)")
        self._tg_grid.setChecked(True)
        self._tg_grid.toggled.connect(self._on_toggle_grid_btn)
        sb.addPermanentWidget(self._tg_grid)

        self._tg_snap = _StatusToggle("SNAP", "Snap (F9)")
        self._tg_snap.setChecked(True)
        self._tg_snap.toggled.connect(self._on_toggle_snap_btn)
        sb.addPermanentWidget(self._tg_snap)

        self._tg_ortho = _StatusToggle("ORTHO", "Ortho (F8)")
        self._tg_ortho.toggled.connect(self._on_toggle_ortho_btn)
        sb.addPermanentWidget(self._tg_ortho)

        self._tg_polar = _StatusToggle("POLAR", "Polar (F10)")
        self._tg_polar.toggled.connect(self._on_toggle_polar_btn)
        sb.addPermanentWidget(self._tg_polar)

        self._tg_osnap = _StatusToggle("OSNAP", "Object Snap (F3)")
        self._tg_osnap.setChecked(True)
        self._tg_osnap.toggled.connect(self._on_toggle_osnap_btn)
        sb.addPermanentWidget(self._tg_osnap)

    # ── Bağlama ──────────────────────────────────────────────────────────────

    def _wire_canvas(self):
        self.canvas.cursor_moved.connect(self._on_cursor_moved)
        self.canvas.zoom_changed.connect(self._on_zoom_changed)
        self.canvas.tool_changed.connect(self._on_tool_changed)
        self.canvas.selection_changed.connect(self._on_selection_changed)
        self.canvas.status_message.connect(self._on_status_message)
        self.canvas.command_prompt.connect(self.command_line.set_prompt)

        self.command_line.command_entered.connect(self.canvas.execute_command)

        self.tools_panel.tool_selected.connect(self.canvas.set_tool)

    def _wire_panels(self):
        # Properties panel and layers panel are dock widgets
        self.properties_panel = PropertiesPanel()
        self.layers_panel = LayersPanel()

        self.properties_panel.property_changed.connect(self._on_property_changed)
        self.layers_panel.layers_modified.connect(self._on_layers_modified)
        self.layers_panel.active_layer_changed.connect(self._on_active_layer_changed)

        # Right side dock with tabs
        self._right_dock = QDockWidget("ÖZELLİKLER")
        self._right_dock.setObjectName("PropsDock")
        self._right_dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
        self._right_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable
        )

        right_tabs = QTabWidget()
        right_tabs.addTab(self.properties_panel, "Özellikler")
        right_tabs.addTab(self.layers_panel, "Katmanlar")
        right_tabs.setMinimumWidth(320)

        self._right_dock.setWidget(right_tabs)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._right_dock)

    # ── Welcome / Editor geçişleri ───────────────────────────────────────────

    def _show_welcome(self):
        self._stacked.setCurrentWidget(self._welcome)
        self._refresh_recent()
        self.setWindowTitle("DXF CAD Pro")

    def _show_editor(self):
        self._stacked.setCurrentWidget(self._editor)

    def _refresh_recent(self):
        # Welcome ekranını yeniden inşa et (recent listesi güncellensin)
        old = self._welcome
        new = WelcomeScreen()
        new.new_requested.connect(self._on_new)
        new.open_requested.connect(self._on_open)
        new.import_dxf_requested.connect(self._on_import_dxf)
        new.recent_chosen.connect(self._open_path)
        new.template_chosen.connect(self._on_template)
        idx = self._stacked.indexOf(old)
        self._stacked.removeWidget(old)
        self._stacked.insertWidget(idx, new)
        old.deleteLater()
        self._welcome = new
        if self.document is None:
            self._stacked.setCurrentWidget(self._welcome)

    # ── Belge yönetimi ───────────────────────────────────────────────────────

    def _set_document(self, doc: Optional[Document]):
        self.document = doc
        self.canvas.set_document(doc)
        self.properties_panel.set_document(doc)
        self.layers_panel.set_document(doc)

        if doc:
            self._show_editor()
            self._update_window_title()
            self._update_count()
            self._update_layer_label()
        else:
            self._show_welcome()

        self._update_actions()

    def _update_window_title(self):
        if not self.document:
            self.setWindowTitle("DXF CAD Pro")
            self._doc_title_lbl.setText("")
            return
        title = self.document.display_title
        self.setWindowTitle(f"{title} — DXF CAD Pro")
        self._doc_title_lbl.setText(title)

    def _update_count(self):
        if not self.document:
            self._count_lbl.setText("")
            return
        n = self.document.entity_count
        sel = len(self.document.selected_entities())
        if sel:
            self._count_lbl.setText(f"{sel} seçili / {n} nesne")
        else:
            self._count_lbl.setText(f"{n} nesne")

    def _update_layer_label(self):
        if not self.document:
            self._layer_lbl.setText("")
            return
        active = self.canvas.get_active_layer()
        self._layer_lbl.setText(f"Katman: {active}")

    def _update_actions(self):
        has_doc = self.document is not None
        for key in ("save", "export", "close", "delete", "select_all",
                     "zoom_fit", "zoom_in", "zoom_out", "grid", "snap",
                     "ortho", "polar", "osnap"):
            if key in self._actions:
                self._actions[key].setEnabled(has_doc)
        for key in ("save_btn", "export_btn"):
            if key in self._actions:
                self._actions[key].setEnabled(has_doc)

        # Undo / redo
        if "undo" in self._actions:
            self._actions["undo"].setEnabled(has_doc and self.canvas.history.can_undo())
        if "redo" in self._actions:
            self._actions["redo"].setEnabled(has_doc and self.canvas.history.can_redo())
        if "undo_btn" in self._actions:
            self._actions["undo_btn"].setEnabled(has_doc and self.canvas.history.can_undo())
        if "redo_btn" in self._actions:
            self._actions["redo_btn"].setEnabled(has_doc and self.canvas.history.can_redo())

    def _confirm_unsaved(self) -> bool:
        if not self.document or not self.document.is_modified:
            return True
        ans = QMessageBox.question(
            self, "Kaydedilmemiş değişiklikler",
            f"'{self.document.meta.name}' kaydedilmedi. Kaydedilsin mi?",
            QMessageBox.StandardButton.Save |
            QMessageBox.StandardButton.Discard |
            QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save
        )
        if ans == QMessageBox.StandardButton.Cancel:
            return False
        if ans == QMessageBox.StandardButton.Save:
            return self._on_save()
        return True

    # ── Slotlar ──────────────────────────────────────────────────────────────

    def _on_new(self):
        if not self._confirm_unsaved():
            return
        dlg = NewDrawingDialog(self)
        if dlg.exec() == NewDrawingDialog.DialogCode.Accepted:
            v = dlg.get_values()
            doc = Document(name=v["name"], width=v["width"], height=v["height"])
            doc.settings.units = v["unit"]
            self._set_document(doc)

    def _on_template(self, name: str, w: float, h: float):
        if not self._confirm_unsaved():
            return
        doc = Document(name=name, width=w, height=h)
        self._set_document(doc)

    def _on_open(self):
        if not self._confirm_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Proje Aç", str(Path.home()),
            "DXF CAD Projesi (*.dcad);;Tüm dosyalar (*.*)"
        )
        if path:
            self._open_path(path)

    def _open_path(self, path: str):
        try:
            doc = load_document(path)
            self._set_document(doc)
        except DocumentIOError as e:
            QMessageBox.critical(self, "Açılamadı", str(e))

    def _on_save(self) -> bool:
        if not self.document:
            return False
        if self.document.file_path:
            try:
                save_document(self.document, self.document.file_path)
                self._update_window_title()
                self._update_count()
                return True
            except DocumentIOError as e:
                QMessageBox.critical(self, "Kaydedilemedi", str(e))
                return False
        return self._on_save_as()

    def _on_save_as(self) -> bool:
        if not self.document:
            return False
        default = self.document.file_path or str(Path.home() / f"{self.document.meta.name}.dcad")
        path, _ = QFileDialog.getSaveFileName(
            self, "Farklı Kaydet", default, "DXF CAD Projesi (*.dcad)"
        )
        if not path:
            return False
        if not path.endswith(".dcad"):
            path += ".dcad"
        try:
            save_document(self.document, path)
            self._update_window_title()
            return True
        except DocumentIOError as e:
            QMessageBox.critical(self, "Kaydedilemedi", str(e))
            return False

    def _on_import_dxf(self):
        if not self._confirm_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "DXF İçe Aktar", str(Path.home()),
            "DXF Dosyaları (*.dxf);;Tüm dosyalar (*.*)"
        )
        if not path:
            return
        try:
            doc = import_dxf(path)
            self._set_document(doc)
        except DXFError as e:
            QMessageBox.critical(self, "İçe aktarılamadı", str(e))

    def _on_export_dxf(self):
        if not self.document:
            return
        default = str(Path.home() / f"{self.document.meta.name}.dxf")
        path, _ = QFileDialog.getSaveFileName(
            self, "DXF Dışa Aktar", default, "DXF Dosyaları (*.dxf)"
        )
        if not path:
            return
        if not path.endswith(".dxf"):
            path += ".dxf"
        try:
            export_dxf(self.document, path)
            self._on_status_message(f"DXF kaydedildi: {os.path.basename(path)}")
        except DXFError as e:
            QMessageBox.critical(self, "Dışa aktarılamadı", str(e))

    def _on_close_project(self):
        if not self._confirm_unsaved():
            return
        self._set_document(None)

    def _on_undo(self):
        self.canvas.undo()

    def _on_redo(self):
        self.canvas.redo()

    def _on_delete(self):
        self.canvas.delete_selected()

    def _on_select_all(self):
        self.canvas.select_all()

    def _select_tool(self, tool: DrawTool):
        self.canvas.set_tool(tool)
        self.tools_panel.set_active_tool(tool)

    def _on_zoom_fit(self):
        self.canvas.fit_view()

    def _on_zoom_in(self):
        self.canvas.zoom_in()

    def _on_zoom_out(self):
        self.canvas.zoom_out()

    def _on_about(self):
        AboutDialog(self).exec()

    # ── Mod toggles ──────────────────────────────────────────────────────────

    def _on_toggle_grid(self, checked):
        self._tg_grid.setChecked(checked)
        self.canvas.set_show_grid(checked)
        if self.document:
            self.document.settings.grid_visible = checked

    def _on_toggle_grid_btn(self, checked):
        if "grid" in self._actions:
            self._actions["grid"].setChecked(checked)
        self.canvas.set_show_grid(checked)
        if self.document:
            self.document.settings.grid_visible = checked

    def _on_toggle_snap(self, checked):
        self._tg_snap.setChecked(checked)
        if self.document:
            self.document.settings.snap_enabled = checked

    def _on_toggle_snap_btn(self, checked):
        if "snap" in self._actions:
            self._actions["snap"].setChecked(checked)
        if self.document:
            self.document.settings.snap_enabled = checked

    def _on_toggle_ortho(self, checked):
        self._tg_ortho.setChecked(checked)
        self.canvas.set_ortho(checked)

    def _on_toggle_ortho_btn(self, checked):
        if "ortho" in self._actions:
            self._actions["ortho"].setChecked(checked)
        self.canvas.set_ortho(checked)

    def _on_toggle_polar(self, checked):
        self._tg_polar.setChecked(checked)
        self.canvas.set_polar(checked)

    def _on_toggle_polar_btn(self, checked):
        if "polar" in self._actions:
            self._actions["polar"].setChecked(checked)
        self.canvas.set_polar(checked)

    def _on_toggle_osnap(self, checked):
        self._tg_osnap.setChecked(checked)
        self.canvas.set_osnap_enabled(checked)

    def _on_toggle_osnap_btn(self, checked):
        if "osnap" in self._actions:
            self._actions["osnap"].setChecked(checked)
        self.canvas.set_osnap_enabled(checked)

    # ── Canvas event'leri ────────────────────────────────────────────────────

    def _on_cursor_moved(self, x: float, y: float):
        self._coord_lbl.setText(f"X: {x:.2f}   Y: {y:.2f}")

    def _on_zoom_changed(self, percent: float):
        self._zoom_lbl.setText(f"{percent:.0f}%")

    def _on_tool_changed(self, tool: DrawTool):
        from app.ui.icons import ENTITY_NAMES
        names = {
            DrawTool.SELECT: "Seç", DrawTool.LINE: "Çizgi",
            DrawTool.RECT: "Dikdörtgen", DrawTool.CIRCLE_CR: "Daire",
            DrawTool.CIRCLE_3P: "Daire 3P", DrawTool.ARC_3P: "Yay",
            DrawTool.ARC_CSE: "Yay (M-B-S)", DrawTool.ELLIPSE: "Elips",
            DrawTool.POLYGON: "Çokgen", DrawTool.POLYLINE: "Polyline",
            DrawTool.SPLINE: "Spline", DrawTool.TEXT: "Metin",
            DrawTool.MTEXT: "Çoklu Metin", DrawTool.POINT: "Nokta",
            DrawTool.HATCH: "Tarama", DrawTool.XLINE: "Sonsuz Çizgi",
            DrawTool.RAY: "Işın",
            DrawTool.MOVE: "Taşı", DrawTool.COPY: "Kopyala",
            DrawTool.ROTATE: "Döndür", DrawTool.SCALE: "Ölçekle",
            DrawTool.MIRROR: "Aynala", DrawTool.OFFSET: "Offset",
            DrawTool.TRIM: "Kırp", DrawTool.EXTEND: "Uzat",
            DrawTool.FILLET: "Yuvarla", DrawTool.CHAMFER: "Eğ",
            DrawTool.DIM_LINEAR: "Doğrusal Boyut",
            DrawTool.DIM_ALIGNED: "Eğik Boyut",
            DrawTool.DIM_ANGULAR: "Açı Boyutu",
            DrawTool.DIM_RADIAL: "Yarıçap",
            DrawTool.DIM_DIAMETER: "Çap",
        }
        self._tool_lbl.setText(names.get(tool, str(tool.value)))
        self.tools_panel.set_active_tool(tool)

    def _on_selection_changed(self):
        self.properties_panel.refresh_selection()
        self._update_count()

    def _on_status_message(self, msg: str):
        self.command_line.append_log(msg)

    def _on_history_changed(self):
        self._update_actions()
        self._update_window_title()
        self._update_count()

    def _on_property_changed(self, entity_ids: list, attr: str, value):
        if not self.document:
            return
        # Old values
        old = {}
        for eid in entity_ids:
            e = self.document.get_entity(eid)
            if e and hasattr(e, attr):
                old[eid] = getattr(e, attr)
        if not old:
            return
        if len(entity_ids) == 1:
            cmd = ChangePropertyCommand(entity_ids[0], attr, old[entity_ids[0]], value)
        else:
            cmd = BatchPropertyCommand(list(old.keys()), attr, value, old)
        self.canvas.history.execute(self.document, cmd)
        self.canvas.update()
        self.properties_panel.refresh_selection()

    def _on_layers_modified(self):
        self.canvas.update()
        if self.document:
            self.document.mark_modified()
            self._update_window_title()

    def _on_active_layer_changed(self, name: str):
        self.canvas.set_active_layer(name)
        self._update_layer_label()

    # ── Close ────────────────────────────────────────────────────────────────

    def closeEvent(self, ev: QCloseEvent):
        if self._confirm_unsaved():
            ev.accept()
        else:
            ev.ignore()
