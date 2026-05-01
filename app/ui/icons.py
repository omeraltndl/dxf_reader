"""
Tool ikonları — Unicode glyphler.
"""

from app.models import DrawTool


# Çizim araçları için ikonlar
TOOL_ICONS = {
    DrawTool.SELECT:      "▱",
    DrawTool.PAN:         "✣",
    DrawTool.LINE:        "／",
    DrawTool.RECT:        "▭",
    DrawTool.CIRCLE_CR:   "○",
    DrawTool.CIRCLE_2P:   "◯",
    DrawTool.CIRCLE_3P:   "◎",
    DrawTool.ARC_3P:      "◜",
    DrawTool.ARC_CSE:     "◠",
    DrawTool.ELLIPSE:     "◯",
    DrawTool.POLYGON:     "⬠",
    DrawTool.POLYLINE:    "⌇",
    DrawTool.SPLINE:      "～",
    DrawTool.TEXT:        "T",
    DrawTool.MTEXT:       "¶",
    DrawTool.POINT:       "·",
    DrawTool.HATCH:       "▦",
    DrawTool.XLINE:       "⟷",
    DrawTool.RAY:         "→",

    DrawTool.DIM_LINEAR:   "↔",
    DrawTool.DIM_ALIGNED:  "⤢",
    DrawTool.DIM_ANGULAR:  "∠",
    DrawTool.DIM_RADIAL:   "R",
    DrawTool.DIM_DIAMETER: "Ø",

    DrawTool.MOVE:    "✥",
    DrawTool.COPY:    "❏",
    DrawTool.ROTATE:  "↻",
    DrawTool.SCALE:   "⇲",
    DrawTool.MIRROR:  "▷◁",
    DrawTool.OFFSET:  "≡",
    DrawTool.TRIM:    "✂",
    DrawTool.EXTEND:  "⇥",
    DrawTool.FILLET:  "⌒",
    DrawTool.CHAMFER: "◢",
    DrawTool.ARRAY:   "▦",
}


# Entity tip ikonları
ENTITY_ICONS = {
    "line":     "／",
    "circle":   "○",
    "arc":      "◜",
    "ellipse":  "◯",
    "rect":     "▭",
    "polyline": "⌇",
    "spline":   "～",
    "text":     "T",
    "mtext":    "¶",
    "point":    "·",
    "hatch":    "▦",
    "dim_linear":  "↔",
    "dim_aligned": "⤢",
    "dim_angular": "∠",
    "dim_radial":  "R",
    "dim_diameter":"Ø",
    "xline":    "⟷",
    "ray":      "→",
    "block_ref":"⊞",
}


# Entity tip Türkçe isimleri
ENTITY_NAMES = {
    "line":     "Çizgi",
    "circle":   "Daire",
    "arc":      "Yay",
    "ellipse":  "Elips",
    "rect":     "Dikdörtgen",
    "polyline": "Polyline",
    "spline":   "Spline",
    "text":     "Metin",
    "mtext":    "Çoklu Metin",
    "point":    "Nokta",
    "hatch":    "Tarama",
    "dim_linear":  "Doğrusal Ölçü",
    "dim_aligned": "Eğik Ölçü",
    "dim_angular": "Açı Ölçüsü",
    "dim_radial":  "Yarıçap",
    "dim_diameter":"Çap",
    "xline":    "Sonsuz Çizgi",
    "ray":      "Işın",
    "block_ref":"Blok",
}


def tool_icon(tool: DrawTool) -> str:
    return TOOL_ICONS.get(tool, "?")


def entity_icon(kind: str) -> str:
    return ENTITY_ICONS.get(kind, "?")


def entity_name(kind: str) -> str:
    return ENTITY_NAMES.get(kind, kind)
