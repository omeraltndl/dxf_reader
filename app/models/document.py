"""
Belge (Document)
Bir CAD projesinin tam içeriği:
  - Entities (çizim nesneleri)
  - Layers
  - Linetypes
  - Blocks
  - Sayfa boyutu, birimler, ayarlar
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional

from app.models.entities import Entity
from app.models.layer import Layer
from app.models.linetype import Linetype, STANDARD_LINETYPES
from app.models.block import Block


@dataclass
class DocumentMeta:
    name: str = "Yeni Çizim"
    author: str = ""
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    modified_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self):
        return {"name": self.name, "author": self.author, "description": self.description,
                "created_at": self.created_at, "modified_at": self.modified_at}

    @classmethod
    def from_dict(cls, d):
        return cls(
            name=d.get("name", "Yeni Çizim"),
            author=d.get("author", ""),
            description=d.get("description", ""),
            created_at=d.get("created_at", datetime.now().isoformat()),
            modified_at=d.get("modified_at", datetime.now().isoformat()),
        )


@dataclass
class Settings:
    """Belge ayarları"""
    units: str = "mm"               # mm, cm, m, inch
    grid_size: float = 10.0
    grid_visible: bool = True
    snap_size: float = 5.0
    snap_enabled: bool = True
    ortho: bool = False             # F8 - dik yakalama
    polar: bool = False             # polar tracking
    polar_angle: float = 45.0
    osnap_enabled: bool = True
    osnap_modes: List[str] = field(default_factory=lambda: [
        "endpoint", "midpoint", "center", "intersection", "perpendicular"
    ])
    background_color: str = "#FFFFFF"
    isolate_active_layer: bool = False

    def to_dict(self):
        return {
            "units": self.units,
            "grid_size": self.grid_size,
            "grid_visible": self.grid_visible,
            "snap_size": self.snap_size,
            "snap_enabled": self.snap_enabled,
            "ortho": self.ortho,
            "polar": self.polar,
            "polar_angle": self.polar_angle,
            "osnap_enabled": self.osnap_enabled,
            "osnap_modes": list(self.osnap_modes),
            "background_color": self.background_color,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            units=d.get("units", "mm"),
            grid_size=d.get("grid_size", 10.0),
            grid_visible=d.get("grid_visible", True),
            snap_size=d.get("snap_size", 5.0),
            snap_enabled=d.get("snap_enabled", True),
            ortho=d.get("ortho", False),
            polar=d.get("polar", False),
            polar_angle=d.get("polar_angle", 45.0),
            osnap_enabled=d.get("osnap_enabled", True),
            osnap_modes=list(d.get("osnap_modes", ["endpoint", "midpoint", "center"])),
            background_color=d.get("background_color", "#FFFFFF"),
        )


class Document:
    FORMAT_VERSION = "2.0"
    FILE_EXTENSION = ".dcad"     # DXF CAD project

    def __init__(self, name: str = "Yeni Çizim",
                 width: float = 1000.0, height: float = 1000.0):
        self.id = str(uuid.uuid4())
        self.meta = DocumentMeta(name=name)
        self.entities: List[Entity] = []
        self.layers: Dict[str, Layer] = {"0": Layer.default()}
        self.linetypes: Dict[str, Linetype] = dict(STANDARD_LINETYPES)
        self.blocks: Dict[str, Block] = {}
        self.settings = Settings()
        self.width = width
        self.height = height
        self.file_path: Optional[str] = None
        self._modified = False

    # ── Modifikasyon ──────────────────────────────────────────────────────

    def mark_modified(self):
        self._modified = True
        self.meta.modified_at = datetime.now().isoformat()

    def mark_saved(self):
        self._modified = False

    @property
    def is_modified(self) -> bool:
        return self._modified

    @property
    def display_title(self) -> str:
        prefix = "● " if self._modified else ""
        return f"{prefix}{self.meta.name}"

    # ── Entity ────────────────────────────────────────────────────────────

    def add_entity(self, e: Entity):
        self.entities.append(e)
        self.mark_modified()

    def add_entities(self, entities: List[Entity]):
        self.entities.extend(entities)
        self.mark_modified()

    def remove_entity(self, eid: str):
        self.entities = [e for e in self.entities if e.id != eid]
        self.mark_modified()

    def remove_entities(self, ids: List[str]):
        s = set(ids)
        self.entities = [e for e in self.entities if e.id not in s]
        self.mark_modified()

    def get_entity(self, eid: str) -> Optional[Entity]:
        for e in self.entities:
            if e.id == eid:
                return e
        return None

    def selected_entities(self) -> List[Entity]:
        return [e for e in self.entities if e.selected]

    def deselect_all(self):
        for e in self.entities:
            e.selected = False

    def select_all(self):
        for e in self.entities:
            layer = self.layers.get(e.layer)
            if layer and layer.visible and not layer.locked and not layer.frozen:
                e.selected = True

    def visible_entities(self) -> List[Entity]:
        return [
            e for e in self.entities
            if (layer := self.layers.get(e.layer))
            and layer.visible and not layer.frozen
        ]

    def selectable_entities(self) -> List[Entity]:
        return [
            e for e in self.entities
            if (layer := self.layers.get(e.layer))
            and layer.visible and not layer.frozen and not layer.locked
        ]

    def clear(self):
        self.entities.clear()
        self.mark_modified()

    # ── Katman ────────────────────────────────────────────────────────────

    def add_layer(self, layer: Layer) -> bool:
        if layer.name not in self.layers:
            self.layers[layer.name] = layer
            self.mark_modified()
            return True
        return False

    def remove_layer(self, name: str) -> bool:
        if name == "0":
            return False
        if name in self.layers:
            for e in self.entities:
                if e.layer == name:
                    e.layer = "0"
            del self.layers[name]
            self.mark_modified()
            return True
        return False

    def rename_layer(self, old: str, new: str) -> bool:
        if old == "0" or old not in self.layers or new in self.layers:
            return False
        layer = self.layers.pop(old)
        layer.name = new
        self.layers[new] = layer
        for e in self.entities:
            if e.layer == old:
                e.layer = new
        self.mark_modified()
        return True

    # ── Block ─────────────────────────────────────────────────────────────

    def add_block(self, block: Block) -> bool:
        if block.name not in self.blocks:
            self.blocks[block.name] = block
            self.mark_modified()
            return True
        return False

    def remove_block(self, name: str) -> bool:
        if name in self.blocks:
            del self.blocks[name]
            self.mark_modified()
            return True
        return False

    # ── Serialize ─────────────────────────────────────────────────────────

    def to_dict(self) -> Dict[str, Any]:
        return {
            "format": "dcad",
            "version": self.FORMAT_VERSION,
            "id": self.id,
            "meta": self.meta.to_dict(),
            "settings": self.settings.to_dict(),
            "width": self.width,
            "height": self.height,
            "layers": [l.to_dict() for l in self.layers.values()],
            "linetypes": [lt.to_dict() for lt in self.linetypes.values()],
            "blocks": [b.to_dict() for b in self.blocks.values()],
            "entities": [e.to_dict() for e in self.entities],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Document":
        doc = cls(name=d["meta"]["name"])
        doc.id = d.get("id", str(uuid.uuid4()))
        doc.meta = DocumentMeta.from_dict(d["meta"])
        doc.settings = Settings.from_dict(d.get("settings", {}))
        doc.width = d.get("width", 1000.0)
        doc.height = d.get("height", 1000.0)

        doc.layers = {l["name"]: Layer.from_dict(l) for l in d.get("layers", [])}
        if "0" not in doc.layers:
            doc.layers["0"] = Layer.default()

        # Linetypes (özelleri ekle, standartlar kalsın)
        for lt in d.get("linetypes", []):
            doc.linetypes[lt["name"]] = Linetype.from_dict(lt)

        # Entities
        doc.entities = [Entity.from_dict(e) for e in d.get("entities", [])]

        # Blocks
        doc.blocks = {}
        for bd in d.get("blocks", []):
            block = Block.from_dict(bd, Entity.from_dict)
            doc.blocks[block.name] = block

        return doc

    # ── İstatistik ────────────────────────────────────────────────────────

    @property
    def entity_count(self) -> int:
        return len(self.entities)

    @property
    def layer_count(self) -> int:
        return len(self.layers)
