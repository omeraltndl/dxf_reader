"""
Tema — Profesyonel CAD görünümü
Soğuk gri tonlar, koyu sidebar, beyaz canvas.
"""


class Colors:
    # Saf
    WHITE = "#FFFFFF"
    BLACK = "#000000"

    # Soğuk gri palet (zinc)
    G_50  = "#FAFAFA"
    G_100 = "#F4F4F5"
    G_150 = "#ECECEE"
    G_200 = "#E4E4E7"
    G_250 = "#D8D8DC"
    G_300 = "#D4D4D8"
    G_400 = "#A1A1AA"
    G_500 = "#71717A"
    G_600 = "#52525B"
    G_700 = "#3F3F46"
    G_800 = "#27272A"
    G_850 = "#1F1F23"
    G_900 = "#18181B"
    G_950 = "#0A0A0B"

    # Vurgular (gerektiğinde)
    DANGER = "#DC2626"
    SUCCESS = "#16A34A"
    WARNING = "#D97706"
    INFO = "#2563EB"

    # Atamalar
    BG_BASE      = "#E0E0E3"
    BG_PANEL     = "#F4F4F5"
    BG_RAISED    = WHITE
    BG_SUNKEN    = "#ECECEE"
    BG_CANVAS    = "#FFFFFF"
    BG_SIDEBAR   = "#1F1F23"
    BG_TOOLBAR   = "#27272A"
    BG_STATUSBAR = "#18181B"
    BG_RIBBON    = "#FAFAFA"

    BORDER       = "#D4D4D8"
    BORDER_SOFT  = "#E4E4E7"
    BORDER_DARK  = "#A1A1AA"
    BORDER_HARD  = "#71717A"

    TEXT_PRIMARY   = "#18181B"
    TEXT_SECONDARY = "#52525B"
    TEXT_TERTIARY  = "#71717A"
    TEXT_MUTED     = "#A1A1AA"
    TEXT_INVERSE   = WHITE

    ACCENT       = "#18181B"
    ACCENT_HOVER = "#27272A"
    ACCENT_TEXT  = WHITE

    SIDEBAR_TEXT       = "#A1A1AA"
    SIDEBAR_TEXT_ACTIVE = WHITE
    SIDEBAR_HOVER      = "#27272A"
    SIDEBAR_ACTIVE     = "#3F3F46"
    SIDEBAR_BORDER     = "#0A0A0B"

    # Canvas
    GRID_MAJOR = "#D4D4D8"
    GRID_MINOR = "#ECECEE"
    GRID_AXIS  = "#71717A"
    AXIS_X     = "#DC2626"   # kırmızı X
    AXIS_Y     = "#16A34A"   # yeşil Y

    SELECTION       = "#2563EB"
    SELECTION_FILL  = "#DBEAFE"
    HOVER_FILL      = "#F4F4F5"

    OSNAP_COLOR     = "#16A34A"  # yeşil snap işaretçileri
    PREVIEW_COLOR   = "#2563EB"  # mavi önizleme

    ENTITY_DEFAULT = "#27272A"


def get_stylesheet() -> str:
    C = Colors
    return f"""
QWidget {{
    font-family: -apple-system, "Segoe UI", "Inter", system-ui, sans-serif;
    font-size: 12px;
    color: {C.TEXT_PRIMARY};
}}
QMainWindow, QWidget {{
    background-color: {C.BG_PANEL};
}}
QLabel {{
    background: transparent;
    border: none;
    color: {C.TEXT_PRIMARY};
}}

/* MENU */
QMenuBar {{
    background-color: {C.BG_TOOLBAR};
    color: {C.WHITE};
    border: none;
    border-bottom: 1px solid {C.G_950};
    padding: 2px 4px;
    font-size: 12px;
}}
QMenuBar::item {{
    background: transparent;
    padding: 5px 11px;
    border-radius: 3px;
    color: {C.G_300};
}}
QMenuBar::item:selected {{
    background-color: {C.G_700};
    color: {C.WHITE};
}}
QMenuBar::item:pressed {{
    background-color: {C.G_800};
}}

QMenu {{
    background-color: {C.WHITE};
    border: 1px solid {C.BORDER};
    border-radius: 4px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 24px 6px 14px;
    border-radius: 3px;
    color: {C.TEXT_PRIMARY};
    margin: 1px;
}}
QMenu::item:selected {{
    background-color: {C.G_100};
}}
QMenu::item:disabled {{
    color: {C.TEXT_MUTED};
}}
QMenu::separator {{
    height: 1px;
    background-color: {C.BORDER_SOFT};
    margin: 4px 8px;
}}

/* TOOLBAR */
QToolBar {{
    background-color: {C.BG_RIBBON};
    border: none;
    border-bottom: 1px solid {C.BORDER};
    padding: 4px 6px;
    spacing: 2px;
}}
QToolBar::separator {{
    background-color: {C.BORDER};
    width: 1px;
    margin: 4px 4px;
}}
QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 4px 9px;
    color: {C.TEXT_SECONDARY};
    font-weight: 500;
    font-size: 12px;
}}
QToolButton:hover {{
    background-color: {C.G_150};
    color: {C.TEXT_PRIMARY};
}}
QToolButton:pressed, QToolButton:checked {{
    background-color: {C.G_900};
    color: {C.WHITE};
}}
QToolButton:disabled {{
    color: {C.TEXT_MUTED};
}}

/* STATUS BAR */
QStatusBar {{
    background-color: {C.BG_STATUSBAR};
    color: {C.G_300};
    border: none;
    padding: 2px 10px;
    font-size: 11px;
    min-height: 26px;
}}
QStatusBar::item {{ border: none; }}
QStatusBar QLabel {{
    color: {C.G_300};
    padding: 0 8px;
}}

/* DOCK */
QDockWidget {{
    background-color: {C.BG_PANEL};
    color: {C.TEXT_PRIMARY};
}}
QDockWidget::title {{
    background-color: {C.BG_PANEL};
    border-bottom: 1px solid {C.BORDER};
    padding: 7px 14px;
    font-weight: 600;
    font-size: 11px;
    text-align: left;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: {C.TEXT_SECONDARY};
}}

/* BUTONLAR */
QPushButton {{
    background-color: {C.WHITE};
    border: 1px solid {C.BORDER_DARK};
    border-radius: 4px;
    padding: 5px 12px;
    color: {C.TEXT_PRIMARY};
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {C.G_50};
    border-color: {C.G_400};
}}
QPushButton:pressed {{
    background-color: {C.G_100};
}}
QPushButton:disabled {{
    background-color: {C.G_50};
    color: {C.TEXT_MUTED};
    border-color: {C.BORDER_SOFT};
}}

QPushButton[primary="true"] {{
    background-color: {C.G_900};
    color: {C.WHITE};
    border: 1px solid {C.G_950};
    font-weight: 600;
}}
QPushButton[primary="true"]:hover {{
    background-color: {C.G_800};
}}
QPushButton[primary="true"]:disabled {{
    background-color: {C.G_400};
    color: {C.G_200};
    border-color: {C.G_400};
}}

QPushButton[danger="true"] {{
    color: {C.DANGER};
}}
QPushButton[danger="true"]:hover {{
    background-color: #FEF2F2;
    border-color: {C.DANGER};
}}

/* INPUT */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background-color: {C.WHITE};
    border: 1px solid {C.BORDER_DARK};
    border-radius: 3px;
    padding: 4px 8px;
    color: {C.TEXT_PRIMARY};
    selection-background-color: {C.G_800};
    selection-color: {C.WHITE};
    min-height: 16px;
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border-color: {C.G_900};
}}
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
    background-color: {C.G_50};
    color: {C.TEXT_MUTED};
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-position: top right;
    width: 13px;
    background: transparent;
    border: none;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-position: bottom right;
    width: 13px;
    background: transparent;
    border: none;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: none;
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-bottom: 4px solid {C.G_500};
    width: 0; height: 0;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: none;
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-top: 4px solid {C.G_500};
    width: 0; height: 0;
}}
QComboBox::drop-down {{
    border: none;
    width: 18px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-top: 4px solid {C.G_500};
    width: 0; height: 0;
}}
QComboBox QAbstractItemView {{
    background-color: {C.WHITE};
    border: 1px solid {C.BORDER};
    border-radius: 3px;
    padding: 2px;
    selection-background-color: {C.G_100};
    selection-color: {C.TEXT_PRIMARY};
    outline: 0;
}}

/* LİSTE */
QListWidget, QTreeWidget {{
    background-color: {C.WHITE};
    border: 1px solid {C.BORDER};
    border-radius: 3px;
    outline: 0;
    padding: 0;
    alternate-background-color: {C.G_50};
}}
QListWidget::item, QTreeWidget::item {{
    padding: 5px 8px;
    border: none;
    color: {C.TEXT_PRIMARY};
}}
QListWidget::item:hover, QTreeWidget::item:hover {{
    background-color: {C.G_50};
}}
QListWidget::item:selected, QTreeWidget::item:selected {{
    background-color: {C.G_100};
    color: {C.TEXT_PRIMARY};
    border-left: 2px solid {C.G_900};
}}

QHeaderView::section {{
    background-color: {C.G_100};
    border: none;
    border-bottom: 1px solid {C.BORDER};
    padding: 5px 10px;
    font-weight: 600;
    font-size: 10px;
    color: {C.TEXT_SECONDARY};
    text-transform: uppercase;
    letter-spacing: 0.4px;
}}

/* CHECKBOX */
QCheckBox {{
    color: {C.TEXT_PRIMARY};
    spacing: 6px;
    background: transparent;
}}
QCheckBox::indicator {{
    width: 13px;
    height: 13px;
    border: 1px solid {C.BORDER_DARK};
    border-radius: 2px;
    background-color: {C.WHITE};
}}
QCheckBox::indicator:hover {{
    border-color: {C.G_700};
}}
QCheckBox::indicator:checked {{
    background-color: {C.G_900};
    border-color: {C.G_900};
}}

/* SCROLL */
QScrollBar:vertical {{
    background: transparent;
    width: 9px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {C.G_300};
    border-radius: 4px;
    min-height: 30px;
    margin: 1px;
}}
QScrollBar::handle:vertical:hover {{ background: {C.G_400}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0; background: transparent;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 9px;
    margin: 0;
}}
QScrollBar::handle:horizontal {{
    background: {C.G_300};
    border-radius: 4px;
    min-width: 30px;
    margin: 1px;
}}
QScrollBar::handle:horizontal:hover {{ background: {C.G_400}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0; background: transparent;
}}

/* SPLITTER */
QSplitter::handle {{ background-color: {C.BORDER}; }}
QSplitter::handle:hover {{ background-color: {C.G_500}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}

/* TOOLTIP */
QToolTip {{
    background-color: {C.G_900};
    color: {C.WHITE};
    border: 1px solid {C.G_700};
    padding: 5px 9px;
    border-radius: 3px;
    font-size: 11px;
}}

/* TAB */
QTabWidget::pane {{
    border: 1px solid {C.BORDER};
    border-top: none;
    background-color: {C.BG_PANEL};
}}
QTabBar {{ background-color: transparent; }}
QTabBar::tab {{
    background-color: transparent;
    color: {C.TEXT_SECONDARY};
    border: none;
    border-bottom: 2px solid transparent;
    padding: 7px 14px;
    font-weight: 500;
    font-size: 12px;
}}
QTabBar::tab:selected {{
    color: {C.TEXT_PRIMARY};
    border-bottom: 2px solid {C.G_900};
}}
QTabBar::tab:hover:!selected {{
    color: {C.TEXT_PRIMARY};
}}

/* GROUP BOX */
QGroupBox {{
    background-color: transparent;
    border: 1px solid {C.BORDER};
    border-radius: 4px;
    margin-top: 12px;
    padding-top: 6px;
    font-weight: 600;
    font-size: 10px;
    color: {C.TEXT_SECONDARY};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 6px;
    background-color: {C.BG_PANEL};
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

/* DIALOG */
QDialog {{ background-color: {C.BG_PANEL}; }}
QMessageBox {{ background-color: {C.WHITE}; }}
QMessageBox QLabel {{ color: {C.TEXT_PRIMARY}; min-width: 320px; }}
"""
