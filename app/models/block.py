"""
Block tanımı — tekrar kullanılabilir nesne grubu
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple


@dataclass
class Block:
    """Bir blok = entity listesi + insertion point"""
    name: str
    description: str = ""
    base_point: Tuple[float, float] = (0, 0)
    entities: List = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "base_point": list(self.base_point),
            "entities": [e.to_dict() for e in self.entities],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any], entity_factory) -> "Block":
        return cls(
            name=d["name"],
            description=d.get("description", ""),
            base_point=tuple(d.get("base_point", (0, 0))),
            entities=[entity_factory(e) for e in d.get("entities", [])],
        )
