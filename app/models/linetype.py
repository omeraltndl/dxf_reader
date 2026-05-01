"""
Çizgi tipleri (linetypes)
AutoCAD-uyumlu standart linetypes.
"""

from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class Linetype:
    """Çizgi tipi tanımı"""
    name: str
    description: str = ""
    pattern: List[float] = field(default_factory=list)  # +/- uzunluk segmentleri (mm)

    def to_dict(self):
        return {"name": self.name, "description": self.description, "pattern": list(self.pattern)}

    @classmethod
    def from_dict(cls, d):
        return cls(name=d["name"], description=d.get("description", ""), pattern=list(d.get("pattern", [])))


# Standart linetype'lar
STANDARD_LINETYPES: Dict[str, Linetype] = {
    "Continuous": Linetype("Continuous", "Düz çizgi", []),
    "Dashed":     Linetype("Dashed",     "Kesikli", [5.0, -2.0]),
    "Dotted":     Linetype("Dotted",     "Noktalı", [0.0, -2.0]),
    "DashDot":    Linetype("DashDot",    "Çizgi-nokta", [10.0, -2.0, 0.0, -2.0]),
    "Center":     Linetype("Center",     "Merkez çizgi", [12.5, -2.5, 2.5, -2.5]),
    "Hidden":     Linetype("Hidden",     "Gizli çizgi", [3.0, -1.5]),
    "Phantom":    Linetype("Phantom",    "Hayalet", [12.5, -2.5, 2.5, -2.5, 2.5, -2.5]),
    "Border":     Linetype("Border",     "Kenarlık", [12.5, -2.5, 12.5, -2.5, 0.0, -2.5]),
}


def get_linetype(name: str) -> Linetype:
    return STANDARD_LINETYPES.get(name, STANDARD_LINETYPES["Continuous"])


# Standart lineweight'ler (mm)
STANDARD_LINEWEIGHTS = [
    0.00, 0.05, 0.09, 0.13, 0.15, 0.18, 0.20, 0.25, 0.30, 0.35,
    0.40, 0.50, 0.53, 0.60, 0.70, 0.80, 0.90, 1.00, 1.06, 1.20,
    1.40, 1.58, 2.00, 2.11,
]
