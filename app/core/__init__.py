"""İş mantığı modülleri"""

import importlib

# Bağımsız modüller — doğrudan
from app.core import geometry
from app.core import coordinate
from app.core.coordinate import parse_coordinate, format_coordinate, CoordParseError


def __getattr__(name):
    """app.models'a bağımlı modüller — talep üzerine import"""
    submodule_map = {
        "modify": "app.core.modify",
        "osnap": "app.core.osnap",
    }
    attr_map = {
        "Command":              ("app.core.commands", "Command"),
        "CommandHistory":       ("app.core.commands", "CommandHistory"),
        "AddEntityCommand":     ("app.core.commands", "AddEntityCommand"),
        "AddEntitiesCommand":   ("app.core.commands", "AddEntitiesCommand"),
        "RemoveEntitiesCommand":("app.core.commands", "RemoveEntitiesCommand"),
        "TranslateCommand":     ("app.core.commands", "TranslateCommand"),
        "RotateCommand":        ("app.core.commands", "RotateCommand"),
        "ScaleCommand":         ("app.core.commands", "ScaleCommand"),
        "ReplaceEntitiesCommand":("app.core.commands","ReplaceEntitiesCommand"),
        "ChangePropertyCommand":("app.core.commands", "ChangePropertyCommand"),
        "BatchPropertyCommand": ("app.core.commands", "BatchPropertyCommand"),
        "AddLayerCommand":      ("app.core.commands", "AddLayerCommand"),
        "RemoveLayerCommand":   ("app.core.commands", "RemoveLayerCommand"),
        "save_document":        ("app.core.document_io", "save_document"),
        "load_document":        ("app.core.document_io", "load_document"),
        "DocumentIOError":      ("app.core.document_io", "DocumentIOError"),
        "RecentFiles":          ("app.core.document_io", "RecentFiles"),
        "import_dxf":           ("app.core.dxf_io", "import_dxf"),
        "export_dxf":           ("app.core.dxf_io", "export_dxf"),
        "DXFError":             ("app.core.dxf_io", "DXFError"),
        "find_osnap":           ("app.core.osnap", "find_osnap"),
        "SnapHit":              ("app.core.osnap", "SnapHit"),
    }
    if name in submodule_map:
        return importlib.import_module(submodule_map[name])
    if name in attr_map:
        modname, attr = attr_map[name]
        m = importlib.import_module(modname)
        return getattr(m, attr)
    raise AttributeError(f"module 'app.core' has no attribute '{name}'")
