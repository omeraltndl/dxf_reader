"""
Katmanlar Paneli — AutoCAD seviyesinde
Görünürlük, kilit, donmuş, plot, renk, linetype, lineweight.
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QAction
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QInputDialog, QMessageBox, QColorDialog, QLineEdit, QMenu,
    QSizePolicy, QScrollArea, QComboBox, QDoubleSpinBox,
)

from app.models import Document, Layer, STANDARD_LINETYPES, STANDARD_LINEWEIGHTS
from app.ui.theme import Colors


class _IconButton(QPushButton):
    def __init__(self, text="", tooltip="", parent=None):
        super().__init__(text, parent)
        self.setFixedSize(22, 22)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class LayerRow(QFrame):
    """Tek bir katman satırı"""

    activated = pyqtSignal(str)
    visibility_toggled = pyqtSignal(str)
    lock_toggled = pyqtSignal(str)
    freeze_toggled = pyqtSignal(str)
    plot_toggled = pyqtSignal(str)
    color_clicked = pyqtSignal(str)
    rename_requested = pyqtSignal(str, str)
    delete_requested = pyqtSignal(str)
    linetype_changed = pyqtSignal(str, str)
    lineweight_changed = pyqtSignal(str, float)

    def __init__(self, layer: Layer, doc: Document, is_active: bool = False, parent=None):
        super().__init__(parent)
        self.layer = layer
        self.doc = doc
        self._active = is_active
        self.setObjectName("LayerRow")
        self.setFixedHeight(44)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._build()
        self._apply_style()

    def _build(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(4)

        # On/Off (görünürlük)
        self._eye = _IconButton(tooltip="Görünürlük (On/Off)")
        self._eye.clicked.connect(lambda: self.visibility_toggled.emit(self.layer.name))
        layout.addWidget(self._eye)

        # Freeze
        self._freeze = _IconButton(tooltip="Dondur")
        self._freeze.clicked.connect(lambda: self.freeze_toggled.emit(self.layer.name))
        layout.addWidget(self._freeze)

        # Lock
        self._lock = _IconButton(tooltip="Kilit")
        self._lock.clicked.connect(lambda: self.lock_toggled.emit(self.layer.name))
        layout.addWidget(self._lock)

        # Plot
        self._plot = _IconButton(tooltip="Yazdırılabilir")
        self._plot.clicked.connect(lambda: self.plot_toggled.emit(self.layer.name))
        layout.addWidget(self._plot)

        # Renk
        self._swatch = QPushButton()
        self._swatch.setFixedSize(18, 18)
        self._swatch.setToolTip("Renk")
        self._swatch.setCursor(Qt.CursorShape.PointingHandCursor)
        self._swatch.clicked.connect(lambda: self.color_clicked.emit(self.layer.name))
        layout.addWidget(self._swatch)

        # İsim
        self._name = QLabel(self.layer.name)
        self._name.setMinimumWidth(80)
        layout.addWidget(self._name, 1)

        # Linetype
        self._lt = QComboBox()
        self._lt.setFixedWidth(90)
        self._lt.setStyleSheet(f"""
            QComboBox {{ background-color: {Colors.WHITE}; border: 1px solid {Colors.BORDER};
                         border-radius: 3px; padding: 2px 6px; font-size: 10px; }}
        """)
        for ltname in STANDARD_LINETYPES.keys():
            self._lt.addItem(ltname)
        self._lt.setCurrentText(self.layer.linetype)
        self._lt.currentTextChanged.connect(
            lambda txt: self.linetype_changed.emit(self.layer.name, txt))
        layout.addWidget(self._lt)

        # Lineweight (mm)
        self._lw = QDoubleSpinBox()
        self._lw.setFixedWidth(64)
        self._lw.setRange(0.0, 5.0)
        self._lw.setSingleStep(0.05)
        self._lw.setDecimals(2)
        self._lw.setSuffix("")
        self._lw.setValue(self.layer.lineweight)
        self._lw.setStyleSheet(f"""
            QDoubleSpinBox {{ background-color: {Colors.WHITE}; border: 1px solid {Colors.BORDER};
                              border-radius: 3px; padding: 2px 4px; font-size: 10px; }}
        """)
        self._lw.valueChanged.connect(
            lambda v: self.lineweight_changed.emit(self.layer.name, v))
        layout.addWidget(self._lw)

        self._update_icons()

    def _update_icons(self):
        # Eye
        if self.layer.visible:
            self._eye.setText("◉")
            self._eye.setStyleSheet(f"QPushButton {{ background:transparent; border:none; "
                                     f"color:{Colors.TEXT_PRIMARY}; font-size:13px; font-weight:600; }}"
                                     f"QPushButton:hover {{ background:{Colors.G_100}; border-radius:3px; }}")
        else:
            self._eye.setText("○")
            self._eye.setStyleSheet(f"QPushButton {{ background:transparent; border:none; "
                                     f"color:{Colors.TEXT_MUTED}; font-size:13px; }}"
                                     f"QPushButton:hover {{ background:{Colors.G_100}; border-radius:3px; }}")

        # Freeze (kar tanesi)
        if self.layer.frozen:
            self._freeze.setText("❄")
            self._freeze.setStyleSheet(f"QPushButton {{ background:#E0F2FE; border:1px solid #0284C7; "
                                        f"color:#0284C7; font-size:11px; border-radius:3px; }}")
        else:
            self._freeze.setText("☼")
            self._freeze.setStyleSheet(f"QPushButton {{ background:transparent; border:none; "
                                        f"color:{Colors.WARNING}; font-size:11px; }}"
                                        f"QPushButton:hover {{ background:{Colors.G_100}; border-radius:3px; }}")

        # Lock
        if self.layer.locked:
            self._lock.setText("🔒")
            self._lock.setStyleSheet(f"QPushButton {{ background:#FEF3C7; border:1px solid {Colors.WARNING}; "
                                      f"color:{Colors.WARNING}; font-size:10px; border-radius:3px; }}")
        else:
            self._lock.setText("")
            self._lock.setStyleSheet(f"QPushButton {{ background:transparent; "
                                      f"border:1px dashed {Colors.G_300}; border-radius:3px; }}"
                                      f"QPushButton:hover {{ border-color:{Colors.G_500}; "
                                      f"background:{Colors.G_50}; }}")

        # Plot
        if self.layer.plottable:
            self._plot.setText("✎")
            self._plot.setStyleSheet(f"QPushButton {{ background:transparent; border:none; "
                                      f"color:{Colors.TEXT_SECONDARY}; font-size:12px; }}"
                                      f"QPushButton:hover {{ background:{Colors.G_100}; border-radius:3px; }}")
        else:
            self._plot.setText("⊘")
            self._plot.setStyleSheet(f"QPushButton {{ background:transparent; border:none; "
                                      f"color:{Colors.DANGER}; font-size:12px; }}"
                                      f"QPushButton:hover {{ background:{Colors.G_100}; border-radius:3px; }}")

        # Renk swatch
        self._swatch.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.layer.color};
                border: 1px solid {Colors.BORDER_DARK};
                border-radius: 2px;
            }}
            QPushButton:hover {{ border-color: {Colors.G_700}; }}
        """)

    def _apply_style(self):
        if self._active:
            self.setStyleSheet(f"""
                #LayerRow {{
                    background-color: {Colors.G_100};
                    border-left: 2px solid {Colors.G_900};
                    border-bottom: 1px solid {Colors.BORDER_SOFT};
                }}
            """)
            self._name.setStyleSheet(f"""
                color: {Colors.TEXT_PRIMARY};
                font-size: 12px;
                font-weight: 600;
                background: transparent;
                border: none;
            """)
        else:
            self.setStyleSheet(f"""
                #LayerRow {{
                    background-color: {Colors.WHITE};
                    border-left: 2px solid transparent;
                    border-bottom: 1px solid {Colors.BORDER_SOFT};
                }}
                #LayerRow:hover {{
                    background-color: {Colors.G_50};
                }}
            """)
            self._name.setStyleSheet(f"""
                color: {Colors.TEXT_PRIMARY};
                font-size: 12px;
                background: transparent;
                border: none;
            """)

    def set_active(self, active: bool):
        if self._active != active:
            self._active = active
            self._apply_style()

    def refresh(self):
        self._update_icons()
        self._name.setText(self.layer.name)
        self._lt.setCurrentText(self.layer.linetype)
        self._lw.setValue(self.layer.lineweight)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(ev.position().toPoint())
            if child not in (self._eye, self._lock, self._freeze, self._plot,
                              self._swatch, self._lt, self._lw):
                self.activated.emit(self.layer.name)
        elif ev.button() == Qt.MouseButton.RightButton:
            self._show_context(ev.globalPosition().toPoint())
        super().mousePressEvent(ev)

    def mouseDoubleClickEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(ev.position().toPoint())
            if child is self._name:
                self._start_rename()
        super().mouseDoubleClickEvent(ev)

    def _start_rename(self):
        new, ok = QInputDialog.getText(
            self, "Yeniden Adlandır", "Yeni katman adı:",
            QLineEdit.EchoMode.Normal, self.layer.name
        )
        if ok and new.strip() and new.strip() != self.layer.name:
            self.rename_requested.emit(self.layer.name, new.strip())

    def _show_context(self, pos):
        menu = QMenu(self)
        menu.addAction("Yeniden Adlandır", self._start_rename)
        menu.addAction("Renk Değiştir...",
                       lambda: self.color_clicked.emit(self.layer.name))
        menu.addSeparator()
        if self.layer.name != "0":
            menu.addAction("Sil", lambda: self.delete_requested.emit(self.layer.name))
        menu.exec(pos)


class LayersPanel(QWidget):
    layers_modified = pyqtSignal()
    active_layer_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.document = None
        self._active_layer = "0"
        self._rows = {}
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header satırı (kolon başlıkları)
        head = QFrame()
        head.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.G_100};
                border-bottom: 1px solid {Colors.BORDER};
            }}
        """)
        head.setFixedHeight(28)
        h = QHBoxLayout(head)
        h.setContentsMargins(8, 0, 8, 0)
        h.setSpacing(4)

        for text, w in [("⊙", 22), ("☼", 22), ("🔒", 22), ("✎", 22), ("●", 18)]:
            l = QLabel(text)
            l.setFixedWidth(w)
            l.setAlignment(Qt.AlignmentFlag.AlignCenter)
            l.setStyleSheet(f"color: {Colors.TEXT_TERTIARY}; font-size: 10px; "
                             f"background: transparent; border: none;")
            h.addWidget(l)

        name_lbl = QLabel("İSİM")
        name_lbl.setStyleSheet(f"color: {Colors.TEXT_TERTIARY}; font-size: 9px; "
                                f"font-weight: 700; letter-spacing: 0.5px; background: transparent; border: none;")
        h.addWidget(name_lbl, 1)

        lt_lbl = QLabel("ÇİZGİ TİPİ")
        lt_lbl.setFixedWidth(90)
        lt_lbl.setStyleSheet(f"color: {Colors.TEXT_TERTIARY}; font-size: 9px; "
                              f"font-weight: 700; letter-spacing: 0.5px; background: transparent; border: none;")
        h.addWidget(lt_lbl)

        lw_lbl = QLabel("KAL.")
        lw_lbl.setFixedWidth(64)
        lw_lbl.setStyleSheet(f"color: {Colors.TEXT_TERTIARY}; font-size: 9px; "
                              f"font-weight: 700; letter-spacing: 0.5px; background: transparent; border: none;")
        h.addWidget(lw_lbl)

        layout.addWidget(head)

        # Liste alanı
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._list_widget = QWidget()
        self._list_widget.setStyleSheet(f"background-color: {Colors.WHITE};")
        self._list_layout = QVBoxLayout(self._list_widget)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(0)
        self._list_layout.addStretch()
        scroll.setWidget(self._list_widget)
        layout.addWidget(scroll, 1)

        # Footer
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{ background-color: {Colors.BG_PANEL};
                      border-top: 1px solid {Colors.BORDER}; }}
        """)
        f = QHBoxLayout(footer)
        f.setContentsMargins(8, 6, 8, 6)
        add_btn = QPushButton("+ Yeni Katman")
        add_btn.clicked.connect(self._add_layer)
        f.addWidget(add_btn)
        f.addStretch()
        info_lbl = QLabel("")
        info_lbl.setStyleSheet(f"color: {Colors.TEXT_TERTIARY}; font-size: 11px; "
                                f"background: transparent; border: none;")
        self._info_label = info_lbl
        f.addWidget(info_lbl)
        layout.addWidget(footer)

    def set_document(self, doc):
        self.document = doc
        if doc:
            self._active_layer = next(iter(doc.layers.keys()), "0")
        self.refresh()

    def get_active_layer(self):
        return self._active_layer

    def refresh(self):
        for row in self._rows.values():
            row.setParent(None)
            row.deleteLater()
        self._rows.clear()

        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

        if not self.document:
            self._list_layout.addStretch()
            self._info_label.setText("")
            return

        if self._active_layer not in self.document.layers:
            self._active_layer = next(iter(self.document.layers.keys()), "0")

        for name, layer in self.document.layers.items():
            row = LayerRow(layer, self.document, is_active=(name == self._active_layer))
            row.activated.connect(self._on_activated)
            row.visibility_toggled.connect(self._on_visibility)
            row.lock_toggled.connect(self._on_lock)
            row.freeze_toggled.connect(self._on_freeze)
            row.plot_toggled.connect(self._on_plot)
            row.color_clicked.connect(self._on_color)
            row.rename_requested.connect(self._on_rename)
            row.delete_requested.connect(self._on_delete)
            row.linetype_changed.connect(self._on_linetype)
            row.lineweight_changed.connect(self._on_lineweight)
            self._list_layout.addWidget(row)
            self._rows[name] = row

        self._list_layout.addStretch()
        self._info_label.setText(f"{len(self.document.layers)} katman")

    def _on_activated(self, name):
        if name == self._active_layer:
            return
        self._active_layer = name
        for n, row in self._rows.items():
            row.set_active(n == name)
        self.active_layer_changed.emit(name)

    def _add_layer(self):
        if not self.document:
            return
        n = 1
        while f"Katman{n}" in self.document.layers:
            n += 1
        name = f"Katman{n}"
        text, ok = QInputDialog.getText(self, "Yeni Katman", "Katman adı:",
                                          QLineEdit.EchoMode.Normal, name)
        if not ok or not text.strip():
            return
        text = text.strip()
        if text in self.document.layers:
            QMessageBox.warning(self, "Hata", f"'{text}' adlı katman zaten var.")
            return
        from app.core.commands import AddLayerCommand
        # Doğrudan ekle (komut sistemi ile değil — basit katman ekleme)
        self.document.add_layer(Layer(name=text))
        self._active_layer = text
        self.refresh()
        self.layers_modified.emit()
        self.active_layer_changed.emit(text)

    def _on_visibility(self, name):
        l = self.document.layers.get(name)
        if l:
            l.visible = not l.visible
            self.document.mark_modified()
            self._rows[name].refresh()
            self.layers_modified.emit()

    def _on_lock(self, name):
        l = self.document.layers.get(name)
        if l:
            l.locked = not l.locked
            self.document.mark_modified()
            self._rows[name].refresh()
            self.layers_modified.emit()

    def _on_freeze(self, name):
        if name == "0":
            return
        l = self.document.layers.get(name)
        if l:
            l.frozen = not l.frozen
            self.document.mark_modified()
            self._rows[name].refresh()
            self.layers_modified.emit()

    def _on_plot(self, name):
        l = self.document.layers.get(name)
        if l:
            l.plottable = not l.plottable
            self.document.mark_modified()
            self._rows[name].refresh()
            self.layers_modified.emit()

    def _on_color(self, name):
        l = self.document.layers.get(name)
        if not l:
            return
        c = QColorDialog.getColor(QColor(l.color), self, "Katman Rengi")
        if c.isValid():
            l.color = c.name()
            self.document.mark_modified()
            self._rows[name].refresh()
            self.layers_modified.emit()

    def _on_rename(self, old, new):
        if new in self.document.layers:
            QMessageBox.warning(self, "Hata", f"'{new}' zaten var.")
            return
        if self.document.rename_layer(old, new):
            if self._active_layer == old:
                self._active_layer = new
            self.refresh()
            self.layers_modified.emit()

    def _on_delete(self, name):
        if name == "0":
            return
        layer = self.document.layers.get(name)
        if not layer:
            return
        count = sum(1 for e in self.document.entities if e.layer == name)
        msg = f"'{name}' katmanını sil?"
        if count > 0:
            msg += f"\n\n{count} nesne '0' katmanına taşınacak."
        if QMessageBox.question(self, "Sil", msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        if self.document.remove_layer(name):
            if self._active_layer == name:
                self._active_layer = "0"
            self.refresh()
            self.layers_modified.emit()
            self.active_layer_changed.emit(self._active_layer)

    def _on_linetype(self, name, ltname):
        l = self.document.layers.get(name)
        if l:
            l.linetype = ltname
            self.document.mark_modified()
            self.layers_modified.emit()

    def _on_lineweight(self, name, value):
        l = self.document.layers.get(name)
        if l:
            l.lineweight = value
            self.document.mark_modified()
            self.layers_modified.emit()
