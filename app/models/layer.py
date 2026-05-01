"""
Katman (Layer)
AutoCAD seviyesinde — renk, linetype, lineweight, plot, frozen, locked.
"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class Layer:
    name: str
    color: str = "#1A1A1A"
    linetype: str = "Continuous"
    lineweight: float = 0.25      # mm (0 = ByBlock)
    visible: bool = True          # ON/OFF
    locked: bool = False
    frozen: bool = False          # tamamen ignore edilir (hesaplamalarda da)
    plottable: bool = True
    transparency: int = 0         # 0-90

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "color": self.color,
            "linetype": self.linetype,
            "lineweight": self.lineweight,
            "visible": self.visible,
            "locked": self.locked,
            "frozen": self.frozen,
            "plottable": self.plottable,
            "transparency": self.transparency,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Layer":
        return cls(
            name=d["name"],
            color=d.get("color", "#1A1A1A"),
            linetype=d.get("linetype", "Continuous"),
            lineweight=d.get("lineweight", 0.25),
            visible=d.get("visible", True),
            locked=d.get("locked", False),
            frozen=d.get("frozen", False),
            plottable=d.get("plottable", True),
            transparency=d.get("transparency", 0),
        )

    @classmethod
    def default(cls) -> "Layer":
        return cls(name="0", color="#1A1A1A")
