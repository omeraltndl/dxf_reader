"""
Klavye Kısayolları — AutoCAD'e benzer
"""

from dataclasses import dataclass


@dataclass
class Shortcut:
    name: str
    keys: str
    description: str


class Shortcuts:
    # ── Dosya ──
    NEW          = Shortcut("new",          "Ctrl+N",       "Yeni proje")
    OPEN         = Shortcut("open",         "Ctrl+O",       "Aç")
    SAVE         = Shortcut("save",         "Ctrl+S",       "Kaydet")
    SAVE_AS      = Shortcut("save_as",      "Ctrl+Shift+S", "Farklı kaydet")
    IMPORT_DXF   = Shortcut("import_dxf",   "Ctrl+I",       "DXF içe aktar")
    EXPORT_DXF   = Shortcut("export_dxf",   "Ctrl+E",       "DXF dışa aktar")
    PRINT        = Shortcut("print",        "Ctrl+P",       "Yazdır")
    QUIT         = Shortcut("quit",         "Ctrl+Q",       "Çık")
    CLOSE        = Shortcut("close",        "Ctrl+W",       "Projeyi kapat")

    # ── Düzenle ──
    UNDO         = Shortcut("undo",         "Ctrl+Z",       "Geri al")
    REDO         = Shortcut("redo",         "Ctrl+Y",       "İleri al")
    REDO_ALT     = Shortcut("redo_alt",     "Ctrl+Shift+Z", "İleri al")
    CUT          = Shortcut("cut",          "Ctrl+X",       "Kes")
    COPY         = Shortcut("copy",         "Ctrl+C",       "Kopyala")
    PASTE        = Shortcut("paste",        "Ctrl+V",       "Yapıştır")
    DELETE       = Shortcut("delete",       "Delete",       "Sil")
    SELECT_ALL   = Shortcut("select_all",   "Ctrl+A",       "Tümünü seç")
    DESELECT     = Shortcut("deselect",     "Esc",          "Seçimi kaldır")
    DUPLICATE    = Shortcut("duplicate",    "Ctrl+D",       "Çoğalt")

    # ── Çizim Araçları (AutoCAD harfleri) ──
    TOOL_SELECT  = Shortcut("tool_select",  "S",            "Seç")
    TOOL_LINE    = Shortcut("tool_line",    "L",            "Çizgi")
    TOOL_RECT    = Shortcut("tool_rect",    "R",            "Dikdörtgen")
    TOOL_CIRCLE  = Shortcut("tool_circle",  "C",            "Daire")
    TOOL_ARC     = Shortcut("tool_arc",     "A",            "Yay")
    TOOL_POLY    = Shortcut("tool_poly",    "P",            "Polyline")
    TOOL_ELLIPSE = Shortcut("tool_ellipse", "E",            "Elips")
    TOOL_SPLINE  = Shortcut("tool_spline",  "K",            "Spline")
    TOOL_TEXT    = Shortcut("tool_text",    "T",            "Metin")
    TOOL_MTEXT   = Shortcut("tool_mtext",   "Shift+T",      "Çoklu satır metin")
    TOOL_POINT   = Shortcut("tool_point",   "Shift+P",      "Nokta")
    TOOL_HATCH   = Shortcut("tool_hatch",   "H",            "Tarama")
    TOOL_POLYGON = Shortcut("tool_polygon", "G",            "Çokgen")
    TOOL_XLINE   = Shortcut("tool_xline",   "X",            "Sonsuz çizgi")
    TOOL_RAY     = Shortcut("tool_ray",     "Shift+X",      "Işın")

    # ── Modify (AutoCAD harfleri) ──
    MOVE         = Shortcut("move",         "M",            "Taşı")
    ROTATE       = Shortcut("rotate",       "Shift+R",      "Döndür")
    SCALE        = Shortcut("scale",        "Shift+S",      "Ölçekle")
    MIRROR       = Shortcut("mirror",       "Shift+M",      "Aynala")
    OFFSET       = Shortcut("offset",       "O",            "Offset")
    TRIM         = Shortcut("trim",         "Shift+TR",     "Kırp")
    EXTEND       = Shortcut("extend",       "Shift+E",      "Uzat")
    FILLET       = Shortcut("fillet",       "F",            "Yuvarla")
    CHAMFER      = Shortcut("chamfer",      "Shift+C",      "Eğ")
    EXPLODE      = Shortcut("explode",      "Shift+X",      "Patlat")

    # ── Boyutlandırma ──
    DIM_LINEAR   = Shortcut("dim_linear",   "D",            "Yatay/Dikey ölçü")
    DIM_ALIGNED  = Shortcut("dim_aligned",  "Shift+D",      "Eğik ölçü")
    DIM_ANGULAR  = Shortcut("dim_angular",  "Shift+A",      "Açı ölçüsü")
    DIM_RADIUS   = Shortcut("dim_radius",   "Ctrl+D",       "Yarıçap")
    DIM_DIAMETER = Shortcut("dim_diameter", "Ctrl+Shift+D", "Çap")

    # ── Görünüm ──
    ZOOM_IN      = Shortcut("zoom_in",      "Ctrl+=",       "Yakınlaştır")
    ZOOM_OUT     = Shortcut("zoom_out",     "Ctrl+-",       "Uzaklaştır")
    ZOOM_FIT     = Shortcut("zoom_fit",     "F2",           "Tümünü göster")
    ZOOM_RESET   = Shortcut("zoom_reset",   "Ctrl+0",       "Zoom sıfırla")
    ZOOM_WIN     = Shortcut("zoom_win",     "Ctrl+1",       "Pencere ile yakınlaştır")
    PAN          = Shortcut("pan",          "Space",        "Kaydır (basılı tut)")

    # ── Modlar (status bar toggle'ları) ──
    TOGGLE_GRID  = Shortcut("toggle_grid",  "F7",           "Izgara")
    TOGGLE_SNAP  = Shortcut("toggle_snap",  "F9",           "Snap")
    TOGGLE_ORTHO = Shortcut("toggle_ortho", "F8",           "Ortho")
    TOGGLE_POLAR = Shortcut("toggle_polar", "F10",          "Polar")
    TOGGLE_OSNAP = Shortcut("toggle_osnap", "F3",           "Object Snap")

    # ── Komut satırı ──
    COMMAND      = Shortcut("command",      "F11",          "Komut satırına odaklan")
    PROPS_PANEL  = Shortcut("props_panel",  "Ctrl+1",       "Özellikler")
    LAYER_PANEL  = Shortcut("layer_panel",  "Ctrl+2",       "Katmanlar")

    # ── Yardım ──
    HELP         = Shortcut("help",         "F1",           "Yardım")
