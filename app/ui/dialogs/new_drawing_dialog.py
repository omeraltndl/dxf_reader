"""
Yeni Çizim Diyalogu — şablon seçimi ve özel boyut.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QLineEdit, QDoubleSpinBox, QComboBox, QGridLayout, QGroupBox,
    QDialogButtonBox,
)

from app.ui.theme import Colors


class NewDrawingDialog(QDialog):
    def __init__(self, parent=None, default_name="Yeni Çizim"):
        super().__init__(parent)
        self.setWindowTitle("Yeni Çizim")
        self.setMinimumWidth(440)
        self.setStyleSheet(f"QDialog {{ background-color: {Colors.BG_PANEL}; }}")
        self._build(default_name)

    def _build(self, default_name):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Başlık
        title = QLabel("Yeni Çizim Oluştur")
        title.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY}; font-size: 16px; font-weight: 600; "
            f"background: transparent;"
        )
        layout.addWidget(title)

        # İsim
        name_box = QHBoxLayout()
        name_lbl = QLabel("Çizim Adı:")
        name_lbl.setFixedWidth(90)
        name_lbl.setStyleSheet(
            f"color: {Colors.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        name_box.addWidget(name_lbl)

        self._name_edit = QLineEdit(default_name)
        name_box.addWidget(self._name_edit, 1)
        layout.addLayout(name_box)

        # Şablon
        tmpl_box = QHBoxLayout()
        tmpl_lbl = QLabel("Şablon:")
        tmpl_lbl.setFixedWidth(90)
        tmpl_lbl.setStyleSheet(
            f"color: {Colors.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        tmpl_box.addWidget(tmpl_lbl)

        self._tmpl = QComboBox()
        self._tmpl.addItem("A4 Yatay (297×210)",  (297, 210))
        self._tmpl.addItem("A4 Dikey (210×297)",  (210, 297))
        self._tmpl.addItem("A3 Yatay (420×297)",  (420, 297))
        self._tmpl.addItem("A3 Dikey (297×420)",  (297, 420))
        self._tmpl.addItem("A2 Yatay (594×420)",  (594, 420))
        self._tmpl.addItem("A1 Yatay (841×594)",  (841, 594))
        self._tmpl.addItem("A0 Yatay (1189×841)", (1189, 841))
        self._tmpl.addItem("1000×1000",           (1000, 1000))
        self._tmpl.addItem("Özel...",             None)
        self._tmpl.currentIndexChanged.connect(self._on_tmpl_changed)
        tmpl_box.addWidget(self._tmpl, 1)
        layout.addLayout(tmpl_box)

        # Özel boyut
        size_grid = QGridLayout()
        size_grid.setHorizontalSpacing(8)
        size_grid.setVerticalSpacing(6)

        size_grid.addWidget(QLabel("Genişlik:"), 0, 0)
        self._w = QDoubleSpinBox()
        self._w.setRange(10, 100000)
        self._w.setSingleStep(10)
        self._w.setSuffix(" mm")
        self._w.setValue(297)
        size_grid.addWidget(self._w, 0, 1)

        size_grid.addWidget(QLabel("Yükseklik:"), 1, 0)
        self._h = QDoubleSpinBox()
        self._h.setRange(10, 100000)
        self._h.setSingleStep(10)
        self._h.setSuffix(" mm")
        self._h.setValue(210)
        size_grid.addWidget(self._h, 1, 1)

        size_grid.addWidget(QLabel("Birim:"), 2, 0)
        self._unit = QComboBox()
        self._unit.addItems(["mm", "cm", "m", "inch"])
        size_grid.addWidget(self._unit, 2, 1)

        for i in range(3):
            lbl = size_grid.itemAtPosition(i, 0).widget()
            lbl.setFixedWidth(90)
            lbl.setStyleSheet(
                f"color: {Colors.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
            )

        layout.addLayout(size_grid)

        # Butonlar
        layout.addStretch()
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        ok_btn = btn_box.button(QDialogButtonBox.StandardButton.Ok)
        ok_btn.setText("Oluştur")
        ok_btn.setProperty("primary", True)
        ok_btn.setStyle(ok_btn.style())
        cancel_btn = btn_box.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setText("İptal")
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

        self._on_tmpl_changed()

    def _on_tmpl_changed(self):
        data = self._tmpl.currentData()
        if data is None:
            self._w.setEnabled(True)
            self._h.setEnabled(True)
            return
        w, h = data
        self._w.setValue(w)
        self._h.setValue(h)
        self._w.setEnabled(False)
        self._h.setEnabled(False)

    def get_values(self):
        return {
            "name": self._name_edit.text().strip() or "Yeni Çizim",
            "width": self._w.value(),
            "height": self._h.value(),
            "unit": self._unit.currentText(),
        }
