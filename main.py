"""
DXF CAD Pro — uygulama giriş noktası
"""

import sys
import logging
from pathlib import Path

# Proje kökünü import yoluna ekle
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt

from app.ui.theme import get_stylesheet
from app.ui.main_window import MainWindow


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def main():
    setup_logging()

    app = QApplication(sys.argv)
    app.setApplicationName("DXF CAD Pro")
    app.setOrganizationName("DXF CAD Pro")
    app.setApplicationVersion("5.0")

    # Varsayılan font
    font = QFont("-apple-system", 12)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    app.setFont(font)

    # Tema
    app.setStyleSheet(get_stylesheet())

    win = MainWindow()
    win.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
