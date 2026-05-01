"""
Komut Satırı (Command Line) — AutoCAD tarzı
Alt kısımda: prompt, geçmiş, koordinat girişi.
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QKeyEvent
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QFrame,
)

from app.ui.theme import Colors


class CommandLine(QWidget):
    command_entered = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history = []
        self._history_idx = -1
        self.setStyleSheet(f"""
            CommandLine {{
                background-color: {Colors.G_900};
                border-top: 1px solid {Colors.G_950};
            }}
        """)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Geçmiş satırları
        self._log = QPlainTextEdit()
        self._log.setReadOnly(True)
        self._log.setFixedHeight(64)
        self._log.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._log.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {Colors.G_900};
                color: {Colors.G_300};
                border: none;
                font-family: 'SF Mono', 'Consolas', 'Menlo', monospace;
                font-size: 11px;
                padding: 6px 12px;
            }}
        """)
        f = QFont("SF Mono", 10)
        f.setStyleHint(QFont.StyleHint.Monospace)
        self._log.setFont(f)
        layout.addWidget(self._log)

        # Prompt + input
        bottom = QFrame()
        bottom.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.G_950};
                border-top: 1px solid {Colors.G_800};
            }}
        """)
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(12, 4, 12, 4)
        bl.setSpacing(8)

        self._prompt = QLabel("Komut:")
        self._prompt.setStyleSheet(f"""
            color: {Colors.G_400};
            font-family: 'SF Mono', 'Consolas', monospace;
            font-size: 11px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)
        bl.addWidget(self._prompt)

        self._input = QLineEdit()
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background-color: transparent;
                color: {Colors.WHITE};
                border: none;
                font-family: 'SF Mono', 'Consolas', monospace;
                font-size: 12px;
                padding: 4px 0;
            }}
        """)
        self._input.returnPressed.connect(self._on_submit)
        self._input.installEventFilter(self)
        bl.addWidget(self._input, 1)

        layout.addWidget(bottom)

        self.setFixedHeight(96)

    def eventFilter(self, obj, ev):
        if obj is self._input and ev.type() == QKeyEvent.Type.KeyPress:
            if ev.key() == Qt.Key.Key_Up:
                self._history_back()
                return True
            elif ev.key() == Qt.Key.Key_Down:
                self._history_forward()
                return True
            elif ev.key() == Qt.Key.Key_Escape:
                self._input.clear()
                return True
        return super().eventFilter(obj, ev)

    def _on_submit(self):
        text = self._input.text().strip()
        if not text:
            return
        self._history.append(text)
        self._history_idx = len(self._history)
        self.append_log(f"> {text}")
        self._input.clear()
        self.command_entered.emit(text)

    def _history_back(self):
        if not self._history:
            return
        self._history_idx = max(0, self._history_idx - 1)
        self._input.setText(self._history[self._history_idx])

    def _history_forward(self):
        if not self._history:
            return
        if self._history_idx < len(self._history) - 1:
            self._history_idx += 1
            self._input.setText(self._history[self._history_idx])
        else:
            self._history_idx = len(self._history)
            self._input.clear()

    def set_prompt(self, text: str):
        self._prompt.setText(text or "Komut:")

    def append_log(self, text: str):
        self._log.appendPlainText(text)
        bar = self._log.verticalScrollBar()
        bar.setValue(bar.maximum())

    def focus_input(self):
        self._input.setFocus()
