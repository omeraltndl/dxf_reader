"""
Komut Deseni (Undo/Redo)
Tüm modifikasyonlar Command olarak yığına eklenir.
"""

from typing import List, Callable, Optional
from copy import deepcopy

from app.models import Document, Entity, Layer


class Command:
    description: str = ""

    def execute(self, doc: Document):
        raise NotImplementedError

    def undo(self, doc: Document):
        raise NotImplementedError


# ── Add / Remove ─────────────────────────────────────────────────────────────

class AddEntityCommand(Command):
    def __init__(self, entity: Entity):
        self.entity = entity
        self.description = f"{entity.kind.value.capitalize()} ekle"

    def execute(self, doc):
        doc.entities.append(self.entity)
        doc.mark_modified()

    def undo(self, doc):
        doc.entities = [e for e in doc.entities if e.id != self.entity.id]
        doc.mark_modified()


class AddEntitiesCommand(Command):
    def __init__(self, entities: List[Entity], description: str = None):
        self.entities = list(entities)
        self.description = description or f"{len(entities)} nesne ekle"

    def execute(self, doc):
        for e in self.entities:
            doc.entities.append(e)
        doc.mark_modified()

    def undo(self, doc):
        ids = {e.id for e in self.entities}
        doc.entities = [e for e in doc.entities if e.id not in ids]
        doc.mark_modified()


class RemoveEntitiesCommand(Command):
    def __init__(self, entities: List[Entity]):
        self.entities = list(entities)
        self.description = f"{len(entities)} nesne sil"

    def execute(self, doc):
        ids = {e.id for e in self.entities}
        doc.entities = [e for e in doc.entities if e.id not in ids]
        doc.mark_modified()

    def undo(self, doc):
        for e in self.entities:
            doc.entities.append(e)
        doc.mark_modified()


# ── Modify ───────────────────────────────────────────────────────────────────

class TranslateCommand(Command):
    def __init__(self, entities: List[Entity], dx: float, dy: float):
        self.ids = [e.id for e in entities]
        self.dx, self.dy = dx, dy
        self.description = f"{len(entities)} nesne taşı"

    def execute(self, doc):
        for e in doc.entities:
            if e.id in self.ids:
                e.translate(self.dx, self.dy)
        doc.mark_modified()

    def undo(self, doc):
        for e in doc.entities:
            if e.id in self.ids:
                e.translate(-self.dx, -self.dy)
        doc.mark_modified()


class RotateCommand(Command):
    def __init__(self, entities: List[Entity], center, angle_deg: float):
        self.ids = [e.id for e in entities]
        self.center = center
        self.angle = angle_deg
        self.description = f"{len(entities)} nesne döndür"

    def execute(self, doc):
        for e in doc.entities:
            if e.id in self.ids:
                e.rotate(self.center, self.angle)
        doc.mark_modified()

    def undo(self, doc):
        for e in doc.entities:
            if e.id in self.ids:
                e.rotate(self.center, -self.angle)
        doc.mark_modified()


class ScaleCommand(Command):
    def __init__(self, entities: List[Entity], center, factor: float):
        self.ids = [e.id for e in entities]
        self.center = center
        self.factor = factor
        self.description = f"{len(entities)} nesne ölçekle"

    def execute(self, doc):
        for e in doc.entities:
            if e.id in self.ids:
                e.scale_by(self.center, self.factor)
        doc.mark_modified()

    def undo(self, doc):
        if self.factor == 0:
            return
        inv = 1.0 / self.factor
        for e in doc.entities:
            if e.id in self.ids:
                e.scale_by(self.center, inv)
        doc.mark_modified()


class ReplaceEntitiesCommand(Command):
    """Bir grup entity'yi başka bir grupla değiştir (trim, fillet, vb. için)"""
    def __init__(self, removed: List[Entity], added: List[Entity], description: str = ""):
        self.removed = list(removed)
        self.added = list(added)
        self.description = description or "Düzenle"

    def execute(self, doc):
        ids = {e.id for e in self.removed}
        doc.entities = [e for e in doc.entities if e.id not in ids]
        for e in self.added:
            doc.entities.append(e)
        doc.mark_modified()

    def undo(self, doc):
        ids = {e.id for e in self.added}
        doc.entities = [e for e in doc.entities if e.id not in ids]
        for e in self.removed:
            doc.entities.append(e)
        doc.mark_modified()


class ChangePropertyCommand(Command):
    def __init__(self, entity_id: str, attr: str, old_value, new_value):
        self.entity_id = entity_id
        self.attr = attr
        self.old_value = old_value
        self.new_value = new_value
        self.description = f"{attr} = {new_value}"

    def execute(self, doc):
        e = doc.get_entity(self.entity_id)
        if e:
            setattr(e, self.attr, self.new_value)
            doc.mark_modified()

    def undo(self, doc):
        e = doc.get_entity(self.entity_id)
        if e:
            setattr(e, self.attr, self.old_value)
            doc.mark_modified()


class BatchPropertyCommand(Command):
    """Birden fazla nesneye aynı property değişikliği uygula"""
    def __init__(self, entity_ids: List[str], attr: str, new_value, old_values: dict = None):
        self.entity_ids = list(entity_ids)
        self.attr = attr
        self.new_value = new_value
        self.old_values = old_values or {}    # id -> eski değer
        self.description = f"{attr} = {new_value} ({len(entity_ids)} nesne)"

    def execute(self, doc):
        for eid in self.entity_ids:
            e = doc.get_entity(eid)
            if e:
                if eid not in self.old_values:
                    self.old_values[eid] = getattr(e, self.attr)
                setattr(e, self.attr, self.new_value)
        doc.mark_modified()

    def undo(self, doc):
        for eid in self.entity_ids:
            e = doc.get_entity(eid)
            if e and eid in self.old_values:
                setattr(e, self.attr, self.old_values[eid])
        doc.mark_modified()


# ── Layer komutları ──────────────────────────────────────────────────────────

class AddLayerCommand(Command):
    def __init__(self, layer: Layer):
        self.layer = layer
        self.description = f"Katman ekle: {layer.name}"

    def execute(self, doc):
        doc.add_layer(self.layer)

    def undo(self, doc):
        doc.remove_layer(self.layer.name)


class RemoveLayerCommand(Command):
    def __init__(self, name: str):
        self.name = name
        self._stored_layer = None
        self._reassigned = []
        self.description = f"Katman sil: {name}"

    def execute(self, doc):
        if self.name not in doc.layers:
            return
        self._stored_layer = doc.layers[self.name]
        self._reassigned = [(e.id, e.layer) for e in doc.entities if e.layer == self.name]
        doc.remove_layer(self.name)

    def undo(self, doc):
        if not self._stored_layer:
            return
        doc.layers[self.name] = self._stored_layer
        for eid, _ in self._reassigned:
            e = doc.get_entity(eid)
            if e:
                e.layer = self.name
        doc.mark_modified()


# ── Undo/Redo geçmişi ────────────────────────────────────────────────────────

class CommandHistory:
    MAX_HISTORY = 200

    def __init__(self):
        self._undo: List[Command] = []
        self._redo: List[Command] = []
        self._listeners: List[Callable[[], None]] = []

    def add_listener(self, cb):
        self._listeners.append(cb)

    def _notify(self):
        for cb in self._listeners:
            try:
                cb()
            except Exception:
                pass

    def execute(self, doc, cmd: Command):
        cmd.execute(doc)
        self._undo.append(cmd)
        if len(self._undo) > self.MAX_HISTORY:
            self._undo.pop(0)
        self._redo.clear()
        self._notify()

    def undo(self, doc) -> Optional[str]:
        if not self._undo:
            return None
        c = self._undo.pop()
        c.undo(doc)
        self._redo.append(c)
        self._notify()
        return c.description

    def redo(self, doc) -> Optional[str]:
        if not self._redo:
            return None
        c = self._redo.pop()
        c.execute(doc)
        self._undo.append(c)
        self._notify()
        return c.description

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def clear(self):
        self._undo.clear()
        self._redo.clear()
        self._notify()

    def undo_description(self):
        return self._undo[-1].description if self._undo else None

    def redo_description(self):
        return self._redo[-1].description if self._redo else None
